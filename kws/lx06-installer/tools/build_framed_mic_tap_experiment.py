"""Link the isolated framed microphone tap with the original native wake bridge.

Offline only. Does not operate a speaker, load official SDK or change defaults.
The unchanged LXA1/native wake code stays linked beside the account-only LXA2
publisher. Output and failed evidence directories are never overwritten.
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
BASE=ROOT/'build/rc24-question-vad-research'
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args,**kwargs):
    result=subprocess.run([str(x) for x in args],capture_output=True,**kwargs)
    if result.returncode:raise RuntimeError('offline build failed: '+result.stderr.decode(errors='replace')[:8000])
    return result

def main(candidate,name):
    assert os.geteuid()==0
    candidate=Path(candidate).resolve()
    provenance=json.loads((candidate/'generation-report.json').read_text())
    assert provenance['passed'] and provenance['production_sources_unchanged']
    for path,digest in provenance['generated'].items():assert sha(candidate/path)==digest
    assert re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}',name)
    out=BASE/name;assert not out.exists();out.mkdir()
    original=ROOT/'hooks/xiaoai/native-wake-bridge.c'
    before=sha(original)
    source=candidate/'src/hooks/xiaoai/processed-mic-tap.c'
    report=dict(passed=False,actual_device=False,cloud_request=False,official_sdk_loaded=False,
                candidate=candidate.name,timestamp_semantics='post-DNN availability, not ADC capture',
                original_native_bridge_sha256=before,tap_source_sha256=sha(source))
    try:
        with tempfile.TemporaryDirectory(prefix='lxaf-tap-link-') as temporary:
            td=Path(temporary);tree=td/'root'
            assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
            run(['unsquashfs','-q','-d',tree,IMAGE])
            flags=['-std=gnu11','-O2','-fPIC','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32',
                   '-Werror=implicit-function-declaration']
            objects=[]
            for i,path in enumerate([source,original,ROOT/'hooks/webd/shim225.c']):
                target=td/(str(i)+'.o');objects.append(target)
                run(['arm-linux-gnueabihf-gcc',*flags,'-c',path,'-o',target])
            binary=out/'processed-mic-tap-v2.so'
            run(['arm-linux-gnueabihf-gcc','-shared','-nostdlib','-Wl,-z,now,-z,relro,-z,defs',
                 *objects,tree/'lib/libc.so.6',tree/'lib/libdl.so.2',tree/'lib/libpthread.so.0',
                 tree/'lib/libgcc_s.so.1','-lgcc','-o',binary])
            run(['arm-linux-gnueabihf-strip','--strip-unneeded',binary])
            symbols=run(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',binary]).stdout.decode()
            assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
            for symbol in ['xaudio_wrapper_dnn','lx06_native_audio','lx06_native_poll']:
                assert re.search(r'\b'+symbol+r'\b',symbols)
            (out/'tap-dynsyms.txt').write_text(symbols)
            shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static')
            (tree/'qemu-arm-static').chmod(0o755)
            (tree/'tmp').mkdir(exist_ok=True);shutil.copyfile(binary,tree/'tmp/framed-tap.so')
            trace=out/'preload-network.txt'
            loaded=run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',trace,
                        'chroot',tree,'/qemu-arm-static','-E','LD_PRELOAD=/tmp/framed-tap.so',
                        '/bin/busybox','true'],env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C.UTF-8'),timeout=15)
            assert not loaded.stdout and not loaded.stderr
            assert not re.search(r'\b(?:AF_INET|AF_INET6)\b',trace.read_text())
            report.update(passed=True,binary_sha256=sha(binary),binary_bytes=binary.stat().st_size,
                          stock_glibc_225=True,loadable_shared_hook=True,offline_preload=True,
                          internet_socket_syscalls=0,producer_device_verified=False)
    finally:
        report['original_native_bridge_unchanged']=sha(original)==before
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['original_native_bridge_unchanged'];print(json.dumps(report))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',required=True);parser.add_argument('--output-name',required=True)
    args=parser.parse_args();main(args.candidate,args.output_name)
