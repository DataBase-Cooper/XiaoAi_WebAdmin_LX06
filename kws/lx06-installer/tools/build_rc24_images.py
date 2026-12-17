"""Build new rc24 images from immutable rc23 and a pinned native ROM staging.

WSL Python only. This creates local images and packed-file evidence, never flashes
or publishes. It does not infer acoustic acceptance from ABI or image checks.
The corresponding package entry must separately require real device evidence for
this exact staging manifest. Source and all earlier outputs remain unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

from build_rc20_images import inventory, run, sha, write_json
import build_rc23_images as ui_checks

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261101.1-rc24'
BASE_VERSION = 'V20261031.1-rc23'
BASE = ROOT / 'build/releases' / ('LX06Installer-' + BASE_VERSION)
OUTPUT = ROOT / 'build' / ('firmware-' + VERSION)
COMPONENTS = ROOT / 'build/rc24-components'
SCRIPTS = ROOT / 'build/rc24-scripts'
FLAVORS = ('official', 'official-ssh', 'official-hooked')
VERSION_FILES = {'usr/sbin/lx06webd', 'lx06-firmware-version',
                 'usr/lib/lx06/wake-stack.json', 'usr/lib/lx06/web/index.html'}


def relative(root, name):
    """Manifest paths must stay inside one nominated source tree."""
    assert isinstance(name, str) and name and not name.startswith('/')
    assert '\\' not in name and ':' not in name and '..' not in name.split('/')
    result = root / name
    assert result.resolve().is_relative_to(root.resolve())
    return result


def checked_staging(folder, expected):
    folder = folder.resolve()
    assert re.fullmatch(r'[0-9a-f]{64}', expected)
    manifest_file = folder / 'manifest.json'
    assert sha(manifest_file) == expected, 'staging manifest changed'
    data = json.loads(manifest_file.read_text())
    assert data['schema'] == 'lx06-rc24-production-audio-staging-v1'
    assert data['passed'] and data['canonical_unchanged']
    assert data['status'] == 'pending_acoustic'
    assert data['baseline_image_sha256'] == sha(BASE / 'official-ssh/root.squashfs')
    assert {p.relative_to(folder).as_posix() for p in folder.rglob('*')
            if p.is_file() and not p.is_symlink()} == set(data['files']) | {'manifest.json'}
    assert {p.relative_to(folder).as_posix() for p in folder.rglob('*')
            if p.is_symlink()} == set(data['symlinks'])
    for name, record in data['files'].items():
        path = relative(folder, name)
        assert path.is_file() and not path.is_symlink(), name
        assert sha(path) == record['sha256'] and path.stat().st_size == record['bytes'], name
    for name, target in data['symlinks'].items():
        path = relative(folder, name)
        assert path.is_symlink() and os.readlink(path) == target, name
    assert len(data['products']) == 11
    assert set(data['overlay_allowlist']) == {
        p.relative_to(folder / 'rom').as_posix()
        for p in (folder / 'rom').rglob('*') if p.is_file() or p.is_symlink()}
    assert not any(name.startswith(('data/', 'usr/bin/lx06-model-'))
                   for name in data['overlay_allowlist'])
    return folder, data


def checked_scripts(native, expected_stage, folder=SCRIPTS):
    data = json.loads((folder / 'provenance.json').read_text())
    assert data['schema'] == 'lx06-rc24-script-preparation-v1'
    assert data['version'] == VERSION and data['base_version'] == BASE_VERSION
    assert data['stage_manifest_sha256'] == expected_stage
    assert data['compressed_payloads_scanned'] and not data['uploaded'] and not data['executed']
    names = {'xz_watch.sh', 'doubao_watch.sh', 'door_open.sh', 'chatgpt_account.sh',
             'grok_account.sh', 'deepseek_account.sh'}
    assert set(data['scripts']) == {p.name for p in folder.glob('*.sh')} == names
    for name, record in data['scripts'].items():
        path = folder / name
        assert path.is_file() and not path.is_symlink()
        assert sha(path) == record['sha256'] and path.stat().st_size == record['bytes'], name
    assert data['rom_products'] == {role: {key:record[key] for key in ('path', 'sha256', 'bytes')}
                                    for role,record in native['products'].items()}
    return data


def install_overlay(tree, stage, manifest):
    """Set intended packed modes explicitly; DrvFS chmod is not provenance."""
    modes = {record['path'].lstrip('/'): int(record['mode'], 8)
             for record in manifest['products'].values()}
    for name in manifest['overlay_allowlist']:
        source = relative(stage / 'rom', name)
        target = relative(tree, name)
        assert target.parent.is_dir(), 'unexpected new directory: ' + name
        if source.is_symlink():
            assert name == 'etc/rc.d/S84lx06-native-audio'
            assert os.readlink(source) == '../init.d/lx06-native-audio'
            assert not target.exists() and not target.is_symlink()
            target.symlink_to(os.readlink(source))
            run('chown', '-h', '0:0', target)
        else:
            assert not target.is_symlink()
            shutil.copyfile(source, target)
            mode = modes.get(name, 0o644 if name.endswith('.sha256') else 0o755)
            target.chmod(mode)
            run('chown', '0:0', target)
            assert sha(target) == sha(source)


def check_extensions(tree, temporary, scripts=SCRIPTS):
    checks = []
    folders = [('rc24', scripts), ('rc23', BASE / '用户脚本'),
               ('sanitized', scripts / 'public-templates' / VERSION)]
    for label, folder in folders:
        assert len(list(folder.glob('*.sh'))) == 6
        for script in sorted(folder.glob('*.sh')):
            data = script.read_bytes()
            expected = b'# LX06-EXTENSION-BEGIN' in data[:16384]
            result = subprocess.run(['qemu-arm', '-L', str(tree), str(tree / 'usr/sbin/lx06webd'),
                '--check-extension', str(script)], capture_output=True, text=True, timeout=20)
            assert result.returncode == (0 if expected else 1), (label, script.name)
            assert json.loads(result.stdout)['ok'] == expected
            if expected:
                end = data.index(b'# LX06-EXTENSION-END') + len(b'# LX06-EXTENSION-END')
                sample = temporary / (label + '-' + script.name)
                sample.write_bytes(data[:end] + b'\nexit 0\n')
                sample.chmod(0o600)
                env = {k:v for k,v in os.environ.items() if not k.startswith('LX06_EXTENSION_')}
                shown = subprocess.run(['qemu-arm', '-L', str(tree), str(tree / 'usr/lib/lx06/script-settings'),
                    'show', str(sample)], capture_output=True, text=True, env=env, timeout=20)
                assert shown.returncode == 0 and 'values' in json.loads(shown.stdout), (label, script.name)
            checks.append(dict(source=label, script=script.name, extension=expected))
    return checks


def main(args):
    assert __debug__, 'integrity checks require ordinary Python'
    assert os.geteuid() == 0, 'root WSL filesystem is required for packed metadata'
    output = args.output.resolve()
    scripts = args.scripts.resolve()
    components = (args.components or
                  (COMPONENTS if output == OUTPUT.resolve() else
                   output.parent / (output.name + '-components'))).resolve()
    assert not output.exists() and not components.exists(), 'never overwrite a previous rc24 attempt'
    assert output != components and not output.is_relative_to(components) and not components.is_relative_to(output), 'image/component outputs must be separate new directories'
    stage, native = checked_staging(args.staging, args.staging_sha)
    assert all(not destination.is_relative_to(source) for destination in (output, components)
               for source in (stage, scripts, BASE.resolve())), 'outputs cannot be placed inside immutable inputs'
    script_provenance = checked_scripts(native, args.staging_sha, scripts)
    script_provenance_sha = sha(scripts / 'provenance.json')
    base_manifest = json.loads((BASE / '文件校验.json').read_text())
    assert base_manifest['version'] == BASE_VERSION
    for flavor in FLAVORS:
        assert sha(BASE / flavor / 'root.squashfs') == base_manifest['files'][flavor + '/root.squashfs']['sha256']
    # Keep the accepted rc23 UI/settings/catalog. Only its displayed firmware
    # version requires a fresh webd; parser and controls are verified from the
    # actual packed executable below.
    components.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='lx06-rc24-image-') as temporary:
        temporary = Path(temporary)
        webd = components / 'lx06webd'
        subprocess.run(['bash', str(ROOT / 'scripts/build_webd_standalone.sh'), str(webd)],
            cwd=ROOT, check=True, env={**os.environ, 'LX06_FW_VERSION': VERSION,
              'LX06_LIB': str(ROOT / 'build/model-adapter-v1/abi'), 'LX06_BUILD_TMPDIR': str(temporary)})
        web_sources = sorted({Path(__file__), ROOT / 'scripts/build_webd_standalone.sh',
            *[p for p in (ROOT / 'hooks/webd').rglob('*') if p.suffix in ('.c', '.h')],
            *[p for p in (ROOT / 'build/model-adapter-v1/abi').rglob('*') if p.is_file()]})
        component_sources = dict(version=VERSION, webd_sha256=sha(webd),
            source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in web_sources},
            native_staging_sha256=args.staging_sha,
            toolchain=subprocess.check_output(['arm-linux-gnueabihf-gcc', '--version'], text=True).splitlines()[0])
        write_json(components / 'source-build.json', component_sources)
        assembled = temporary / 'images'
        assembled.mkdir()
        allowlist = set(native['overlay_allowlist']) | VERSION_FILES
        check = None
        for flavor in FLAVORS:
            source = BASE / flavor
            dest = assembled / flavor
            dest.mkdir()
            base = source / 'root.squashfs'
            image = dest / 'root.squashfs'
            meta = json.loads((source / 'firmware.json').read_text())
            changed, added = {}, []
            if flavor != 'official-ssh':
                shutil.copyfile(base, image)
            else:
                tree = temporary / 'root'
                run('unsquashfs', '-q', '-d', tree, base)
                before = inventory(tree)
                for name, digest in native['baseline_preservation_witness'].items():
                    assert sha(tree / name) == digest, 'unexpected baseline source: ' + name
                install_overlay(tree, stage, native)
                shutil.copyfile(webd, tree / 'usr/sbin/lx06webd')
                (tree / 'usr/sbin/lx06webd').chmod(before['usr/sbin/lx06webd']['mode'] & 0o7777)
                # Firmware upgrade console UI (hooks/webd/index.html -> / GET 源)
                webhtml = tree / 'usr/lib/lx06/web/index.html'
                shutil.copyfile(ROOT / 'hooks/webd/index.html', webhtml)
                webhtml.chmod(before['usr/lib/lx06/web/index.html']['mode'] & 0o7777)
                run('chown', '0:0', webhtml)
                (tree / 'lx06-firmware-version').write_text(VERSION + '\n')
                wake_path = tree / 'usr/lib/lx06/wake-stack.json'
                wake = json.loads(wake_path.read_text())
                assert wake['calibration_identity'] == ui_checks.CALIBRATION
                wake['version'] = VERSION
                for name in set(wake['files']) | set(native['overlay_allowlist']):
                    path = tree / name
                    if path.is_file() and not path.is_symlink():
                        wake['files'][name] = sha(path)
                write_json(wake_path, wake)
                after = inventory(tree)
                assert before.keys() <= after.keys(), 'no original node can be removed'
                added = sorted(after.keys() - before.keys())
                changed = {name: after[name].get('sha256') for name in before if before[name] != after[name]}
                assert set(added) | set(changed) <= allowlist
                assert VERSION_FILES <= set(changed)
                metadata_changes = {}
                for name in before.keys() & after.keys():
                    if name not in allowlist:
                        assert before[name] == after[name], 'unrelated node changed: ' + name
                    elif name in native['overlay_allowlist']:
                        # The accepted tap was 0755; the new shared object is
                        # intentionally 0644. Only manifest-declared overlay
                        # regular-file modes may differ, never node type/owner.
                        declared = native['intended_file_metadata']['/' + name]
                        assert stat.S_ISREG(after[name]['mode'])
                        assert stat.S_IMODE(after[name]['mode']) == int(declared['mode'], 8)
                        assert after[name]['uid'] == after[name]['gid'] == 0
                        assert stat.S_IFMT(before[name]['mode']) == stat.S_IFMT(after[name]['mode'])
                        if before[name]['mode'] != after[name]['mode']:
                            metadata_changes[name] = dict(before_mode=oct(before[name]['mode'] & 0o7777),
                                                          after_mode=oct(after[name]['mode'] & 0o7777))
                    else:
                        assert {k:v for k,v in before[name].items() if k != 'sha256'} == {
                               k:v for k,v in after[name].items() if k != 'sha256'}, name
                for name, digest in native['preserved_stock_paths'].items():
                    # Native staging preserves webd; the image entry separately
                    # recompiles it solely to display this firmware version.
                    if name not in VERSION_FILES:
                        assert sha(tree / name) == digest, name
                assert not (tree / 'data/lx06').exists() and not (tree / 'data/wakeword').exists()
                run('mksquashfs', tree, image, '-noappend', '-comp', 'xz', '-b', '131072',
                    '-tailends', '-no-xattrs', '-no-exports', '-all-root', '-processors', '2', '-no-progress')
                verified = temporary / 'verified'
                run('unsquashfs', '-q', '-d', verified, image)
                assert inventory(verified) == after, 'packed node/metadata mismatch'
                packed_wake = json.loads((verified / 'usr/lib/lx06/wake-stack.json').read_text())
                assert all(sha(verified / name) == value for name, value in packed_wake['files'].items())
                for record in native['products'].values():
                    p = verified / record['path'].lstrip('/')
                    assert sha(p) == record['sha256']
                    assert stat.S_IMODE(p.stat().st_mode) == int(record['mode'], 8)
                    assert p.stat().st_uid == p.stat().st_gid == 0 and p.stat().st_nlink == 1
                for name, record in native['intended_file_metadata'].items():
                    assert name.startswith('/') and record['symlink'] is False
                    p = relative(verified, name[1:])
                    assert p.is_file() and not p.is_symlink(), name
                    st = p.stat()
                    assert stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == int(record['mode'], 8), name
                    assert st.st_uid == record['uid'] == 0 and st.st_gid == record['gid'] == 0, name
                    assert st.st_nlink == record['nlink'] == 1, name
                extensions = check_extensions(verified, temporary, scripts)
                catalog = ui_checks.check_catalog(verified)
                decimal = ui_checks.check_decimal_store(verified)
                check = dict(version=VERSION, actual_packed_arm_binary=True,
                    native_staging_sha256=args.staging_sha, native_products=native['products'],
                    native_metadata_verified=len(native['intended_file_metadata']),
                    checks=extensions, model_catalog=catalog, decimal_controls=decimal,
                    calibration_identity=ui_checks.CALIBRATION, mfcc_sha256=ui_checks.WAKE_HASHES,
                    untouched_runtime_and_wake_verified=True, packed_wake_manifest_verified=True,
                    actual_device_tested=False, acceptance_complete=False, network_requests=False)
                write_json(assembled / 'extension-verification.json', check)
                meta['internal_web_version'] = VERSION
            assert image.stat().st_size <= 41943040
            audit = dict(version=VERSION, flavor=flavor, base_version=BASE_VERSION,
                base_sha256=sha(base), sha256=sha(image), bytes=image.stat().st_size,
                changed_files=changed, added_files=added, removed_files=[],
                allowed_changes=sorted(allowlist), other_original_files_identical=True,
                file_modes_nodes_links_verified=flavor == 'official-ssh',
                native_staging_sha256=args.staging_sha,
                declared_metadata_changes=metadata_changes if flavor == 'official-ssh' else {},
                flashed=False, acceptance_complete=False)
            write_json(dest / 'image-audit.json', audit)
            meta.update(version=VERSION, sha256=sha(image), release_notes='docs/rc24-release.md',
                        native_staging_sha256=args.staging_sha, acceptance_complete=False)
            if 'companion_scripts' in meta:
                meta['companion_scripts'] = {name: dict(sha256=sha(scripts / name),
                    client_sha256=next(iter(script_provenance['scripts'][name]['embedded_helpers'].values())))
                    for name in ('xz_watch.sh', 'doubao_watch.sh')}
            if 'account_scripts' in meta:
                meta['account_scripts'] = {name: dict(sha256=sha(scripts / name),
                    helpers='rc24 ROM account audio; script-owned provider authentication')
                    for name in ('chatgpt_account.sh', 'grok_account.sh', 'deepseek_account.sh')}
            write_json(dest / 'firmware.json', meta)
            (dest / 'version.txt').write_text(VERSION + '\n')
            (dest / 'SHA256SUMS.txt').write_text(f'{sha(image)}  {image.stat().st_size}  root.squashfs\n')
            (dest / 'SOURCE.txt').write_text('rc24: immutable rc23 baseline plus pinned native ROM overlay. '
                'Official images unchanged. Actual node differences: image-audit.json. Local image evidence '
                'does not substitute acoustic acceptance.\n')
            print(json.dumps(audit), flush=True)
        assert check is not None
        write_json(assembled / 'native-source-reference.json', dict(version=VERSION,
            manifest_sha256=args.staging_sha, source_staging=stage.relative_to(ROOT).as_posix(),
            products=native['products'], acceptance_complete=False, published=False))
        write_json(assembled / 'component-source-build.json', component_sources)
        assert sha(scripts / 'provenance.json') == script_provenance_sha
        assert checked_scripts(native, args.staging_sha, scripts) == script_provenance
        checked_staging(stage, args.staging_sha)
        write_json(assembled / 'image-bundle-manifest.json', dict(schema='lx06-rc24-image-bundle-v1',
            version=VERSION, base_version=BASE_VERSION, native_staging_sha256=args.staging_sha,
            files={p.relative_to(assembled).as_posix(): dict(sha256=sha(p), bytes=p.stat().st_size)
                   for p in sorted(assembled.rglob('*')) if p.is_file()}))
        shutil.copytree(assembled, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staging', type=Path, required=True)
    parser.add_argument('--staging-sha', required=True)
    parser.add_argument('--scripts', type=Path, default=SCRIPTS,
                        help='Exact prepared script directory matching this staging SHA')
    parser.add_argument('--output', type=Path, default=OUTPUT,
                        help='New complete image directory; existing paths are refused')
    parser.add_argument('--components', type=Path,
                        help='New component-build directory; defaults beside a custom output')
    main(parser.parse_args())
