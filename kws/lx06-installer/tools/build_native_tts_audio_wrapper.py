"""Build an immutable ARM/stock-glibc wrapper experiment, without a device.

Only unavailable/invalid-argument paths run under qemu in an empty network
namespace. Protocol/process fixtures run with synthetic host executables.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/rc24-native-tts-offline/audio-wrapper-candidate-attempt1'
SOURCE=ROOT/'runtime/model-adapter/experiments/native-tts-audio-wrapper.c'
HEADER=SOURCE.with_name('native-tts-ipc.h')
SHIM=ROOT/'hooks/webd/shim225.c'
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(args,**kwargs):return subprocess.run([str(x) for x in args],check=True,**kwargs)


def main():
    assert not OUT.exists(),'preserve prior evidence'
    assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    fixture=call(['python3',ROOT/'tools/test_native_tts_audio_wrapper.py'],capture_output=True,text=True)
    tests=json.loads(fixture.stdout);assert tests['passed'] and tests['cases']==28
    with tempfile.TemporaryDirectory(prefix='lx06-native-wrapper-build-') as temporary:
        base=Path(temporary);tree=base/'root'
        call(['unsquashfs','-q','-d',tree,IMAGE],stdout=subprocess.DEVNULL)
        common=['-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
        call(['arm-linux-gnueabihf-gcc','-std=c11','-Wall','-Wextra','-Werror',*common,
              '-c',SOURCE,'-o',base/'wrapper.o'])
        call(['arm-linux-gnueabihf-gcc',*common,'-c',SHIM,'-o',base/'shim.o'])
        crt=Path('/usr/arm-linux-gnueabihf/lib')
        gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
        binary=base/'native-tts-audio-wrapper'
        call(['arm-linux-gnueabihf-gcc','-nostdlib','-pie',
              '-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro',
              crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',base/'wrapper.o',base/'shim.o',
              tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',
              gcc/'crtendS.o',crt/'crtn.o','-o',binary])
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static')
        (tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True)
        shutil.copyfile(binary,tree/'tmp/wrapper');(tree/'tmp/wrapper').chmod(0o755)
        arm=[]
        traces=[]
        for index,(argument,code) in enumerate([('--invalid',2),('--synthesize',75),('--stream-synthesize',75)]):
            trace=base/f'network-{index}.txt'
            result=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                                   'chroot',str(tree),'/qemu-arm-static','/tmp/wrapper',argument],
                                  capture_output=True,timeout=10,env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C.UTF-8'))
            assert result.returncode==code and not result.stdout
            assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
            arm.append(dict(argument=argument,exit_code=code,stdout_bytes=0,network_syscalls=0))
            traces.append(trace.read_text())
        OUT.mkdir()
        (OUT/binary.name).write_bytes(binary.read_bytes())
        (OUT/'dynsyms.txt').write_text(symbols)
        (OUT/'host-fixtures.json').write_text(json.dumps(tests,indent=2)+'\n')
        for index,trace in enumerate(traces):(OUT/f'arm-network-{index}.txt').write_text(trace)
        report=dict(source=str(SOURCE.relative_to(ROOT)),source_sha256=sha(SOURCE),
                    ipc_header_sha256=sha(HEADER),shim_sha256=sha(SHIM),image_sha256=sha(IMAGE),
                    binary_sha256=sha(binary),bytes=binary.stat().st_size,stock_glibc_225=True,
                    qemu_loaded=True,host_fixture_cases=tests['cases'],arm_checks=arm,
                    actual_device=False,actual_sdk=False,credential_reads=False,provider_requests=0,
                    actual_pcm_acceptance=False)
        (OUT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))


if __name__=='__main__':main()
