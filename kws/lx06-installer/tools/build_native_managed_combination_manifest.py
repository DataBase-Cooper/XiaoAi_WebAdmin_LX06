"""Create immutable public-software metadata for a managed native audio trial.

Reads only nominated software artifacts and their public offline build reports.
No device connection, credentials, private logs, snapshots or recordings. A
pending manifest is never deployment acceptance; final verification requires an
explicit new supervisor binary and its separately supplied exact expected SHA.
"""
from pathlib import Path
import argparse
from datetime import datetime,timezone
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/rc24-native-audio-supervisor'
TTS=ROOT/'build/rc24-native-tts-offline'
COMPONENT_DIR='/tmp/lx06-native-managed-probe'
STATE_DIR='/tmp/run/lx06-native-managed-state'
EXPORT_DIR='/tmp/run/lx06-native-managed-probe'
MICO='/usr/bin/mico_aivs_lab'
SDK='/usr/lib/libaivs_sdk.so'
EXPECTED={
 'hook':'d9556841ad608e108a182b62fb3f3924a94dd7eb76aa93e11fee747624045080',
 'lifecycle_client':'94e77f8c163927770c40112a2f3f78c821f2fabcfda4890b4dcd6f22675a796d',
 'broker':'b83112d5d19c2c1906e8f182b710e6dc8e3d24ee2e9c896a9a1cd3e0fac0617a',
 'worker':'11ed0f5e198f63c0d38e3926dee38d86048622ae2ad415c1646cf1f9a8cf0c51',
 'mico':'e7d03a1ddc5cd95caabfe6b87b0114236d2f54de07fd66b4e1f738252132f606',
 'sdk':'6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(path):return path.resolve().relative_to(ROOT).as_posix()


def report(path):
    value=json.loads(path.read_text())
    if not isinstance(value,dict):raise ValueError('Expected offline build report object')
    return value


def artifact(role,path,target,expected,build_report,recorded):
    actual=sha(path)
    if actual!=expected or actual!=recorded:raise ValueError('Software hash mismatch: '+role)
    if path.read_bytes()[:4]!=b'\x7fELF':raise ValueError('Expected complete ELF: '+role)
    return {'role':role,'local_path':relative(path),'target_path':target,'bytes':path.stat().st_size,
            'sha256':actual,'sha256_verified':True,'offline_build_report':relative(build_report),
            'offline_build_report_sha256':sha(build_report),'target_uid':0,'target_nlink':1,
            'target_mode':'0644' if role=='hook' else '0755'}


def main(output_name,supervisor,expected_supervisor,integration_report):
    if not re.fullmatch(r'managed-combination-manifest-attempt[1-9][0-9]*\.json',output_name):raise ValueError('Use an explicit new manifest attempt name')
    output=BASE/output_name
    if output.exists():raise ValueError('Refusing to overwrite an immutable manifest')
    if bool(supervisor)!=bool(expected_supervisor):raise ValueError('Supervisor path and expected SHA must be supplied together')
    if bool(supervisor)!=bool(integration_report):raise ValueError('Final supervisor also requires its passed matching host integration report')
    files={}
    lifecycle=TTS/'lifecycle-arm-managed-attempt1';lifecycle_report=lifecycle/'report.json';lr=report(lifecycle_report)
    paths={'directory':EXPORT_DIR,'supervisor_exe':COMPONENT_DIR+'/supervisor','client_exe':COMPONENT_DIR+'/lifecycle-client','mico_exe':MICO}
    if not lr.get('passed') or lr.get('compiled_paths')!=paths:raise ValueError('Managed lifecycle build path contract mismatch')
    for role,name,target in [('hook','native-config-lifecycle-probe.so','hook.so'),('lifecycle_client','native-config-lifecycle-client','lifecycle-client')]:
        files[role]=artifact(role,lifecycle/name,COMPONENT_DIR+'/'+target,EXPECTED[role],lifecycle_report,lr['files'][name]['sha256'])
    broker=TTS/'supervised-broker-arm-attempt1';broker_report=broker/'report.json';br=report(broker_report)
    if not br.get('passed') or not br.get('stock_glibc_225'):raise ValueError('Supervised broker offline ARM evidence is incomplete')
    name='native-tts-supervised-broker';files['broker']=artifact('broker',broker/name,COMPONENT_DIR+'/broker',EXPECTED['broker'],broker_report,br['files'][name]['sha256'])
    worker=TTS/'session-backend-candidate-attempt2';worker_report=worker/'build-report.json';wr=report(worker_report)
    name='native-tts-session-worker';files['worker']=artifact('worker',worker/name,COMPONENT_DIR+'/worker',EXPECTED['worker'],worker_report,wr['binaries'][name]['sha256'])
    if wr.get('sdk_sha256')!=EXPECTED['sdk'] or not wr['binaries'][name]['glibc_225_compatible_symbols']:raise ValueError('Worker SDK/ABI evidence mismatch')
    evidence={}
    if supervisor:
        supervisor=supervisor.resolve()
        if not re.fullmatch(r'[0-9a-f]{64}',expected_supervisor or ''):raise ValueError('Use the exact lower-case supervisor SHA256')
        if expected_supervisor.startswith('376931'):raise ValueError('The earlier pre-review supervisor is not approved for this manifest')
        supervisor_report=supervisor.parent/'report.json';sr=report(supervisor_report)
        if not sr.get('passed') or not sr.get('inputs_unchanged') or not sr.get('original_sources_unchanged'):raise ValueError('Final supervisor ARM report has not passed integrity checks')
        recorded=sr['binaries'][supervisor.name]
        if not recorded.get('stock_glibc_225_symbols') or recorded.get('sdk_linked'):raise ValueError('Unexpected supervisor ABI/SDK linkage')
        files['supervisor']=artifact('supervisor',supervisor,COMPONENT_DIR+'/supervisor',expected_supervisor,supervisor_report,recorded['sha256'])
        integration_report=integration_report.resolve();ir=report(integration_report)
        if not ir.get('passed') or not ir.get('input_unchanged') or not ir.get('original_sources_unchanged'):raise ValueError('Matching integrated host evidence has not passed integrity checks')
        source_key='runtime/model-adapter/experiments/native-audio-supervisor-experiment.c'
        wire_key='runtime/model-adapter/experiments/native-broker-supervision-wire.h'
        if ir['input_sha256'][source_key]!=sr['input_sha256'][source_key] or ir['input_sha256'][wire_key]!=br['files']['native-broker-supervision-wire.h']['sha256']:
            raise ValueError('Integration report does not cover the exact ARM supervisor/broker protocol sources')
        generated_key='source/runtime/model-adapter/experiments/native-tts-supervised-broker.c'
        if ir['files'][generated_key]['sha256']!=br['files']['native-tts-supervised-broker.c']['sha256']:raise ValueError('Integration report used another broker candidate source')
        for variant in ['ordinary','sanitized']:
            if not ir['fixtures'][variant].get('passed'):raise ValueError('Both ordinary and sanitized integrated host fixtures are required')
        host_report=ROOT/ir['supervisor_evidence']/'report.json';hr=report(host_report)
        if not hr.get('passed') or hr['files']['src/native-audio-supervisor-experiment.c']['sha256']!=sr['input_sha256'][source_key]:
            raise ValueError('Generic host supervisor evidence does not match the final ARM source')
        for variant in ['ordinary','sanitized']:
            if not hr['fixtures'][variant].get('passed'):raise ValueError('Ordinary and sanitized generic supervisor host fixtures are required')
        evidence={'host_integration':{'path':relative(integration_report),'sha256':sha(integration_report),
            'scope':'Actual host supervisor/generated broker/NVR; synthetic SDK backend only.',
            'variants':{name:{'passed':ir['fixtures'][name]['passed'],'assertions':ir['fixtures'][name]['assertions']} for name in ['ordinary','sanitized']},
            'exact_supervisor_source_matches_arm':True,'exact_broker_source_matches_arm':True,'wire_matches_arm':True,
            'stock_sdk_executed':False,'actual_device':False},
            'host_supervisor':{'path':relative(host_report),'sha256':sha(host_report),
              'exact_supervisor_source_matches_arm':True,
              'variants':{name:{'passed':hr['fixtures'][name]['passed'],'assertions':hr['fixtures'][name]['assertions']} for name in ['ordinary','sanitized']}}}
    else:
        files['supervisor']={'role':'supervisor','local_path':None,'target_path':COMPONENT_DIR+'/supervisor',
            'sha256':None,'sha256_verified':False,'pending_reason':'Awaiting newly reviewed ARM supervisor with duplicate-READY rejection and closed-stdio handling.'}
    socket_path=STATE_DIR+'/tts.sock';supervisor_path=COMPONENT_DIR+'/supervisor';broker_path=COMPONENT_DIR+'/broker'
    manifest={
      'schema':'lx06-native-managed-combination-v1','created_utc':datetime.now(timezone.utc).isoformat(),
      'scope':'Public software composition and integrity metadata only; not device or acoustic acceptance.',
      'passed':bool(supervisor),'software_integrity_complete':bool(supervisor),
      'status':'software_verified_pending_unique_controller_trial' if supervisor else 'pending_reviewed_supervisor',
      'actual_device_tested_by_this_generator':False,'audio_acceptance_proven_by_this_manifest':False,
      'private_data_included':False,'production_defaults_changed':False,
      'generator':{'local_path':relative(Path(__file__)),'sha256':sha(Path(__file__))},
      'components':files,
      'optional_voice_frontend':{'included':False,'reason':'The unique device controller nominates the separate existing voice/audio frontend candidate and its original audio/rollback configuration; this manifest verifies only the five required lifecycle components.'},
      'composition_evidence':evidence,
      'required_stock_software':{
        'mico':{'path':MICO,'sha256':EXPECTED['mico'],'must_match_before_hook_load':True},
        'sdk':{'path':SDK,'sha256':EXPECTED['sdk'],'must_match_before_hook_load':True},
        'runtime':{'abi':'ARMv7 hard-float; stock glibc 2.25','existing_library':'/usr/lib/libcrypto.so.1.0.0',
                   'openssl_sha256_ctx_bytes':112,'openssl_sha256_ctx_alignment':4}},
      'directories':[
        {'path':COMPONENT_DIR,'uid':0,'mode':'0700','contents':'Only nominated public software binaries; no account or snapshot files.'},
        {'path':STATE_DIR,'uid':0,'mode':'0700','contents':'Supervisor circuit lock/state, ephemeral readiness marker and broker socket.'},
        {'path':EXPORT_DIR,'uid':0,'mode':'0700','contents':'Lifecycle metadata/snapshot UNIX socket only.'}],
      'runtime_files':{'broker_socket':{'path':socket_path,'mode':'0600','uid':0},
                       'lifecycle_socket':{'template':EXPORT_DIR+'/export.${MICO_PID}.${MICO_BIRTH_TICKS}.sock','mode':'0600','uid':0},
                       'readiness_marker':{'path':STATE_DIR+'/native-ready','mode':'0600','uid':0},
                       'circuit_marker':{'path':STATE_DIR+'/circuit-state','mode':'0600','uid':0},
                       'circuit_lock':{'path':STATE_DIR+'/circuit-lock','mode':'0600','uid':0}},
      'commands':{
        'supervisor':{'argv':[supervisor_path,'--state-dir',STATE_DIR,'--mico-exe',MICO,'--sdk',SDK,
            '--broker',broker_path,'--worker',COMPONENT_DIR+'/worker','--snapshot-client',COMPONENT_DIR+'/lifecycle-client',
            '--socket',socket_path,'--export-dir',EXPORT_DIR,'--broker-contract','supervised-v1'],
            'environment':{'PATH':'/usr/bin:/bin','LANG':'C'},'stdio':'Open 0/1/2 to suitable controller-owned pipes or /dev/null; no credential output.'},
        'broker_child':{'invoked_only_by':'supervisor','argv':[broker_path,'--serve','--socket',socket_path,
            '--worker',COMPONENT_DIR+'/worker','--snapshot-client',COMPONENT_DIR+'/lifecycle-client','--sdk',SDK,
            '--mico-pid','${MICO_PID}','--supervisor-status-fd','${INHERITED_PRIVATE_SEQPACKET_FD}',
            '--mico-birth','${MICO_BIRTH_TICKS}','--factory-generation','${FACTORY_GENERATION}','--snapshot-export-dir',EXPORT_DIR],
            'environment':{'PATH':'/usr/bin:/bin','LANG':'C'},
            'inherited_status':'Private AF_UNIX/SOCK_SEQPACKET fd >=3, only broker inherits; supervisor receives SO_PASSCRED per packet.'},
        'snapshot_client_child':{'invoked_only_by':'broker_once_per_epoch','argv':[COMPONENT_DIR+'/lifecycle-client',
            '--expect-pid','${MICO_PID}','--expect-birth','${MICO_BIRTH_TICKS}','--export-dir',EXPORT_DIR],
            'stdin':'/dev/null','stdout':'Direct private RAM pipe consumed by broker; never terminal/log/disk.',
            'stderr':'/dev/null','status_fd_inherited':False},
        'worker_child':{'invoked_only_by':'broker_after_authorized_session_command','argv':[COMPONENT_DIR+'/worker',
            '--session-worker',SDK,'--control-fd','3'],'stdin':'One bounded RAM snapshot pipe only.',
            'stdout':'/dev/null','stderr':'/dev/null','control_fd':'Private AF_UNIX/SOCK_SEQPACKET fd3.','supervisor_status_fd_inherited':False},
        'authorized_broker_clients':{
            'warm':[broker_path,'--warm','--socket',socket_path],
            'request':[broker_path,'--request','--socket',socket_path,'--generation','${UTTERANCE_GENERATION}'],
            'advance':[broker_path,'--advance','--socket',socket_path,'--generation','${UTTERANCE_GENERATION}'],
            'end':[broker_path,'--end','--socket',socket_path],
            'request_stdin':'Bounded TTS text from a private pipe.','request_stdout':'Framed private URL IPC pipe only, never regular file.',
            'authorization':'Existing exact live session lease, PID/birth, SID and bounded ancestor chain remain mandatory.'}},
      'mico_hook_environment':{
        'required':{'LX06_NATIVE_CONFIG_LIFECYCLE':'1'},
        'explicit_optional':{'LX06_CONTROL_ASR_PROBE':{'enabled_value':'1','reason':'Only if the unique controller intentionally uses the hook embedded legacy ASR baseline in its chosen composition.'}},
        'ld_preload_chain':None,'preload_or_bind_composition_status':'Unspecified: sole device controller must select and verify exact coexistence with existing bridge; no inferred dual interposition.',
        'existing_production_bridge_automatically_modified':False,
        'known_legacy_baseline_automatically_modified':False},
      'protocols':{
        'lifecycle':{'magic':'NAS1','bytes':32,'commands':{'S':'One RAM snapshot attempt per PID/birth, never cache replay.','V':'Initial candidate metadata then invalidation events; not periodic heartbeat.'},
                     'candidate_is_sdk_ready':False},
        'broker_capability':{'magic':'NBS1','bytes':64,'kinds':{'1':'READY','2':'WITHDRAW','3':'FAILURE'},
            'ready_requires':['Actual current worker NTTS_READY','Already owner-authorized WARM','Exact mico/factory/broker/worker tuple','Per-packet root broker SCM_CREDENTIALS','Fresh identity audit and lifecycle queue drain before marker publication']},
        'worker':'LNT1 v1, 32-byte explicit LE header; original native-tts-ipc.h.'},
      'fallback_and_revocation':[
        {'condition':'Export socket absent, no candidate, native startup not ready or first utterance starts before READY.','action':'Keep legacy route for new not-yet-dispatched requests; do not wait for READY before first QUESTION.'},
        {'condition':'User session busy before persistent claim.','action':'Wait without consuming capture attempt; recheck immediately before claim.'},
        {'condition':'Owner becomes busy after claim and broker refuses original idle capture guard.','action':'Conservatively disable native for this epoch; keep legacy for future new requests, no same-epoch S retry.'},
        {'condition':'Normal END or owner change.','action':'Withdraw exact old readiness capability before teardown; permit later authorized WARM with a new worker/capability generation, retaining only the original RAM snapshot.'},
        {'condition':'Config setter, second Factory, malformed/lost lifecycle data, software identity loss, same-epoch supervisor restart, broker/worker fault, duplicate READY, bad status credentials/rights/length, channel EOF/RESET or nonblocking send failure.','action':'Withdraw marker, stop only exact self-owned broker/worker, permanently disable native in that PID/birth; only a genuinely new verified mico PID/birth can reset the breaker.'},
        {'condition':'Native request already dispatched, posted, started PCM, uncertain or cancelled before failure.','action':'Drop stale work; never replay it through legacy TTS or another native worker.'},
        {'condition':'Fingerprint/symbol/preload coexistence preflight fails.','action':'Do not load candidate hook; preserve the known legacy/production bridge and original settings.'},
        {'condition':'Controlled trial ends or health watchdog triggers.','action':'Unique device controller restores its recorded original bridge/init/mappings; this manifest performs no restore or official service restart.'}],
      'privacy_and_storage':{'snapshot':'RAM pipe only, never cache/replay/disk/export.','authentication':'Worker reads its own speaker existing nominated miio cache read-only; no fixed DID/token/credential copied into software.',
          'data_partition_changes_by_generator':False,'core_dumps':'Disabled before snapshot/Auth processing.',
          'excluded':['Private device identities','Accounts/tokens/codes','Raw device logs','Snapshots','Recordings','Enrollment models','Door or DeepSeek operations']},
      'known_limits':['Initial Config/ClientInfo multi-field capture atomicity and unknown inline ClientInfo mutations are not proved.',
          'A blocked initial S getter delays V notification; no capability can become READY until S and real worker startup succeed. V is event-based, not heartbeat.',
          'Published offline software hashes do not establish on-device coexistence, latency, interruption or acoustic acceptance.',
          'SDK setter return declarations remain unknown; exact named transparent ARM tail thunks require all eleven nominated SDK symbols before hook load.']}
    BASE.mkdir(parents=True,exist_ok=True)
    with output.open('x') as stream:json.dump(manifest,stream,indent=2,ensure_ascii=False);stream.write('\n')
    print(json.dumps({'path':relative(output),'passed':manifest['passed'],'status':manifest['status'],'software_components_verified':sum(bool(x.get('sha256_verified')) for x in files.values())}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    parser.add_argument('--supervisor',type=Path);parser.add_argument('--expected-supervisor-sha')
    parser.add_argument('--integration-report',type=Path)
    args=parser.parse_args();main(args.output_name,args.supervisor,args.expected_supervisor_sha,args.integration_report)
