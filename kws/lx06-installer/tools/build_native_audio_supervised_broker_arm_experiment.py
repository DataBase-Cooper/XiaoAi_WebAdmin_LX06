"""Stock-glibc2.25 ARM link/cold checks for an independent supervised broker.

Consumes a passed immutable host candidate. No installation, SDK/Factory/start,
snapshot capture or cloud. Complete supervisor integration remains separate.
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import tempfile

import build_native_audio_supervised_broker_experiment as host

ROOT=host.ROOT;BASE=host.BASE
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'


def main(candidate,name):
    candidate=candidate.resolve()
    if not candidate.is_dir() or not json.loads((candidate/'report.json').read_text()).get('passed'):raise ValueError('Use a passed host candidate')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name) or (BASE/name).exists():raise ValueError('Use a new immutable output name')
    out=BASE/name;out.mkdir();report={'passed':False,'actual_device':False,'sdk_used':False,'snapshot_capture':False,'cloud_requests':0,'host_candidate':str(candidate.relative_to(ROOT))}
    inputs=[host.SOURCE,host.OWNER,IMAGE];before={str(p.relative_to(ROOT)):host.sha(p) for p in inputs}
    try:
        for name in ['native-tts-supervised-broker.c',host.IPC.name,host.WIRE.name,host.CODEC.name]:shutil.copyfile(candidate/name,out/name)
        shutil.copyfile(Path(__file__),out/Path(__file__).name)
        with tempfile.TemporaryDirectory(prefix='nbs-arm-') as temporary:
            temp=Path(temporary);tree=temp/'root'
            assert host.sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
            host.command(['unsquashfs','-q','-d',tree,IMAGE])
            flags=['-std=gnu11','-O2','-fPIE','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation',
                   '-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-I'+str(out)]
            broker=temp/'broker.o';codec=temp/'codec.o';shim=temp/'shim.o'
            host.command(['arm-linux-gnueabihf-gcc',*flags,'-c',out/'native-tts-supervised-broker.c','-o',broker])
            host.command(['arm-linux-gnueabihf-gcc',*flags,'-c',out/host.CODEC.name,'-o',codec])
            host.command(['arm-linux-gnueabihf-gcc','-O2','-fPIE','-c',ROOT/'hooks/webd/shim225.c','-o',shim])
            crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(host.command(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o']).stdout.strip()).parent
            prefix=['-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,relro,-z,now',
                    crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o']
            suffix=[shim,tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o']
            binary=out/'native-tts-supervised-broker';codec_binary=out/'supervision-wire-arm-fixture'
            for obj,target in [(broker,binary),(codec,codec_binary)]:
                host.command(['arm-linux-gnueabihf-gcc',*prefix,obj,*suffix,'-o',target])
                symbols=host.command(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',target]).stdout
                assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
                (out/(target.name+'-dynsyms.txt')).write_text(symbols)
            shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
            (tree/'tmp').mkdir(exist_ok=True)
            for path in [binary,codec_binary]:shutil.copyfile(path,tree/'tmp'/path.name);(tree/'tmp'/path.name).chmod(0o755)
            trace=out/'codec-network.strace'
            result=host.command(['unshare','--net','strace','-f','-e','trace=network','-o',trace,'chroot',tree,
                                 '/qemu-arm-static','/tmp/'+codec_binary.name])
            report['arm_codec']=json.loads(result.stdout);assert report['arm_codec']['passed']
            assert not re.search(r'\bAF_INET6?\b',trace.read_text())
            import subprocess
            cold=subprocess.run(['unshare','--net','chroot',str(tree),'/qemu-arm-static','/tmp/'+binary.name,'--serve'],capture_output=True,timeout=10)
            assert cold.returncode==2 and not cold.stdout and not cold.stderr
            report['cold_invalid_serve_rejected']=True;report['stock_glibc_225']=True;report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        report['read_only_inputs_unchanged']=before=={str(p.relative_to(ROOT)):host.sha(p) for p in inputs}
        if not report['read_only_inputs_unchanged']:report['passed']=False
        report['input_sha256']=before
        report['files']={p.name:{'bytes':p.stat().st_size,'sha256':host.sha(p)} for p in out.iterdir() if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in {'files','input_sha256'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--candidate',type=Path,required=True);parser.add_argument('--output-name',required=True)
    args=parser.parse_args();main(args.candidate,args.output_name)
