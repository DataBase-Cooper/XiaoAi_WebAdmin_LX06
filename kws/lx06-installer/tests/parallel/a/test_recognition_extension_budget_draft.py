"""Whole-owner elapsed and call budget over the original private exchange."""
import ctypes as C
import errno
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_exchange_draft as prior
import test_keeper_readback_draft as readback


class RecognitionExtensionBudget(prior.RecognitionExtensionExchange):
    prepare_file = 'prepare-extension-budget.py'
    client_file = 'test-extension-budget-client.c'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rxb_config.argtypes=[C.c_int64,C.c_uint]
        cls.lib.rxb_fault.argtypes=[C.c_int,C.c_int]
        cls.lib.rxb_value.argtypes=[C.c_int];cls.lib.rxb_value.restype=C.c_int64
        cls.probes=[]
        flags=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
            '-DLX06_KEEPER_SESSION_FIXTURE','-DLK_SOCKET="'+str(cls.socket)+'"',
            '-I'+str(cls.composed/'client')]
        for name,extra in (('normal',[]),('sanitized',prior.SANITIZE)):
            target=cls.work/('budget-probe-'+name)
            cls.compile([*flags,*extra,str(prior.DRAFT/'test-extension-budget.c'),'-o',str(target)])
            cls.probes.append(target)
        cls.relative=[]
        for name,extra in (('normal',[]),('sanitized',prior.SANITIZE)):
            target=cls.work/('budget-relative-'+name)
            cls.compile([*flags,*extra,'-DLX06_KEEPER_EXCHANGE_FIXTURE',
                str(prior.DRAFT/'test-keeper-exchange.c'),
                *['-Wl,--wrap='+n for n in ('clock_gettime','poll','send','recv','getsockopt','close')],
                '-o',str(target)])
            cls.relative.append(target)

    def setUp(self):
        super().setUp()
        self.assertEqual(self.lib.rxb_value(0),0)
        self.assertEqual(self.lib.rxb_config(2000,128),0)

    def stage(self,mode='normal',*,observe=None,after=None,allocation_fault=0,**kwargs):
        errors=[];seen=[];receipt=prior.prior.Receipt(*([77]*6))
        before=self.visible(),(self.cache/'dynamic.json').read_bytes()
        fd_before=len(os.listdir('/proc/self/fd'))
        with self.session_peer(mode) as control:
            @prior.prior.Observe
            def observer(p,ctx):
                try:
                    seen.append(C.cast(p,C.c_void_p).value)
                    self.assertEqual(self.lib.rxrt_current(p),0)
                    return 0 if observe is None else observe(p,control)
                except BaseException as error:errors.append(error);return -1
            def launch(v):
                self.lib.rxrt_scope_fault(allocation_fault)
                try:rc=self.lib.rxx_consume(v,observer,None,C.byref(receipt))
                finally:self.lib.rxrt_scope_fault(0)
                if after:after(v,control)
                return rc
            result=self.launch_stage(observe=launch,**kwargs)
            stats=self.control(control,'stats')
            values=[self.lib.rxb_value(i) for i in range(6)]
            self.assertEqual((stats['fd_delta'],values[0],values[5]),(0,0,0))
            self.assertEqual(values[2:5],[stats['statuses']+stats['starts'],stats['starts'],stats['statuses']])
            self.executed.append(dict(method=self.id(),mode=mode,stats=stats,
                budget=dict(active=values[0],failure=values[1],calls=values[2],starts=values[3],statuses=values[4]),
                outer=result[0],receipt={n:getattr(receipt,n) for n,_ in receipt._fields_}))
        if errors:raise errors[0]
        self.assertEqual(len(os.listdir('/proc/self/fd')),fd_before)
        self.assertEqual(self.lib.rxrt_active(),0)
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
        self.clean()
        return result[0],receipt,seen,stats

    def test_call_cap_before_start_never_submits_or_retries(self):
        self.assertEqual(self.lib.rxb_config(2000,3),0)
        rc,r,seen,s=self.stage()
        self.assertNotEqual(rc,0)
        self.assertEqual((s['starts'],s['statuses'],seen,r.attempted),(0,3,[],77))
        self.assertEqual(self.lib.rxb_value(1),errno.E2BIG)

    def test_call_cap_after_start_closes_phase_without_stop(self):
        self.assertEqual(self.lib.rxb_config(2000,60),0)
        rc,r,seen,s=self.stage()
        self.assertEqual((rc,r.start_valid,s['starts'],s['stops']),(1,1,1,0))
        self.assertEqual(s['starts']+s['statuses'],60)
        self.assertEqual(self.lib.rxb_value(1),errno.E2BIG)

    def test_cumulative_elapsed_is_shared_before_start(self):
        self.assertEqual(self.lib.rxb_config(100,128),0);self.lib.rxb_fault(3,10)
        rc,r,seen,s=self.stage()
        self.assertNotEqual(rc,0);self.assertEqual((s['starts'],r.attempted,seen),(0,77,[]))
        self.assertGreater(s['statuses'],0);self.assertLessEqual(s['statuses'],10)
        self.assertEqual(self.lib.rxb_value(1),errno.ETIMEDOUT)

    def test_late_start_reply_cannot_grant_identity_or_later_status_adoption(self):
        self.lib.rxb_fault(4,10000)
        rc,r,seen,s=self.stage()
        self.assertEqual((rc,r.start_returned,r.start_valid,seen,s['starts'],s['post'],s['metadata'],s['stops']),
                         (1,0,0,[],1,0,2,0))
        self.assertEqual((s['pid'],s['ticks']),(1234,0x100000001))
        self.assertEqual(self.lib.rxb_value(1),errno.ETIMEDOUT)

    def test_late_outer_unwind_fails_even_after_successful_inner_receipt(self):
        rc,r,seen,s=self.stage(after=lambda v,c:self.lib.rxb_fault(1,10000))
        self.assertEqual((rc,r.entered,r.current_failed,len(seen),s['starts'],s['stops']),(1,1,0,1,1,0))
        self.assertEqual(self.lib.rxb_value(1),errno.ETIMEDOUT)

    def test_elapsed_clock_error_and_rollback_latch_under_same_owner(self):
        for kind,value,error in ((1,10000,errno.ETIMEDOUT),(2,1,errno.EIO),(1,-1000000,errno.EIO)):
            self.session.load();self.assertEqual(self.lib.rxb_config(2000,128),0)
            def observe(p,c):
                before=self.lib.rxb_value(2);until=self.lib.rxb_value(5)
                self.lib.rxb_fault(kind,value)
                self.assertLess(self.lib.rxrt_current(p),0)
                self.lib.rxb_fault(kind,0)
                self.assertLess(self.lib.rxrt_current(p),0)
                self.assertEqual((self.lib.rxb_value(2),self.lib.rxb_value(5)),(before,until))
                self.assertEqual(self.lib.rxb_value(1),error);return 0
            rc,r,_,s=self.stage(observe=observe)
            self.assertEqual((rc,r.current_failed,s['starts'],s['stops']),(1,1,1,0))

    def test_borrow_cannot_reset_or_extend_current_budget(self):
        def observe(p,c):
            until=self.lib.rxb_value(5)
            self.assertLess(self.lib.rxb_begin(),0)
            self.assertLess(self.lib.rxb_config(100000,100000),0)
            self.assertEqual(self.lib.rxb_value(5),until)
            self.assertEqual(self.lib.rxrt_current(p),0);return 0
        self.assertEqual(self.stage(observe=observe)[0],0)

    def test_begin_overflow_and_clock_failure_have_zero_exchange(self):
        for overflow in (True,False):
            self.session.load()
            self.assertEqual(self.lib.rxb_config(0x7fffffffffffffff if overflow else 2000,128),0)
            if not overflow:self.lib.rxb_fault(2,1)
            rc,r,seen,s=self.stage()
            self.assertNotEqual(rc,0)
            self.assertEqual((r.attempted,seen,s['starts'],s['statuses']),(77,[],0,0))

    def test_independent_next_owner_gets_fresh_budget_after_closed_attempt(self):
        self.assertEqual(self.lib.rxb_config(2000,1),0)
        self.assertNotEqual(self.stage()[0],0)
        self.session.load();self.assertEqual(self.lib.rxb_config(2000,128),0)
        self.assertEqual(self.stage()[0],0)

    def test_native_budget_failures_normal_and_sanitized(self):
        for binary,server in zip(self.probes,self.servers):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(binary)],capture_output=True,text=True,timeout=15,
                    env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertIn('budget_cases=14 fd_delta=0 sticky_failure=1',p.stdout)
                s=self.control(control,'stats')
                self.assertEqual((s['starts'],s['statuses'],s['stops'],s['fd_delta']),(0,28,0,0))
                self.executed.append(dict(runner=binary.name,server=server.name,stdout=p.stdout,stats=s))

    def test_absolute_candidate_keeps_abi_and_relative_compatibility(self):
        text=(self.composed/'client/keeper_client.h').read_text()
        source=(prior.KEEPER.with_name('keeper_client.h')).read_text()
        prefix=source[:source.index('static inline int64_t lk_now_ms')]
        self.assertTrue(text.startswith(prefix))
        self.assertIn('return lk_call_until(req,reply,now+timeout_ms);',text)
        self.assertTrue(self.pins['whole_owner_budget']['relative_compatibility'])

    def test_relative_entry_preserves_deadline_races_and_reply_clearing(self):
        expected=readback.Request(magic=0x4c4b3031,action=1,argc=5,flags=4,
            name=b'ext-00000000000000000000000000000000')
        for i,arg in enumerate((b'/usr/bin/lx06webd',b'--extension-run',b'/tmp/example/input.json',
                                b'/data/uploads/example.sh',b'example-action')):
            expected.argv[i].value=arg
        reply=readback.Reply(magic=0x4c4b3031,jobs=1,pid=1234,start_ticks=0x100000001)
        reply.job[0]=readback.Job(pid=1234,start_ticks=reply.start_ticks,uid=61000,name=expected.name)
        for binary in self.relative:
            for scenario,error in (('normal',0),('ready-expired',errno.ETIMEDOUT),
                    ('reply-expired',errno.ETIMEDOUT),('close-expired',errno.ETIMEDOUT),
                    ('interrupt-budget',errno.ETIMEDOUT),('reply-clock-failed',errno.EIO)):
                with readback.Peer(self.socket,bytes(reply),expected=bytes(expected),
                                   allow_empty=True,allow_disconnect=True) as peer:
                    p=subprocess.run([str(binary),scenario],capture_output=True,text=True,timeout=5,
                        env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                    self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                result={k:int(v) for k,v in (item.split('=') for item in p.stdout.split())}
                self.assertEqual((result['rc'],result['error'],result['fd_delta']),(-1 if error else 0,error,0))
                self.assertEqual(result['cleared'],int(bool(error)))
                self.assertLessEqual(peer.calls,1)
                if not error:self.assertEqual((result['pid'],result['ticks']),(1234,0x100000001))
                self.executed.append(dict(runner=binary.name,scenario=scenario,result=result,actual_requests=peer.calls))

    def test_budget_sources_refuse_without_guard(self):
        for name in ('test-extension-budget.c','test-extension-budget-client.c'):
            p=subprocess.run(['gcc','-fsyntax-only','-I'+str(prior.KEEPER.parent),
                '-I'+str(self.composed/'client'),str(prior.DRAFT/name)],capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0);self.assertIn('fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
