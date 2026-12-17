"""Independent synchronous bootstrap hook/client fixtures; no device or SDK.

The interposer uses a fake original Factory/setter test harness, synthetic S
payload and exact local V wire. Fixed ROM allowlist defaults are never enabled
by this builder; host paths are explicit trusted ephemeral executables.
"""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import socket
import sys
import subprocess
import tempfile
import threading

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/rc24-native-tts-offline'
SOURCE=ROOT/'hooks/xiaoai/experiments/native-config-bootstrap-probe.cc'
HEADER=SOURCE.with_name('native-config-lifecycle-wire.h')
CLIENT=SOURCE.with_name('native-config-lifecycle-client.c')
FIXTURE=ROOT/'tools/fixtures/native-config-bootstrap-fixture.cc'
READ_ONLY=['hooks/xiaoai/experiments/native-config-export-probe.cc',
           'hooks/xiaoai/experiments/native-config-lifecycle-probe.cc',
           'tools/fixtures/native-config-lifecycle-fixture.cc',
           'tools/build_native_lifecycle_experiment.py',
           'tools/build_native_lifecycle_arm_experiment.py',
           'hooks/xiaoai/experiments/native-config-snapshot-client.c',
           'hooks/xiaoai/experiments/native-url-asr-baseline.inc',
           'runtime/model-adapter/experiments/native-config-snapshot.hpp',
           'runtime/model-adapter/experiments/native-config-symbols.hpp']


