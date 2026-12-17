"""Offline native detach launch/exec checks and stock glibc2.25 ARM build."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'hooks/xiaoai/experiments/native-detach.c'
SHIM=ROOT/'hooks/webd/shim225.c'
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
OUT=ROOT/'build/rc24-native-tts-offline/detach-launcher-candidate-attempt1'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(args,**kwargs):return subprocess.run([str(x) for x in args],check=True,**kwargs)


def main():
    assert not OUT.exists(),'preserve prior evidence'
    assert ctypes.CDLL(None).prctl(36,1,0,0,0)==0 # This test process reaps its own orphan children.
    assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    with tempfile.TemporaryDirectory(prefix='lx06-detach-build-') as temporary:
        base=Path(temporary);host=base/'host-detach'
        call(['cc','-std=c11','-Wall','-Wextra','-Werror','-O2',SOURCE,'-o',host])
        child=base/'child'
        child.write_text('''#!/usr/bin/python3
import json,os,sys,time
assert sys.stdin.buffer.read()==b''
print(json.dumps(dict(pid=os.getpid(),sid=os.getsid(0),group=os.getpgrp(),cwd=os.getcwd())),flush=True)
print('fixed child stderr',file=sys.stderr,flush=True)
time.sleep(20)
''');child.chmod(0o700)
        stdout,stderr=base/'out',base/'err'
        before=time.monotonic()
        p=call([host,'--out',stdout,'--err',stderr,'--',child],capture_output=True,timeout=4)
        assert time.monotonic()-before<3 and not p.stderr
        pid=json.loads(p.stdout)['pid'];assert pid>1
        until=time.monotonic()+2
        while not stdout.exists() or not stdout.stat().st_size:
            assert time.monotonic()<until;time.sleep(.005)
        meta=json.loads(stdout.read_text());assert meta['pid']==pid and meta['sid']!=os.getsid(0)
        assert meta['cwd']=='/' and stderr.read_text()=='fixed child stderr\n'
        os.kill(pid,signal.SIGTERM);assert os.waitpid(pid,0)[0]==pid
        checks=['double_fork_exec_ack','separate_session','null_stdin','explicit_stdio','cwd_root','owned_orphan_reaped']
        for args,expected in [(['--invalid'],2),
               (['--out',stdout,'--err',stderr,'--',base/'absent'],3),
               (['--out',base/'missing/out','--err',stderr,'--',child],3)]:
            p=subprocess.run([str(host),*map(str,args)],capture_output=True,timeout=4)
            assert p.returncode==expected and not p.stdout
            if expected==3:assert json.loads(p.stderr)['type']=='native_detach_failure'
            checks.append('rejected_'+str(len(checks)))
        # Reap short-lived failed grandchildren as this test's subreaper.
        until=time.monotonic()+1
        while time.monotonic()<until:
            try:
                got,_=os.waitpid(-1,os.WNOHANG)
                if not got:time.sleep(.005)
            except ChildProcessError:break
        tree=base/'root';call(['unsquashfs','-q','-d',tree,IMAGE],stdout=subprocess.DEVNULL)
        common=['-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
        call(['arm-linux-gnueabihf-gcc','-std=c11','-Wall','-Wextra','-Werror',*common,'-c',SOURCE,'-o',base/'main.o'])
        call(['arm-linux-gnueabihf-gcc',*common,'-c',SHIM,'-o',base/'shim.o'])
        crt=Path('/usr/arm-linux-gnueabihf/lib')
        gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
        binary=base/'native-detach'
        call(['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
              '-Wl,-z,now,-z,relro',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',base/'main.o',base/'shim.o',
              tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        shutil.copyfile(binary,tree/'tmp/detach');(tree/'tmp/detach').chmod(0o755)
        trace=base/'network.txt'
        p=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                          'chroot',str(tree),'/qemu-arm-static','/tmp/detach','--invalid'],capture_output=True,timeout=10)
        assert p.returncode==2 and not p.stdout and not p.stderr
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
        OUT.mkdir();(OUT/binary.name).write_bytes(binary.read_bytes());(OUT/'network.txt').write_text(trace.read_text())
        report=dict(source_sha256=sha(SOURCE),binary_sha256=sha(binary),bytes=binary.stat().st_size,
                    host_checks=checks,stock_glibc_225_loaded=True,arm_invalid_cli=True,network_syscalls=0,
                    actual_device=False,credential_reads=False,cloud_requests=0)
        (OUT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
