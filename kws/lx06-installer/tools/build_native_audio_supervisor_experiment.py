"""Build/run independent host supervisor with real synthetic child lifecycles.

No image, production default, account, speaker or stock SDK is touched. Host
fake identities are compiled only into explicitly named fixture executables.
The ordinary stock-identity executable is built, never pointed at a device.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/rc24-native-audio-supervisor'
OWN=ROOT/'runtime/model-adapter/experiments'
WIRE=ROOT/'hooks/xiaoai/experiments/native-config-lifecycle-wire.h'
BROKER_WIRE=OWN/'native-broker-supervision-wire.h'
SESSION_OWNER=ROOT/'hooks/xiaoai/session-owner.h'
FIXTURE=ROOT/'tools/fixtures/native-audio-supervisor-fake-component.c'
CONTRACT=ROOT/'tools/fixtures/native-audio-supervisor-broker-cli-fixture.c'
HARNESS=ROOT/'tools/test_native_audio_supervisor_experiment.py'
ORIGINALS=['hooks/xiaoai/experiments/native-config-export-probe.cc',
 'runtime/model-adapter/experiments/native-tts-broker.c',
 'runtime/model-adapter/experiments/native-tts-audio-wrapper.c',
 'runtime/model-adapter/model-voice.c','runtime/common/control_asr.c',
 'runtime/common/control_asr.h','runtime/model-adapter/account-voice.sh']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def command(args,env=None):
    run=subprocess.run([str(v) for v in args],text=True,stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE,env=env)
    if run.returncode:
        raise RuntimeError(f'command failed ({run.returncode}): {args}\n{run.stdout}{run.stderr}')
    return run.stdout


def main(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name):
        raise ValueError('One new short output name required')
    out=BASE/name
    if out.exists():raise FileExistsError('Refusing to replace old evidence: '+str(out))
    before={p:sha(ROOT/p) for p in ORIGINALS};out.mkdir(parents=True)
    report=dict(passed=False,scope='actual host supervisor/child/Unix socket experiment',
      device_access=False,cloud_requests=False,stock_sdk_executed=False,
      production_defaults_changed=False,production_hook_integrated=False,
      production_audio_ready_proved=False,snapshot_atomicity_proved=False,
      same_epoch_snapshot_replay=False,mico_restart=False,original_sha256_before=before)
    try:
        local=out/'src';local.mkdir()
        for source in [OWN/'native-audio-circuit.c',OWN/'native-audio-circuit.h',
                       OWN/'native-audio-supervisor-experiment.c',OWN/'native-voice-readiness.h',WIRE,BROKER_WIRE,SESSION_OWNER,FIXTURE,CONTRACT,HARNESS]:
            shutil.copyfile(source,local/source.name)
        # Preserve the real parser and its include layout in the evidence tree.
        # This copy is compiled, never modified or executed as the real broker.
        contract_root=out/'actual-broker-source'
        for relative in ['runtime/model-adapter/experiments/native-tts-broker.c',
                         'runtime/model-adapter/experiments/native-tts-ipc.h',
                         'hooks/xiaoai/session-owner.h']:
            target=contract_root/relative;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/relative,target)
        shutil.copyfile(Path(__file__),out/Path(__file__).name)
        strict=['-std=c11','-g','-O2','-Wall','-Wextra','-Werror','-Wshadow','-Wconversion','-pedantic']
        component=out/'components';component.mkdir()
        source=local/FIXTURE.name
        # The original parser has a compact pre-existing style; suppress only
        # those original-source style warnings, not supervisor diagnostics.
        parser_flags=['-std=c11','-g','-O2','-Wall','-Wextra','-Werror',
                      '-Wno-misleading-indentation','-Wno-unused-function',
                      f'-DNAS_BROKER_SOURCE="{contract_root}/runtime/model-adapter/experiments/native-tts-broker.c"']
        contract_object=component/'actual-broker-options.o'
        command(['gcc',*parser_flags,'-DNAS_BROKER_CLI_LIBRARY','-c',local/CONTRACT.name,'-o',contract_object])
        command(['gcc',*strict,source,contract_object,'-o',component/'broker'])
        command(['gcc',*strict,'-DNAS_FAKE_MICO',source,'-ldl','-o',component/'mico'])
        command(['gcc',*strict,'-DNAS_FAKE_SDK','-fPIC','-shared',source,'-o',component/'sdk'])
        identities=[f'-DNAS_MICO_SHA256="{sha(component/"mico")}"',f'-DNAS_SDK_SHA256="{sha(component/"sdk")}"',
                    f'-DLX06_SESSION_FILE="{component}/synthetic-owner"']
        report['synthetic_component_sha256']={p.name:sha(p) for p in component.iterdir()}
        sources=[local/'native-audio-supervisor-experiment.c',local/'native-audio-circuit.c']
        report['compiler']=command(['gcc','--version']).splitlines()[0]
        common=[*strict,'-fno-pie','-fno-omit-frame-pointer','-I'+str(local)]
        stock=out/'supervisor-stock-identities'
        command(['gcc',*common,'-no-pie',*sources,'-lcrypto','-o',stock])
        # A normal build must reject the fake /proc/pipe flags. Do not run it
        # against any official service or real matching identity.
        refused=subprocess.run([str(stock),'--test-proc-root','/tmp'],text=True,capture_output=True)
        refusal=json.loads(refused.stdout)
        if refused.returncode!=2 or refusal['event']!=8:
            raise AssertionError('Host control flags leaked into ordinary executable')
        report['normal_rejects_host_flags']=True
        report['fixtures']={}
        for variant,sanitized in [('ordinary',False),('sanitized',True)]:
            folder=out/variant;folder.mkdir()
            flags=[*common,*identities]
            if sanitized:flags+=['-O1','-fsanitize=address,undefined']
            ordinary=folder/'supervisor-synthetic-identities'
            host=folder/'supervisor-host-fixture'
            command(['gcc',*flags,'-no-pie',*sources,'-lcrypto','-o',ordinary])
            command(['gcc',*flags,'-DNAS_HOST_TEST','-no-pie',*sources,'-lcrypto','-o',host])
            env=dict(os.environ)
            if sanitized:
                env['ASAN_OPTIONS']='detect_leaks=1:abort_on_error=1'
                env['UBSAN_OPTIONS']='halt_on_error=1:print_stacktrace=1'
            contract_binary=folder/'actual-broker-cli-contract'
            contract_build=[*parser_flags]
            if sanitized:contract_build+=['-O1','-fsanitize=address,undefined','-fno-pie','-no-pie']
            command(['gcc',*contract_build,local/CONTRACT.name,'-o',contract_binary])
            contract_result=json.loads(command([contract_binary],env=env))
            if not contract_result.get('passed'):raise AssertionError('Actual broker parser contract failed')
            args=[sys.executable,local/HARNESS.name,'--host-binary',host,
                  '--ordinary-binary',ordinary,'--components',component]
            value=json.loads(command(args,env=env));value['actual_broker_cli_contract']=contract_result;report['fixtures'][variant]=value
            if not value.get('passed'):raise AssertionError('Lifecycle fixture failed')
        # Actual syscalls under ptrace are measured separately from sanitizers.
        trace=out/'ordinary/supervisor-syscalls.private.txt'
        args=[sys.executable,local/HARNESS.name,'--host-binary',out/'ordinary/supervisor-host-fixture',
              '--ordinary-binary',out/'ordinary/supervisor-synthetic-identities','--components',component]
        value=json.loads(command(['unshare','--net','--','strace','-f','-e','trace=process,signal,network','-o',trace,*args]))
        text=trace.read_text()
        if re.search(r'\b(?:socket|connect)\([^\n]*AF_INET',text):
            raise AssertionError('External network syscall observed')
        if re.search(r'\bkill\(2147483\d+',text):
            raise AssertionError('Supervisor signalled an observed fake mico PID')
        metrics={name:len(re.findall(pattern,text)) for name,pattern in {
            'execveat_calls':r'\bexecveat\(', 'wait4_calls':r'\bwait4\(',
            'fork_clone_calls':r'\b(?:fork|vfork|clone3?)\(',
            'term_kill_calls':r'\bkill\([^\n]*SIGTERM',
            'hard_kill_calls':r'\bkill\([^\n]*SIGKILL',
            'unix_seqpacket_sockets':r'\bsocket\(AF_UNIX,[^\n]*SOCK_SEQPACKET',
            'peer_credential_checks':r'\bgetsockopt\([^\n]*SO_PEERCRED'}.items()}
        if not all(metrics[key]>0 for key in metrics):raise AssertionError('Missing expected actual lifecycle syscall')
        report['syscall_fixture']=dict(**value,**metrics,external_network_syscalls=0,
                                        isolated_network_namespace=True)
        report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        after={p:sha(ROOT/p) for p in ORIGINALS};report['original_sha256_after']=after
        report['original_sources_unchanged']=before==after
        if before!=after:report['passed']=False
        report['files']={p.relative_to(out).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p))
                         for p in sorted(out.rglob('*')) if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['original_sources_unchanged']:raise AssertionError('Concurrent original source change')
    print(json.dumps({k:v for k,v in report.items() if k not in {'files','original_sha256_before','original_sha256_after'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)
