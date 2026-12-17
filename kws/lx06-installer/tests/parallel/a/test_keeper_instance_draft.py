"""Pre-START keeper instance source and zero-send replacement rejection."""
import ctypes as C
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
KEEPER = ROOT/'kws/lx06-installer/hooks/robust/keeper.c'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result


existing = module('instance_existing_types', ROOT/'kws/lx06-installer/tests/parallel/a/test_keeper_stop_expected_draft.py')
Request, Reply = existing.Request, existing.Reply


class Identity(C.Structure):
    _fields_ = [('pid', C.c_int64), ('ticks', C.c_uint64), ('uid', C.c_uint32)]


class Peer:
    """A private protocol peer: reads packets and replies, never executes them."""
    def __init__(self, path, *, packets=1, error=0, malformed=False, drop=False, handler=None):
        self.path=path;self.packets=packets;self.error=error
        self.malformed=malformed;self.drop=drop;self.requests=[];self.errors=[]
        self.handler=handler

    def __enter__(self):
        self.path.unlink(missing_ok=True)
        self.listener=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        self.listener.bind(str(self.path));self.listener.listen(1);self.listener.settimeout(3)
        def serve():
            try:
                for _ in range(self.packets):
                    with self.listener.accept()[0] as peer:
                        peer.settimeout(2);raw=peer.recv(C.sizeof(Request)+1,socket.MSG_PEEK if self.handler else 0)
                        if not raw:continue
                        if len(raw)!=C.sizeof(Request):raise AssertionError('bad packet size')
                        q=Request.from_buffer_copy(raw);self.requests.append(q)
                        if self.handler:
                            self.handler(peer.detach());continue
                        if self.drop:time.sleep(.15);continue
                        reply=Reply();reply.magic=0x4c4b3031;reply.error=self.error
                        if q.action==1:
                            reply.pid=1234;reply.ticks=0x100000001;reply.jobs=1
                            reply.job[0].pid=reply.pid;reply.job[0].ticks=reply.ticks
                            reply.job[0].uid=61000;reply.job[0].name=q.name
                        try:peer.send(bytes(reply)[:-1] if self.malformed else bytes(reply))
                        except BrokenPipeError:pass
            except BaseException as error:self.errors.append(error)
        self.worker=threading.Thread(target=serve);self.worker.start();return self

    def __exit__(self,*_):
        self.worker.join(5);self.listener.close();self.path.unlink(missing_ok=True)
        if self.worker.is_alive():raise AssertionError('peer did not finish')
        if self.errors:raise self.errors[0]


