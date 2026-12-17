"""Independent public SHA256 header/stock libcrypto ARM ABI evidence.

No supervisor edits, SDK calls, speaker, account or network request. The host's
published OpenSSL 3 header is used only for its legacy SHA256_CTX and three
published C declarations; actual calls link to the fixed stock OpenSSL 1.0 ELF.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/rc24-native-tts-offline'
FIXTURE=ROOT/'tools/fixtures/native-sha256-header-fixture.c'
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args,check=True):
    result=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=180)
    if check and result.returncode:raise RuntimeError(f'{args}: {result.stderr}')
    return result


def main(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name) or (BASE/name).exists():raise ValueError('Use a new immutable output name')
    out=BASE/name;out.mkdir();shutil.copyfile(FIXTURE,out/FIXTURE.name);shutil.copyfile(Path(__file__),out/Path(__file__).name)
    report={'passed':False,'actual_device':False,'sdk_used':False,'cloud_requests':0}
    try:
        with tempfile.TemporaryDirectory(prefix='sha-arm-') as temporary:
            temp=Path(temporary);tree=temp/'root'
            assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
            run(['unsquashfs','-q','-d',tree,IMAGE])
            default=run(['arm-linux-gnueabihf-gcc','-std=c11','-c',FIXTURE,'-o',temp/'default.o'],False)
            (out/'default-header-search.txt').write_text(default.stderr)
            report['default_cross_header_search_compiles']=default.returncode==0
            assert default.returncode==0,'Published OpenSSL cross header is unavailable in the default search path'
            flags=['-std=c11','-Wall','-Wextra','-Werror','-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
            deps=run(['arm-linux-gnueabihf-gcc',*flags,'-M',FIXTURE]).stdout
            (out/'header-dependencies.txt').write_text(deps)
            headers=[Path(x) for x in re.findall(r'/[^\s\\]+',deps) if '/openssl/' in x]
            assert Path('/usr/include/openssl/sha.h') in headers
            report['public_openssl_headers']={str(x):{'bytes':x.stat().st_size,'sha256':sha(x)} for x in headers}
            obj=temp/'fixture.o';run(['arm-linux-gnueabihf-gcc',*flags,'-c',FIXTURE,'-o',obj])
            crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(run(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o']).stdout.strip()).parent
            crypto=tree/'usr/lib/libcrypto.so.1.0.0';binary=out/'sha256-stock-arm-probe'
            run(['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
                 '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',
                 '-Wl,-rpath-link,'+str(tree/'lib'),'-Wl,-rpath-link,'+str(tree/'usr/lib'),
                 crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',obj,crypto,tree/'lib/libdl.so.2',
                 tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
            symbols=run(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',binary]).stdout
            (out/'probe-dynsyms.txt').write_text(symbols)
            assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
            imports=set(re.findall(r'\b(SHA256_[A-Za-z]+)(?:@|\s)',symbols));assert imports=={'SHA256_Init','SHA256_Update','SHA256_Final'}
            shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
            (tree/'tmp').mkdir(exist_ok=True);shutil.copyfile(binary,tree/'tmp'/binary.name);(tree/'tmp'/binary.name).chmod(0o755)
            trace=out/'probe-network.strace'
            checked=run(['unshare','--net','strace','-f','-e','trace=network','-o',trace,'chroot',tree,'/qemu-arm-static','/tmp/'+binary.name])
            report['arm_probe']=json.loads(checked.stdout);assert report['arm_probe']['passed']
            assert not re.search(r'\bAF_INET6?\b',trace.read_text())
            report['stock_crypto_sha256']=sha(crypto);report['stock_glibc_225']=True
            report['recommended_include_flags']=[]
            report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        report['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.iterdir() if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in {'files','public_openssl_headers'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)