def sha(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(args,env=None,timeout=60):
    result=subprocess.run([str(a) for a in args],capture_output=True,text=True,env=env,timeout=timeout)
    if result.returncode:raise RuntimeError(f'command failed {result.returncode}: {args}\n{result.stdout}{result.stderr}')
    return result


def client_fixtures(binary,temp,env,unprivileged=True):
    directory=temp/'client-export';directory.mkdir(mode=0o700)
    # The only server is this root-owned host Python process with synthetic
    # bytes. Compile-time exe allowlisting is still exercised, not bypassed.
    stat=Path('/proc/self/stat').read_text();birth=int(stat[stat.rfind(')')+2:].split()[19])
    path=directory/f'export.{os.getpid()}.{birth}.sock'
    args=[binary,'--expect-pid',str(os.getpid()),'--expect-birth',str(birth),'--export-dir',directory]
    checked=0
    def exchange(payload,status,expected_stdout=b'',broken_pipe=False):
        nonlocal checked
        listener=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);listener.bind(str(path));path.chmod(0o600);listener.listen(1)
        errors=[]
        def serve():
            try:
                listener.settimeout(4);peer,_=listener.accept()
                with peer:
                    assert peer.recv(2)==b'S'
                    if payload is not None:peer.sendall(payload)
            except Exception as exc:errors.append(str(exc))
        thread=threading.Thread(target=serve);thread.start()
        try:
            if broken_pipe:
                child=subprocess.Popen([str(p) for p in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
                child.stdout.close();code=child.wait(timeout=5);stderr=child.stderr.read();stdout=b''
            else:
                result=subprocess.run([str(p) for p in args],capture_output=True,env=env,timeout=5)
                code,stdout,stderr=result.returncode,result.stdout,result.stderr
            assert code==status,(code,stderr)
            assert stdout==expected_stdout
            if status:assert stderr.startswith(b'lifecycle-client: ')
            thread.join(timeout=5);assert not thread.is_alive() and not errors,errors
            checked+=1
        finally:
            listener.close();path.unlink(missing_ok=True)
    payload=b'{"schema":1,"factory_type":2,"config":[],"client":{}}'
    exchange(payload,0,payload)
    for invalid in [b'{',b'not-json',b'{"nul":"\0"}',b'{'+b'x'*(96*1024)+b'}',None]:exchange(invalid,4)
    exchange(payload,4,broken_pipe=True)
    listener=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);listener.bind(str(path));path.chmod(0o600);listener.listen(1)
    try:
        def refused(extra=None,code=3):
            nonlocal checked
            result=subprocess.run([str(p) for p in (extra or args)],capture_output=True,env=env,timeout=5)
            assert result.returncode==code and not result.stdout,result.stderr
            checked+=1
        wrong=list(args);wrong[4]=str(birth+1);refused(wrong)
        directory.chmod(0o755);refused();directory.chmod(0o700)
        path.chmod(0o666);refused();path.chmod(0o600)
        link=temp/'symlink-export';link.symlink_to(directory,target_is_directory=True)
        wrong=list(args);wrong[-1]=link;refused(wrong);link.unlink()
        for values in [['--expect-pid','-2','--expect-birth','1'],['--expect-pid','2'],
                       ['--expect-pid','99999999999999999999999','--expect-birth','1'],
                       ['--expect-pid','2','--expect-birth','1','--expect-pid','2'],
                       ['--expect-pid','2','--expect-birth','1','--export-dir','relative']]:
            refused([binary,*values],2)
        if unprivileged:
            temp.chmod(0o755)
            result=subprocess.run([str(p) for p in args],capture_output=True,timeout=5,
                                  preexec_fn=lambda:os.setuid(65534),env=env)
            assert result.returncode==3 and result.stderr==b'lifecycle-client: root required\n' and not result.stdout
            checked+=1;temp.chmod(0o700)
    finally:listener.close();path.unlink(missing_ok=True)
    directory.rmdir()
    return {'passed':True,'cases':checked,'synthetic_payload_only':True,
            'pid_birth_exe_and_0700_0600_checked':True,'oversize_nul_eof_and_downstream_rejected':True}


def main(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name) or (BASE/name).exists():
        raise ValueError('Use one new immutable output directory')
    assert os.geteuid()==0,'Local root is required for faithful UNIX peer fixtures'
    before={p:sha(ROOT/p) for p in READ_ONLY};out=BASE/name;out.mkdir()
    report={'scope':'synchronous first-Factory bootstrap lifecycle host fixture, synthetic SDK only','passed':False,
            'actual_device':False,'real_sdk_loaded':False,'cloud_requests':0,'snapshot_credentials_used':False,
            'read_only_before':before,'variants':{}}
    for path in [SOURCE,HEADER,CLIENT,FIXTURE,Path(__file__)]:shutil.copyfile(path,out/path.name)
    vendor=BASE/'vendor/jsoncpp-1.8.4'
    try:
        with tempfile.TemporaryDirectory(prefix='ncl-') as temporary:
            temp=Path(temporary)
            for variant,sanitize in [('ordinary',False),('sanitized',True)]:
                folder=out/variant;folder.mkdir();binary=temp/('fixture-'+variant);directory=temp/('export-'+variant)
                flags=['-O1' if sanitize else '-O2','-g','-fno-omit-frame-pointer','-fno-pie']
                if sanitize:flags+=['-fsanitize=address,undefined']
                json_obj=temp/(variant+'-json.o')
                command(['gcc',*flags,'-c',ROOT/'runtime/doubao/src/json.c','-o',json_obj])
                compile_flags=['-std=c++14','-Wall','-Wextra','-Werror','-Wno-deprecated-declarations',
                    '-I'+str(vendor/'include'),'-I'+str(SOURCE.parent),
                    '-DLX06_LIFECYCLE_DIRECTORY="'+str(directory)+'"',
                    '-DLX06_LIFECYCLE_SUPERVISOR_EXE="'+str(binary)+'"',
                    '-DLX06_LIFECYCLE_CLIENT_EXE="'+str(binary)+'"']
                command(['g++',*flags,*compile_flags,'-no-pie',FIXTURE,json_obj,'-Wl,--wrap=dlsym','-lpthread','-ldl','-o',binary])
                binary.chmod(0o755)
                client=temp/('client-'+variant)
                command(['gcc','-std=c11','-Wall','-Wextra','-Werror',*flags,
                         '-DLX06_LIFECYCLE_MICO_EXE="'+str(Path(sys.executable).resolve())+'"','-no-pie',CLIENT,'-o',client])
                env=dict(os.environ)
                if sanitize:
                    env['ASAN_OPTIONS']='detect_leaks=1:abort_on_error=1'
                    env['UBSAN_OPTIONS']='halt_on_error=1:print_stacktrace=1'
                cases=['abi','disabled','guard','caller','type','null-config','null-info','server-fail','once','postcapture','protocol','factory','other','race','wipe',
                       'factory-fail','factory-throw','factory-invalid','capture-fail','capture-throw','capture-big']+['put-'+str(i) for i in range(12)]
                results={}
                for case in cases:
                    args=['unshare','--net']
                    trace=folder/(case+'-network.strace')
                    if not sanitize:args+=['strace','-f','-e','trace=network','-o',trace]
                    result=command([*args,binary,case],env=env,timeout=15)
                    results[case]=json.loads(result.stdout);assert results[case]['passed']
                    if not sanitize:assert not re.search(r'\bAF_INET6?\b',trace.read_text())
                report['variants'][variant]=results
                report.setdefault('client',{})[variant]=client_fixtures(client,temp,env,not sanitize)
                shutil.copyfile(binary,folder/'fixture');shutil.copyfile(client,folder/'lifecycle-client')
        report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        after={p:sha(ROOT/p) for p in READ_ONLY};report['read_only_after']=after
        report['originals_unchanged']=before==after
        if before!=after:report['passed']=False
        report['files']={p.relative_to(out).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size}
                         for p in sorted(out.rglob('*')) if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['passed']:raise AssertionError('Lifecycle experiment boundary failure')
    print(json.dumps({k:v for k,v in report.items() if k not in {'files','read_only_before','read_only_after'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)
