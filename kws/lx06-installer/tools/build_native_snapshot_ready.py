"""Build one read-only native snapshot readiness process; no device access."""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    if p.returncode:raise RuntimeError(p.stderr[-4000:])
    return p.stdout
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--arm',action='store_true');ap.add_argument('--fixture',action='store_true');ap.add_argument('--sanitize',action='store_true');a=ap.parse_args()
    out=Path(a.output).resolve()
    if out.parent!=(ROOT/'build').resolve() or out.exists() or a.arm and a.sanitize:raise ValueError('new direct build child and valid target required')
    out.mkdir();source=ROOT/'tools/native_snapshot_ready.c';inputs=[source,Path(__file__).resolve(),ROOT/'runtime/dialogue-core/io/compat.h']
    report=dict(passed=False,arm=a.arm,fixture=a.fixture,sanitized=a.sanitize,device_access=False,cloud_requests=False,snapshot_content_read=False,product_processes=1,product_threads=1,sources={str(p.relative_to(ROOT)):sha(p) for p in inputs})
    try:
        cc='arm-linux-gnueabihf-gcc' if a.arm else 'gcc';flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-fstack-usage','-fPIE']
        if a.arm:flags+=['-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
        if a.fixture:flags+=['-DLX06_SNAPSHOT_READY_FIXTURE']
        if a.sanitize:flags+=['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all']
        obj=out/'ready.o';binary=out/'native-snapshot-ready';run([cc,*flags,'-c',source,'-o',obj])
        if not a.arm:run([cc,*flags,obj,'-pie','-o',binary])
        else:
            legacy=Path(os.environ.get('LX06_LEGACY_LIB','/mnt/c/root'));crt=Path('/usr/arm-linux-gnueabihf/lib');gcc=Path(run([cc,'-print-file-name=crtbeginS.o']).strip()).parent
            run([cc,'-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro,-z,max-page-size=4096',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',obj,legacy/'sysarm-libc-2.25.so',legacy/'sysarm-libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
            symbols=run(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',binary]);(out/'dynsyms.txt').write_text(symbols)
            if re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols):raise RuntimeError('unsupported post2.25 ABI')
            if re.search(r'\b(?:fork|vfork|clone|clone3|pthread_create|posix_spawn|execve|system|popen|socket|connect|accept|recv|send|kill|unlink|rename)@',symbols):raise RuntimeError('unexpected spawn/network/mutation import')
            report['spawn_network_mutation_imports_absent']=True;run(['arm-linux-gnueabihf-strip',binary])
        stacks=[]
        for p in out.glob('*.su'):
            for line in p.read_text().splitlines():
                fn,size,kind=line.split('\t');stacks.append(dict(function=fn,bytes=int(size),kind=kind))
        report.update(passed=True,sha256=sha(binary),bytes=binary.stat().st_size,max_stack_frame=max(x['bytes'] for x in stacks),stack=stacks)
    finally:
        report['source_unchanged']=all(sha(ROOT/p)==digest for p,digest in report['sources'].items());report['passed']&=report['source_unchanged']
        (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('sources','stack')}))
if __name__=='__main__':main()
