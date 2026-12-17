"""Build the rc24 UI-spacing firmware from frozen rc23 (WSL only).

This isolated release lane changes the extension's top inset and version
metadata. It does not consume or compile the pending rc24 audio experiments.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_rc20_images import inventory, sha, write_json, run

VERSION = 'V20261101.1-rc24'
BASE_VERSION = 'V20261031.1-rc23'
BASE = ROOT / 'build/releases' / ('LX06Installer-' + BASE_VERSION)
OUT = ROOT / 'build' / ('firmware-' + VERSION + '-spacing')
CALIBRATION = 'mfcc-lifter32:8:duration-bank2-candidate1'
ALLOWED = {'usr/sbin/lx06webd', 'usr/lib/lx06/web/index.html',
           'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json'}


def main():
    assert BASE.is_dir() and not OUT.exists(), 'baseline missing or output already exists'
    baseline_index = json.loads((BASE / '文件校验.json').read_text(encoding='utf8'))
    assert baseline_index['version'] == BASE_VERSION
    for name, entry in baseline_index['files'].items():
        path = BASE / name
        assert path.is_file() and path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], name

    OUT.mkdir()
    for flavor in ('official', 'official-hooked'):
        shutil.copytree(BASE / flavor, OUT / flavor)

    with tempfile.TemporaryDirectory(prefix='lx06-rc24-spacing-') as temporary:
        td = Path(temporary)
        webd = td / 'lx06webd'
        env = {**os.environ, 'LX06_FW_VERSION': VERSION,
               'LX06_LIB': str(ROOT / 'build/model-adapter-v1/abi'),
               'LX06_BUILD_TMPDIR': str(td)}
        subprocess.run(['bash', str(ROOT / 'scripts/build_webd_standalone.sh'), str(webd)],
                       cwd=ROOT, env=env, check=True)

        source = BASE / 'official-ssh'
        destination = OUT / 'official-ssh'
        destination.mkdir()
        for path in source.iterdir():
            if path.is_file():
                shutil.copy2(path, destination / path.name)

        image = destination / 'root.squashfs'
        tree = td / 'root'
        run('unsquashfs', '-q', '-d', tree, source / 'root.squashfs')
        before = inventory(tree)
        assert before['usr/lib/lx06/wakeword/wakeword_template']['sha256'] == \
            '290526df742628120f9fd4602f06d6fc01a93b1322613bd54d6bd9ed044479cc'
        assert CALIBRATION in (tree / 'usr/lib/lx06/wake-stack.json').read_text()
        html_path = tree / 'usr/lib/lx06/web/index.html'
        html = html_path.read_text(encoding='utf8')
        old = '.extension-scroll { min-height: 0; overflow-y: auto; padding: 0 22px 18px;'
        new = '.extension-scroll { min-height: 0; overflow-y: auto; padding: 16px 22px 18px;'
        assert html.count(old) == 1 and html.count(new) == 0
        html_path.write_text(html.replace(old, new), encoding='utf8', newline='\n')
        shutil.copy2(webd, tree / 'usr/sbin/lx06webd')
        (tree / 'usr/sbin/lx06webd').chmod(before['usr/sbin/lx06webd']['mode'] & 0o7777)
        (tree / 'lx06-firmware-version').write_text(VERSION + '\n', encoding='ascii', newline='\n')
        wake_path = tree / 'usr/lib/lx06/wake-stack.json'
        wake = json.loads(wake_path.read_text(encoding='utf8'))
        wake['version'] = VERSION
        wake['files']['usr/sbin/lx06webd'] = sha(tree / 'usr/sbin/lx06webd')
        wake['files']['usr/lib/lx06/web/index.html'] = sha(html_path)
        for name in wake['files']:
            assert name in before, name
            wake['files'][name] = sha(tree / name)
        write_json(wake_path, wake)

        after = inventory(tree)
        assert before.keys() == after.keys()
        changed = {name for name in before if before[name] != after[name]}
        assert changed == ALLOWED, sorted(changed)
        for name in changed:
            assert {k: v for k, v in before[name].items() if k != 'sha256'} == \
                   {k: v for k, v in after[name].items() if k != 'sha256'}, name
        run('mksquashfs', tree, image, '-noappend', '-comp', 'xz', '-b', '131072',
            '-tailends', '-no-xattrs', '-no-exports', '-all-root', '-processors', '2', '-no-progress')
        verified = td / 'verified'
        run('unsquashfs', '-q', '-d', verified, image)
        assert inventory(verified) == after
        assert '.extension-scroll { min-height: 0; overflow-y: auto; padding: 16px 22px 18px;' in \
               (verified / 'usr/lib/lx06/web/index.html').read_text(encoding='utf8')
        assert (verified / 'lx06-firmware-version').read_text().strip() == VERSION
        packed_wake = json.loads((verified / 'usr/lib/lx06/wake-stack.json').read_text())
        assert all(sha(verified / name) == digest for name, digest in packed_wake['files'].items())
        assert sha(verified / 'usr/lib/lx06/wakeword/wakeword_template') == \
               '290526df742628120f9fd4602f06d6fc01a93b1322613bd54d6bd9ed044479cc'

        meta = json.loads((source / 'firmware.json').read_text(encoding='utf8'))
        meta.update(version=VERSION, sha256=sha(image), internal_web_version=VERSION,
                    release_notes='docs/rc24-spacing-release.md', acceptance_complete=False,
                    cosmetic_only=True, audio_runtime_inherited_from=BASE_VERSION)
        write_json(destination / 'firmware.json', meta)
        write_json(destination / 'image-audit.json', {
            'version': VERSION, 'flavor': 'official-ssh', 'base_version': BASE_VERSION,
            'base_sha256': sha(source / 'root.squashfs'), 'sha256': sha(image),
            'bytes': image.stat().st_size, 'changed_files': sorted(changed),
            'allowed_changes': sorted(ALLOWED), 'added_files': [], 'removed_files': [],
            'other_original_files_identical': True, 'file_modes_nodes_links_verified': True,
            'frozen_audio_runtime': True, 'calibration_identity': CALIBRATION,
            'experimental_audio_included': False, 'flashed': False,
            'acceptance_complete': False})
        (destination / 'version.txt').write_text(VERSION + '\n', encoding='ascii', newline='\n')
        (destination / 'SHA256SUMS.txt').write_text(
            f'{sha(image)}  {image.stat().st_size}  root.squashfs\n', encoding='ascii', newline='\n')
        (destination / 'SOURCE.txt').write_text(
            'V20261101.1-rc24 UI spacing only, based on immutable rc23. '
            'Only webd, extension CSS, firmware version, and wake-stack identity changed. '
            'All audio, MFCC, scripts and official images inherit rc23.\n', encoding='utf8', newline='\n')

    write_json(OUT / 'extension-verification.json', {
        'version': VERSION, 'actual_packed_arm_binary': True,
        'inherited_ui_checks_from': BASE_VERSION, 'spacing_css_packed': True,
        'spacing_css_top_padding_px': 16, 'frozen_audio_runtime': True,
        'experimental_audio_included': False, 'calibration_identity': CALIBRATION,
        'network_requests': False, 'device_operations': False, 'scripts_executed': False})
    index = {}
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        folder = OUT / flavor
        if flavor != 'official-ssh':
            assert sha(folder / 'root.squashfs') == sha(BASE / flavor / 'root.squashfs')
        for path in folder.iterdir():
            if path.is_file():
                index[f'{flavor}/{path.name}'] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    write_json(OUT / 'image-index.json', {'version': VERSION, 'files': index,
        'standard_official_images_inherited': True, 'audio_experiments_included': False})
    print(json.dumps({'version': VERSION, 'firmware': str(OUT), 'changed_files': sorted(ALLOWED),
        'official_images_unchanged': True, 'audio_experiments_included': False,
        'flashed': False, 'acceptance_complete': False}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
