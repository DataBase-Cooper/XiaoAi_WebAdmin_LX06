"""Conditional stop against the original keeper table and stop/signal pipeline."""
import ctypes as C
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
KEEPER = ROOT/'kws/lx06-installer/hooks/robust/keeper.c'


class Request(C.Structure):
    _fields_ = [(n,C.c_uint32) for n in ('magic','action','flags','argc','timeout_sec','reserved')]+[
        ('name',C.c_char*65),('argv',(C.c_char*512)*16)]


class Job(C.Structure):
    _fields_ = [('pid',C.c_int64),('ticks',C.c_uint64),('rss',C.c_uint64),
               ('uid',C.c_uint32),('members',C.c_uint32),('name',C.c_char*65)]


class Reply(C.Structure):
    _fields_ = [('magic',C.c_uint32),('error',C.c_int32),('pid',C.c_int64),
               ('ticks',C.c_uint64),('rss',C.c_uint64),('budget',C.c_uint64),
               ('safe_mode',C.c_uint32),('jobs',C.c_uint32),('reason',C.c_char*160),('job',Job*8)]


def module(name, file):
    spec=importlib.util.spec_from_file_location(name,DRAFT/file)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result


class KeeperStopExpected(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.geteuid()!=0:raise AssertionError('root required by original keeper peer contract, no skip')
        cls.tmp=tempfile.TemporaryDirectory(prefix='lx06-stop-expected-',dir='/tmp')
        cls.addClassCleanup(cls.tmp.cleanup);cls.work=Path(cls.tmp.name)
        cls.prepare=module('stop_expected_prepare','prepare-keeper-stop-expected.py')
        cls.output=cls.work/'source';cls.metadata=cls.prepare.prepare(KEEPER,cls.output)
        cls.socket=cls.work/'keeper.sock';cls.commands=[];cls.executed=[];cls.artifacts=[]
        client=module('stop_expected_client','prepare-keeper-exchange.py')
        cls.client_metadata=client.prepare(KEEPER.with_name('keeper_client.h'),cls.work/'client')
        common=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-DLX06_KEEPER_STOP_EXPECTED_FIXTURE']
        cls.compile([*common,'-fsyntax-only','-I'+str(KEEPER.parent),str(cls.output/'keeper-candidate.c')])
        cls.compile([*common,'-I'+str(KEEPER.parent),str(cls.output/'keeper-candidate.c'),
            '-o',str(cls.work/'keeper-candidate-never-executed')])
        cls.libs=[]
        for legacy in (False,True):
            binary=cls.work/('legacy.so' if legacy else 'stop.so')
            cls.compile([*common,*(['-DLKSE_LEGACY'] if legacy else []),'-I'+str(cls.output),
                '-shared','-fPIC',str(DRAFT/'test-keeper-stop-expected.c'),'-Wl,-z,defs','-o',str(binary)])
            lib=C.CDLL(str(binary),use_errno=True)
            lib.lkset_reset.argtypes=[C.c_int,C.c_int];lib.lkset_change.argtypes=[C.c_int,C.c_uint64]
            lib.lkset_metric.argtypes=[C.c_int];lib.lkset_metric.restype=C.c_uint64
            lib.lkset_serve.argtypes=[C.c_int];cls.libs.append(lib)
        cls.lib=cls.libs[0]
        binary=cls.work/'client.so'
        cls.compile([*common,'-I'+str(cls.work/'client'),'-DLK_SOCKET="'+str(cls.socket)+'"',
            '-shared','-fPIC',str(DRAFT/'test-keeper-stop-expected-client.c'),'-Wl,-z,defs','-o',str(binary)])
        cls.client=C.CDLL(str(binary),use_errno=True)
        cls.client.lkset_call.argtypes=[C.POINTER(Request),C.POINTER(Reply),C.c_int]
        cls.runners=[]
        for suffix,flags in (('normal',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined',
                '-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            binary=cls.work/suffix
            cls.compile([*common,*flags,'-I'+str(cls.output),'-DLKSE_NATIVE',
                str(DRAFT/'test-keeper-stop-expected.c'),'-o',str(binary)])
            cls.runners.append(binary)
        for binary in cls.artifacts:
            if binary.name=='keeper-candidate-never-executed':continue
            result=subprocess.run(['nm','-u',str(binary)],capture_output=True,text=True,timeout=10)
            if result.returncode or result.stderr:raise AssertionError(result.stderr)
            forbidden={'kill','fork','execve','setuid','setresuid','setgid','setresgid','waitid'}
            if forbidden.intersection(line.split()[-1].split('@')[0] for line in result.stdout.splitlines()):
                raise AssertionError('fixture links process-changing syscall')
        if os.environ.get('LX06_KEEPER_STOP_EXPECTED_REPORT'):
            def report():
                paths=[*cls.artifacts,*cls.output.iterdir(),*(cls.work/'client').iterdir()]
                Path(os.environ['LX06_KEEPER_STOP_EXPECTED_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.metadata,client=cls.client_metadata,compile_commands=cls.commands,
                    actually_executed=cls.executed,artifact_sha256={str(p.relative_to(cls.work)):
                    hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()},
                    actual_daemon=False,actual_signals=False,reaping_proven=False),indent=2)+'\n')
            cls.addClassCleanup(report)

    @classmethod
    def compile(cls,command):
        result=subprocess.run(command,capture_output=True,text=True,timeout=40)
        if result.returncode or result.stderr:raise AssertionError(result.stdout+result.stderr)
        cls.commands.append(command)
        if '-o' in command:cls.artifacts.append(Path(command[command.index('-o')+1]))

    def setUp(self):self.lib.lkset_reset(0,0)

    def request(self,root=False):
        q=Request();q.magic=0x4c4b3031;q.action=6;q.argc=5;q.name=b'ext-example'
        for i,value in enumerate((1234,0x100000001,0 if root else 61000,os.getpid(),0x300000001)):
            q.argv[i].value=str(value).encode()
        return q

    def execute(self,q=None,*,raw=None,lib=None,rpc=False):
        q=self.request() if q is None else q;lib=lib or self.lib
        payload=bytes(q) if raw is None else raw
        if rpc:
            errors=[];self.socket.unlink(missing_ok=True)
            with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as listener:
                listener.bind(str(self.socket));listener.listen(1);listener.settimeout(2)
                def serve():
                    try:
                        peer,_=listener.accept()
                        try:lib.lkset_serve(peer.detach())
                        finally:peer.close()
                    except BaseException as error:errors.append(error)
                worker=threading.Thread(target=serve);worker.start()
                reply=Reply();C.memset(C.byref(reply),77,C.sizeof(reply))
                try:
                    rc=self.client.lkset_call(C.byref(q),C.byref(reply),500);error=C.get_errno() if rc else 0
                finally:worker.join(3)
            self.socket.unlink(missing_ok=True);self.assertFalse(worker.is_alive())
            if errors:raise errors[0]
            if rc:self.assertEqual(bytes(reply),bytes(C.sizeof(reply)))
        else:
            peer,client=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
            try:
                client.settimeout(1);client.send(payload);lib.lkset_serve(peer.detach())
                data=client.recv(C.sizeof(Reply)+1)
            finally:peer.close();client.close()
            self.assertEqual(len(data),C.sizeof(Reply));reply=Reply.from_buffer_copy(data)
            error=reply.error;rc=-1 if error else 0
        metrics=[lib.lkset_metric(i) for i in range(9)]
        self.assertEqual(metrics[6],0,'other job must never stop')
        self.executed.append(dict(method=self.id(),rpc=rpc,action=q.action,error=error,metrics=metrics))
        return error,reply,metrics

    def rejected(self,q,error=errno.EINVAL,**kwargs):
        actual,reply,metrics=self.execute(q,**kwargs);self.assertEqual(actual,error)
        self.assertEqual(metrics[:3],[0,0,0]);self.assertEqual(metrics[5],0);return reply

    def test_matching_identity_uses_original_stop_and_does_not_claim_exit(self):
        error,reply,m=self.execute(rpc=True)
        self.assertEqual((error,m[0],m[1],m[5],m[7]),(0,1,1,1,12595))
        self.assertEqual((reply.jobs,reply.pid,reply.ticks),(2,0,0))
        self.assertEqual(reply.job[0].pid,1234) # still present: not completion

    def test_same_name_replacement_pid_ticks_or_uid_refused(self):
        for field,value in ((0,4321),(1,0x200000001),(2,61001)):
            self.lib.lkset_reset(0,0);self.lib.lkset_change(field,value)
            self.rejected(self.request(),errno.ESTALE)

    def test_full_uint64_ticks_not_low_32_bits(self):
        q=self.request();q.argv[1].raw=bytes(512);q.argv[1].value=b'1';self.rejected(q,errno.ESTALE)
        self.lib.lkset_change(1,2**64-1);q.argv[1].value=str(2**64-1).encode()
        self.assertEqual(self.execute(q)[0],0)

    def test_keeper_generation_mismatch_and_unreadable_identity(self):
        q=self.request();q.argv[3].value=str(os.getpid()+1).encode();self.rejected(q,errno.ESTALE)
        q=self.request();q.argv[4].value=str(0x400000001).encode();self.rejected(q,errno.ESTALE)
        for mode,error in ((1,errno.EIO),(2,errno.ESTALE),(3,errno.ESTALE)):
            self.lib.lkset_reset(mode,0);self.rejected(self.request(),error)

    def test_absent_registered_job_is_not_release_success(self):
        self.lib.lkset_change(3,0);self.rejected(self.request(),errno.ESRCH)

    def test_duplicate_table_name_refuses_all_without_partial_stop(self):
        self.lib.lkset_change(4,0);self.rejected(self.request(),errno.EPROTO)

    def test_repeat_request_does_not_repeat_original_stop_signals(self):
        self.assertEqual(self.execute()[0],0);error,_,m=self.execute()
        self.assertEqual((error,m[0],m[1],m[5]),(0,1,1,1))

    def test_lost_reply_remains_unknown_and_never_falls_back(self):
        self.lib.lkset_reset(9,0);error,_,m=self.execute(rpc=True)
        self.assertEqual(error,errno.EPROTO);self.assertEqual((m[0],m[1],m[4],m[5]),(1,1,1,1))

    def test_legacy_daemon_rejects_extension_without_any_stop(self):
        legacy=self.libs[1];legacy.lkset_reset(0,0)
        self.rejected(self.request(),errno.EPROTO,lib=legacy,rpc=True)

    def test_original_named_stop_and_status_still_work(self):
        for lib in self.libs:
            lib.lkset_reset(0,0);q=Request();q.magic=0x4c4b3031;q.action=3
            self.assertEqual(self.execute(q,lib=lib)[0],0)
            q.action=2;q.name=b'ext-example'
            error,_,m=self.execute(q,lib=lib)
            self.assertEqual((error,m[0],m[1],m[5]),(0,1,1,1))

    def test_root_job_keeps_original_orphan_pipeline(self):
        self.lib.lkset_reset(0,1);error,_,m=self.execute(self.request(root=True))
        self.assertEqual((error,m[0],m[1],m[2],m[5]),(0,1,1,1,1))

    def test_original_launcher_proc_mismatch_never_signals_reused_pid(self):
        for mode in (4,5,6,10,11):
            self.lib.lkset_reset(mode,0);error,_,m=self.execute()
            self.assertEqual((error,m[0],m[1],m[5]),(0,0,1,1))

    def test_preexec_root_launcher_and_reaped_leader_preserve_original_rules(self):
        self.lib.lkset_reset(7,0);self.lib.lkset_change(7,0)
        self.assertEqual(self.execute()[2][0],1)
        self.lib.lkset_reset(0,0);self.lib.lkset_change(6,1)
        self.assertEqual(self.execute()[2][0],0)

    def test_scan_failure_latches_original_safety_without_proving_completion(self):
        self.lib.lkset_reset(8,0);error,reply,m=self.execute()
        self.assertEqual((error,reply.safe_mode,m[8],m[5]),(0,1,1,1))

    def test_malformed_numbers_signs_whitespace_overflow_and_sentinel_rejected(self):
        for index in range(5):
            for raw in (b'',b'-1',b'+1',b' 1',b'1 ',b'01',b'1e3',b'1x',b'18446744073709551616'):
                q=self.request();q.argv[index].value=raw
                with self.subTest(index=index,raw=raw):self.rejected(q)
        for index,raw in ((0,b'2147483648'),(3,b'2147483648'),(2,b'4294967295'),(2,b'60999'),
                          (2,b'61032'),(0,b'0'),(1,b'0'),(3,b'0'),(4,b'0')):
            q=self.request();q.argv[index].value=raw;self.rejected(q)

    def test_missing_identity_bad_name_ignored_tail_and_nonzero_flags_rejected(self):
        for field,value in (('argc',0),('argc',4),('argc',6),('flags',1),('timeout_sec',1),('reserved',1)):
            q=self.request();setattr(q,field,value);self.rejected(q,errno.EPROTO if field=='reserved' else errno.EINVAL)
        for name in (b'',b'../ext-example',b'ext example'):
            q=self.request();q.name=name;self.rejected(q)
        q=self.request();q.argv[5].value=b'hidden';self.rejected(q)
        for location in (Request.name.offset+len(b'ext-example')+1,Request.argv.offset+10):
            q=self.request();C.memset(C.addressof(q)+location,88,1);self.rejected(q)
        q=self.request();C.memset(q.argv[0],49,512);self.rejected(q)

    def test_short_oversized_and_wrong_magic_packets_rejected_before_stop(self):
        q=self.request();self.rejected(q,errno.EPROTO,raw=bytes(q)[:-1])
        self.rejected(q,errno.EPROTO,raw=bytes(q)+b'x');q.magic=0;self.rejected(q,errno.EPROTO)
        q=self.request();C.memset(C.addressof(q)+Request.name.offset,65,65);self.rejected(q,errno.EPROTO)

    def test_bad_clock_refuses_before_original_stop(self):
        for value in (2**64-1,2**63-1):
            self.lib.lkset_change(5,value);self.rejected(self.request(),errno.EIO)

    def test_native_original_stop_and_sanitizers(self):
        for runner in self.runners:
            p=subprocess.run([str(runner)],capture_output=True,text=True,timeout=10,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
            self.assertIn('stop_requests=64 signal_seams=1 actual_signals=0 reaped_proven=0',p.stdout)
            self.executed.append(dict(runner=runner.name,stdout=p.stdout))

    def test_repeated_requests_leave_fd_count_stable(self):
        before=len(os.listdir('/proc/self/fd'))
        for _ in range(32):self.assertEqual(self.execute(rpc=True)[0],0)
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)

    def test_transport_refusal_is_not_fallback_stop_or_success(self):
        self.socket.unlink(missing_ok=True);before=len(os.listdir('/proc/self/fd'))
        q=self.request();reply=Reply();C.memset(C.byref(reply),77,C.sizeof(reply))
        self.assertLess(self.client.lkset_call(C.byref(q),C.byref(reply),50),0)
        self.assertIn(C.get_errno(),(errno.ENOENT,errno.ECONNREFUSED))
        self.assertEqual(bytes(reply),bytes(C.sizeof(reply)))
        self.assertEqual([self.lib.lkset_metric(i) for i in range(3)],[0,0,0])
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)

    def test_source_drift_and_destination_reuse_refuse(self):
        for name in self.prepare.PINS:
            with tempfile.TemporaryDirectory(prefix='drift-',dir=self.work) as tmp:
                tmp=Path(tmp)
                for source in self.prepare.PINS:(tmp/source).write_bytes(KEEPER.with_name(source).read_bytes())
                (tmp/name).write_bytes((tmp/name).read_bytes()+b'\n')
                with self.assertRaisesRegex(ValueError,'source drift'):
                    self.prepare.prepare(tmp/'keeper.c',tmp/'refused')
                self.assertFalse((tmp/'refused').exists())
        with self.assertRaises(ValueError):self.prepare.prepare(KEEPER,self.output)
        with self.assertRaises(ValueError):self.prepare.replace('x x','x','y')

    def test_fixture_guards_prevent_product_builds(self):
        for file in ('test-keeper-stop-expected.c','test-keeper-stop-expected-client.c'):
            p=subprocess.run(['gcc','-std=c11','-fsyntax-only','-I'+str(self.output),str(DRAFT/file)],
                capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0);self.assertIn('fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
