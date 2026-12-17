"""Read-only readiness: synthetic failures, stock ARM ABI and real procfs.

No device, credentials, SDK snapshot, cloud, audio or active socket connection.
Only the fixture producer creates a listener; the product never creates one.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading

ROOT=Path(__file__).resolve().parents[1]
FIXED='/tmp/lx06-native-sdk-snapshot.sock'
COMM='mico_aivs_lab'
HEADER='Num       RefCount Protocol Flags    Type St Inode Path\n'
ROW='0000000000000000: 00000002 00000000 00010000 0005 01 987654321 '+FIXED+'\n'
SECRET='DO_NOT_EMIT_account_secret'
KEYS={'schema','ready','reason','errors','phase','mico_count','pid','birth','listener_inode','fd_matches','duration_ms'}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args,**kw):return subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=20,**kw)
def stat(pid=800,birth=4294967311):return f'{pid} ({COMM}) S '+' '.join(['1']*18+[str(birth)])+' 0 0\n'
def process(root,pid=800,birth=4294967311):
    p=root/str(pid);p.mkdir();(p/'comm').write_text(COMM+'\n');(p/'stat').write_text(stat(pid,birth))
    (p/'status').write_text('Name:\t'+COMM+'\nUid:\t0\t0\t0\t0\n')
    (p/'fd').mkdir();(p/'fd/3').symlink_to('socket:[987654321]');return p

def check(args,rc,reason):
    p=run(args);assert p.returncode==rc,(p.returncode,p.stdout,p.stderr,rc,reason)
    assert not p.stderr and SECRET not in p.stdout and FIXED not in p.stdout
    data=json.loads(p.stdout);assert set(data)==KEYS and data['schema']==1 and type(data['ready']) is bool
    assert all(type(v) is int and v>=0 for k,v in data.items() if k!='ready')
    assert data['ready']==(rc==0) and data['reason']==reason,data
    return data

def cases(prefix,base,arm=False):
    results=[]
    for name in ['ready','zero-birth','expected','missing-mico','multiple-mico','bad-stat','bad-uid','not-root-owner',
                 'expected-pid','expected-birth','missing-socket','regular-socket','symlink-socket','unsafe-socket',
                 'nonroot-socket','missing-listener','duplicate-listener','wrong-type','wrong-state','wrong-flags',
                 'zero-inode','bad-unix-header','overflow-inode','bad-unix-row','missing-fd-owner','bad-fd',
                 'missing-fd-dir','long-fd-link','changed-identity','changed-socket','changed-listener','changed-fd',
                 'dead-mico','wrong-stat-name','bad-comm-read','bad-status','partial-unix-row','unrelated-process']:
        root=base/'proc';root.mkdir();(root/'net').mkdir();(root/'net/unix').write_text(HEADER+ROW)
        p=process(root);path=base/FIXED.lstrip('/') if arm else base/'listener.sock';path.parent.mkdir(parents=True,exist_ok=True)
        sock=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);sock.bind(str(path));sock.listen(1);os.chmod(path,0o700)
        args=prefix+([] if arm else ['--proc-root',root,'--socket-file',path]);rc=0;reason=0;thread=None
        try:
            if name=='zero-birth':(p/'stat').write_text(stat(birth=0))
            elif name=='expected':args+=['--expect-pid','800','--expect-birth','4294967311']
            elif name=='missing-mico':(p/'comm').write_text(SECRET+'\n');rc=1;reason=1
            elif name=='multiple-mico':process(root,801);rc=2;reason=2
            elif name=='bad-stat':(p/'stat').write_text(SECRET);rc=2;reason=3
            elif name=='bad-uid':(p/'status').write_text('Uid:\t0\t0\t1\t0\n');rc=2;reason=3
            elif name=='not-root-owner':os.chown(p,1,1);rc=2;reason=3
            elif name=='expected-pid':args+=['--expect-pid','801','--expect-birth','4294967311'];rc=2;reason=5
            elif name=='expected-birth':args+=['--expect-pid','800','--expect-birth','4294967312'];rc=2;reason=5
            elif name=='missing-socket':path.unlink();rc=1;reason=6
            elif name=='regular-socket':path.unlink();path.write_text(SECRET);rc=2;reason=7
            elif name=='symlink-socket':path.unlink();path.symlink_to('/tmp/'+SECRET);rc=2;reason=7
            elif name=='unsafe-socket':os.chmod(path,0o777);rc=2;reason=7
            elif name=='nonroot-socket':os.chown(path,1,1);rc=2;reason=7
            elif name=='missing-listener':(root/'net/unix').write_text(HEADER);rc=1;reason=9
            elif name=='duplicate-listener':(root/'net/unix').write_text(HEADER+ROW*2);rc=2;reason=10
            elif name in ['wrong-type','wrong-state','wrong-flags','zero-inode']:
                old,new={'wrong-type':('0005 01','0001 01'),'wrong-state':('0005 01','0005 03'),'wrong-flags':('00010000','00000000'),'zero-inode':('987654321','0')}[name]
                (root/'net/unix').write_text(HEADER+ROW.replace(old,new));rc=2;reason=11
            elif name=='bad-unix-header':(root/'net/unix').write_text(SECRET+'\n'+ROW);rc=2;reason=8
            elif name=='overflow-inode':(root/'net/unix').write_text(HEADER+ROW.replace('987654321','18446744073709551616'));rc=2;reason=8
            elif name=='bad-unix-row':(root/'net/unix').write_text(HEADER+SECRET+'\n');rc=2;reason=8
            elif name=='missing-fd-owner':(p/'fd/3').unlink();rc=1;reason=13
            elif name=='bad-fd':(p/'fd/3').unlink();(p/'fd/3').write_text(SECRET);rc=2;reason=12
            elif name=='missing-fd-dir':shutil.rmtree(p/'fd');rc=2;reason=12
            elif name=='long-fd-link':(p/'fd/3').unlink();(p/'fd/3').symlink_to('/tmp/'+SECRET*8);rc=2;reason=12
            elif name.startswith('changed-'):
                net=root/'net/unix';net.unlink();os.mkfifo(net)
                # Replace the pathname while the first reader holds the FIFO.
                # That FD gets the old row; the next open sees the new file.
                def writer():
                    with net.open('w') as f:
                        net.unlink();net.write_text(HEADER+ROW.replace('987654321','987654322') if name=='changed-listener' else HEADER+ROW)
                        if name=='changed-identity':(p/'stat').write_text(stat(birth=4294967312))
                        elif name=='changed-socket':os.chmod(path,0o600)
                        elif name=='changed-fd':(p/'fd/3').unlink()
                        f.write(HEADER+ROW)
                thread=threading.Thread(target=writer,daemon=True);thread.start();rc=2
                reason={'changed-identity':14,'changed-socket':16-1,'changed-listener':16,'changed-fd':13}[name]
                if name=='changed-fd':rc=1 # Mutation precedes the first FD scan.
            elif name=='dead-mico':(p/'stat').write_text(stat().replace(') S ',') Z '));rc=2;reason=3
            elif name=='wrong-stat-name':(p/'stat').write_text(stat().replace(COMM,SECRET));rc=2;reason=3
            elif name=='bad-comm-read':(p/'comm').unlink();rc=2;reason=3
            elif name=='bad-status':(p/'status').write_text('Uid: 0 0 0 '+SECRET+'\n');rc=2;reason=3
            elif name=='partial-unix-row':(root/'net/unix').write_text(HEADER+ROW.rstrip('\n'));rc=2;reason=8
            elif name=='unrelated-process':
                q=root/'801';q.mkdir();(q/'comm').write_text(SECRET+'\n')
            data=check(args,rc,reason)
            if rc==0:assert data['phase']==6 and data['mico_count']==1 and data['pid']==800 and data['listener_inode']==987654321 and data['fd_matches']==1
            if thread:thread.join(1);assert not thread.is_alive()
            assert not select.select([sock],[],[],0)[0],'product connected to snapshot listener'
            results.append(dict(case=name,passed=True))
        finally:
            sock.close()
            if path.is_symlink() or path.exists():path.unlink()
            shutil.rmtree(root)
    for extra in [['--expect-pid','800'],['--expect-birth','1'],['--expect-pid','0','--expect-birth','1'],
                  ['--expect-pid','800','--expect-birth','18446744073709551616'],['--expect-pid','800','--expect-birth','-1'],
                  ['--expect-pid','800','--expect-birth','1','--expect-birth','2'],['--snapshot'],['--socket','/tmp/'+SECRET]]:
        p=run(prefix+extra);assert p.returncode==64 and not p.stdout and not p.stderr
    results.append(dict(case='strict-argument-validation',passed=True));return results

def actual(args):
    # Executed under private mount/net namespaces. The /tmp mount and AF_UNIX
    # namespace are separate from all existing host paths/listeners.
    p=run(['mount','--make-rprivate','/']);assert p.returncode==0,p.stderr
    p=run(['mount','-t','tmpfs','-o','mode=1777,size=8m','tmpfs','/tmp']);assert p.returncode==0,p.stderr
    libc=ctypes.CDLL(None);assert libc.prctl(15,COMM.encode(),0,0,0)==0
    sock=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);sock.bind(FIXED);sock.listen(1);os.chmod(FIXED,0o700)
    expected_pid=os.getpid();birth=Path('/proc/self/stat').read_text().split(') ',1)[1].split()[19]
    results=[]
    for label,prefix in [('host',[args.host]),('stock_arm',['qemu-arm-static','-L',args.sysroot,args.arm])]:
        # Process exits in unrelated host work are legitimate fail-closed races.
        # Retry only complete numerical errors, never suppress a false ready.
        attempts=[]
        for attempt in range(10):
            trace=Path('/tmp/ready-'+label+'.trace')
            p=run(['strace','-f','-qq','-o',trace,'-e','trace=process,network',*prefix,'--expect-pid',str(expected_pid),'--expect-birth',birth])
            assert not p.stderr and SECRET not in p.stdout,(p.returncode,p.stderr,p.stdout)
            data=json.loads(p.stdout);attempts.append(dict(exit=p.returncode,reason=data['reason']))
            if p.returncode==0:break
        assert p.returncode==0 and data['ready'] and data['pid']==expected_pid and data['birth']==int(birth),(label,attempts,data)
        text=trace.read_text();forbidden=re.findall(r'\b(?:clone3?|fork|vfork|socket|connect|accept4?|send\w*|recv\w*|kill|tgkill)\(',text)
        # QEMU itself may create one helper thread, so syscall non-creation is
        # asserted on native product. ARM's static import gate independently
        # proves it has no thread/process/network entry points.
        if label=='host':assert not forbidden,forbidden
        assert not select.select([sock],[],[],0)[0]
        results.append(dict(target=label,passed=True,attempts=attempts,ready=data,native_product_no_process_network_syscalls=label=='host',qemu_wrapper_forbidden_calls=len(forbidden)))
    sock.close();print(json.dumps(results))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output-name');ap.add_argument('--actual',action='store_true');ap.add_argument('--host');ap.add_argument('--arm');ap.add_argument('--sysroot');args=ap.parse_args()
    if args.actual:return actual(args)
    out=ROOT/'build'/args.output_name;out.mkdir(exist_ok=False)
    report=dict(passed=False,device_access=False,cloud_requests=False,snapshot_content_read=False,actual_audio=False,results={});binaries={}
    def save():(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    for label,options in [('host_fixture',['--fixture','--sanitize']),('host',[]),('arm_fixture',['--arm','--fixture']),('arm',['--arm'])]:
        dest=ROOT/'build'/(args.output_name+'-'+label)
        p=run(['python3',ROOT/'tools/build_native_snapshot_ready.py','--output',dest,*options]);assert p.returncode==0,p.stderr
        binaries[label]=dest/'native-snapshot-ready'
    with tempfile.TemporaryDirectory(prefix='native-ready-') as temp:
        td=Path(temp);base=td/'host';base.mkdir();report['results']['sanitized_host']=cases([str(binaries['host_fixture'])],base);save()
        tree=td/'stock';p=run(['unsquashfs','-no-progress','-d',tree,ROOT/'build/releases/LX06Installer-V20261031.1-rc23/official-ssh/root.squashfs']);assert p.returncode==0,p.stderr
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        shutil.copyfile(binaries['arm_fixture'],tree/'tmp/native-snapshot-ready');(tree/'tmp/native-snapshot-ready').chmod(0o755)
        if (tree/'proc').exists():shutil.rmtree(tree/'proc')
        report['results']['stock_arm']=cases(['chroot',tree,'/qemu-arm-static','/tmp/native-snapshot-ready'],tree,True);save()
        shutil.copyfile(binaries['arm'],tree/'tmp/native-snapshot-ready');(tree/'tmp/native-snapshot-ready').chmod(0o755)
        for extra in [['--proc-root','/tmp'],['--socket-file','/tmp/'+SECRET]]:
            p=run(['chroot',tree,'/qemu-arm-static','/tmp/native-snapshot-ready',*extra]);assert p.returncode==64 and not p.stdout and not p.stderr
        # Keep only unchanged stock loader/runtime bytes visible across the
        # child's private /tmp; never copy /dev or other special rootfs nodes.
        actual_root=out/'stock-runtime';(actual_root/'lib').mkdir(parents=True)
        for name in ['ld-2.25.so','libc-2.25.so','libgcc_s.so.1']:
            shutil.copyfile(tree/'lib'/name,actual_root/'lib'/name)
        (actual_root/'lib/ld-linux-armhf.so.3').symlink_to('ld-2.25.so')
        (actual_root/'lib/libc.so.6').symlink_to('libc-2.25.so')
        try:
            p=run(['unshare','--mount','--net',sys.executable,Path(__file__).resolve(),'--actual','--host',binaries['host'],'--arm',binaries['arm'],'--sysroot',actual_root]);assert p.returncode==0,(p.stdout,p.stderr)
            report['results']['actual_proc']=json.loads(p.stdout);save()
        finally:shutil.rmtree(actual_root)
    report['binaries']={label:dict(path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size,manifest_sha256=sha(p.parent/'manifest.json')) for label,p in binaries.items()}
    report['sources']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'tools/native_snapshot_ready.c',ROOT/'tools/build_native_snapshot_ready.py']}
    report['passed']=True;save();print(json.dumps(dict(passed=True,sanitized_host=len(report['results']['sanitized_host']),stock_arm=len(report['results']['stock_arm'])+2,actual_proc=len(report['results']['actual_proc']),binaries=report['binaries'],report_sha256=sha(out/'report.json'))))

if __name__=='__main__':main()
