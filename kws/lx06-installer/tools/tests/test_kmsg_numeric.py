"""Synthetic Host + stock ARM/glibc2.25 checks; no device, SDK or network."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'tools/diagnostics/kmsg-numeric'
IMAGE=None
OUT=None
NAMES=['baseline_history','after_ignores_history','after_new_oom','ring_start_gap','baseline_internal_gap','epipe','malformed_header','buffer_einval','read_denied','record_limit','time_limit','sequence_reset','timestamp_reset','eintr_retry','empty_ring','duplicate_seq','backwards_time','fault_and_panic','non_event_text','future_header','overflow_seq','missing_timestamp','new_kill_no_body_time','old_kill_no_body_time','emsgsize','unexpected_eof','clock_failure','old_gap_ignored','new_gap','repeated_epipe','actual_oversize','long_header','empty_flags','userspace_oom_text','userspace_bug_text']
EXPECTED={
0:(0,{'complete':1,'records':3,'last_seq':12,'oom_invoked':1,'oom_killed':1}),
1:(0,{'complete':1,'records':1,'ignored_records':3,'oom_invoked':0,'oom_killed':0}),
2:(1,{'complete':1,'records':2,'oom_invoked':1,'oom_killed':1}),
3:(2,{'complete':0,'gap':2,'gap_events':1}),4:(2,{'complete':0,'gap':1}),
5:(2,{'complete':0,'epipe':1,'read_errors':1}),6:(2,{'complete':0,'malformed':1}),
7:(2,{'complete':0,'oversized':1,'last_errno':22}),8:(2,{'complete':0,'last_errno':13}),
9:(2,{'complete':0,'limit_reached':1,'scanned_records':1}),10:(2,{'complete':0,'limit_reached':1}),
11:(2,{'complete':0,'sequence_reset':1}),12:(2,{'complete':0,'timestamp_reset':1}),
13:(0,{'complete':1,'interrupted_reads':1,'read_errors':0,'last_errno':0,'records':1}),
14:(2,{'complete':0,'empty_source':1}),15:(2,{'complete':0,'nonmonotonic':1}),
16:(2,{'complete':0,'nonmonotonic':1}),17:(1,{'complete':1,'kernel_fault':1,'panic':1}),
18:(0,{'complete':1,'oom_invoked':0,'oom_killed':0}),19:(0,{'complete':1}),
20:(2,{'complete':0,'malformed':1}),21:(2,{'complete':0,'malformed':1}),
22:(1,{'complete':1,'oom_killed':1,'monotonic_min_us':130}),
23:(0,{'complete':1,'oom_killed':0,'records':0,'ignored_records':2}),
24:(2,{'complete':0,'oversized':1,'last_errno':90}),25:(2,{'complete':0,'read_errors':1}),
26:(2,{'complete':0,'clock_error':1}),27:(0,{'complete':1,'gap':0,'records':1}),
28:(2,{'complete':0,'gap':1}),29:(2,{'complete':0,'epipe':4,'read_errors':4}),
30:(2,{'complete':0,'oversized':1}),31:(2,{'complete':0,'malformed':1}),32:(2,{'complete':0,'malformed':1}),
33:(0,{'complete':1,'non_kernel_records':1,'oom_killed':0}),34:(0,{'complete':1,'non_kernel_records':1,'kernel_fault':0}),
}
def run(args,check=True):
    p=subprocess.run([str(x) for x in args],capture_output=True,timeout=60)
    if check and p.returncode:raise RuntimeError('local command failed: '+str(args[0])+' '+p.stderr.decode(errors='replace')[-1000:])
    return p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decoded(p):
    assert not p.stderr,p.stderr
    d=json.loads(p.stdout)
    assert all(type(x) is int and x>=0 for x in d.values()),d
    assert d['schema']==1
    assert b'synthetic' not in p.stdout and b'fixture' not in p.stdout
    return d
def exercise(command,cli):
    results={}
    for i,name in enumerate(NAMES):
        p=run([*command,str(i)],check=False);d=decoded(p);code,fields=EXPECTED[i]
        assert p.returncode==code,(name,p.returncode,code,d)
        for k,v in fields.items():assert d[k]==v,(name,k,d[k],v)
        results[name]={'exit':p.returncode,'numeric':d}
    cli_cases=[
      (['0','--baseline'],0,{'complete':1,'last_seq':12}),
      (['0','--after-seq','12','--after-monotonic-us','120'],0,{'complete':1,'records':0}),
      (['1','--baseline'],2,{'complete':0,'source_opened':0,'last_errno':13}),
      (['2','--baseline'],2,{'complete':0,'epipe':1}),
      (['0','--after-seq','18446744073709551616'],2,{'argument_error':1,'source_opened':0}),
      (['0','--baseline','--after-seq','1'],2,{'argument_error':1}),
      (['0','--baseline','--after-monotonic-us','1'],2,{'argument_error':1}),
      (['0','--baseline','--max-ms','501'],2,{'argument_error':1}),
      (['0','--baseline','--max-records','0'],2,{'argument_error':1}),
      (['0','--baseline','--source','/proc/kmsg'],2,{'argument_error':1,'source_opened':0}),
    ]
    for i,(args,code,fields) in enumerate(cli_cases):
        p=run([*cli,*args],check=False);d=decoded(p);assert p.returncode==code,(i,p.returncode,d)
        for k,v in fields.items():assert d[k]==v,(i,k,d[k],v)
        results['cli_'+str(i)]={'exit':p.returncode,'numeric':d}
    return results
def main():
    global IMAGE,OUT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock-image',required=True,type=Path,help='Explicit local LX06 stock-compatible root.squashfs with ARM glibc2.25; never fetched.')
    parser.add_argument('--output',type=Path,default=ROOT/'build/kmsg-numeric-diagnostics',help='Only generated evidence and binaries are written here.')
    args=parser.parse_args()
    IMAGE=args.stock_image.resolve(strict=True);OUT=args.output.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    origin=json.loads((HERE/'source-origin.json').read_text())
    for name,entry in origin['copied_files'].items():
        p=HERE/name
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
    unchanged=[HERE/name for name in origin['copied_files']]+[Path(__file__),ROOT/'hooks/webd/shim225.c']
    before={str(p.relative_to(ROOT)):sha(p) for p in unchanged}
    report={'passed':False,'device_access':False,'cloud_requests':0,'sdk_loaded':False,'synthetic_only':True}
    common=['-std=gnu11','-O2','-Wall','-Wextra','-Werror','-I'+str(HERE/'src')]
    wrap=['-Wl,--wrap='+s for s in ['open','read','close','clock_gettime']]
    with tempfile.TemporaryDirectory(prefix='kmsg-num-') as temporary:
        td=Path(temporary)
        source=HERE/'src/kmsg-numeric.c'
        run(['gcc',*common,source,'-o',OUT/'kmsg-numeric-host'])
        run(['gcc',*common,'-DKN_NO_MAIN','-c',source,'-o',td/'host-core.o'])
        run(['gcc',*common,'-Dmain=kn_cli_main','-c',source,'-o',td/'host-cli.o'])
        run(['gcc',*common,HERE/'fixture.c',td/'host-core.o','-o',OUT/'fixture-host'])
        run(['gcc',*common,HERE/'cli-fixture.c',td/'host-cli.o',*wrap,'-o',OUT/'cli-fixture-host'])
        report['host']=exercise([OUT/'fixture-host'],[OUT/'cli-fixture-host'])
        tree=td/'root';run(['unsquashfs','-q','-d',tree,IMAGE])
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True)
        flags=[*common,'-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
        for name,extra,src in [('main',[],source),('core',['-DKN_NO_MAIN'],source),('cli',['-Dmain=kn_cli_main'],source),('fixture',[],HERE/'fixture.c'),('cli-fixture',[],HERE/'cli-fixture.c')]:
            run(['arm-linux-gnueabihf-gcc',*flags,*extra,'-c',src,'-o',td/(name+'.o')])
        run(['arm-linux-gnueabihf-gcc','-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-c',ROOT/'hooks/webd/shim225.c','-o',td/'shim.o'])
        crt=Path('/usr/arm-linux-gnueabihf/lib');gcc=Path(run(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o']).stdout.decode().strip()).parent
        prefix=['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o']
        suffix=[td/'shim.o',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o']
        for name,parts,extra in [('kmsg-numeric-arm',[td/'main.o'],[]),('fixture-arm',[td/'core.o',td/'fixture.o'],[]),('cli-fixture-arm',[td/'cli.o',td/'cli-fixture.o'],wrap)]:
            run([*prefix,*parts,*extra,*suffix,'-o',OUT/name])
            symbols=run(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',OUT/name]).stdout.decode()
            assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
            (OUT/(name+'-dynsyms.txt')).write_text(symbols)
            shutil.copyfile(OUT/name,tree/'tmp'/name);(tree/'tmp'/name).chmod(0o755)
        report['stock_arm']=exercise(['chroot',tree,'/qemu-arm-static','/tmp/fixture-arm'],['chroot',tree,'/qemu-arm-static','/tmp/cli-fixture-arm'])
        # Real ARM entry point, stock loader/libc; isolated chroot has no kmsg.
        p=run(['chroot',tree,'/qemu-arm-static','/tmp/kmsg-numeric-arm','--baseline'],check=False)
        d=decoded(p);assert p.returncode==2 and d['source_opened']==0 and d['last_errno']==2
        report['stock_arm_real_entry_no_device']={'exit':p.returncode,'numeric':d}
        report['stock_glibc_225']=True
        trace=OUT/'network-syscalls.txt'
        run(['strace','-f','-qq','-e','trace=network','-o',trace,OUT/'fixture-host','1'])
        assert not re.search(r'\b(?:socket|socketpair|connect|bind|listen|accept|sendto|recvfrom|sendmsg|recvmsg)\(',trace.read_text())
        arm_trace=OUT/'arm-network-syscalls.txt'
        run(['strace','-f','-qq','-e','trace=network','-o',arm_trace,'chroot',tree,'/qemu-arm-static','/tmp/fixture-arm','1'])
        assert not re.search(r'\b(?:socket|socketpair|connect|bind|listen|accept|sendto|recvfrom|sendmsg|recvmsg)\(',arm_trace.read_text())
        report['network_syscalls']=0
    report['source_before']=before;report['source_after']={str(p.relative_to(ROOT)):sha(p) for p in unchanged}
    report['source_inputs_unchanged']=report['source_before']==report['source_after']
    assert report['source_inputs_unchanged']
    report['reference_arm_binary_matches']=sha(OUT/'kmsg-numeric-arm')==origin['original_arm_sha256']
    report['stock_image_sha256']=sha(IMAGE)
    report['passed']=True
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    artifacts=[HERE/'src/kmsg-numeric.c',HERE/'src/kmsg-numeric.h',HERE/'fixture.c',HERE/'cli-fixture.c',Path(__file__),ROOT/'docs/kmsg-numeric-diagnostics.md',HERE/'source-origin.json',OUT/'kmsg-numeric-arm',OUT/'report.json']
    manifest={'schema':'lx06-kmsg-numeric-local-build-v1','files':{str(p.relative_to(ROOT)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in artifacts}}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'passed':True,'host_cases':len(report['host']),'stock_arm_cases':len(report['stock_arm']),'network_syscalls':0,'source_inputs_unchanged':True}))
if __name__=='__main__':main()
