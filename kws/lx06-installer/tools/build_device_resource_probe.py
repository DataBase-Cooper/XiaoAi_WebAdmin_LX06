"""Build a read-only single-process resource probe against stock ARM glibc2.25.

No device access or deployment. A --fixture binary can read a synthetic proc
directory; production binaries deliberately omit that option.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    if p.returncode:raise RuntimeError(p.stderr[-4000:])
    return p.stdout

def build(output,arm=False,fixture=False,sanitize=False):
    output=Path(output).resolve()
    if output.parent!=(ROOT/'build').resolve() or output.exists():raise ValueError('new direct child of build/ required')
    if arm and sanitize:raise ValueError('sanitizer runtime is host-only')
    output.mkdir();source=ROOT/'tools/device_resource_probe.c'
    report=dict(passed=False,arm=arm,fixture=fixture,sanitized=sanitize,device_access=False,cloud_requests=False,
        product_processes=1,product_threads=1,product_spawn_calls=0,sources={str(p.relative_to(ROOT)):sha(p) for p in (source,Path(__file__).resolve())})
    try:
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-fstack-usage','-fPIE']
        if arm:flags+=['-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
        if fixture:flags.append('-DLX06_RESOURCE_FIXTURE')
        if sanitize:flags+=['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all']
        cc='arm-linux-gnueabihf-gcc' if arm else 'gcc';obj=output/'probe.o';binary=output/'device-resource-probe'
        run([cc,*flags,'-c',source,'-o',obj])
        if not arm:run([cc,*flags,obj,'-pie','-o',binary])
        else:
            legacy=Path(os.environ.get('LX06_LEGACY_LIB','/mnt/c/root'));crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(run([cc,'-print-file-name=crtbeginS.o']).strip()).parent
            libs=[legacy/'sysarm-libc-2.25.so',legacy/'sysarm-libgcc_s.so.1'];report['libraries']={p.name:sha(p) for p in libs}
            run([cc,'-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro,-z,max-page-size=4096','-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',obj,*libs,'-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
            symbols=run([cc.replace('gcc','readelf'),'--dyn-syms','-W',binary]);(output/'dynsyms.txt').write_text(symbols)
            if re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols):raise RuntimeError('unsupported post2.25 ABI')
            if re.search(r'\b(?:fork|vfork|clone|clone3|pthread_create|posix_spawn|execve|system|popen)@',symbols):raise RuntimeError('unexpected child/thread/process import')
            report['spawn_thread_imports_absent']=True
            run([cc.replace('gcc','strip'),binary])
        stacks=[]
        for p in output.glob('*.su'):
            for line in p.read_text().splitlines():
                function,size,kind=line.split('\t');stacks.append(dict(function=function,bytes=int(size),kind=kind))
        report.update(bytes=binary.stat().st_size,sha256=sha(binary),max_stack_frame=max(x['bytes'] for x in stacks),stack=stacks,passed=True)
    except BaseException as error:report['failure']=str(error);raise
    finally:
        report['source_unchanged']=all(sha(ROOT/p)==h for p,h in report['sources'].items());report['passed']&=report['source_unchanged']
        (output/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('sources','libraries','stack')}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--arm',action='store_true');p.add_argument('--fixture',action='store_true');p.add_argument('--sanitize',action='store_true')
    args=p.parse_args();build(args.output,args.arm,args.fixture,args.sanitize)
