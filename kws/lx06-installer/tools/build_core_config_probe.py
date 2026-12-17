"""Build the actual configure/number parser only, against host or stock ARM.

No audio/controller implementation is linked: function sections + GC discard
the included main.c's unused hardware/session code. The probe has no ownership
bypass and never opens a lease, SDK, account, device audio or network socket.
"""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    if p.returncode:raise RuntimeError(p.stderr[-3000:])
    return p.stdout
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--arm',action='store_true');ap.add_argument('--sanitize',action='store_true');ap.add_argument('--bad-shim-control',action='store_true');a=ap.parse_args()
    output=Path(a.output).resolve()
    if output.parent!=(ROOT/'build').resolve() or output.exists() or a.arm and a.sanitize or a.bad_shim_control and not a.arm:raise ValueError('new direct build child and valid target required')
    output.mkdir();source=ROOT/'tools/core_config_probe.c';shim=ROOT/'hooks/webd/shim225.c'
    inputs=[source,shim,Path(__file__).resolve(),ROOT/'runtime/dialogue-core/main.c',*sorted((ROOT/'runtime/dialogue-core').rglob('*.h'))]
    report=dict(passed=False,arm=a.arm,sanitized=a.sanitize,bad_shim_negative_control=a.bad_shim_control,device_access=False,audio=False,cloud_requests=False,sources={str(p.relative_to(ROOT)):sha(p) for p in inputs})
    try:
        cc='arm-linux-gnueabihf-gcc' if a.arm else 'gcc'
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-fPIE','-ffunction-sections','-fdata-sections']
        if a.arm:flags+=['-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
        if a.sanitize:flags+=['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all']
        obj=output/'probe.o';run([cc,*flags,'-c',source,'-o',obj]);objects=[obj]
        if a.arm:
            so=output/'shim.o';feature='-D_GNU_SOURCE' if a.bad_shim_control else '-D_POSIX_C_SOURCE=200809L'
            run([cc,*flags,feature,'-c',shim,'-o',so]);objects.append(so)
            symbols=run(['arm-linux-gnueabihf-readelf','-sW',so]);relocations=run(['arm-linux-gnueabihf-readelf','-rW',so])
            (output/'shim225-disassembly.txt').write_text(run(['arm-linux-gnueabihf-objdump','-dr',so]))
            safe=all(re.search(r'\bUND\s+'+s+r'\b',symbols) for s in ('strtol','strtoul'))
            safe=safe and not re.search(r'R_ARM_\S+\s+\S+\s+__isoc23_strtou?l\b',relocations)
            if safe==a.bad_shim_control:raise RuntimeError('unexpected numeric shim safety')
            report['shim_base_numeric_imports_verified']=bool(safe)
        binary=output/'core-config-probe'
        if not a.arm:run([cc,*flags,'-Wl,--gc-sections',*objects,'-pie','-o',binary])
        else:
            legacy=Path(os.environ.get('LX06_LEGACY_LIB','/mnt/c/root'));crt=Path('/usr/arm-linux-gnueabihf/lib');gcc=Path(run([cc,'-print-file-name=crtbeginS.o']).strip()).parent
            run([cc,'-nostdlib','-pie','-Wl,--gc-sections,-z,now,-z,relro,-z,max-page-size=4096','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',*objects,legacy/'sysarm-libc-2.25.so',legacy/'sysarm-libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
            symbols=run(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',binary]);(output/'dynsyms.txt').write_text(symbols)
            if re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols):raise RuntimeError('unsupported stock ABI')
            if re.search(r'\b(?:fork|clone|execve|socket|connect|snd_|pthread_create|dc_session|dc_io)\w*(?:@|\b)',symbols):raise RuntimeError('unexpected audio/session/network/process symbol')
            run(['arm-linux-gnueabihf-strip',binary])
        report.update(passed=True,sha256=sha(binary),bytes=binary.stat().st_size)
    finally:
        report['source_unchanged']=all(sha(ROOT/p)==digest for p,digest in report['sources'].items());report['passed']&=report['source_unchanged']
        (output/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='sources'}))
if __name__=='__main__':main()
