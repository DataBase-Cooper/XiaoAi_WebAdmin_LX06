"""Build complete supervisor against stock ARM glibc2.25/crypto, offline only.

Runs cold-start/refusal and synthetic cached-identity probes under QEMU in a
temporary chroot without a mounted /proc, account files, SDK execution or cloud.
Native child/peer lifecycle behavior remains the separate actual-host fixture.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time

import build_native_audio_supervisor_experiment as host

ROOT=host.ROOT;BASE=host.BASE
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
SOURCE=ROOT/'runtime/model-adapter/experiments/native-audio-supervisor-experiment.c'
CIRCUIT=SOURCE.with_name('native-audio-circuit.c')
INPUTS=[SOURCE,CIRCUIT,CIRCUIT.with_suffix('.h'),SOURCE.with_name('native-voice-readiness.h'),host.WIRE,host.BROKER_WIRE,host.SESSION_OWNER,
        ROOT/'hooks/webd/shim225.c',Path(__file__)]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def command(args,**kwargs):
    result=subprocess.run([str(item) for item in args],text=True,capture_output=True,**kwargs)
    if result.returncode:raise RuntimeError(f'command failed: {args}\n{result.stdout}{result.stderr}')
    return result.stdout


def main(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name) or (BASE/name).exists():
        raise ValueError('Use a new immutable output name')
    before={str(path.relative_to(ROOT)):sha(path) for path in INPUTS}
    originals={item:sha(ROOT/item) for item in host.ORIGINALS}
    assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    out=BASE/name;out.mkdir(parents=True)
    report=dict(passed=False,scope='complete ARM supervisor build and cold-start ABI checks',
      device_access=False,cloud_requests=False,stock_sdk_executed=False,account_files_accessed=False,
      production_defaults_changed=False,real_arm_fork_lifecycle_proved=False,production_audio_ready_proved=False,
      input_sha256=before,original_sha256_before=originals,image_sha256=sha(IMAGE))
    try:
        local=out/'src';local.mkdir()
        for path in INPUTS:shutil.copyfile(path,local/path.name)
        with tempfile.TemporaryDirectory(prefix='nas-arm-') as temporary:
            temp=Path(temporary);tree=temp/'root';command(['unsquashfs','-q','-d',tree,IMAGE],timeout=180)
            # Runtime test chroot has only software libraries plus synthetic
            # fixtures, never stock miio/account/config state from an image.
            runroot=temp/'runroot';runroot.mkdir()
            for directory in ['lib','usr/lib']:
                shutil.copytree(tree/directory,runroot/directory,symlinks=True)
            for directory in ['tmp','dev','proc']:(runroot/directory).mkdir(mode=0o700)
            os.mknod(runroot/'dev/null',0o20666,os.makedev(1,3))
            shutil.copyfile(shutil.which('qemu-arm-static'),runroot/'qemu-arm-static');(runroot/'qemu-arm-static').chmod(0o755)
            fixtures=runroot/'fixtures';fixtures.mkdir(mode=0o700)
            for directory in ['state','export','proc']:(fixtures/directory).mkdir(mode=0o700)
            for target,data in [('mico',b'synthetic mico component, not executable\n'),('sdk',b'synthetic sdk component, never loaded\n')]:
                (fixtures/target).write_bytes(data);(fixtures/target).chmod(0o600)
            identity_pid=2147483001;birth=10000;process=fixtures/'proc'/str(identity_pid);process.mkdir(mode=0o700)
            fields=['S','1',str(identity_pid),str(identity_pid)]+['0']*15+[str(birth),'0']
            (process/'stat').write_text(f'{identity_pid} (fixture ) name) '+' '.join(fields)+'\n')
            (process/'exe').symlink_to('/fixtures/mico');stat=(fixtures/'sdk').stat()
            (process/'maps').write_text(f'10000-20000 r-xp 00000000 {os.major(stat.st_dev):x}:{os.minor(stat.st_dev):x} {stat.st_ino} /fixtures/sdk\n')
            flags=['-std=c11','-O2','-fPIE','-Wall','-Wextra','-Werror','-Wshadow','-Wconversion','-pedantic',
                   '-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-I'+str(local)]
            command(['arm-linux-gnueabihf-gcc',*flags,'-c',local/CIRCUIT.name,'-o',temp/'circuit.o'])
            command(['arm-linux-gnueabihf-gcc','-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32',
                     '-c',local/'shim225.c','-o',temp/'shim.o'])
            crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(command(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o']).strip()).parent
            start=[crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o'];end=[gcc/'crtendS.o',crt/'crtn.o']
            crypto=next(tree.rglob('libcrypto.so.1.0.0'))
            linker=['-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro',
                    '-Wl,--unresolved-symbols=ignore-in-shared-libs','-Wl,-rpath-link,'+str(tree/'lib')]
            report['binaries']={}
            for variant,extra in [('native-audio-supervisor',[]),('arm-supervisor-synthetic-fixture',[
                '-DNAS_HOST_TEST','-DLX06_SESSION_FILE="/fixtures/owner"',f'-DNAS_MICO_SHA256="{sha(fixtures/"mico")}"',f'-DNAS_SDK_SHA256="{sha(fixtures/"sdk")}"'])]:
                obj=temp/(variant+'.o');binary=out/variant
                command(['arm-linux-gnueabihf-gcc',*flags,*extra,'-c',local/SOURCE.name,'-o',obj])
                command(['arm-linux-gnueabihf-gcc',*linker,*start,obj,temp/'circuit.o',temp/'shim.o',crypto,
                         tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',*end,'-o',binary])
                symbols=command(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',binary])
                assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
                needed=command(['arm-linux-gnueabihf-readelf','-d','-W',binary])
                assert 'libaivs_sdk' not in needed
                assert all(symbol in symbols for symbol in ['SHA256_Init','SHA256_Update','SHA256_Final','__fxstat64','__lxstat64'])
                (out/(variant+'-dynsyms.txt')).write_text(symbols)
                (out/(variant+'-dynamic.txt')).write_text(needed)
                report['binaries'][variant]=dict(sha256=sha(binary),bytes=binary.stat().st_size,stock_glibc_225_symbols=True,sdk_linked=False)
                shutil.copyfile(binary,runroot/'tmp'/variant);(runroot/'tmp'/variant).chmod(0o755)
            results=[]
            for case,args,expected in [('no_arguments',[],2),('host_flags_rejected',['--test-proc-root','/fixtures/proc'],2)]:
                trace=out/(case+'-network.strace')
                value=subprocess.run(['unshare','--net','strace','-f','-e','trace=network','-o',str(trace),'chroot',str(runroot),
                    '/qemu-arm-static','/tmp/native-audio-supervisor',*args],text=True,capture_output=True,timeout=10)
                event=json.loads(value.stdout);assert value.returncode==expected and event['event']==8 and not value.stderr
                assert not re.search(r'\b(?:socket|socketpair|connect|bind|listen|send\w*|recv\w*|getsock\w*|setsock\w*)\(',trace.read_text())
                results.append(dict(case=case,passed=True,network_syscalls=0))
            # No broker can launch: trusted export socket has not appeared. The
            # probe exercises actual stock stat64, streaming SHA256 and marker
            # storage while ordinary synthesis remains unready.
            args=['--state-dir','/fixtures/state','--mico-exe','/fixtures/mico','--sdk','/fixtures/sdk',
                  '--broker','/fixtures/unused-broker','--worker','/fixtures/unused-worker','--snapshot-client','/fixtures/unused-client',
                  '--socket','/fixtures/unused.sock','--export-dir','/fixtures/export','--test-proc-root','/fixtures/proc']
            trace=out/'synthetic-observation-network.strace'
            value=subprocess.Popen(['unshare','--net','strace','-f','-e','trace=network','-o',str(trace),'chroot',str(runroot),
                    '/qemu-arm-static','/tmp/arm-supervisor-synthetic-fixture',*args],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                    start_new_session=True)
            time.sleep(1.05);os.killpg(value.pid,signal.SIGTERM);stdout,stderr=value.communicate(timeout=5)
            # This is an exact fixture-owned PGID, containing only strace/QEMU.
            assert value.returncode in (0,-signal.SIGTERM) and not stderr,(value.returncode,stdout,stderr)
            events=[json.loads(line) for line in stdout.splitlines()]
            assert any(item['event']==2 and item['pid']==identity_pid for item in events),events
            assert not any(item['event'] in (3,4,5) for item in events),events
            scans=[item for item in events if item['event']==9]
            assert 2<=len(scans)<=3 and scans[-1]['pid']>=8,events
            assert not (fixtures/'state/native-ready').exists()
            assert not re.search(r'\bAF_INET6?\b',trace.read_text())
            (out/'synthetic-observation-events.json').write_text(json.dumps(events,indent=2)+'\n')
            results.append(dict(case='synthetic_cached_observation',passed=True,full_scans=len(scans),light_checks=scans[-1]['pid'],
                                native_ready_published=False,broker_launched=False,external_network_syscalls=0))
            report['arm_checks']=results;report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        after={str(path.relative_to(ROOT)):sha(path) for path in INPUTS};report['inputs_unchanged']=before==after
        report['original_sha256_after']={item:sha(ROOT/item) for item in host.ORIGINALS}
        report['original_sources_unchanged']=originals==report['original_sha256_after']
        if not report['inputs_unchanged'] or not report['original_sources_unchanged']:report['passed']=False
        report['files']={path.relative_to(out).as_posix():dict(sha256=sha(path),bytes=path.stat().st_size)
                         for path in sorted(out.rglob('*')) if path.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['passed']:raise AssertionError('Input changed during experiment')
    print(json.dumps({key:value for key,value in report.items() if key not in {'files','input_sha256','original_sha256_before','original_sha256_after'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)
