#!/usr/bin/env python3
"""Offline experiment, NOT a production admission implementation.

Run on a private tmpfs in a private mount+network namespace. The sole modified
session-run is a scratch copy: inherited fd + one-byte one-shot pipe bypass its
ordinary busy/open only. This explores lifetime, not authenticated admission.
"""
import fcntl
import os
import pathlib
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent

def check(value, message):
    if not value:
        raise AssertionError(message)

def wait_until(predicate, message, seconds=5):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(.01)
    raise AssertionError(message)

def main():
    check(os.environ.get('EXPERIMENT_NETNS') == '1', 'requires isolated mount and network namespaces')
    check(pathlib.Path('/proc/self/ns/net').readlink() != pathlib.Path('/proc/1/ns/net').readlink(), 'network namespace not private')
    with tempfile.TemporaryDirectory(prefix='lx06-fd-', dir=os.environ['TMPDIR']) as d:
        d = pathlib.Path(d)
        check(subprocess.check_output(['stat', '-f', '-c', '%T', str(d)], text=True).strip() == 'tmpfs', 'not tmpfs')
        lockpath, mem, binary = d/'owner', d/'meminfo', d/'session-run'
        mem.write_text('MemFree: 16000 kB\nMemAvailable: 32000 kB\n')
        src = (ROOT/'hooks/xiaoai/session-run.c').read_text()
        old1 = '    if(lx06_session_busy()) return 75;'
        new1 = '''    const char *test_fd=getenv("EXPERIMENT_PREHELD_FD");
    const char *test_token=getenv("EXPERIMENT_TOKEN_FD");
    if(!test_fd && lx06_session_busy()) return 75;'''
        old2 = '''    int lock=open(LX06_SESSION_FILE,O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);
    if(lock<0 || flock(lock,LOCK_EX|LOCK_NB)) return 75;'''
        new2 = '''    int lock;
    if(test_fd) {
        if(!test_token) return 75;
        int token_fd=atoi(test_token); char token;
        ssize_t got=read(token_fd,&token,1); close(token_fd);
        if(got!=1 || token!='A') return 75;
        lock=atoi(test_fd);
        struct stat a,b;
        if(lock<3 || fstat(lock,&a) || stat(LX06_SESSION_FILE,&b) ||
           !S_ISREG(a.st_mode) || a.st_dev!=b.st_dev || a.st_ino!=b.st_ino) return 75;
        if(fcntl(lock,F_SETFD,FD_CLOEXEC)) return 75;
    } else {
        lock=open(LX06_SESSION_FILE,O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);
        if(lock<0 || flock(lock,LOCK_EX|LOCK_NB)) return 75;
    }'''
        check(src.count(old1)==1 and src.count(old2)==1, 'source anchors changed')
        copy = d/'session-run.c'
        copy.write_text(src.replace(old1,new1).replace(old2,new2))
        subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror', '-I'+str(ROOT/'hooks/xiaoai'),
                        '-DLX06_SESSION_FILE="'+str(lockpath)+'"', '-DLX06_MEMINFO_FILE="'+str(mem)+'"',
                        str(copy),'-o',str(binary)], check=True)
        processes = []
        fds = set()
        child_pidfd = None
        def close(fd):
            if fd in fds:
                os.close(fd); fds.remove(fd)
        def held():
            fd = os.open(lockpath,os.O_RDWR|os.O_CREAT,0o600)
            try:
                try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError: return True
                fcntl.flock(fd,fcntl.LOCK_UN); return False
            finally: os.close(fd)
        def reserve():
            fd=os.open(lockpath,os.O_RDWR|os.O_CREAT|os.O_CLOEXEC,0o600); fds.add(fd)
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            r,w=os.pipe(); fds.update((r,w))
            return fd,r,w
        def launch(fd,r,cmd):
            env=os.environ.copy(); env.update(EXPERIMENT_PREHELD_FD=str(fd),EXPERIMENT_TOKEN_FD=str(r))
            p=subprocess.Popen([str(binary),'run','fixture',*cmd],env=env,pass_fds=(fd,r), stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            processes.append(p); return p
        def ordinary():
            return subprocess.run([str(binary),'run','other','/bin/true'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5).returncode
        def done(p,code):
            result=p.wait(timeout=5); check(result==code, f'expected exit {code}, got {result}')
        def holder_child(p):
            path=pathlib.Path('/proc')/str(p.pid)/'task'/str(p.pid)/'children'
            try:
                for child in path.read_text().split():
                    for ent in (pathlib.Path('/proc')/child/'fd').iterdir():
                        try:
                            if os.stat(ent).st_ino == os.stat(lockpath).st_ino and os.stat(ent).st_dev == os.stat(lockpath).st_dev:
                                return int(child)
                        except FileNotFoundError: pass
            except FileNotFoundError: pass
            return None
        try:
            # An unconsumed reservation and an empty token handoff release safely.
            fd,r,w=reserve(); check(ordinary()==75,'preheld reservation did not block competitor')
            close(w); p=launch(fd,r,['/bin/true']); close(r); close(fd); done(p,75)
            wait_until(lambda:not held(),'interrupted token handoff leaked lock')
            print('PASS interrupted handoff and competing start')
            # Kill the importer while it is blocked waiting for admission.
            fd,r,w=reserve(); p=launch(fd,r,['/bin/true']); close(fd); close(r)
            check(held(),'blocked importer dropped reservation')
            p.kill(); done(p,-signal.SIGKILL); close(w)
            wait_until(lambda:not held(),'killed handoff leaked lock')
            print('PASS importer death during handoff')

            fd,r,w=reserve(); os.write(w,b'A'); close(w)
            p=launch(fd,r,['/definitely-not-an-executable']); close(fd); close(r)
            done(p,127); wait_until(lambda:not held(),'failed exec leaked lock')
            check(ordinary()==0,'failed exec blocked next start')
            print('PASS failed exec and next start')

            fd,r,w=reserve(); os.write(w,b'A'); close(w)
            p=launch(fd,r,['/bin/sleep','30'])
            wait_until(lambda:holder_child(p) is not None,'exec child missing inherited lease')
            # Both attempts inherit exactly the SAME open file description: flock
            # alone would not reject the second; the one-shot pipe does.
            q=launch(fd,r,['/bin/true']); done(q,75)
            close(r); close(fd)
            check(held() and ordinary()==75,'session child not excluding a new open')
            child=holder_child(p); check(child is not None,'child lease absent')
            print('PASS duplicate admission and lock held during child life')
            p.send_signal(signal.SIGTERM); done(p,0)
            wait_until(lambda:not held(),'normal shutdown leaked lock')
            check(ordinary()==0,'normal shutdown blocks next session')
            print('PASS normal supervisor cleanup and lease release')

            # Child deliberately ignores TERM so a dead supervisor cannot be
            # mistaken for release while the inherited open description survives.
            fd,r,w=reserve(); os.write(w,b'A'); close(w)
            marker=d/'child-ready'
            code='import signal,time,pathlib,sys; signal.signal(signal.SIGTERM,signal.SIG_IGN); pathlib.Path(sys.argv[1]).touch(); time.sleep(30)'
            p=launch(fd,r,[sys.executable,'-c',code,str(marker)]); close(fd); close(r)
            wait_until(marker.exists,'child did not reach ready')
            child=holder_child(p); check(child is not None,'child lost lock before supervisor death')
            child_pidfd=os.pidfd_open(child)
            p.kill(); done(p,-signal.SIGKILL)
            check(held() and ordinary()==75,'supervisor death unlocked surviving child')
            # pidfd avoids signalling a reused numeric PID.
            signal.pidfd_send_signal(child_pidfd,signal.SIGKILL)
            os.close(child_pidfd); child_pidfd=None
            wait_until(lambda:not held(),'lease held after last child death')
            print('PASS supervisor death retains lock until last holder dies')
        finally:
            if child_pidfd is not None:
                try: signal.pidfd_send_signal(child_pidfd,signal.SIGKILL)
                except ProcessLookupError: pass
                os.close(child_pidfd)
            for fd in list(fds): close(fd)
            for p in processes:
                if p.poll() is None:
                    p.kill(); p.wait(timeout=5)
        print('PASS all preheld-session offline experiments')

if __name__ == '__main__':
    main()
