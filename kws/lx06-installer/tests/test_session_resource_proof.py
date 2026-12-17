"""Original session-run emits only after real descendant reap and lease close.

All processes and the session path belong to this fresh local namespace. No
speaker, account, external model, audio or runtime registration is involved.
"""
import ctypes as C
import array,fcntl,hashlib,json,os,shlex,shutil,signal,socket,struct,subprocess,sys,tempfile,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOOK=ROOT/'hooks/xiaoai'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Record(C.Structure):
    _fields_=[('magic',C.c_uint32),('supervisor',C.c_uint32),('group',C.c_uint32),('reserved',C.c_uint32),('supervisor_ticks',C.c_uint64),('group_ticks',C.c_uint64)]

class SessionResourceProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.environ.get('LX06_RESOURCE_INSIDE')=='1','run as a script in its private namespace'
        cls.temp=tempfile.TemporaryDirectory(prefix='session-resource-',dir='/var/tmp');cls.work=Path(cls.temp.name)
        cls.owner=cls.work/'owner';cls.memory=cls.work/'memory';cls.memory.write_text('MemFree: 16384 kB\nMemAvailable: 65536 kB\n')
        output=os.environ.get('LX06_SESSION_PROOF_REPORT');cls.evidence=Path(output)/('consumer-'+str(time.time_ns())) if output else cls.work/'evidence';cls.evidence.mkdir(parents=True)
        cls.commands=[];cls.units=[]
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation','-fstack-usage','-I'+str(HOOK),'-DLX06_SESSION_FILE="'+str(cls.owner)+'"','-DLX06_MEMINFO_FILE="'+str(cls.memory)+'"']
        cls.instrument=['-O1','-g','-fsanitize=undefined','-fno-sanitize-recover=all'] if os.environ.get('LX06_SESSION_RESOURCE_SANITIZE')=='1' else []
        flags+=cls.instrument
        sources=[('session-run',HOOK/'session-run.c',[]),('reader',HOOK/'session-resource-proof.c',['-fPIC']),('business',ROOT/'tests/session-resource-business-fixture.c',[])]
        for name,source,extra in sources:
            obj=cls.work/(name+'.o');dep=obj.with_suffix('.d');cls.command(['gcc',*flags,*extra,'-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)],name+'-compile')
            rows=[]
            for token in shlex.split(dep.read_text().replace('\\\n',' ').partition(':')[2]):
                p=Path(token).resolve();digest=sha(p);dest=cls.evidence/'inputs'/digest;dest.parent.mkdir(exist_ok=True)
                if not dest.exists():shutil.copyfile(p,dest)
                rows.append(dict(path=str(p),sha256=digest,snapshot='inputs/'+digest))
            cls.units.append(dict(name=name,source=str(source),source_sha256=sha(source),object_sha256=sha(obj),dependencies=rows))
            shutil.copyfile(obj,cls.evidence/obj.name);shutil.copyfile(dep,cls.evidence/dep.name)
        cls.runner=cls.work/'session-run';cls.business=cls.work/'business';cls.library=cls.work/'reader.so'
        cls.command(['gcc',*cls.instrument,cls.work/'session-run.o','-o',cls.runner],'session-run-link')
        cls.command(['gcc',*cls.instrument,'-shared','-Wl,-z,defs',cls.work/'reader.o','-o',cls.library],'reader-link')
        cls.command(['gcc',*cls.instrument,cls.work/'business.o','-o',cls.business],'business-link')
        for p in (cls.runner,cls.business,cls.library):shutil.copyfile(p,cls.evidence/p.name)
        (cls.evidence/'translation-units.json').write_text(json.dumps(cls.units,indent=2)+'\n')
        cls.lib=C.CDLL(str(cls.library));cls.lib.lx06_session_resource_channel.argtypes=[C.POINTER(C.c_int)]
        cls.lib.lx06_session_resource_open.argtypes=[C.c_int,C.c_int,C.c_char_p];cls.lib.lx06_session_resource_open.restype=C.c_void_p
        cls.lib.lx06_session_resource_poll.argtypes=[C.c_void_p];cls.lib.lx06_session_resource_identity.argtypes=[C.c_void_p,C.POINTER(Record)]
        cls.lib.lx06_session_resource_free.argtypes=[C.c_void_p]
        cls.addClassCleanup(cls.temp.cleanup)

    @classmethod
    def command(cls,argv,name):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,timeout=120);cls.commands.append(dict(name=name,command=argv,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr));(cls.evidence/'commands.json').write_text(json.dumps(cls.commands,indent=2)+'\n')
        if r.returncode:raise AssertionError(r.stdout+r.stderr)
        return r

    def start(self,mode='normal',enabled=True):
        case=type(self).evidence/(self.id().split('.')[-1]+'-'+mode);case.mkdir();fds=(C.c_int*2)();reader=None
        env={**os.environ};env.pop('LX06_SESSION_PROOF_FD',None);passed=()
        if enabled:
            self.assertEqual(self.lib.lx06_session_resource_channel(fds),0);env['LX06_SESSION_PROOF_FD']=str(fds[1]);passed=(fds[1],)
        auxiliary=None
        if mode=='export-lease':
            receive,send=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
            env['LX06_TEST_LEASE_EXPORT_FD']=str(send.fileno());passed=(*passed,send.fileno());auxiliary=(receive,send)
            self.addCleanup(receive.close)
        command=[str(self.runner),'run','proof-test',str(self.business),mode,str(case),str(fds[1]) if enabled else '-1']
        error=(case/'stderr.log').open('wb');proc=subprocess.Popen(command,pass_fds=passed,env=env,stdout=subprocess.DEVNULL,stderr=error)
        if auxiliary:auxiliary[1].close();self.lease_export=auxiliary[0]
        if enabled:
            os.close(fds[1]);reader=self.lib.lx06_session_resource_open(fds[0],proc.pid,b'proof-test');self.assertTrue(reader)
        (case/'launch.json').write_text(json.dumps(dict(command=command,pid=proc.pid,enabled=enabled),indent=2)+'\n')
        self.addCleanup(self.cleanup_owned,proc,reader,error,case)
        return proc,reader,case

    def cleanup_owned(self,proc,reader,error,case):
        (case/'release').touch(exist_ok=True)
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=3)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=3)
        if reader:self.lib.lx06_session_resource_free(reader)
        error.close();(case/'owned-supervisor-stopped.json').write_text(json.dumps(dict(pid=proc.pid,exit_code=proc.returncode,reaped=True),indent=2)+'\n')
        if hasattr(self,'restore'):
            original,replacement=self.restore
            if replacement.exists():replacement.unlink()
            original.rename(replacement);del self.restore

    def wait_started(self,reader,case,descendant=False):
        record=Record();deadline=time.monotonic()+3
        while True:
            state=self.lib.lx06_session_resource_poll(reader);identity=self.lib.lx06_session_resource_identity(reader,C.byref(record))
            if state<0:raise AssertionError('owner proof rejected before work: '+(case/'stderr.log').read_text())
            ready=case/('descendant-ready' if descendant else 'business-started')
            if identity==1 and ready.exists():break
            self.assertLess(time.monotonic(),deadline);time.sleep(.005)
        self.assertEqual(state,0);self.assertTrue((case/'business-started').read_text().startswith('actual work'))
        (case/'bound-record.json').write_text(json.dumps({n:getattr(record,n) for n,_ in record._fields_},indent=2)+'\n');return record

    def wait_result(self,reader,case):
        deadline=time.monotonic()+4
        while True:
            status=self.lib.lx06_session_resource_poll(reader)
            if status:return status
            self.assertLess(time.monotonic(),deadline,(case/'stderr.log').read_text());time.sleep(.005)

    def test_original_nonempty_work_issues_resource_closure(self):
        proc,reader,case=self.start();record=self.wait_started(reader,case)
        self.assertEqual(record.supervisor,proc.pid);self.assertEqual(self.lib.lx06_session_resource_poll(reader),0)
        (case/'release').touch();self.assertEqual(self.wait_result(reader,case),1);self.assertEqual(proc.wait(timeout=3),0)
        self.assertEqual(self.owner.stat().st_size,0);self.assertTrue((case/'business-finished').exists())

    def test_adopted_cross_group_descendant_without_lease_is_actually_waited(self):
        proc,reader,case=self.start('descendant');self.wait_started(reader,case,True)
        time.sleep(.08);self.assertIsNone(proc.poll());self.assertEqual(self.lib.lx06_session_resource_poll(reader),0)
        (case/'release').touch();self.assertEqual(self.wait_result(reader,case),1);self.assertEqual(proc.wait(timeout=3),0)
        self.assertTrue((case/'business-finished').exists());self.assertEqual(self.owner.stat().st_size,0)

    def test_early_shared_description_unlock_cannot_issue_closure(self):
        proc,reader,case=self.start('early-unlock');self.wait_started(reader,case,True)
        self.assertEqual(self.lib.lx06_session_resource_poll(reader),0);(case/'release').touch()
        self.assertEqual(self.wait_result(reader,case),-1);self.assertEqual(proc.wait(timeout=3),0)

    def test_replaced_lease_does_not_receive_old_owner_truncate_or_certificate(self):
        proc,reader,case=self.start();self.wait_started(reader,case)
        saved=self.owner.with_name('owner-retained');self.owner.rename(saved);self.owner.write_bytes(b'new owner data');self.owner.chmod(0o600);self.restore=(saved,self.owner)
        (case/'release').touch();self.assertEqual(self.wait_result(reader,case),-1);self.assertEqual(proc.wait(timeout=3),0)
        self.assertEqual(self.owner.read_bytes(),b'new owner data')

    def test_owner_crash_without_certificate_stays_unknown(self):
        proc,reader,case=self.start();self.wait_started(reader,case);proc.kill()
        self.assertEqual(self.wait_result(reader,case),-1);proc.wait(timeout=3)
        # All PIDs are in this test's private namespace. Adopt/reap only its
        # known original group after the supervisor's own PDEATHSIG cleanup.
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            try:pid,_=os.waitpid(-1,os.WNOHANG)
            except ChildProcessError:break
            if not pid:time.sleep(.005)

    def test_transferred_original_lease_description_is_not_closed_by_child_reap(self):
        proc,reader,case=self.start('export-lease');self.wait_started(reader,case)
        self.lease_export.settimeout(2)
        data,ancillary,flags,_=self.lease_export.recvmsg(1,socket.CMSG_SPACE(array.array('i').itemsize),socket.MSG_CMSG_CLOEXEC)
        received=array.array('i')
        for level,kind,value in ancillary:
            self.assertEqual((level,kind),(socket.SOL_SOCKET,socket.SCM_RIGHTS));received.frombytes(value)
        self.assertEqual(data,b'x');self.assertEqual(len(received),1);held=received[0];self.addCleanup(os.close,held)
        self.assertEqual(os.fstat(held).st_ino,self.owner.stat().st_ino)
        (case/'release').touch();status=self.wait_result(reader,case);proc.wait(timeout=3)
        self.assertEqual(status,-1,'ECHILD and closing only supervisor FD did not release transferred original lease OFD')

    def test_reader_rejects_rights_with_kernel_cloexec_and_no_received_fd_left(self):
        cls=type(self);case=cls.evidence/self.id().split('.')[-1];case.mkdir()
        observer=case/'recvmsg-observer.c';observer.write_text(r"""#define _GNU_SOURCE
#include <sys/socket.h>
#include <fcntl.h>
#include <unistd.h>
#include <string.h>
static int observed_flags,received,all_cloexec=1,numbers[4];
ssize_t __real_recvmsg(int,struct msghdr *,int);
ssize_t __wrap_recvmsg(int fd,struct msghdr *m,int flags){
    ssize_t n=__real_recvmsg(fd,m,flags);observed_flags=flags;
    if(n>=0)for(struct cmsghdr *c=CMSG_FIRSTHDR(m);c;c=CMSG_NXTHDR(m,c))
        if(c->cmsg_level==SOL_SOCKET&&c->cmsg_type==SCM_RIGHTS&&c->cmsg_len>=CMSG_LEN(0)){
            size_t count=(c->cmsg_len-CMSG_LEN(0))/sizeof(int);int *fds=(int *)CMSG_DATA(c);
            for(size_t i=0;i<count;i++){if(received<4)numbers[received]=fds[i];received++;int mask=fcntl(fds[i],F_GETFD);if(mask<0||!(mask&FD_CLOEXEC))all_cloexec=0;}
        }
    return n;
}
int resource_test_flags(void){return observed_flags;}
int resource_test_received(void){return received;}
int resource_test_cloexec(void){return all_cloexec;}
int resource_test_number(unsigned i){return i<4?numbers[i]:-1;}
""")
        obj=case/'observer.o';dep=case/'observer.d';library=case/'reader-observed.so'
        cls.command(['gcc','-O2','-fPIC','-Wall','-Wextra','-Werror',*cls.instrument,'-MD','-MF',dep,'-c',observer,'-o',obj],'ancillary-observer-compile')
        cls.command(['gcc',*cls.instrument,'-shared','-Wl,-z,defs','-Wl,--wrap=recvmsg',cls.work/'reader.o',obj,'-o',library],'ancillary-observer-link')
        deps=[]
        for name in shlex.split(dep.read_text().replace(chr(92)+chr(10),' ').partition(':')[2]):
            source=Path(name).resolve();digest=sha(source);dest=cls.evidence/'inputs'/digest
            if not dest.exists():shutil.copyfile(source,dest)
            deps.append(dict(path=str(source),sha256=digest,snapshot='inputs/'+digest))
        (case/'observer-dependencies.json').write_text(json.dumps(dict(object_sha256=sha(obj),dependencies=deps),indent=2)+'\n')
        lib=C.CDLL(str(library));lib.lx06_session_resource_channel.argtypes=[C.POINTER(C.c_int)]
        lib.lx06_session_resource_open.argtypes=[C.c_int,C.c_int,C.c_char_p];lib.lx06_session_resource_open.restype=C.c_void_p
        lib.lx06_session_resource_poll.argtypes=[C.c_void_p];lib.lx06_session_resource_free.argtypes=[C.c_void_p]
        lib.resource_test_number.argtypes=[C.c_uint]
        offered=case/'offered';offered.write_bytes(b'only controlled local descriptor');offered.chmod(0o600)
        pair=(C.c_int*2)();self.assertEqual(lib.lx06_session_resource_channel(pair),0);child=os.fork()
        if child==0:
            try:
                os.close(pair[0]);send=socket.socket(fileno=pair[1]);send.settimeout(2);fd=os.open(offered,os.O_RDONLY|os.O_CLOEXEC);st=os.fstat(fd)
                ticks=int(Path('/proc/self/stat').read_text().rpartition(')')[2].split()[19]);parent=os.getppid();parent=parent if parent>1 else os.getpid()+1
                # A synthetic valid START-shaped negative input only. It is
                # never a resource closure claim or an alternate real issuer.
                payload=struct.pack('=IHHIIIIQQQQIIII64s4I',0x31525053,1,1,0x3153584c,os.getpid(),parent,3,ticks,1,st.st_dev,st.st_ino,os.getuid(),os.getgid(),st.st_mode,1,b'proof-test',0,0,0,0)
                rights=array.array('i',[fd]);send.sendmsg([payload],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,rights)])
                send.recv(1);os.close(fd);send.close();os._exit(0)
            except BaseException:os._exit(92)
        os.close(pair[1]);reader=lib.lx06_session_resource_open(pair[0],child,b'proof-test');self.assertTrue(reader)
        try:
            deadline=time.monotonic()+2
            while True:
                status=lib.lx06_session_resource_poll(reader)
                if status:break
                self.assertLess(time.monotonic(),deadline);time.sleep(.002)
            count=lib.resource_test_received();numbers=[lib.resource_test_number(i) for i in range(min(count,4))];closed=[]
            for fd in numbers:
                try:fcntl.fcntl(fd,fcntl.F_GETFD);closed.append(False)
                except OSError as error:closed.append(error.errno==9)
            result=dict(status=status,received=count,numbers=numbers,closed=closed,recv_flags=lib.resource_test_flags(),kernel_cloexec=bool(lib.resource_test_cloexec()),synthetic_negative_input=True)
            (case/'result.json').write_text(json.dumps(result,indent=2)+'\n')
            self.assertEqual(status,-1);self.assertEqual(count,1);self.assertEqual(closed,[True])
            self.assertTrue(result['recv_flags']&socket.MSG_CMSG_CLOEXEC,result);self.assertTrue(result['kernel_cloexec'],result)
        finally:
            os.write(pair[0],b'!');lib.lx06_session_resource_free(reader);self.assertEqual(os.waitpid(child,0)[1],0)

    def test_unconfigured_legacy_work_remains_original(self):
        proc,reader,case=self.start(enabled=False);deadline=time.monotonic()+3
        while not (case/'business-started').exists():self.assertLess(time.monotonic(),deadline);time.sleep(.005)
        (case/'release').touch();self.assertEqual(proc.wait(timeout=3),0);self.assertEqual(self.owner.stat().st_size,0)

if __name__=='__main__':
    if '--inside' not in sys.argv:
        env={**os.environ,'LX06_RESOURCE_INSIDE':'1','PYTHONDONTWRITEBYTECODE':'1'}
        raise SystemExit(subprocess.run(['unshare','--mount','--pid','--net','--fork','--mount-proc',sys.executable,str(Path(__file__).resolve()),'--inside',*sys.argv[1:]],env=env).returncode)
    sys.argv.remove('--inside');subprocess.run(['mount','--make-rprivate','/'],check=True)
    # The private test parent adopts any fixture orphan after crash cases.
    assert C.CDLL(None).prctl(36,1,0,0,0)==0
    unittest.main()
