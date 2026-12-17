"""Single-process resource probe: sanitized host + production stock ARM.

Synthetic proc trees contain deliberately private-looking unknown names/paths;
no such text may appear in stdout/stderr. QEMU uses the unmodified production
binary inside the original rootfs with a synthetic /proc, no device/network.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

ROOT=Path(__file__).resolve().parents[1]
STAGE='/tmp/lx06-native-0123456789'
SECRET='DO_NOT_EMIT_customer_account_token'
MEM={'MemTotal':65536,'MemAvailable':30000,'MemFree':4000,'Cached':10000,'Buffers':2000,'SReclaimable':3000,'Slab':5000,'KernelStack':1600,'PageTables':300,'Shmem':1000}
OPERATIONS=['root','scan','directory','stat','status','maps','exe','identity','memory','limit']
REASONS=['missing','vanished','denied','format','overflow','io','zero_birth','identity_changed','other']

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,**kwargs):return subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=10,**kwargs)
def seed(root):
    root.mkdir();(root/'meminfo').write_text(''.join(f'{k}: {v} kB\n' for k,v in MEM.items()))
def stat_text(pid,birth):
    fields=['1']*19;fields[-1]=str(birth)
    return f'{pid} ({SECRET}) S '+' '.join(fields)+' 0 0\n'

def process(root,pid,name='unlisted_'+SECRET,rss=100,threads=2,birth=4294967311,path='/data/'+SECRET):
    directory=root/str(pid);directory.mkdir()
    (directory/'stat').write_text(stat_text(pid,birth))
    (directory/'status').write_text(f'Name:\t{name}\nVmRSS:\t{rss} kB\nThreads:\t{threads}\n')
    (directory/'maps').write_text(f'1000-2000 r-xp 0000 00:01 2 {path}\n')
    (directory/'exe').symlink_to(path)
    return directory

def check(prefix,root,arm=False,stage=None,rc=0):
    args=prefix+([] if arm else ['--proc-root',str(root)])+(['--stage',stage] if stage else [])
    result=run(args);assert result.returncode==rc,(args,result.returncode,result.stdout,result.stderr)
    assert not result.stderr and SECRET not in result.stdout and '/tmp/' not in result.stdout and '/data/' not in result.stdout
    data=json.loads(result.stdout)
    assert data['schema']==1
    assert list(data['groups'])==['mico','pns','nano','core','adapter','other']
    assert set(data['memory_kb'])==set(MEM)
    assert 'processes' not in data['groups']['other']
    assert list(data['failures'])==OPERATIONS
    assert all(list(counters)==REASONS for counters in data['failures'].values())
    assert all(type(n) is int and n>=0 for counters in data['failures'].values() for n in counters.values())
    assert sum(sum(counters.values()) for counters in data['failures'].values())==data['errors']+data['races']
    return data

def cases(prefix,base,arm=False):
    result=[]
    for case in range(22):
        root=base/'proc';seed(root)
        try:
            if case==0:
                for index,name in enumerate(['mico_aivs_lab','mipns-xiaomi','nano','lx06-dialogued','lx06-transport-','unlisted_'+SECRET]):process(root,800+index,name,100+index,2+index)
                data=check(prefix,root,arm);assert data['complete']
                for index,name in enumerate(data['groups']):
                    g=data['groups'][name];assert (g['count'],g['rss_kb'],g['threads'])==(1,100+index,2+index)
                    if name!='other':assert g['processes'][0]['birth']==4294967311
            elif case==1:
                p=process(root,800,'mico_aivs_lab',path=STAGE+'/root/bin/fixture')
                (p/'maps').write_text((p/'maps').read_text()*2)
                data=check(prefix,root,arm,STAGE,3);assert data['stage']==dict(requested=True,exec_processes=1,map_processes=1,map_regions=2,safe_to_cleanup=False)
            elif case==2:
                process(root,800,path=STAGE+'0/fixture')
                data=check(prefix,root,arm,STAGE);assert data['stage']['safe_to_cleanup']
            elif case==3:
                p=process(root,800);(p/'stat').write_text(SECRET)
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['stat']['format']==1 and not data['stage']['safe_to_cleanup']
            elif case==4:
                p=process(root,800);(p/'status').write_text('Name: '+SECRET+'\nThreads: '+SECRET+'\n')
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['status']['format']==1 and not data['stage']['safe_to_cleanup']
            elif case==5:
                p=process(root,800);(p/'maps').unlink()
                data=check(prefix,root,arm,STAGE,2);assert data['races']==1 and data['failures']['maps']['missing']==1 and not data['complete']
            elif case==6:
                with (root/'meminfo').open('a') as f:f.write('MemTotal: 65536 kB\n')
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['memory']['format']==1
            elif case==7:
                for pid in range(800,833):process(root,pid,'mico_aivs_lab')
                data=check(prefix,root,arm,STAGE,2);assert data['groups']['mico']['count']==33 and len(data['groups']['mico']['processes'])==32 and data['failures']['limit']['overflow']==1
            elif case==8:
                for pid in range(800,950):process(root,pid)
                process(root,2147483648)
                data=check(prefix,root,arm,STAGE);assert data['groups']['other']['count']==150 and data['groups']['other']['threads']==300 and data['groups']['other']['rss_kb']==15000
            elif case==9:
                process(root,800,path=STAGE+'/'+SECRET*60)
                data=check(prefix,root,arm,STAGE,3);assert data['stage']['map_regions']==1
            elif case==10:
                process(root,800,birth=0)
                data=check(prefix,root,arm,STAGE);assert data['complete'] and data['groups']['other']['count']==1 and data['stage']['safe_to_cleanup']
            elif case==11:
                p=process(root,800);(p/'exe').unlink()
                data=check(prefix,root,arm,STAGE);assert data['complete'] and data['stage']['safe_to_cleanup'] and data['groups']['other']['count']==1
            elif case==12:
                p=process(root,800);(p/'exe').unlink();(p/'exe').write_text(SECRET)
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['exe']['other']==1
            elif case==13:
                p=process(root,800);(p/'maps').write_text(SECRET+'\n')
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['maps']['format']==1
            elif case==14:
                p=process(root,800);(p/'status').unlink()
                data=check(prefix,root,arm,STAGE,2);assert data['races']==1 and data['failures']['status']['missing']==1
            elif case==15:
                (root/'meminfo').unlink()
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['memory']['missing']==1
            elif case==16:
                (root/'800').symlink_to('/absent/'+SECRET)
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['directory']['other']==1
            elif case==17:
                for index,name in enumerate(['early_kernel_'+SECRET,'unlisted_user_'+SECRET,'nano_httpd']):process(root,800+index,name,birth=0)
                data=check(prefix,root,arm,STAGE);assert data['complete'] and data['groups']['other']['count']==2 and data['groups']['nano']['processes'][0]['birth']==0
            elif case==18:
                process(root,800,birth=0,path=STAGE+'/still_referenced')
                data=check(prefix,root,arm,STAGE,3);assert data['complete'] and data['stage']['exec_processes']==1 and data['stage']['map_regions']==1 and not data['stage']['safe_to_cleanup']
            elif case==19:
                p=process(root,800,birth=0);(p/'maps').write_text(SECRET+'\n')
                data=check(prefix,root,arm,STAGE,2);assert data['errors']==1 and data['failures']['maps']['format']==1
            else:
                p=process(root,800,birth=0);maps=(p/'maps').read_text()
                for name in ['stat','maps']:(p/name).unlink();os.mkfifo(p/name)
                # The maps FIFO orders the second stat open after the first
                # completed. Only this fixture's producer has a helper thread;
                # both production probes remain single-threaded/no-fork.
                def writer():
                    with (p/'stat').open('w') as f:f.write(stat_text(800,0))
                    with (p/'maps').open('w') as f:f.write(maps)
                    with (p/'stat').open('w') as f:f.write(stat_text(800,1) if case==20 else SECRET)
                thread=threading.Thread(target=writer,daemon=True);thread.start()
                data=check(prefix,root,arm,STAGE,2);thread.join(1);assert not thread.is_alive()
                if case==20:assert data['races']==1 and data['failures']['identity']['identity_changed']==1
                else:assert data['errors']==1 and data['failures']['identity']['format']==1
            result.append(dict(case=case,passed=True))
        finally:shutil.rmtree(root)
    for stage in ['/tmp/lx06-native-012345678A',STAGE+'/..','/tmp/lx06-native-01234','/tmp/other-0123456789']:
        p=run(prefix+['--stage',stage]);assert p.returncode==64 and not p.stdout and not p.stderr
    result.append(dict(case='stage-argument-rejection',passed=True))
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output-name',required=True);args=ap.parse_args()
    out=ROOT/'build'/args.output_name;out.mkdir(exist_ok=False)
    report=dict(passed=False,device_access=False,cloud_requests=False,actual_audio=False,results={})
    def save():(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    save();binaries={}
    for label,options in [('host',['--fixture','--sanitize']),('arm',['--arm'])]:
        dest=ROOT/'build'/(args.output_name+'-'+label)
        p=run(['python3',ROOT/'tools/build_device_resource_probe.py','--output',dest,*options]);assert p.returncode==0,p.stderr
        binaries[label]=dest/'device-resource-probe'
    with tempfile.TemporaryDirectory(prefix='resource-probe-') as temporary:
        td=Path(temporary);host=td/'host';host.mkdir();report['results']['host']=cases([str(binaries['host'])],host)
        tree=td/'root';p=run(['unsquashfs','-no-progress','-d',tree,ROOT/'build/releases/LX06Installer-V20261031.1-rc23/official-ssh/root.squashfs']);assert p.returncode==0,p.stderr
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        shutil.copyfile(binaries['arm'],tree/'tmp/resource-probe');(tree/'tmp/resource-probe').chmod(0o755)
        if (tree/'proc').exists():shutil.rmtree(tree/'proc')
        report['results']['stock_arm']=cases(['chroot',str(tree),'/qemu-arm-static','/tmp/resource-probe'],tree,True)
        p=run(['chroot',tree,'/qemu-arm-static','/tmp/resource-probe','--proc-root','/tmp']);assert p.returncode==64 and not p.stdout and not p.stderr
    report['binaries']={label:dict(sha256=sha(p),bytes=p.stat().st_size,manifest_sha256=sha(p.parent/'manifest.json')) for label,p in binaries.items()}
    report['sources']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'tools/device_resource_probe.c',ROOT/'tools/build_device_resource_probe.py']}
    report['passed']=True;save();print(json.dumps(dict(passed=True,host_cases=len(report['results']['host']),stock_arm_cases=len(report['results']['stock_arm'])+1,binaries=report['binaries'],report_sha256=sha(out/'report.json'))))

if __name__=='__main__':main()
