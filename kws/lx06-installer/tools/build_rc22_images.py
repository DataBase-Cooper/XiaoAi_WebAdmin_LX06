"""Build rc22 from immutable rc21; only generic UI/settings/version changes.

Run with WSL Python. No speaker access, USB flash, user-script execution or
account operations. Verify actual packed ARM controls and decimal persistence
inside a temporary chroot; never write the host's /data.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from build_rc20_images import inventory, sha, write_json, run

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261031.1-rc22'
BASE = ROOT/'build/releases/LX06Installer-V20261031.1-rc21'
OUT = ROOT/'build'/('firmware-'+VERSION)
BIN = ROOT/'build/rc22-components'
SCRIPTS = ROOT/'build/rc22-scripts'
CALIBRATION = 'mfcc-lifter32:8:duration-bank2-candidate1'
REPLACEMENTS = {'usr/sbin/lx06webd': BIN/'lx06webd',
                'usr/lib/lx06/script-settings': BIN/'script-settings',
                'usr/lib/lx06/web/index.html': ROOT/'hooks/webd/index.html'}


def check_decimal_store(tree):
    """Exercise exact packed helper save/show/run; fake schema, no provider."""
    shutil.copyfile(shutil.which('qemu-arm-static'), tree/'qemu-arm-static')
    (tree/'qemu-arm-static').chmod(0o755)
    (tree/'data/lx06').mkdir(parents=True, exist_ok=True)
    (tree/'tmp').mkdir(exist_ok=True)
    declaration = dict(version=1, title='Gain fixture', fields=[dict(
        name='gain', env='XZ_INPUT_GAIN_DB', label='Gain', type='number',
        widget='slider', min=-12, max=12, step=.01, precision=2, center=0,
        unit='dB', default='0.00')], actions=[dict(id='save', label='Save', fields=['gain'])])
    script = tree/'tmp/gain.sh'
    script.write_text('#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(declaration)+
                      '\n# LX06-EXTENSION-END\nexit 99\n')
    script.chmod(0o600)
    args = ['chroot', str(tree), '/qemu-arm-static', '/usr/lib/lx06/script-settings']
    env = {k:v for k,v in os.environ.items() if not k.startswith(('LX06_EXTENSION_', 'XZ_INPUT_GAIN'))}

    def invoke(cmd, value=None, more=()):
        body = None if value is None else json.dumps(dict(action='save', values=dict(gain=value)))
        return subprocess.run(args+[cmd, '/tmp/gain.sh', *more], input=body,
                              capture_output=True, text=True, env=env, timeout=20)

    for value in ['-12.00', '-3.25', '0.00', '3.25', '12.00']:
        saved = invoke('save', value)
        assert saved.returncode == 0, saved.stdout+saved.stderr
        shown = invoke('show')
        assert json.loads(shown.stdout)['values']['gain'] == value
        executed = invoke('run', more=('/qemu-arm-static', '/bin/busybox', 'env'))
        assert executed.returncode == 0 and 'XZ_INPUT_GAIN_DB='+value in executed.stdout.splitlines(), executed.stderr
    for bad in ['12.01', '-12.01', '1.001', 'nan', '', '2;id']:
        assert invoke('save', bad).returncode != 0
        assert json.loads(invoke('show').stdout)['values']['gain'] == '12.00'
    return dict(exact_packed_helper=True, save_show_exec=True, invalid_save_preserves_record=True,
                values_tested=['-12.00', '-3.25', '0.00', '3.25', '12.00'])


def main():
    assert not OUT.exists(), 'never overwrite existing images'
    BIN.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, 'LX06_LIB': str(ROOT/'build/model-adapter-v1/abi'), 'LX06_FW_VERSION': VERSION}
    for script, name in [('build_webd_standalone.sh', 'lx06webd'), ('build_script_settings.sh', 'script-settings')]:
        subprocess.run(['bash', str(ROOT/'scripts'/script), str(BIN/name)], cwd=ROOT, env=env, check=True)
    inputs = json.loads((BASE/'文件校验.json').read_text())['files']
    assert len(list(SCRIPTS.glob('*.sh'))) == 6
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        assert sha(BASE/flavor/'root.squashfs') == inputs[flavor+'/root.squashfs']['sha256']
    OUT.mkdir()
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        source = BASE/flavor; dest = OUT/flavor; dest.mkdir()
        base = source/'root.squashfs'; image = dest/'root.squashfs'
        meta = json.loads((source/'firmware.json').read_text()); changed = {}
        if flavor != 'official-ssh':
            shutil.copyfile(base, image)
        else:
            with tempfile.TemporaryDirectory(prefix='lx06-rc22-') as td:
                tree = Path(td)/'root'; run('unsquashfs', '-q', '-d', tree, base)
                before = inventory(tree)
                for name, path in REPLACEMENTS.items():
                    shutil.copyfile(path, tree/name); (tree/name).chmod(0o644 if name.endswith('.html') else 0o755)
                (tree/'lx06-firmware-version').write_text(VERSION+'\n')
                wp = tree/'usr/lib/lx06/wake-stack.json'; wake = json.loads(wp.read_text())
                assert wake['calibration_identity'] == CALIBRATION
                wake['version'] = VERSION
                for name, path in REPLACEMENTS.items(): wake['files'][name] = sha(path)
                write_json(wp, wake); after = inventory(tree)
                assert before.keys() == after.keys()
                names = {n for n in before if before[n] != after[n]}
                assert names == set(REPLACEMENTS)|{'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json'}, names
                changed = {n:after[n]['sha256'] for n in sorted(names)}
                run('mksquashfs', tree, image, '-noappend', '-comp', 'xz', '-b', '131072', '-tailends',
                    '-no-xattrs', '-no-exports', '-all-root', '-processors', '2', '-no-progress')
                verified = Path(td)/'verified'; run('unsquashfs', '-q', '-d', verified, image)
                assert inventory(verified) == after
                checks = []
                for label, folder in [('rc22', SCRIPTS), ('rc21', BASE/'用户脚本'),
                                      ('sanitized', ROOT/'scripts/examples/user-scripts'/VERSION)]:
                    for script in sorted(folder.glob('*.sh')):
                        expected = b'# LX06-EXTENSION-BEGIN' in script.read_bytes()[:16384]
                        result = subprocess.run(['qemu-arm', '-L', str(verified), str(verified/'usr/sbin/lx06webd'),
                                                 '--check-extension', str(script)], capture_output=True, text=True, timeout=20)
                        assert result.returncode == (0 if expected else 1), (label, script.name, result.stdout)
                        assert json.loads(result.stdout)['ok'] == expected
                        if expected:
                            data = script.read_bytes(); end = data.index(b'# LX06-EXTENSION-END')+len(b'# LX06-EXTENSION-END')
                            sample = Path(td)/script.name; sample.write_bytes(data[:end]+b'\nexit 0\n'); sample.chmod(0o600)
                            checked_env = {k:v for k,v in os.environ.items() if not k.startswith('LX06_EXTENSION_')}
                            shown = subprocess.run(['qemu-arm', '-L', str(verified), str(verified/'usr/lib/lx06/script-settings'),
                                                    'show', str(sample)], capture_output=True, text=True, env=checked_env, timeout=20)
                            assert shown.returncode == 0 and 'values' in json.loads(shown.stdout), (script.name, shown.stdout)
                        checks.append(dict(source=label, script=script.name, extension=expected))
                # All remaining image components, including MFCC and catalog,
                # must be byte-identical to the already audited rc21 baseline.
                assert all(before[n] == after[n] for n in before if n not in names)
                store = check_decimal_store(verified)
                xz = ROOT.parent/'scratch/xz-client-rewrite'
                run('arm-linux-gnueabihf-gcc', '-O2', '-static', '-I'+str(xz/'src'),
                    xz/'tests/test_input_gain.c', '-lm', '-o', Path(td)/'gain-test')
                run('qemu-arm', Path(td)/'gain-test')
                write_json(OUT/'extension-verification.json', dict(version=VERSION,
                    actual_packed_arm_binary=True, checks=checks, decimal_controls=store,
                    arm_gain_unit=True, inherited_mfcc_and_catalog_unchanged=True,
                    calibration_identity=CALIBRATION))
                meta['internal_web_version'] = VERSION
        assert image.stat().st_size <= 41943040
        audit = dict(version=VERSION, flavor=flavor, base_version='V20261031.1-rc21', base_sha256=sha(base),
                     sha256=sha(image), bytes=image.stat().st_size, changed_files=changed, added_files=[], removed_files=[],
                     other_original_files_identical=True, file_modes_nodes_links_verified=flavor=='official-ssh',
                     flashed=False, acceptance_complete=False)
        write_json(dest/'image-audit.json', audit)
        meta.update(version=VERSION, sha256=sha(image), release_notes='docs/rc22-controls-input-gain.md', acceptance_complete=False)
        write_json(dest/'firmware.json', meta); (dest/'version.txt').write_text(VERSION+'\n')
        (dest/'SHA256SUMS.txt').write_text(f'{sha(image)}  {image.stat().st_size}  root.squashfs\n')
        (dest/'SOURCE.txt').write_text('rc22: audited rc21 baseline, generic controls/settings/UI only. See image-audit.json.\n')
        print(json.dumps(audit), flush=True)


if __name__ == '__main__': main()
