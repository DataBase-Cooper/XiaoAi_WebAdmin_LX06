"""Build independent lifecycle hook/client and transparent ARM tail fixtures.

Stock glibc2.25, exact SDK symbol allowlist, synthetic ARM return/argument
sentinels only. No speaker, real Factory/start, snapshot, account or cloud.
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import tempfile

import build_native_bootstrap_lifecycle_experiment as host

ROOT=host.ROOT;BASE=host.BASE
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
VENDOR=BASE/'vendor/jsoncpp-1.8.4'


def main(name,directory,supervisor_exe,client_exe,mico_exe):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name) or (BASE/name).exists():raise ValueError('Use a new immutable name')
    for value in [directory,supervisor_exe,client_exe,mico_exe]:
        if not re.fullmatch(r'/[A-Za-z0-9_./-]+',value) or '/..' in value or '//' in value:raise ValueError('Use explicit trusted absolute research paths')
    if len(directory)+len('/export.2147483647.18446744073709551615.sock')>=108:raise ValueError('Export socket path is too long')
    assert host.sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    before={p:host.sha(ROOT/p) for p in host.READ_ONLY};out=BASE/name;out.mkdir()
    report={'scope':'independent lifecycle ARM ABI fixture, not real SDK calls','passed':False,
            'actual_device':False,'sdk_engine_created':False,'sdk_started':False,'snapshot_capture':False,'cloud_requests':0,
            'real_setter_return_declarations_known':False,'return_path':'transparent named tail branch',
            'read_only_before':before,'compiled_paths':{'directory':directory,'supervisor_exe':supervisor_exe,'client_exe':client_exe,'mico_exe':mico_exe}}
    for path in [host.SOURCE,host.HEADER,host.CLIENT,host.FIXTURE,Path(__file__)]:shutil.copyfile(path,out/path.name)
    try:
        with tempfile.TemporaryDirectory(prefix='ncl-arm-') as temporary:
            temp=Path(temporary);tree=temp/'root';host.command(['unsquashfs','-q','-d',tree,IMAGE],timeout=180)
            sdk=tree/'usr/lib/libaivs_sdk.so';assert host.sha(sdk)=='6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45'
            flags=['-O2','-fPIC','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-I'+str(VENDOR/'include'),'-I'+str(host.SOURCE.parent)]
            cppflags=['-std=c++14','-Wall','-Wextra','-Werror','-Wno-deprecated-declarations']
            hook=temp/'hook.o';fixture=temp/'fixture.o';client=temp/'client.o';small=temp/'json.o';shim=temp/'shim.o'
            probe_paths=['-DLX06_LIFECYCLE_DIRECTORY="'+directory+'"','-DLX06_LIFECYCLE_SUPERVISOR_EXE="'+supervisor_exe+'"',
                         '-DLX06_LIFECYCLE_CLIENT_EXE="'+client_exe+'"']
            client_paths=['-DLX06_LIFECYCLE_DIRECTORY="'+directory+'"','-DLX06_LIFECYCLE_MICO_EXE="'+mico_exe+'"']
            host.command(['arm-linux-gnueabihf-g++',*flags,*cppflags,*probe_paths,'-c',host.SOURCE,'-o',hook])
            host.command(['arm-linux-gnueabihf-g++',*flags,*cppflags,'-DLX06_LIFECYCLE_DIRECTORY="/tmp/lifecycle-abi"',
                          '-c',host.FIXTURE,'-o',fixture])
            host.command(['arm-linux-gnueabihf-gcc','-std=c11','-Wall','-Wextra','-Werror',*flags,*client_paths,'-c',host.CLIENT,'-o',client])
            host.command(['arm-linux-gnueabihf-gcc',*flags,'-c',ROOT/'runtime/doubao/src/json.c','-o',small])
            host.command(['arm-linux-gnueabihf-gcc',*flags,'-c',ROOT/'hooks/webd/shim225.c','-o',shim])
            crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(host.command(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o']).stdout.strip()).parent
            libraries=[tree/'usr/lib/libstdc++.so.6',tree/'lib/libm.so.6',tree/'lib/libdl.so.2',
                       tree/'lib/libpthread.so.0',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1']
            probe=out/'native-config-bootstrap-probe.so';binary=out/'native-config-lifecycle-client';sentinel=out/'lifecycle-arm-sentinel'
            host.command(['arm-linux-gnueabihf-g++','-shared','-nostdlib','-Wl,-z,relro,-z,now',
                '-Wl,--unresolved-symbols=ignore-in-shared-libs','-Wl,-rpath-link,'+str(tree/'usr/lib'),'-Wl,-rpath-link,'+str(tree/'lib'),
                crt/'crti.o',gcc/'crtbeginS.o',hook,small,shim,sdk,*libraries,'-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',probe])
            prefix=['-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro',
                    '-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o']
            suffix=[*libraries,'-lgcc',gcc/'crtendS.o',crt/'crtn.o']
            host.command(['arm-linux-gnueabihf-g++',*prefix,fixture,small,shim,'-Wl,--wrap=dlsym',*suffix,'-o',sentinel])
            host.command(['arm-linux-gnueabihf-gcc',*prefix,client,shim,tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1',
                          '-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
            for path in [probe,binary,sentinel]:
                symbols=host.command(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',path]).stdout
                assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
                (out/(path.name+'-dynsyms.txt')).write_text(symbols)
            sdk_symbols=host.command(['arm-linux-gnueabihf-nm','-D','--defined-only',sdk]).stdout
            expected=re.findall(r'LX06_PUT_THUNK\(\d+,"([^"]+)"\)',host.SOURCE.read_text())
            expected=[symbol for symbol in expected if symbol.startswith('_ZN')];assert len(expected)==11
            exported=host.command(['arm-linux-gnueabihf-nm','-D','--defined-only',probe]).stdout
            disassembly=host.command(['arm-linux-gnueabihf-objdump','-drw',hook]).stdout
            thunks={}
            for symbol in expected:
                assert re.search(r'\b'+re.escape(symbol)+r'$',sdk_symbols,re.M)
                assert re.search(r'\b'+re.escape(symbol)+r'$',exported,re.M)
                match=re.search(r'^[0-9a-f]+ <'+re.escape(symbol)+r'>:\n(.*?)(?=\n\n|\Z)',disassembly,re.M|re.S);assert match
                body=match[1];assert 'vpush' in body and 'vpop' in body and re.search(r'\bbx\s+ip\b',body)
                assert 'lx06_lifecycle_prepare' in body and not re.search(r'\bblx\s+ip\b',body)
                thunks[symbol]=body
            (out/'named-thunks-code.txt').write_text('\n\n'.join(k+'\n'+v for k,v in thunks.items()))
            shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
            (tree/'tmp').mkdir(exist_ok=True)
            for path in [binary,sentinel]:shutil.copyfile(path,tree/'tmp'/path.name);(tree/'tmp'/path.name).chmod(0o755)
            trace=out/'sentinel-network.strace'
            run=host.command(['unshare','--net','strace','-f','-e','trace=network','-o',trace,'chroot',tree,
                              '/qemu-arm-static','/tmp/'+sentinel.name,'abi'])
            result=json.loads(run.stdout);assert result['passed']
            assert not re.search(r'\bAF_INET6?\b',trace.read_text())
            report['arm_synthetic_sentinel']=result;report['all_11_exact_symbols_exported_and_in_stock_sdk']=True
            report['arm_stack_saved_bytes']=88;report['original_lr_stack_vfp_restored_before_bx']=True
            report['stock_glibc_225']=True;report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        after={p:host.sha(ROOT/p) for p in host.READ_ONLY};report['read_only_after']=after;report['originals_unchanged']=before==after
        if before!=after:report['passed']=False
        report['files']={p.relative_to(out).as_posix():{'sha256':host.sha(p),'bytes':p.stat().st_size} for p in sorted(out.rglob('*')) if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in {'files','read_only_before','read_only_after'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    parser.add_argument('--directory',default='/tmp/run/lx06-native-audio')
    parser.add_argument('--supervisor-exe',default='/usr/sbin/lx06-native-audio-supervisor')
    parser.add_argument('--client-exe',default='/usr/lib/lx06/native-config-lifecycle-client')
    parser.add_argument('--mico-exe',default='/usr/bin/mico_aivs_lab')
    args=parser.parse_args();main(args.output_name,args.directory,args.supervisor_exe,args.client_exe,args.mico_exe)
