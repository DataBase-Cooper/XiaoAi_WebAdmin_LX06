"""Build the rc23 UI/wake freeze from immutable rc22 (WSL Python).

Only the six allowlisted enhanced-image paths may change. Audio, ASR, voice,
HTTP, router, watcher, MFCC and training bytes are inherited. Current audio
experiments are intentionally not compiled. Every check runs locally against
the exact packed ARM files, never against a speaker or a user's DATA.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from build_rc20_images import inventory, sha, write_json, run
from build_rc22_images import check_decimal_store

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261031.1-rc23'
BASE = ROOT/'build/releases/LX06Installer-V20261031.1-rc22'
OUT = ROOT/'build'/('firmware-'+VERSION)
BIN = ROOT/'build/rc23-components'
SCRIPTS = ROOT/'build/rc23-scripts'
CALIBRATION = 'mfcc-lifter32:8:duration-bank2-candidate1'
REPLACEMENTS = {'usr/sbin/lx06webd': BIN/'lx06webd',
                'usr/lib/lx06/script-settings': BIN/'script-settings',
                'usr/lib/lx06/web/index.html': BIN/'index.html',
                'usr/bin/lx06-model-tool': BIN/'model-tool'}
ALLOWLIST = set(REPLACEMENTS) | {'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json'}
REQUIRED = {'usr/sbin/lx06webd', 'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json'}
WAKE_HASHES = {
    'wakeword_template': '290526df742628120f9fd4602f06d6fc01a93b1322613bd54d6bd9ed044479cc',
    'wakeword_calibrate': '4bab1a648f5087469455ae1f3f8f5322933d39bd3954bba689fe6b28f4244e97',
    'watch-ww.sh': '7d5285840be8007d18be6a6bb879274c295882e394b37d8b688868cd44945cc6',
    'ww-train.sh': '9b11c76b64fe843ea0a8b6cfcf5e402fe82abead20ef97f53b20ab4ae7b6430b',
    'ww-record.sh': 'f2029a1ad4d21481cb307a8e7191973a47b83da72027187a1b2fa9474b40d4d4'}
FROZEN_RUNTIME = ['usr/bin/lx06-model-'+name for name in ('audio', 'asr', 'voice', 'http')]


def compile_components(td):
    """Compile only reviewed generic UI/settings/catalog components."""
    assert not BIN.exists(), 'preserve prior component build'
    BIN.mkdir(parents=True)
    env = {**os.environ, 'LX06_LIB': str(ROOT/'build/model-adapter-v1/abi'),
           'LX06_FW_VERSION': VERSION, 'LX06_BUILD_TMPDIR': str(td)}
    for script, name in [('build_webd_standalone.sh', 'lx06webd'),
                         ('build_script_settings.sh', 'script-settings')]:
        subprocess.run(['bash', str(ROOT/'scripts'/script), str(BIN/name)], cwd=ROOT, env=env, check=True)
    subprocess.run(['bash', str(ROOT/'runtime/model-adapter/build.sh'), str(BIN/'model-tool'), 'model-tool.c'],
                   cwd=ROOT, env=env, check=True)
    shutil.copyfile(ROOT/'hooks/webd/index.html', BIN/'index.html')
    # Recompile to a disposable path solely to verify the source still
    # describes the accepted rc21/rc22 MFCC bytes. These are NOT replacements.
    provenance = {}
    for name in ('wakeword_template', 'wakeword_calibrate'):
        target = td/name
        flags = ['-DWW_MFCC=3'] if name == 'wakeword_template' else []
        run('arm-linux-gnueabihf-gcc', '-O3', '-mcpu=cortex-a53', '-mfpu=neon-vfpv4',
            '-static', '-ffast-math', *flags, '-o', target, ROOT/'hooks/wakeword'/(name+'.c'), '-lm')
        run('arm-linux-gnueabihf-strip', target)
        assert sha(target) == WAKE_HASHES[name] == sha(ROOT/'build/rc21-components'/name), name+' source drift'
        provenance[name] = dict(source_sha256=sha(ROOT/'hooks/wakeword'/(name+'.c')),
                                rebuilt_sha256=sha(target), matches_accepted_rc21=True, packed_from='rc22 image')
    sources = [ROOT/'scripts/build_webd_standalone.sh', ROOT/'scripts/build_script_settings.sh',
               ROOT/'runtime/model-adapter/build.sh', ROOT/'runtime/model-adapter/model-tool.c',
               ROOT/'runtime/model-adapter/script-settings.c', ROOT/'hooks/webd/app-extension.h',
               ROOT/'hooks/webd/webd.c', ROOT/'hooks/webd/index.html', Path(__file__)]
    write_json(BIN/'source-build.json', dict(version=VERSION, calibration_identity=CALIBRATION,
        source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in sources},
        components={name: sha(path) for name, path in REPLACEMENTS.items()}, mfcc_source_provenance=provenance,
        audio_compiled=False, device_operations=False))
    return provenance


def check_catalog(tree):
    """The actual packed ARM model-tool merges provider catalog layouts."""
    prefix = ['qemu-arm', '-L', str(tree), str(tree/'usr/bin/lx06-model-tool'), 'list-options', 'model']
    def invoke(catalog, mappings):
        return subprocess.run(prefix+mappings, input=json.dumps(catalog), capture_output=True, text=True, timeout=20)
    mappings = ['models', 'slug', 'display_name', 'visibility', 'list', 'data', 'id', 'name', '-', '-']
    catalog = dict(models=[dict(slug='a', display_name='模型甲', visibility='list'),
                           dict(slug='hidden', visibility='hide')],
                   data=[dict(id='a', name='Duplicate'), dict(id='b', name='模型乙'), dict(id='c')])
    result = invoke(catalog, mappings)
    assert result.returncode == 0, result.stderr
    options = json.loads(result.stdout)['options']['model']
    assert options == [dict(value='a', label='模型甲'), dict(value='b', label='模型乙'), dict(value='c', label='c')], options
    repeated = invoke(dict(data=[dict(id='model-'+str(n), name='Model '+str(n)) for n in range(17)]),
                      ['data', 'id', 'name', '-', '-']*4)
    assert repeated.returncode == 0 and len(json.loads(repeated.stdout)['options']['model']) == 17
    larger = invoke(dict(data=[dict(id='m'+str(n)) for n in range(40)]), ['data', 'id', 'name', '-', '-']*4)
    assert larger.returncode == 0 and len(json.loads(larger.stdout)['options']['model']) == 40
    # The primary schema must reject malformed records; alternative schemas
    # may skip a missing alternate id key by design (e.g. slug versus id).
    invalid = [dict(models=[], data=[]), dict(models=[dict(slug='good', visibility='list'),
               dict(display_name='missing id', visibility='list')]),
               dict(data=[dict(id='bad\nvalue')]), dict(data=[dict(id=str(n)) for n in range(65)])]
    for value in invalid:
        denied = invoke(value, mappings)
        assert denied.returncode != 0 and not denied.stdout, (value, denied.stdout)
    return dict(actual_packed_arm_binary=True, mixed_catalogs=True, merge_deduplicate=True,
                repeated_17_models_4_mappings=True, repeated_40_models_4_mappings=True,
                invalid_catalogs_rejected=len(invalid), network_requests=False)


def check_extensions(tree, td):
    checks = []
    for label, folder in [('rc23', SCRIPTS), ('rc22', BASE/'用户脚本'),
                          ('sanitized', ROOT/'scripts/examples/user-scripts'/VERSION)]:
        assert len(list(folder.glob('*.sh'))) == 6
        for script in sorted(folder.glob('*.sh')):
            data = script.read_bytes()
            expected = b'# LX06-EXTENSION-BEGIN' in data[:16384]
            result = subprocess.run(['qemu-arm', '-L', str(tree), str(tree/'usr/sbin/lx06webd'),
                                     '--check-extension', str(script)], capture_output=True, text=True, timeout=20)
            assert result.returncode == (0 if expected else 1), (label, script.name, result.stdout)
            assert json.loads(result.stdout)['ok'] == expected
            if expected:
                end = data.index(b'# LX06-EXTENSION-END')+len(b'# LX06-EXTENSION-END')
                sample = td/(label+'-'+script.name)
                sample.write_bytes(data[:end]+b'\nexit 0\n'); sample.chmod(0o600)
                env = {k:v for k,v in os.environ.items() if not k.startswith('LX06_EXTENSION_')}
                shown = subprocess.run(['qemu-arm', '-L', str(tree), str(tree/'usr/lib/lx06/script-settings'),
                                        'show', str(sample)], capture_output=True, text=True, env=env, timeout=20)
                assert shown.returncode == 0 and 'values' in json.loads(shown.stdout), (script.name, shown.stdout)
            checks.append(dict(source=label, script=script.name, extension=expected))
    return checks


def update_script_metadata(meta):
    provenance = json.loads((SCRIPTS/'provenance.json').read_text())
    assert provenance['version'] == VERSION and not provenance['experimental_audio_included']
    for name, info in provenance['scripts'].items():
        assert info['sha256'] == sha(SCRIPTS/name)
    if 'companion_scripts' in meta:
        meta['companion_scripts'] = {name: dict(sha256=sha(SCRIPTS/name), client_sha256=
            next(iter(provenance['scripts'][name]['embedded_helpers'].values())))
            for name in ('xz_watch.sh', 'doubao_watch.sh')}
    if 'account_scripts' in meta:
        meta['account_scripts'] = {name: dict(sha256=sha(SCRIPTS/name), helpers=
            ('rc22 script safe runtime + auth/stream helpers' if name.startswith('deepseek') else 'rc22 ROM'))
            for name in ('chatgpt_account.sh', 'grok_account.sh', 'deepseek_account.sh')}


def main():
    assert not OUT.exists(), 'never overwrite existing images'
    inputs = json.loads((BASE/'文件校验.json').read_text())['files']
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        assert sha(BASE/flavor/'root.squashfs') == inputs[flavor+'/root.squashfs']['sha256']
    with tempfile.TemporaryDirectory(prefix='lx06-rc23-') as dirname:
        td = Path(dirname); output = td/'firmware'; output.mkdir()
        provenance = compile_components(td)
        for flavor in ('official', 'official-ssh', 'official-hooked'):
            source = BASE/flavor; dest = output/flavor; dest.mkdir()
            base = source/'root.squashfs'; image = dest/'root.squashfs'
            meta = json.loads((source/'firmware.json').read_text()); changed = {}; frozen = {}; manifest_drift = {}
            if flavor != 'official-ssh':
                shutil.copyfile(base, image)
            else:
                tree = td/'root'; run('unsquashfs', '-q', '-d', tree, base)
                before = inventory(tree)
                for name, value in WAKE_HASHES.items():
                    assert sha(tree/'usr/lib/lx06/wakeword'/name) == value, name
                wake = json.loads((tree/'usr/lib/lx06/wake-stack.json').read_text())
                assert wake['calibration_identity'] == CALIBRATION
                for name, declared in wake['files'].items():
                    actual = sha(tree/name)
                    if actual != declared:
                        manifest_drift[name] = dict(declared_sha256=declared, actual_sha256=actual)
                assert all(sha(tree/name) == value for name, value in wake['stock_audio_sha256'].items())
                # rc22 has no ROM HTTP helper: its scripts fall back to curl,
                # or DeepSeek's independently embedded safe runtime. Absence
                # is part of the freeze, not permission to add a new binary.
                frozen = {name: sha(tree/name) if (tree/name).is_file() else None for name in FROZEN_RUNTIME}
                assert all(frozen[name] for name in FROZEN_RUNTIME[:-1])
                assert frozen['usr/bin/lx06-model-http'] is None
                for name, path in REPLACEMENTS.items():
                    shutil.copyfile(path, tree/name)
                    # Preserve the baseline node's mode, uid and gid.
                    (tree/name).chmod(before[name]['mode'] & 0o7777)
                (tree/'lx06-firmware-version').write_text(VERSION+'\n')
                wake['version'] = VERSION
                for name, path in REPLACEMENTS.items(): wake['files'][name] = sha(path)
                # A previous version retained a stale voice hash. Repair only
                # the manifest to describe inherited bytes; do not replace
                # that worker with the unrelated binary named by the hash.
                for name in wake['files']: wake['files'][name] = sha(tree/name)
                write_json(tree/'usr/lib/lx06/wake-stack.json', wake)
                after = inventory(tree)
                assert before.keys() == after.keys(), 'no added or removed nodes'
                names = {n for n in before if before[n] != after[n]}
                assert REQUIRED <= names <= ALLOWLIST, names
                for name in names:
                    assert {k:v for k,v in before[name].items() if k != 'sha256'} == {k:v for k,v in after[name].items() if k != 'sha256'}
                changed = {n: after[n]['sha256'] for n in sorted(names)}
                assert all(before[n] == after[n] for n in before if n not in ALLOWLIST)
                assert all((sha(tree/name) == value if value is not None else not (tree/name).exists())
                           for name, value in frozen.items())
                assert not (tree/'data/lx06').exists() and not (tree/'data/wakeword').exists()
                run('mksquashfs', tree, image, '-noappend', '-comp', 'xz', '-b', '131072', '-tailends',
                    '-no-xattrs', '-no-exports', '-all-root', '-processors', '2', '-no-progress')
                verified = td/'verified'; run('unsquashfs', '-q', '-d', verified, image)
                assert inventory(verified) == after, 'packed tree differs from audited nodes'
                for name, path in REPLACEMENTS.items(): assert sha(verified/name) == sha(path)
                packed_wake = json.loads((verified/'usr/lib/lx06/wake-stack.json').read_text())
                assert all(sha(verified/name) == value for name, value in packed_wake['files'].items())
                assert (verified/'lx06-firmware-version').read_text().strip() == VERSION
                info = subprocess.check_output(['qemu-arm', str(verified/'usr/lib/lx06/wakeword/wakeword_template'), 'info'], text=True)
                assert 'calibration=duration-bank2-candidate1' in info
                extensions = check_extensions(verified, td)
                catalog = check_catalog(verified)
                store = check_decimal_store(verified)
                xz = ROOT.parent/'scratch/xz-client-rewrite'
                run('arm-linux-gnueabihf-gcc', '-O2', '-static', '-I'+str(xz/'src'),
                    xz/'tests/test_input_gain.c', '-lm', '-o', td/'gain-test')
                run('qemu-arm', td/'gain-test')
                write_json(output/'extension-verification.json', dict(version=VERSION, actual_packed_arm_binary=True,
                    checks=extensions, decimal_controls=store, model_catalog=catalog, arm_gain_unit=True,
                    frozen_audio_runtime=True, frozen_audio_sha256=frozen, calibration_identity=CALIBRATION,
                    inherited_manifest_drift_corrected=manifest_drift, packed_wake_manifest_verified=True,
                    mfcc_sha256=WAKE_HASHES, mfcc_source_provenance=provenance, audio_experiments_included=False,
                    network_requests=False, device_operations=False, scripts_executed=False))
                meta['internal_web_version'] = VERSION
            assert image.stat().st_size <= 41943040
            audit = dict(version=VERSION, flavor=flavor, base_version='V20261031.1-rc22', base_sha256=sha(base),
                sha256=sha(image), bytes=image.stat().st_size, changed_files=changed, allowed_changes=sorted(ALLOWLIST),
                added_files=[], removed_files=[], other_original_files_identical=True,
                file_modes_nodes_links_verified=flavor=='official-ssh', frozen_audio_runtime=True,
                inherited_manifest_drift_corrected=manifest_drift,
                frozen_audio_sha256=frozen, calibration_identity=CALIBRATION,
                flashed=False, acceptance_complete=False)
            write_json(dest/'image-audit.json', audit)
            update_script_metadata(meta)
            meta.update(version=VERSION, sha256=sha(image), release_notes='docs/rc23-freeze-release.md', acceptance_complete=False)
            write_json(dest/'firmware.json', meta)
            (dest/'version.txt').write_text(VERSION+'\n')
            (dest/'SHA256SUMS.txt').write_text(f'{sha(image)}  {image.stat().st_size}  root.squashfs\n')
            (dest/'SOURCE.txt').write_text('rc23 freeze: immutable rc22 baseline; generic UI/settings/catalog and version files only. Audio/ASR/voice/HTTP and MFCC bytes inherited. See image-audit.json.\n')
            print(json.dumps(audit), flush=True)
        shutil.copytree(output, OUT)


if __name__ == '__main__':
    main()
