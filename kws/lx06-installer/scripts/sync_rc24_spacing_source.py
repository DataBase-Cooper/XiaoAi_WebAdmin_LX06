"""Sync the public project snapshot limited to frozen rc23 plus UI spacing.

The source export must first be produced with export_github.py --source-only.
This copies only reviewed allowlisted source files, excludes WIP rc24 audio/phone
work, and rewrites the public source manifest for the cosmetic rc24 release.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261101.1-rc24'
SOURCE = ROOT / 'build/rc24-spacing-source-review'
PROJECT = Path(r'C:\Users\developer\LX06_XiaoAI_WebAdmin')
ALLOW_RC24 = {
    'kws/lx06-installer/scripts/package_rc24_spacing.py',
    'kws/lx06-installer/tools/build_rc24_spacing.py',
    'kws/lx06-installer/docs/rc24-spacing-release.md',
}
EXCLUDED_PARTS = {'phone-audio', 'dialogue-core'}
EXCLUDED_PREFIXES = (
    'kws/lx06-installer/runtime/model-adapter/experiments/',
    'kws/lx06-installer/runtime/model-adapter/providers/',
    'kws/lx06-installer/runtime/dialogue-core/',
    'kws/lx06-installer/runtime/phone-audio/',
    'kws/lx06-installer/runtime/common/control_asr.',
    'kws/lx06-installer/runtime/model-adapter/account-voice.sh',
    'kws/lx06-installer/runtime/model-adapter/account-wait.c',
    'kws/lx06-installer/runtime/model-adapter/model-audio',
    'kws/lx06-installer/runtime/model-adapter/model-voice.c',
    'kws/lx06-installer/runtime/doubao/',
    'kws/lx06-installer/hooks/xiaoai/dialog-light-owner.h',
    'kws/lx06-installer/hooks/xiaoai/script-audio-mode.h',
    'kws/lx06-installer/hooks/xiaoai/test_script_audio_mode.c',
    'kws/lx06-installer/hooks/init.d/lx06-model-tts',
    'kws/lx06-installer/docs/new-account-providers-',
    'kws/lx06-installer/docs/device-resource-probe-',
    'kws/lx06-installer/docs/kmsg-numeric-',
    'kws/lx06-installer/docs/native-',
    'kws/lx06-installer/docs/recovery-',
    'kws/lx06-installer/tools/analyze_question_',
    'kws/lx06-installer/tools/audit_native_',
    'kws/lx06-installer/tools/build_account_',
    'kws/lx06-installer/tools/build_core_',
    'kws/lx06-installer/tools/build_native_',
    'kws/lx06-installer/tools/build_rc24_images.py',
    'kws/lx06-installer/tools/stage_rc24_',
    'kws/lx06-installer/scripts/prepare_rc24_scripts.py',
    'kws/lx06-installer/scripts/package_rc24.py',
    'kws/lx06-installer/scripts/sync_rc24_spacing_source.py',
    'kws/lx06-installer/scripts/package_provider_',
    'kws/lx06-installer/scripts/package_claude_',
    'kws/lx06-installer/runtime/model-adapter/providers/',
)


def included(name: str) -> bool:
    parts = Path(name).parts
    if any(part in EXCLUDED_PARTS for part in parts):
        return False
    if '/experiments/' in '/' + name or name.endswith('/experiments'):
        return False
    if any(name.startswith(prefix) for prefix in EXCLUDED_PREFIXES):
        return False
    if '/rc24-' in '/' + name and name not in ALLOW_RC24:
        return False
    if name.startswith('kws/lx06-installer/runtime/common/tests/test_control_asr_'):
        return False
    if name.startswith('kws/lx06-installer/runtime/model-adapter/') and Path(name).name in {
            'test_account_interrupt_fast.py', 'test_account_voice_idle.py',
            'test_account_voice_wait.py', 'test_model_audio.py', 'test_model_audio_stream.py'}:
        return False
    if name.startswith('kws/lx06-installer/tools/'):
        stem = Path(name).name.lower()
        if any(token in stem for token in ('native', 'question', 'recovery', 'experiment',
                'account_mic', 'account-wait', 'device_resource', 'core_config', 'kmsg_numeric',
                'http_cancel', 'sse_phase', 'retired_rom', 'grok_low_reasoning')):
            return False
        if '/fixtures/' in name and any(token in stem for token in ('audio', 'account_mic', 'question', 'native')):
            return False
    if 'phone-' in Path(name).name or 'unified-' in Path(name).name:
        return False
    return True


def main():
    source_manifest = SOURCE / 'source-manifest.json'
    assert source_manifest.is_file() and PROJECT.is_dir()
    manifest = json.loads(source_manifest.read_text(encoding='utf8'))
    entries = manifest['files']
    selected = {name: entry for name, entry in entries.items() if included(name)}
    assert ALLOW_RC24 <= selected.keys(), sorted(ALLOW_RC24 - selected.keys())
    for name in sorted(selected):
        source = SOURCE / name
        target = PROJECT / name
        assert source.is_file()
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    manifest['version'] = VERSION
    manifest['files'] = selected
    manifest['excluded'] += '; rc24 UI-spacing release excludes unaccepted audio-controller, phone-audio and native-audio experiments'
    target_manifest = PROJECT / 'source-manifest.json'
    target_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                               encoding='utf8', newline='\n')
    print(json.dumps({'version': VERSION, 'files_synced': len(selected),
        'excluded_experiment_files': len(entries) - len(selected),
        'private_user_scripts': False, 'phone_bridge': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
