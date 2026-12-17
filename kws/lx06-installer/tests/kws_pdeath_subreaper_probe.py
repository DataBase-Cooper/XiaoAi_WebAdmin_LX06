import ctypes, os, signal, time
L=ctypes.CDLL(None, use_errno=True)
def prctl(option, value):
    if L.prctl(option,value,0,0,0): raise OSError(ctypes.get_errno(), 'prctl')
def stat(pid):
    s=open('/proc/%d/stat'%pid).read().rsplit(') ',1)[1].split()
    return s[0],int(s[1]),int(s[19])
def run(mode):
    r,w=os.pipe(); owner=os.fork()
    if owner==0:
        os.close(r); child=os.fork()
        if child==0:
            p=os.getppid(); prctl(1,signal.SIGKILL)
            if os.getppid()!=p: os._exit(91)
            os.write(w,('%d\n'%os.getpid()).encode()); os.close(w)
            while True: signal.pause()
        os.close(w)
        while True: signal.pause()
    os.close(w); child=int(os.read(r,40)); os.close(r)
    before=stat(child); assert before[1]==owner
    if mode=='stop':
        os.kill(owner,signal.SIGSTOP); time.sleep(.3)
        s=stat(child); assert s[0]!='Z' and s[1]==owner and s[2]==before[2]
        print('STOP: parent stopped; PDEATHSIG child remains alive; start_ticks=%d'%s[2], flush=True)
    os.kill(owner,signal.SIGKILL); os.waitpid(owner,0)
    until=time.monotonic()+3
    while time.monotonic()<until:
        s=stat(child)
        if s[0]=='Z' and s[1]==os.getpid(): break
        time.sleep(.01)
    else: raise AssertionError('child not killed and adopted: '+str(s))
    assert s[2]==before[2]
    pid,status=os.waitpid(child,0)
    assert pid==child and os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL
    assert not os.path.exists('/proc/%d'%child)
    print('%s: PDEATHSIG killed child; subreaper adopted and reaped it (identity matched)'%mode.upper(),flush=True)
prctl(36,1)
run('kill'); run('stop')
