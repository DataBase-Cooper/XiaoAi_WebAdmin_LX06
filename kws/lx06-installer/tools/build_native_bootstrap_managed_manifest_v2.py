"""Build a new immutable bootstrap manifest/context from reviewed attempt2.

Offline public software/report reads only. Does not connect to or update a
speaker. Four component records and all trusted paths remain exactly unchanged.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'build/rc24-native-audio-supervisor'
OLD = BASE / 'managed-combination-manifest-attempt2.json'
OLD_SHA = '7b1c026e46765f92b3efd71caed044e1ce7da4ce9f093e9b57beff7a90f2417a'
OLD_CONTEXT = ROOT / 'build/rc24-native-managed-device-context.py'
OLD_CONTEXT_SHA = '3255d8e63c4c5d904bd50bf3da2aa7b330fb95e6e7f39d7b1a7277a57be8cf85'
ARM = ROOT / 'build/rc24-native-tts-offline/bootstrap-lifecycle-arm-managed-attempt2'
ARM_REPORT_SHA = '61f779e7fe8cefeb4e2a1121ca557ff2a20ffff51e5205ddacf450b1323d2dad'
HOST = ROOT / 'build/rc24-native-tts-offline/bootstrap-lifecycle-host-attempt2/report.json'
HOST_SHA = 'cd16f54887878ad843b8714c9967619390a92ac258565d6bb4d351a81660e7ea'
STATIC = ROOT / 'build/rc24-native-tts-offline/first-factory-boundary-static-attempt4/report.json'
STATIC_SHA = 'ec7445233d29816fc8886e564808c769b8331a51bfc723129e9eb54e17a3635a'
SOURCE = ROOT / 'hooks/xiaoai/experiments/native-config-bootstrap-probe.cc'
SOURCE_SHA = 'fb06e23bc5f841f1186df1df99e4dfdcf27c96cb1928597a2a5a640d967ad19a'
HOOK_SHA = '57a3d54d0b1e3c96407a1e9316a106ec0cd799c9f6fe77a06b5df3d20d0211b9'
OUTPUT = BASE / 'managed-combination-manifest-attempt4.json'
CONTEXT = ROOT / 'build/rc24-native-bootstrap-managed-device-context-v2.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def checked(path, expected):
    assert sha(path) == expected, 'nominated public software/report SHA differs'
    return json.loads(path.read_text())


def build():
    assert not OUTPUT.exists() and not CONTEXT.exists(), 'preserve previous immutable outputs'
    old = checked(OLD, OLD_SHA)
    arm = checked(ARM / 'report.json', ARM_REPORT_SHA)
    host = checked(HOST, HOST_SHA)
    static = checked(STATIC, STATIC_SHA)
    assert old['passed'] and old['software_integrity_complete']
    assert sha(OLD_CONTEXT) == OLD_CONTEXT_SHA and sha(SOURCE) == SOURCE_SHA
    assert arm['passed'] and arm['originals_unchanged'] and arm['stock_glibc_225']
    assert not arm['actual_device'] and not arm['sdk_engine_created'] and not arm['sdk_started']
    assert arm['arm_synthetic_sentinel']['passed'] and arm['arm_synthetic_sentinel']['assertions'] == 78
    assert arm['compiled_paths'] == {'directory': '/tmp/run/lx06-native-managed-probe',
           'supervisor_exe': '/tmp/lx06-native-managed-probe/supervisor',
           'client_exe': '/tmp/lx06-native-managed-probe/lifecycle-client', 'mico_exe': '/usr/bin/mico_aivs_lab'}
    assert host['passed'] and host['originals_unchanged'] and not host['real_sdk_loaded'] and not host['actual_device']
    assert static['passed'] and not static['actual_device'] and not static['sdk_executed']
    variants = {}
    for name, total, clients in [('ordinary', 955, 17), ('sanitized', 955, 16)]:
        cases = host['variants'][name]
        assert len(cases) == 33 and all(item['passed'] and not item['sdk_loaded'] for item in cases.values())
        assert sum(item['assertions'] for item in cases.values()) == total
        assert host['client'][name]['passed'] and host['client'][name]['cases'] == clients
        variants[name] = dict(cases=33, assertions=total, client_cases=clients, passed=True)
    for report in (arm, host):
        assert report['files']['native-config-bootstrap-probe.cc']['sha256'] == SOURCE_SHA
    hook = ARM / 'native-config-bootstrap-probe.so'
    assert sha(hook) == HOOK_SHA and hook.stat().st_size == 81528 and hook.read_bytes()[:4] == b'\x7fELF'
    assert arm['files'][hook.name]['sha256'] == HOOK_SHA
    client = ARM / 'native-config-lifecycle-client'
    assert sha(client) == old['components']['lifecycle_client']['sha256']
    manifest = copy.deepcopy(old)
    manifest['created_utc'] = datetime.now(timezone.utc).isoformat()
    manifest['generator'] = dict(local_path=rel(Path(__file__)), sha256=sha(Path(__file__)))
    manifest['inherited_manifest'] = dict(path=rel(OLD), sha256=OLD_SHA, other_four_components_unchanged=True,
                                          trusted_paths_unchanged=True)
    manifest['components']['hook'].update(local_path=rel(hook), bytes=81528, sha256=HOOK_SHA,
          offline_build_report=rel(ARM / 'report.json'), offline_build_report_sha256=ARM_REPORT_SHA)
    manifest['composition_evidence']['bootstrap_boundary'] = dict(
        source=rel(SOURCE), source_sha256=SOURCE_SHA, host_report=rel(HOST), host_report_sha256=HOST_SHA,
        variants=variants, arm_report=rel(ARM / 'report.json'), arm_report_sha256=ARM_REPORT_SHA,
        arm_abi_assertions=78, static_report=rel(STATIC), static_report_sha256=STATIC_SHA,
        actual_device=False, stock_sdk_executed=False,
        scope='Exact first named Factory bootstrap offline evidence; real five-component combination still pending.')
    manifest['protocols']['lifecycle']['commands']['S'] = (
        'Consume the already captured immutable first-Factory RAM blob once; no live Config/ClientInfo getter, cache replay, disk or host export.')
    manifest['protocols']['lifecycle']['bootstrap'] = dict(
        capture='Synchronous before the first exact named stock SDK Factory publication.',
        ready='Only after that original Factory succeeds; metadata candidate remains distinct from actual worker/audio READY.',
        failure='Failed/throwing/oversize capture preserves original Factory behavior and denies native snapshot.',
        invalidation='Known Config mutation or second Factory invalidates and wipes the blob; no S recapture.',
        target_scope='Exact mico/SDK SHA and checked same-executable caller; no code-address or offset constants.')
    manifest['known_limits'] = [
        'Config belongs to a private owner before fill, not an exclusive local stack variable; exact first-boundary construction/publication was reviewed, not arbitrary whole-program alias safety.',
        'Direct call graphs do not establish every indirect callback/external-library thread; unknown post-Factory inline ClientInfo updates remain a freshness limitation.',
        'S never reads live objects; bootstrap failure never enables an asynchronous fallback capture.',
        'V is invalidation-event notification, not heartbeat; native readiness still requires real authorized WARM and current worker NTTS_READY.',
        'Existing supervisor/broker host integration covers their unchanged sources, not actual ARM bootstrap/SDK coexistence or acoustic acceptance.',
        'Published offline hashes do not establish on-device latency, interruption, multiple sessions or safe official takeover.',
        'SDK setter return declarations remain unknown; all eleven exact transparent ARM tail thunks remain mandatory.']
    for name in ('lifecycle_client', 'broker', 'worker', 'supervisor'):
        assert manifest['components'][name] == old['components'][name]
    for component in manifest['components'].values():
        assert sha(ROOT / component['local_path']) == component['sha256']
    encoded = (json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode()
    context = OLD_CONTEXT.read_text()
    assert context.count('managed-combination-manifest-attempt2.json') == context.count(OLD_SHA) == 1
    context = context.replace('managed-combination-manifest-attempt2.json', OUTPUT.name).replace(OLD_SHA, hashlib.sha256(encoded).hexdigest())
    context = context.replace('PRIVATE controlled managed-component context', 'PRIVATE synchronous-bootstrap managed-component context', 1)
    compile(context, str(CONTEXT), 'exec')
    OUTPUT.write_bytes(encoded)
    CONTEXT.write_text(context, newline='\n')
    assert sha(OLD) == OLD_SHA and sha(OLD_CONTEXT) == OLD_CONTEXT_SHA
    print(json.dumps(dict(manifest=rel(OUTPUT), manifest_sha256=sha(OUTPUT), context=rel(CONTEXT),
                         context_sha256=sha(CONTEXT), changed_software=['hook'], actual_device=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    build()
