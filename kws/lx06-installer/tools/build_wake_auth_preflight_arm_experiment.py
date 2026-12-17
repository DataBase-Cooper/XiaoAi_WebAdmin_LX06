"""Build isolated wake-auth scripts/helper and test stock ARM ABI offline only."""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile

import build_wake_auth_preflight_experiment as source

ROOT=source.ROOT
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'


def command(args,**kw):
    result=subprocess.run([str(arg) for arg in args],capture_output=True,text=True,**kw)
    if result.returncode:raise RuntimeError(f'{args}\n{result.stdout}{result.stderr}')
    return result.stdout


def main(args):
    assert os.geteuid()==0
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',args.output_name)
    assert source.sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    out=source.BASE/args.output_name
    generated=source.generate(out,args.runner,args.input_scripts)
    inputs=[source.HELPER,source.BLOCK,Path(source.__file__),Path(__file__),
            ROOT/'tools/test_wake_auth_preflight_experiment.py',ROOT/'hooks/xiaoai/session-owner.h',
            ROOT/'hooks/webd/shim225.c']
    before={str(path.relative_to(ROOT)):source.sha(path) for path in inputs}
    report=dict(passed=False,scope='isolated wake-auth preflight',source_sha256=before,
        generated=generated,default_enabled=False,device_access=False,accounts_accessed=False,
        sdk_executed=False,cloud_requests=0,production_changed=False,image_sha256=source.sha(IMAGE))
    try:
        snapshot=out/'source';snapshot.mkdir()
        for path in inputs:shutil.copyfile(path,snapshot/path.name)
        host=subprocess.run(['unshare','--net','python3',ROOT/'tools/test_wake_auth_preflight_experiment.py'],
            capture_output=True,text=True,timeout=90)
        (out/'host-fixtures.log').write_text(host.stdout+host.stderr)
        assert host.returncode==0
        report['host_tests']=12
        with tempfile.TemporaryDirectory(prefix='wake-auth-arm-') as temporary:
            temp=Path(temporary);tree=temp/'stock';runroot=temp/'runroot'
            command(['unsquashfs','-q','-d',tree,IMAGE],timeout=180);runroot.mkdir()
            for folder in ('lib','usr/lib'):shutil.copytree(tree/folder,runroot/folder,symlinks=True)
            for folder in ('tmp','proc','dev'):(runroot/folder).mkdir()
            os.mknod(runroot/'dev/null',0o20666,os.makedev(1,3))
            shutil.copyfile(shutil.which('qemu-arm-static'),runroot/'qemu-arm-static');(runroot/'qemu-arm-static').chmod(0o755)
            command(['arm-linux-gnueabihf-gcc','-std=c11','-Os','-fPIE','-Wall','-Wextra','-Werror',
                '-Wno-unused-function','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-c',source.HELPER,'-o',temp/'helper.o'])
            command(['arm-linux-gnueabihf-gcc','-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32',
                '-c',ROOT/'hooks/webd/shim225.c','-o',temp/'shim.o'])
            crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(command(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o']).strip()).parent
            binary=out/'wake-auth-runner'
            command(['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
                '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs','-Wl,-rpath-link,'+str(tree/'lib'),
                crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',temp/'helper.o',temp/'shim.o',tree/'lib/libc.so.6',
                tree/'lib/libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
            symbols=command(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',binary])
            assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
            dynamic=command(['arm-linux-gnueabihf-readelf','-d','-W',binary])
            assert 'libaivs' not in dynamic and 'libcurl' not in dynamic and 'libcrypto' not in dynamic
            (out/'arm-dynsyms.txt').write_text(symbols);(out/'arm-dynamic.txt').write_text(dynamic)
            shutil.copyfile(binary,runroot/'tmp/helper');(runroot/'tmp/helper').chmod(0o755)
            results=[]
            for case,arguments,expected in [('no_arguments',[],2),('unleased_check',['--check','grok_account.sh'],1),
                ('unleased_run',['--run','grok_account.sh','/tmp/no-state','/tmp/grok_account.sh'],1),
                ('invalid_route',['--check','../wrong'],1)]:
                trace=out/(case+'-network.strace')
                check=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                    'chroot',str(runroot),'/qemu-arm-static','/tmp/helper',*arguments],capture_output=True,text=True,timeout=5,
                    env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C'))
                assert check.returncode==expected and not check.stdout and not check.stderr
                assert not re.search(r'\b(?:socket|socketpair|connect|bind|listen|send\w*|recv\w*)\(',trace.read_text())
                results.append(dict(case=case,exit=expected,network_syscalls=0))
            report.update(stock_glibc_225=True,arm_refusal_checks=results,arm_binary_sha256=source.sha(binary),
                arm_binary_bytes=binary.stat().st_size,real_arm_process_lease_lifecycle_proven=False)
        assert before=={str(path.relative_to(ROOT)):source.sha(path) for path in inputs}
        assert generated['production_sha256']=={str(path.relative_to(ROOT)):source.sha(path) for path in source.PRODUCTION}
        report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-name',required=True)
    p.add_argument('--runner',required=True);p.add_argument('--input-scripts',type=Path)
    main(p.parse_args())
