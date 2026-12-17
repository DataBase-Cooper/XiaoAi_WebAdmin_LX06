"""Audit rc14 against rc13; only the enhanced local-alias path/UI may change.

Run in Linux/WSL with squashfs-tools. This does not contact or flash a device.
Vendor images and the tested ARM candidate binaries are explicit local inputs.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261029.1-rc14'
SOURCE = ROOT/'build/firmware-V20261029.1-rc13'
OUT = ROOT/'build'/('firmware-'+VERSION)
CANDIDATE = ROOT/'build/local-alias-fix'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not OUT.exists(), 'preserve previous output'
    checks = json.loads((CANDIDATE/'verification.json').read_text())
    assert checks['pass'] and checks['recordings_models_config_restored']
    assert checks['same_script_stopped_aliases'] == 3
    assert checks['same_script_resident_aliases'] == 3
    OUT.mkdir()
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        source = SOURCE/flavor
        dest = OUT/flavor
        dest.mkdir()
        meta = json.loads((source/'firmware.json').read_text())
        base = source/'root.squashfs'
        assert sha(base) == meta['sha256']
        image = dest/'root.squashfs'
        changes = {}
        if flavor != 'official-ssh':
            # No alias dispatcher exists here. Preserve the tested DID fix and
            # vendor image byte for byte, updating only external package metadata.
            shutil.copyfile(base, image)
        else:
            with tempfile.TemporaryDirectory(prefix='lx06-rc14-') as td:
                tree = Path(td)/'root'
                subprocess.run(['unsquashfs', '-q', '-d', str(tree), str(base)],
                               check=True, stdout=subprocess.DEVNULL)
                before = {p.relative_to(tree).as_posix(): sha(p)
                          for p in tree.rglob('*') if p.is_file() and not p.is_symlink()}
                replacements = {
                    'usr/sbin/lx06webd': CANDIDATE/'lx06webd',
                    'usr/lib/lx06/xiaoai/processed-mic-tap.so': CANDIDATE/'processed-mic-tap.so',
                    'usr/lib/lx06/web/index.html': ROOT/'hooks/webd/index.html',
                }
                for name, path in replacements.items():
                    assert sha(path) == checks['candidate_sha256'][path.name]
                    assert name in before
                    shutil.copyfile(path, tree/name)
                (tree/'lx06-firmware-version').write_text(VERSION+'\n')
                wp = tree/'usr/lib/lx06/wake-stack.json'
                wake = json.loads(wp.read_text())
                # Some historic manifests tracked only added hooks. Preserve
                # their entries and bind the changed path to this tested input.
                wake['version'] = VERSION
                wake['local_alias_origin_fix'] = 1
                for name in replacements:
                    wake['files'][name] = sha(tree/name)
                wp.write_text(json.dumps(wake, indent=2)+'\n')
                after = {p.relative_to(tree).as_posix(): sha(p)
                         for p in tree.rglob('*') if p.is_file() and not p.is_symlink()}
                assert set(after) == set(before), 'no added/deleted firmware files'
                changes = {name: value for name, value in after.items() if before[name] != value}
                assert set(changes) == set(replacements) | {
                    'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json'}
                assert sha(tree/'usr/lib/lx06/wakeword/wakeword_template') == meta['mfcc_binary_sha256']
                assert not (tree/'data/lx06').exists() and not (tree/'data/wakeword').exists()
                assert not (tree/'lx06-init.d').exists()
                subprocess.run(['mksquashfs', str(tree), str(image), '-noappend',
                    '-comp', 'xz', '-b', '131072', '-tailends', '-no-xattrs',
                    '-no-exports', '-all-root', '-processors', '2', '-no-progress'],
                    check=True, stdout=subprocess.DEVNULL)
        assert image.stat().st_size <= 41943040
        audit = dict(version=VERSION, flavor=flavor, base_sha256=sha(base),
                     sha256=sha(image), bytes=image.stat().st_size,
                     changed_files=changes, other_original_files_identical=True,
                     flashed=False, large_did_cloud_device_tested=False)
        (dest/'image-audit.json').write_text(json.dumps(audit, indent=2)+'\n')
        meta.update(version=VERSION, sha256=sha(image),
                    release_notes='docs/rc14-人工验收.md', acceptance_complete=False)
        if flavor == 'official-ssh':
            meta['local_alias_origin_fix'] = 1
        (dest/'firmware.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2)+'\n')
        print(json.dumps(audit), flush=True)


if __name__ == '__main__':
    main()