class KeeperInstance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.geteuid()!=0:raise AssertionError('root required, no skip')
        cls.tmp=tempfile.TemporaryDirectory(prefix='lx06-keeper-instance-',dir='/tmp')
        cls.addClassCleanup(cls.tmp.cleanup);cls.work=Path(cls.tmp.name)
        cls.prepare=module('prepare_instance',DRAFT/'prepare-keeper-instance.py')
        cls.out=cls.work/'source';cls.metadata=cls.prepare.prepare(KEEPER.with_name('keeper_client.h'),cls.out)
        cls.socket=cls.work/'keeper.sock';cls.commands=[];cls.artifacts=[];cls.executed=[]
        audit=module('instance_proc_audit',DRAFT/'audit-writers.py')
        raw=KEEPER.read_bytes().replace(b'\r\n',b'\n')
        if hashlib.sha256(raw).hexdigest()!=existing.module('stop_pin','prepare-keeper-stop-expected.py').PINS['keeper.c']:
            raise AssertionError('original keeper drift')
        text=raw.decode();proc=audit.function(text,'read_proc')
        declaration=text[text.index('struct procinfo {'):text.index('\n',text.index('struct procinfo {'))]
        (cls.out/'proc-body.h').write_text(declaration+'\n'+proc+'\n')
        cls.proc_sha256=hashlib.sha256(proc.encode()).hexdigest()
        common=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
            '-DLX06_KEEPER_INSTANCE_FIXTURE','-I'+str(cls.out),'-DLK_SOCKET="'+str(cls.socket)+'"']
        driver=str(DRAFT/'test-keeper-instance.c')
        cls.compile([*common,'-shared','-fPIC',driver,'-Wl,-z,defs','-o',str(cls.work/'client.so')])
        cls.lib=C.CDLL(str(cls.work/'client.so'),use_errno=True)
        cls.lib.lkit_probe.argtypes=[C.POINTER(Identity),C.POINTER(Reply),C.c_int]
        cls.lib.lkit_call.argtypes=[C.POINTER(Identity),C.POINTER(Reply),C.c_int,C.c_int]
        cls.lib.lkit_legacy.argtypes=[C.POINTER(Reply),C.c_int]
        cls.lib.lkit_bad_probe.argtypes=[C.POINTER(Identity),C.POINTER(Reply),C.c_int]
        stop=existing.module('instance_stop_candidate','prepare-keeper-stop-expected.py')
        cls.stop_metadata=stop.prepare(KEEPER,cls.work/'stop')
        cls.compile(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
            '-DLX06_KEEPER_STOP_EXPECTED_FIXTURE','-I'+str(cls.work/'stop'),'-shared','-fPIC',
            str(DRAFT/'test-keeper-stop-expected.c'),'-Wl,-z,defs','-o',str(cls.work/'stop.so')])
        cls.stop=C.CDLL(str(cls.work/'stop.so'),use_errno=True)
        cls.stop.lkset_reset.argtypes=[C.c_int,C.c_int];cls.stop.lkset_serve.argtypes=[C.c_int]
        cls.stop.lkset_metric.argtypes=[C.c_int];cls.stop.lkset_metric.restype=C.c_uint64
        cls.native=[]
        for name,flags in (('normal',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            binary=cls.work/name
            cls.compile([*common,*flags,'-DLKIT_NATIVE',driver,'-o',str(binary)]);cls.native.append(binary)
        # Full original daemon compilation/link only; it is never run.
        cls.compile(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-D_GNU_SOURCE=',
            '-DLX06_KEEPER_INSTANCE_FIXTURE','-include',str(cls.out/'keeper_client.h'),
            str(KEEPER),'-o',str(cls.work/'keeper-never-executed')])
        for path in cls.artifacts:
            if path.name=='keeper-never-executed':continue
            result=subprocess.run(['nm','-u',str(path)],capture_output=True,text=True,check=True)
            symbols={line.split()[-1].split('@')[0] for line in result.stdout.splitlines()}
            if symbols&{'kill','fork','execve','setuid','setresuid','setgid','setresgid','waitid'}:
                raise AssertionError('process-changing syscall linked')
        if os.environ.get('LX06_KEEPER_INSTANCE_REPORT'):
            def report():
                paths=[*cls.artifacts,*cls.out.iterdir(),*(cls.work/'stop').iterdir()]
                Path(os.environ['LX06_KEEPER_INSTANCE_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.metadata,conditional_stop=cls.stop_metadata,original_read_proc_lf_sha256=cls.proc_sha256,
                    compile_commands=cls.commands,actually_executed=cls.executed,
                    artifact_sha256={str(p.relative_to(cls.work)):hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in paths if p.is_file()},actual_daemon=False,business_execution=False),indent=2)+'\n')
            cls.addClassCleanup(report)

    @classmethod
    def compile(cls, command):
        result=subprocess.run(command,capture_output=True,text=True,timeout=40)
        if result.returncode or result.stderr:raise AssertionError(result.stdout+result.stderr)
        cls.commands.append(command)
        if '-o' in command:cls.artifacts.append(Path(command[command.index('-o')+1]))

    def setUp(self):self.lib.lkit_reset(0)

    def probe(self, mode=0, **kwargs):
        self.lib.lkit_reset(mode);identity=Identity();reply=Reply()
        C.memset(C.byref(identity),0xa5,C.sizeof(identity));C.memset(C.byref(reply),0xa5,C.sizeof(reply))
        before=len(os.listdir('/proc/self/fd'))
        with Peer(self.socket,**kwargs) as peer:
            rc=self.lib.lkit_probe(C.byref(identity),C.byref(reply),50 if kwargs.get('drop') else 500)
            error=C.get_errno() if rc else 0
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)
        if rc:self.assertEqual((bytes(identity),bytes(reply)),(bytes(C.sizeof(identity)),bytes(C.sizeof(reply))))
        self.executed.append(dict(method=self.id(),mode=mode,error=error,packets=len(peer.requests)))
        return error,identity,reply,peer.requests

    def expected(self, identity, *, mode=0, action=1, **kwargs):
        self.lib.lkit_reset(mode);reply=Reply();before=bytes(identity) if identity else None
        with Peer(self.socket,**kwargs) as peer:
            rc=self.lib.lkit_call(C.byref(identity) if identity else None,C.byref(reply),action,500)
            error=C.get_errno() if rc else 0
        if identity:self.assertEqual(bytes(identity),before)
        if rc:self.assertEqual(bytes(reply),bytes(C.sizeof(reply)))
        return error,reply,peer.requests

    def test_probe_status_only_uses_real_peer_and_original_proc(self):
        error,identity,reply,requests=self.probe()
        self.assertEqual(error,0);self.assertEqual((identity.pid,identity.uid),(os.getpid(),0))
        self.assertGreater(identity.ticks,0);self.assertEqual(len(requests),1)
        expected=Request();expected.magic=0x4c4b3031;expected.action=3
        self.assertEqual(bytes(requests[0]),bytes(expected));self.assertEqual(reply.pid,0)

    def test_probe_then_start_and_conditional_stop_keep_same_instance(self):
        error,identity,_,_=self.probe();self.assertEqual(error,0)
        error,reply,requests=self.expected(identity)
        self.assertEqual(error,0);self.assertEqual((reply.pid,reply.ticks),(1234,0x100000001))
        self.assertEqual((len(requests),requests[0].action,requests[0].argc),(1,1,5))
        error,_,requests=self.expected(identity,action=6);self.assertEqual(error,0)
        self.assertEqual([bytes(requests[0].argv[i]).split(b'\0')[0] for i in range(5)],
            [b'1234',b'4294967297',b'61000',str(identity.pid).encode(),str(identity.ticks).encode()])

    def test_bound_stop_consumes_original_conditional_daemon_dispatch(self):
        self.stop.lkset_reset(0,0)
        handler=self.stop.lkset_serve
        error,identity,_,_=self.probe(20,handler=handler);self.assertEqual(error,0)
        error,reply,requests=self.expected(identity,mode=20,action=6,handler=handler)
        self.assertEqual((error,len(requests),reply.pid),(0,1,0))
        self.assertEqual((self.stop.lkset_metric(0),self.stop.lkset_metric(1),
            self.stop.lkset_metric(5)),(1,1,1))
        # This is stop requested, with the prior driver still using inert signal/proc seams.
        self.executed.append(dict(method=self.id(),original_stop_dispatch=True,
            keeper_ticks_synthetic=True,signal_calls=1,job_release_proven=False))

    def test_source_read_faults_and_invalid_fields_reject_before_send(self):
        for mode in (1,2,3,4,7):
            with self.subTest(mode=mode):
                error,_,_,requests=self.probe(mode);self.assertEqual(error,errno.EIO);self.assertFalse(requests)

    def test_instance_change_before_send_is_stale_and_zero_packets(self):
        for mode in (5,12):
            error,_,_,requests=self.probe(mode);self.assertEqual(error,errno.ESTALE);self.assertFalse(requests)

    def test_source_change_after_send_clears_identity_without_replay(self):
        for mode,expected in ((6,errno.ESTALE),(8,errno.EIO)):
            error,_,_,requests=self.probe(mode);self.assertEqual(error,expected);self.assertEqual(len(requests),1)

    def test_bad_peer_credentials_reject_before_identity_read(self):
        for mode,expected in ((9,errno.EPERM),(10,errno.EPROTO),(18,errno.EPERM)):
            error,_,_,requests=self.probe(mode);self.assertEqual(error,expected);self.assertFalse(requests)
            self.assertEqual(self.lib.lkit_metric(0),0)

    def test_deadline_covers_reader_recv_and_close(self):
        for mode,packets in ((17,0),(15,1),(16,1)):
            error,_,_,requests=self.probe(mode);self.assertEqual(error,errno.ETIMEDOUT)
            self.assertEqual(len(requests),packets)

    def test_full_uint64_ticks_are_preserved_and_compared(self):
        error,identity,_,_=self.probe(11);self.assertEqual(error,0)
        self.assertGreater(identity.ticks,1<<50)
        error,_,requests=self.expected(identity,mode=11);self.assertEqual(error,0);self.assertEqual(len(requests),1)
        identity.ticks^=1<<40
        error,_,requests=self.expected(identity,mode=11);self.assertEqual(error,errno.ESTALE);self.assertFalse(requests)

    def test_expected_pid_rejects_before_proc_reader_and_send(self):
        _,identity,_,_=self.probe();identity.pid+=1
        error,_,requests=self.expected(identity);self.assertEqual(error,errno.ESTALE);self.assertFalse(requests)
        self.assertEqual(self.lib.lkit_metric(0),0)

    def test_real_root_peer_process_replacement_is_rejected_before_send(self):
        _,identity,_,_=self.probe();before=bytes(identity)
        # The child creates its own socket: SO_PEERCRED really changes PID.
        # It only counts packets; it cannot execute a START or send a signal.
        code='''import socket,sys,os
s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
s.bind(sys.argv[1]);s.listen(1);s.settimeout(3)
print(os.getpid(),flush=True)
c,_=s.accept();c.settimeout(3)
raw=c.recv(9000)
print(len(raw),flush=True)
c.close();s.close()
'''
        child=subprocess.Popen([sys.executable,'-u','-c',code,str(self.socket)],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            actual_pid=int(child.stdout.readline());self.assertNotEqual(actual_pid,identity.pid)
            self.lib.lkit_reset(0);reply=Reply()
            self.assertEqual(self.lib.lkit_call(C.byref(identity),C.byref(reply),1,500),-1)
            self.assertEqual(C.get_errno(),errno.ESTALE)
            stdout,stderr=child.communicate(timeout=5)
            self.assertEqual((child.returncode,stdout.strip(),stderr),(0,'0',''))
            self.assertEqual((self.lib.lkit_metric(0),self.lib.lkit_metric(1)),(0,0))
            self.assertEqual(bytes(identity),before);self.assertEqual(bytes(reply),bytes(C.sizeof(reply)))
            self.executed.append(dict(method=self.id(),actual_peer_pid_changed=True,packets=0))
        finally:
            if child.poll() is None:child.kill();child.communicate(timeout=5)
            self.socket.unlink(missing_ok=True)
        # Reusing a path did not overwrite the original pin with the child's PID.
        error,_,requests=self.expected(identity);self.assertEqual(error,0);self.assertEqual(len(requests),1)

    def test_same_pid_new_birth_or_wrong_read_identity_reject(self):
        _,identity,_,_=self.probe();identity.ticks^=1<<40
        error,_,requests=self.expected(identity);self.assertEqual(error,errno.ESTALE);self.assertFalse(requests)

    def test_protocol_failure_and_lost_reply_do_not_publish_source(self):
        for kwargs,expected in (({'error':errno.EPROTO},errno.EPROTO),({'malformed':True},errno.EPROTO),
            ({'drop':True},errno.ETIMEDOUT)):
            error,_,_,requests=self.probe(**kwargs);self.assertEqual(error,expected);self.assertEqual(len(requests),1)

    def test_start_lost_reply_preserves_pin_and_sends_once(self):
        _,identity,_,_=self.probe()
        error,_,requests=self.expected(identity,drop=True)
        # Drop peer closes after 150ms; the 500ms client sees EOF, not proof of no START.
        self.assertIn(error,(errno.EPROTO,errno.ECONNRESET));self.assertEqual(len(requests),1)

    def test_send_interrupted_has_no_retry(self):
        error,_,_,requests=self.probe(14);self.assertEqual(error,errno.EINTR);self.assertFalse(requests)
        self.assertEqual(self.lib.lkit_metric(1),1)

    def test_invalid_expected_and_clock_fail_without_socket(self):
        for identity in (None,Identity(0,1,0),Identity(1,0,0),Identity(1,1,1),Identity(1<<32,1,0)):
            self.lib.lkit_reset(0);reply=Reply();C.memset(C.byref(reply),55,C.sizeof(reply))
            rc=self.lib.lkit_call(C.byref(identity) if identity else None,C.byref(reply),1,500)
            self.assertEqual((rc,C.get_errno()),(-1,errno.EINVAL));self.assertEqual(bytes(reply),bytes(C.sizeof(reply)))
            self.assertEqual(self.lib.lkit_metric(1),0)
        self.lib.lkit_reset(13);reply=Reply();identity=Identity(1,1,0)
        self.assertEqual(self.lib.lkit_call(C.byref(identity),C.byref(reply),1,500),-1)
        self.assertEqual(C.get_errno(),errno.EIO)

    def test_bound_lifecycle_refuses_name_stop_recover_forget_and_unknown_actions(self):
        _,identity,_,_=self.probe()
        for action in (0,2,4,5,7,-1):
            self.lib.lkit_reset(0);reply=Reply();C.memset(C.byref(reply),55,C.sizeof(reply))
            self.assertEqual(self.lib.lkit_call(C.byref(identity),C.byref(reply),action,500),-1)
            self.assertEqual(C.get_errno(),errno.EOPNOTSUPP)
            self.assertEqual((self.lib.lkit_metric(0),self.lib.lkit_metric(1)),(0,0))
            self.assertEqual(bytes(reply),bytes(C.sizeof(reply)))

    def test_probe_missing_socket_reader_identity_and_bad_budget_clear_outputs(self):
        self.socket.unlink(missing_ok=True)
        for budget,expected in ((0,errno.EINVAL),(-1,errno.EINVAL),(500,errno.ENOENT)):
            self.lib.lkit_reset(0);reply=Reply();identity=Identity(1,2,0)
            C.memset(C.byref(reply),55,C.sizeof(reply))
            self.assertEqual(self.lib.lkit_probe(C.byref(identity),C.byref(reply),budget),-1)
            self.assertEqual(C.get_errno(),expected)
            self.assertEqual((bytes(identity),bytes(reply)),(bytes(C.sizeof(identity)),bytes(C.sizeof(reply))))
        for which in (0,1):
            reply=Reply();identity=Identity(1,2,0);C.memset(C.byref(reply),55,C.sizeof(reply))
            self.assertEqual(self.lib.lkit_bad_probe(C.byref(identity),C.byref(reply),which),-1)
            self.assertEqual(C.get_errno(),errno.EINVAL);self.assertEqual(bytes(reply),bytes(C.sizeof(reply)))
            if which:self.assertEqual(bytes(identity),bytes(C.sizeof(identity)))

    def test_clock_fault_inside_reader_rejects_without_packets(self):
        error,_,_,requests=self.probe(19);self.assertEqual(error,errno.EIO);self.assertFalse(requests)

    def test_legacy_call_remains_same_exchange_without_instance_reader(self):
        self.lib.lkit_reset(1);reply=Reply()
        with Peer(self.socket) as peer:self.assertEqual(self.lib.lkit_legacy(C.byref(reply),500),0)
        self.assertEqual((self.lib.lkit_metric(0),len(peer.requests)),(0,1))

    def test_normal_and_sanitized_native_repeated_calls_stable_fds(self):
        for binary in self.native:
            with Peer(self.socket,packets=65) as peer:
                result=subprocess.run([str(binary)],capture_output=True,text=True,timeout=15,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual((result.returncode,result.stderr),(0,''),result.stdout+result.stderr)
            self.assertEqual(len(peer.requests),65);self.assertTrue(all(q.action==3 for q in peer.requests))
            self.executed.append(dict(binary=binary.name,stdout=result.stdout.strip(),packets=65))

    def test_preparer_rejects_source_drift_and_nonprivate_or_existing_output(self):
        source=self.work/'bad.h';source.write_bytes(KEEPER.with_name('keeper_client.h').read_bytes()+b'\n')
        for src,out in ((source,self.work/'drift'),(KEEPER.with_name('keeper_client.h'),self.out),
            (KEEPER.with_name('keeper_client.h'),ROOT/'_input/instance-output-forbidden')):
            with self.assertRaises(ValueError):self.prepare.prepare(src,out)

    def test_patch_reproduces_candidate_and_fixture_guard_is_mandatory(self):
        copy=self.work/'patch';copy.mkdir()
        original=self.work/'deadline'
        existing.module('instance_original','prepare-keeper-exchange.py').prepare(KEEPER.with_name('keeper_client.h'),original)
        target=copy/'kws/lx06-installer/hooks/robust/keeper_client.h';target.parent.mkdir(parents=True)
        target.write_bytes((original/'keeper_client.h').read_bytes())
        result=subprocess.run(['patch','-p1','-i',str(self.out/'keeper-instance.patch')],cwd=copy,
            capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(target.read_bytes(),(self.out/'keeper_client.h').read_bytes())
        result=subprocess.run(['gcc','-D_GNU_SOURCE','-fsyntax-only','-x','c',str(target)],
            capture_output=True,text=True,timeout=10)
        self.assertNotEqual(result.returncode,0);self.assertIn('fixture-only',result.stderr)
