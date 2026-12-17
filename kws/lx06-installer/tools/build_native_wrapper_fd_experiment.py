"""Independent bounded-FD wrapper candidate; never stages/deploys a product.

The frozen baseline does 65,533 close calls per helper at a large RLIMIT. This
candidate replaces only that cleanup, refusing exec if procfs cannot be audited.
No timing here identifies the cause of a previously measured cloud/audio delay.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/rc24-native-tts-offline'
SOURCE=ROOT/'runtime/model-adapter/experiments/native-tts-audio-wrapper.c'
HEADER=SOURCE.with_name('native-child-fds.h')
IPC=SOURCE.with_name('native-tts-ipc.h')
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc23/official-ssh/root.squashfs'
SHIM=ROOT/'hooks/webd/shim225.c'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def candidate_source(original):
    old='''static void child_fds(int keep){
    long maximum=sysconf(_SC_OPEN_MAX);
    if(maximum<0||maximum>65536)maximum=65536;
    for(int fd=3;fd<maximum;fd++)if(fd!=keep)close(fd);
}'''
    assert original.count(old)==1,'frozen close loop changed'
    result=original.replace(old,'#include "native-child-fds.h"\nstatic int child_fds(int keep){return ntts_child_close_extra(keep);}')
    assert result.count('    child_fds(-1);')==result.count('    child_fds(ready);')==1
    result=result.replace('    child_fds(-1);','    if(child_fds(-1))_exit(75); /* definitely before dispatch */')
    result=result.replace('    child_fds(ready);','    if(child_fds(ready))_exit(3); /* URL already issued; no replay */')
    return result


def main(output_name):
    assert os.geteuid()==0
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',output_name)
    out=BASE/output_name
    assert not out.exists(),'preserve previous evidence'
    inputs=[SOURCE,HEADER,IPC,SHIM,Path(__file__),ROOT/'tools/test_native_wrapper_fd_experiment.py',
            ROOT/'tools/fixtures/native-child-fds-fixture.c',ROOT/'tools/test_native_tts_audio_wrapper.py']
    before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    out.mkdir()
    source=out/'native-tts-audio-wrapper-fd.c';source.write_text(candidate_source(SOURCE.read_text()))
    shutil.copyfile(HEADER,out/HEADER.name);shutil.copyfile(IPC,out/IPC.name)
    report=dict(kind='isolated_native_wrapper_bounded_fds',passed=False,device_access=False,cloud_requests=False,
                account_files_accessed=False,product_defaults_changed=False,actual_audio_acceptance=False,
                prior_delay_attribution=False,inputs_sha256=before,image_sha256=sha(IMAGE))
    try:
        host=subprocess.run(['unshare','--net','python3',str(ROOT/'tools/test_native_wrapper_fd_experiment.py'),
                             '--source',str(source),'--header',str(out/HEADER.name),'--output',str(out/'host')],
                            capture_output=True,text=True,timeout=180)
        (out/'host-fixtures.log').write_text(host.stdout+host.stderr)
        assert host.returncode==0,'host fixtures failed; preserve evidence'
        report['host']=json.loads(host.stdout.splitlines()[-1]);assert report['host']['passed']
        with tempfile.TemporaryDirectory(prefix='native-wrapper-fd-arm-') as temporary:
            temp=Path(temporary);stock=temp/'stock'
            subprocess.run(['unsquashfs','-q','-d',str(stock),str(IMAGE)],check=True,capture_output=True,timeout=120)
            flags=['-std=c11','-O2','-fPIE','-Wall','-Wextra','-Werror','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-I'+str(out)]
            obj=temp/'wrapper.o';shim=temp/'shim.o'
            subprocess.run(['arm-linux-gnueabihf-gcc',*flags,'-c',str(source),'-o',str(obj)],check=True,capture_output=True)
            subprocess.run(['arm-linux-gnueabihf-gcc','-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32',
                            '-c',str(SHIM),'-o',str(shim)],check=True,capture_output=True)
            crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
            linker=['-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro']
            start=[crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o'];end=[gcc/'crtendS.o',crt/'crtn.o']
            def link(objects,binary):
                subprocess.run(['arm-linux-gnueabihf-gcc',*linker,*map(str,start),*map(str,objects),str(stock/'lib/libc.so.6'),
                                str(stock/'lib/libgcc_s.so.1'),'-lgcc',*map(str,end),'-o',str(binary)],check=True,capture_output=True)
            binary=out/'native-tts-audio-wrapper';link([obj,shim],binary)
            symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
            assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
            (out/'dynsyms.txt').write_text(symbols)
            runroot=temp/'runroot';runroot.mkdir()
            for folder in ['lib','usr/lib']:shutil.copytree(stock/folder,runroot/folder,symlinks=True)
            for folder in ['tmp','dev','proc']:(runroot/folder).mkdir()
            # The disposable build filesystem may be mounted nodev. A regular
            # synthetic empty sink suffices for these FD/ABI checks; this is
            # never represented as a real audio/device acceptance.
            (runroot/'dev/null').write_bytes(b'')
            shutil.copyfile(shutil.which('qemu-arm-static'),runroot/'qemu-arm-static');(runroot/'qemu-arm-static').chmod(0o755)
            shutil.copyfile(binary,runroot/'tmp/wrapper');(runroot/'tmp/wrapper').chmod(0o755)
            arm=[]
            for i,(argument,code) in enumerate([('--invalid',2),('--synthesize',75),('--stream-synthesize',75)]):
                trace=out/f'arm-network-{i}.strace'
                result=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                    'chroot',str(runroot),'/qemu-arm-static','/tmp/wrapper',argument],capture_output=True,timeout=10,
                    env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C.UTF-8'))
                assert result.returncode==code and not result.stdout
                assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
                arm.append(dict(case=argument,exit_code=code,network_syscalls=0))
            # Execute actual target cleanup against the real host procfs through
            # QEMU. No stock SDK/component is loaded. A private mount namespace
            # makes that procfs available only in this disposable ABI chroot.
            fixture=ROOT/'tools/fixtures/native-child-fds-fixture.c';fobj=temp/'fd-fixture.o';fbinary=out/'arm-child-fds-fixture'
            subprocess.run(['arm-linux-gnueabihf-gcc',*flags,'-c',str(fixture),'-o',str(fobj)],check=True,capture_output=True)
            link([fobj,shim],fbinary)
            shutil.copyfile(fbinary,runroot/'tmp/fd-fixture');(runroot/'tmp/fd-fixture').chmod(0o755)
            for case in ['basic','high_keep','closed_stdio','dirfd','missing_proc','ordinary_proc','symlink_proc','eintr_close','eintr_scan_close',
                         'eio_close','eio_scan_close','read_error','read_eintr','read_eintr_bound','oversize_read','bad_record','invalid_name',
                         'overflow_name','unterminated_name','invalid_keep','too_many']:
                command=['unshare','--mount','--net','/bin/sh','-c',
                         'mount --make-rprivate / && mount -t proc proc "$1/proc" && exec chroot "$1" /qemu-arm-static /tmp/fd-fixture "$2"',
                         'fixture',str(runroot),case]
                result=subprocess.run(command,capture_output=True,text=True,timeout=15)
                assert result.returncode==0,(case,result.returncode,result.stdout,result.stderr)
                item=json.loads(result.stdout);assert item['passed']
                arm.append(dict(case=case,**item))
            report.update(arm_checks=arm,stock_glibc_225=True,qemu_loaded=True,arm_cleanup_executed=True,
                          binary_sha256=sha(binary),binary_bytes=binary.stat().st_size,passed=True)
    finally:
        report['inputs_unchanged']=before=={str(p.relative_to(ROOT)):sha(p) for p in inputs}
        if not report['inputs_unchanged']:report['passed']=False
        report['files']={p.relative_to(out).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size)
                         for p in sorted(out.rglob('*')) if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['passed']
    print(json.dumps({k:v for k,v in report.items() if k not in ['files','inputs_sha256']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)
