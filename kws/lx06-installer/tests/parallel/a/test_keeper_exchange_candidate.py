"""Original keeper exchange candidate; actual private sockets, no daemon/jobs."""
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import test_keeper_readback_draft as prior

ROOT, DRAFT = prior.ROOT, prior.DRAFT
SOURCE = ROOT/'kws/lx06-installer/hooks/robust/keeper_client.h'
spec = importlib.util.spec_from_file_location('keeper_exchange',DRAFT/'prepare-keeper-exchange.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class KeeperExchangeCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.geteuid()!=0:
            raise AssertionError('root required for the original SO_PEERCRED client, no skip')
        cls.temp=tempfile.TemporaryDirectory(prefix='lx06-exchange-',dir='/tmp')
        cls.addClassCleanup(cls.temp.cleanup);cls.work=Path(cls.temp.name)
        cls.socket=cls.work/'peer.sock';cls.candidate=cls.work/'candidate'
        cls.metadata=prepare.prepare(SOURCE,cls.candidate)
        cls.original_sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        cls.executed=[];cls.commands=[];cls.artifacts=[]
        cls.binaries=[]
        cls.expected=prior.Request(magic=0x4c4b3031,action=1,argc=5,flags=4,
            name=b'ext-00000000000000000000000000000000')
        for i,arg in enumerate((b'/usr/bin/lx06webd',b'--extension-run',b'/tmp/example/input.json',
                                b'/data/uploads/example.sh',b'example-action')):
            cls.expected.argv[i].value=arg
        for name,include,extra in (
            ('original',SOURCE.parent,[]),('candidate',cls.candidate,[]),
            ('sanitized',cls.candidate,['-O1','-g','-fsanitize=address,undefined',
                '-fno-omit-frame-pointer','-fno-pie','-no-pie']),
        ):
            binary=cls.work/('exchange-'+name)
            cmd=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
                 '-DLX06_KEEPER_EXCHANGE_FIXTURE','-DLK_SOCKET="'+str(cls.socket)+'"',
                 '-I'+str(include),*extra,str(DRAFT/'test-keeper-exchange.c'),
                 *['-Wl,--wrap='+n for n in ('clock_gettime','poll','send','recv','getsockopt','close')],
                 '-o',str(binary)]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
            if p.returncode or p.stderr:raise AssertionError(p.stderr)
            cls.commands.append(cmd);cls.artifacts.append(binary);cls.binaries.append(binary)
        # Compile the full original daemon against the candidate header in a
        # private copy. No daemon execution, host link or OEM claim.
        keeper=SOURCE.with_name('keeper.c')
        (cls.candidate/'keeper.c').write_bytes(keeper.read_bytes())
        target=cls.work/'keeper-client-candidate.o'
        cmd=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(SOURCE.parent),
             '-c',str(cls.candidate/'keeper.c'),'-o',str(target)]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
        if p.returncode or p.stderr:raise AssertionError(p.stderr)
        cls.commands.append(cmd);cls.artifacts.append(target)
        webd=ROOT/'kws/lx06-installer/hooks/webd/webd.c'
        (cls.candidate/'webd.c').write_bytes(webd.read_bytes())
        target=cls.work/'webd-client-candidate.o';dependencies=cls.work/'webd-client-candidate.d'
        cmd=['gcc','-std=c11','-O2','-Werror=implicit-function-declaration',
             '-I'+str(webd.parent),'-I'+str(SOURCE.parent),'-MD','-MF',str(dependencies),
             '-c',str(cls.candidate/'webd.c'),'-o',str(target)]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        if p.returncode or p.stderr:raise AssertionError(p.stderr)
        if str(cls.candidate/'keeper_client.h') not in dependencies.read_text():
            raise AssertionError('full Web compilation did not consume candidate client')
        cls.commands.append(cmd);cls.artifacts.extend((target,dependencies))
        if os.environ.get('LX06_KEEPER_EXCHANGE_REPORT'):
            def report():
                paths=[*cls.artifacts,*cls.candidate.iterdir()]
                Path(os.environ['LX06_KEEPER_EXCHANGE_REPORT']).write_text(json.dumps(dict(
                    preparation=cls.metadata,compile_commands=cls.commands,actually_executed=cls.executed,
                    artifacts_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                    original_unchanged=hashlib.sha256(SOURCE.read_bytes()).hexdigest()==cls.original_sha,
                    actual_private_seqpacket=True,actual_keeper_daemon=False,actual_jobs_started=False),indent=2)+'\n')
            cls.addClassCleanup(report)

    def execute(self,binary,scenario='normal',payload=None,delay=0,missing=False):
        r=prior.Reply(magic=0x4c4b3031,jobs=1,pid=1234,start_ticks=0x100000001)
        r.job[0]=prior.Job(pid=1234,start_ticks=r.start_ticks,uid=61000,name=self.expected.name)
        env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
        def call():
            p=subprocess.run([str(binary),scenario],capture_output=True,text=True,timeout=4,env=env)
            self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
            return p
        if missing:
            p=call();calls=0
        else:
            with prior.Peer(self.socket,bytes(r) if payload is None else payload,delay=delay,
                            expected=bytes(self.expected),allow_empty=True,allow_disconnect=True) as peer:
                p=call()
            calls=peer.calls
        result={k:int(v) for k,v in (item.split('=') for item in p.stdout.split())}
        self.assertEqual(result['fd_delta'],0)
        self.executed.append(dict(binary=binary.name,scenario=scenario,result=result,
                                  actual_requests_received=calls,stderr_empty=True))
        return result,calls

    def refusal(self,scenario,error,*,sends=0,receives=0,**kwargs):
        for binary in self.binaries[1:]:
            r,calls=self.execute(binary,scenario,**kwargs)
            self.assertEqual((r['rc'],r['error'],r['cleared']),(-1,error,1),r)
            self.assertEqual((r['sends'],r['receives']),(sends,receives),r)
            self.assertLessEqual(calls,1)

    def test_original_ready_deadline_race_sends_but_candidate_refuses_before_send(self):
        r,calls=self.execute(self.binaries[0],'ready-expired')
        self.assertEqual((r['sends'],calls),(1,1));self.refusal('ready-expired',errno.ETIMEDOUT)

    def test_original_late_reply_accepted_but_candidate_clears_identity(self):
        r,calls=self.execute(self.binaries[0],'reply-expired')
        self.assertEqual((r['rc'],r['pid'],calls),(0,1234,1))
        self.refusal('reply-expired',errno.ETIMEDOUT,sends=1,receives=1)

    def test_completed_close_crossing_deadline_cannot_report_success(self):
        r,_=self.execute(self.binaries[0],'close-expired');self.assertEqual(r['rc'],0)
        self.refusal('close-expired',errno.ETIMEDOUT,sends=1,receives=1)

    def test_successful_exchange_preserves_full_64bit_identity_and_single_request(self):
        for binary in self.binaries:
            r,calls=self.execute(binary)
            self.assertEqual((r['rc'],r['error'],r['pid'],r['ticks'],r['uid'],calls),
                             (0,0,1234,0x100000001,61000,1))
            self.assertEqual((r['sends'],r['receives'],r['closes']),(1,1,1))

    def test_readiness_clock_failure_refuses_before_send(self):
        self.refusal('ready-clock-failed',errno.EIO)

    def test_reply_clock_failure_clears_full_reply(self):
        self.refusal('reply-clock-failed',errno.EIO,sends=1,receives=1)

    def test_initial_clock_failure_and_invalid_budget_clear_old_reply(self):
        self.refusal('initial-clock-failed',errno.EIO,missing=True)
        self.refusal('bad-budget',errno.EINVAL,missing=True)

    def test_absolute_deadline_addition_overflow_refuses_before_socket(self):
        self.refusal('overflow',errno.EOVERFLOW,missing=True)

    def test_poll_eintr_does_not_reset_whole_exchange_budget(self):
        self.refusal('interrupt-budget',errno.ETIMEDOUT)

    def test_request_send_interrupt_or_again_never_retried(self):
        self.refusal('send-interrupt',errno.EINTR,sends=1)
        self.refusal('send-again',errno.EAGAIN,sends=1)

    def test_reply_interrupt_consumes_exchange_without_resend(self):
        self.refusal('recv-interrupt',errno.EINTR,sends=1,receives=1)

    def test_lost_response_is_timeout_not_automatic_second_start(self):
        self.refusal('normal',errno.ETIMEDOUT,sends=1,delay=.2)

    def test_missing_socket_and_nonroot_peer_never_send(self):
        self.refusal('normal',errno.ENOENT,missing=True)
        self.refusal('wrong-peer',errno.EPERM)

    def test_short_oversized_magic_jobs_errors_clear_reply(self):
        good=prior.Reply(magic=0x4c4b3031,pid=1234,start_ticks=0x100000001)
        variants=[(bytes(good)[:-1],errno.EPROTO),(bytes(good)+b'x',errno.EPROTO)]
        for key,value,error in (('magic',0,errno.EPROTO),('jobs',9,errno.EPROTO),
                                ('error',errno.EBUSY,errno.EBUSY),('error',-1,errno.EPROTO)):
            r=prior.Reply.from_buffer_copy(bytes(good));setattr(r,key,value);variants.append((bytes(r),error))
        for payload,error in variants:self.refusal('normal',error,sends=1,receives=1,payload=payload)

    def test_source_drift_destinations_and_abi_guard(self):
        source=self.work/'drift.h';source.write_bytes(SOURCE.read_bytes()+b'\n')
        with self.assertRaises(ValueError):prepare.prepare(source,self.work/'refused')
        for dest in (self.candidate,ROOT/'_input/refuse-exchange',Path('/tmp/refuse-exchange')):
            with self.assertRaises(ValueError):prepare.prepare(SOURCE,dest)
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),self.original_sha)
        self.assertIn('original_clock_lf_sha256',self.metadata)

    def test_native_driver_without_fixture_guard_refuses_compile(self):
        p=subprocess.run(['gcc','-std=c11','-fsyntax-only','-I'+str(SOURCE.parent),
                          str(DRAFT/'test-keeper-exchange.c')],capture_output=True,text=True,timeout=10)
        self.assertNotEqual(p.returncode,0)
        self.assertIn('keeper exchange driver is fixture-only',p.stderr)

    def test_review_patch_applies_exactly_one_header(self):
        with tempfile.TemporaryDirectory(prefix='apply-',dir=self.work) as path:
            root=Path(path);target=root/SOURCE.relative_to(ROOT);target.parent.mkdir(parents=True)
            target.write_bytes(SOURCE.read_bytes().replace(b'\r\n',b'\n'))
            p=subprocess.run(['patch','-p1','--batch','--forward','-i',str(self.candidate/'keeper-exchange.patch')],
                             cwd=root,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertEqual(target.read_bytes(),(self.candidate/'keeper_client.h').read_bytes())
        golden=DRAFT/'rev13-keeper-exchange.patch'
        self.assertEqual(golden.read_bytes(),(self.candidate/'keeper-exchange.patch').read_bytes())


if __name__=='__main__':unittest.main()
