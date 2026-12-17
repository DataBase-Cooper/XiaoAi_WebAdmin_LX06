"""Compile and exercise exact ARM call sites with the stock loader/libc/json-c."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/did-width-fix'
STOCK_SHA='2780bb24bed5cfc3216f638ad074422d753d77a4715bdc7e36bd4008d2a9d5da'
def run(*args,**kwargs):return subprocess.run([str(a) for a in args],check=True,**kwargs)
def main():
    OUT.mkdir(parents=True,exist_ok=True);sysroot=OUT/'sysroot'
    files=['lib/libc-2.25.so','lib/ld-2.25.so','lib/libdl-2.25.so','lib/libgcc_s.so.1','usr/lib/libjson-c.so.2.0.2']
    for name in files:
        p=sysroot/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(subprocess.check_output(['unsquashfs','-cat',str(ROOT/'official/root.squashfs'),name]))
    for dest,target in {'lib/libc.so.6':'libc-2.25.so','lib/ld-linux-armhf.so.3':'ld-2.25.so',
                        'lib/libdl.so.2':'libdl-2.25.so','usr/lib/libjson-c.so.2':'libjson-c.so.2.0.2'}.items():
        p=sysroot/dest
        if not p.exists():p.symlink_to(target)
    original=subprocess.check_output(['unsquashfs','-cat',str(ROOT/'official/root.squashfs'),'usr/bin/miio_helper'])
    assert hashlib.sha256(original).hexdigest()==STOCK_SHA
    assert original[0xe668:0xe680]==bytes.fromhex('f80084e2b1d8ffeb7c119fe50020a0e10600a0e125d9ffeb')
    cc='arm-linux-gnueabihf-gcc';crt=Path('/usr/arm-linux-gnueabihf/lib')
    src=ROOT/'hooks/did-width'
    for name in ('did-width-fix','fixture-api','test-arm'):
        run(cc,'-std=c11','-O2','-marm','-fPIC','-ftls-model=initial-exec','-fno-builtin','-Wall','-Wextra','-Werror',
            '-c',src/(name+'.c'),'-o',OUT/(name+'.o'))
    libc=sysroot/'lib/libc.so.6';libdl=sysroot/'lib/libdl.so.2';libjson=sysroot/'usr/lib/libjson-c.so.2'
    run(cc,'-shared','-nostdlib','-Wl,-z,defs,-z,relro,-z,now',crt/'crti.o',OUT/'did-width-fix.o',libc,libdl,'-lgcc',crt/'crtn.o','-o',OUT/'did-width-fix.so')
    run(cc,'-shared','-nostdlib','-Wl,-soname,libfixture.so',crt/'crti.o',OUT/'fixture-api.o',libjson,libc,crt/'crtn.o','-o',OUT/'libfixture.so')
    run(cc,'-nostdlib','-no-pie','-Wl,-Ttext-segment=0x400000','-Wl,--unresolved-symbols=ignore-in-shared-libs',
        crt/'crt1.o',crt/'crti.o',OUT/'test-arm.o',OUT/'libfixture.so',libjson,libc,libdl,'-lgcc',crt/'crtn.o','-o',OUT/'test-arm')
    run('arm-linux-gnueabihf-strip',OUT/'did-width-fix.so')
    symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(OUT/'did-width-fix.so')]).decode()
    import re
    assert not re.search(r'@GLIBC_2\.(2[6-9]|[3-9][0-9])',symbols)
    result=run('qemu-arm','-L',sysroot,'-E','LD_PRELOAD='+str(OUT/'did-width-fix.so'),
        '-E','LD_LIBRARY_PATH='+str(OUT)+':'+str(sysroot/'usr/lib'),OUT/'test-arm',capture_output=True,text=True)
    print(result.stdout)
    (OUT/'test-result.json').write_text(json.dumps({'pass':True,'stock_helper_sha256':STOCK_SHA,
        'fix_sha256':hashlib.sha256((OUT/'did-width-fix.so').read_bytes()).hexdigest(),
        'method':'exact ARM instruction sequence and return PCs, stock libc 2.25 and json-c, QEMU',
        'output':result.stdout,'large_did_cloud_device_tested':False},indent=2)+'\n')
if __name__=='__main__':main()
