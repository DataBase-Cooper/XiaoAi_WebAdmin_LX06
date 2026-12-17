"""LX06_TEST_FIXTURE_ONLY: fetch ONLY fixed A Git objects, never its work files."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[6]
INSTALLER = ROOT/'kws/lx06-installer'
BRIDGE = INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT = INSTALLER/'runtime/common/bridge-contract'
A_COMMIT = 'b24474d9e8fe592cda8e2d0c28e03441b142c6f1'
WEB = 'kws/lx06-installer/hooks/webd/'
DRAFT = 'docs/plan/parallel-evidence/a/settings-draft/'
PINS = {
    WEB+'app-extension-objects.h': '5cd69897185ad67f157e81628eef5f179593e461854b66417753f4bc86da8d98',
    WEB+'app-extension.h': 'ff7b18f2d7e6716b24a9796914f6da4c8701f8f6d4ddd022eeeac52ecd1b59f0',
    DRAFT+'extension-objects.c': '90d94fdbc54ad9791eea0a230a7051da114a67194be4a36cc88df0971d40f8b3',
    DRAFT+'ctl-config.c': '68f5831b7d01da7110b0a5c812ad2b29c70650afbd6f2353dd9b54a1f5169dab',
    DRAFT+'ctl-config.h': '98fdee8ea20dfbbcec0545d51722411113fdec3a6d32357d571c1163540b3d4d',
    'kws/lx06-installer/runtime/doubao/src/json.c': 'e99c901a88d0fb239dbeee4d1192e3105ca43ff7fc212de8edad6ba52cb443e1',
    'kws/lx06-installer/runtime/doubao/src/json.h': '815b67759df89890066bf58cc999adb8481473a9460f253d544268268de691a4',
}


def export(work):
    repo = Path(os.environ.get('LX06_A_OBJECT_REPOSITORY', ROOT.parent/'lane-a'))
    for name, expected in PINS.items():
        data = subprocess.check_output(['git', '-C', str(repo), 'show', f'{A_COMMIT}:{name}'])
        if hashlib.sha256(data).hexdigest() != expected:
            raise AssertionError('fixed A content mismatch: '+name)
        path = work/'a'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return work/'a'


def build(work, fixture, sources, extra=(), native=False):
    a = export(work)
    sources = list(sources)
    if BRIDGE/'object_schedule.c' in sources:
        for name in ('schedule_session.c','schedule_session_run.c','schedule_owner.c','flow_session.c','flow_session_log.c',
                     'flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
                     'flow.c','flow_journal.c','system_op.c','system_file.c','session.c'):
            if BRIDGE/name not in sources:
                sources.append(BRIDGE/name)
    output=work/('consumer-native' if native else 'consumer.so')
    command = ['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
               '-O2', *([] if native else ['-shared', '-fPIC']), '-DLX06_EXTENSION_OBJECTS_FIXTURE',
               '-DLX06_SETTINGS_DRAFT_FIXTURE', '-I'+str(a/WEB), '-I'+str(a/DRAFT),
               str(a/DRAFT/'extension-objects.c'), str(a/DRAFT/'ctl-config.c'),
               *map(str, sources), str(fixture), *extra, '-o', str(output)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise AssertionError(result.stderr)
    folder = os.environ.get('LX06_T268_DETAIL_DIR')
    if folder:
        out = Path(folder);out.mkdir(parents=True, exist_ok=True)
        (out/(fixture.stem+('-native' if native else '-shared')+'.json')).write_text(json.dumps(dict(command=command,
            a_commit=A_COMMIT, a_source_sha256=PINS,
            binary_sha256=hashlib.sha256(output.read_bytes()).hexdigest()), indent=2)+'\n')
    return output
