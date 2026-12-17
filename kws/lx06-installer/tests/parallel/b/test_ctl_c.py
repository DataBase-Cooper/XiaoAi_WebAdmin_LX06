"""LX06_TEST_FIXTURE_ONLY: T19 C lifecycle, injected A/transport callbacks."""
import ctypes as C
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_contracts import ROOT

BRIDGE=ROOT.parents[2]/'runtime/dialogue-core/bridge'
FIXTURE=Path(__file__).parent/'shared/ctl_fixture.c'
IDLE,ACTIVE,QUIET,WINDOW,RELEASE,START,WORK,WORK_DRAIN,RESUMING,DRAINING,CLOSED=range(11)
TIMEOUT,MISS,ASR,EXIT,OP,FLOW,END=range(1,8)
READY,LEDGER,FLOW_DONE,FAILED=range(1,5)
def encoded(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()

class CtlC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp')
        cls.production=[ROOT/'caps.c',ROOT/'caps_json.c',BRIDGE/'wire.c',BRIDGE/'ctl.c']
        cls.sources=[str(p) for p in cls.production]+[str(FIXTURE)]
        lib=Path(cls.tmp.name)/'ctl.so'
        subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared',*cls.sources,'-o',str(lib)],check=True,capture_output=True)
        cls.lib=C.CDLL(str(lib));cls.lib.fixture_size.restype=C.c_size_t;cls.lib.fixture_ctl_size.restype=C.c_size_t
        U=C.c_uint64;P=C.c_void_p;N=C.c_size_t;I=C.c_int
        signatures={'init':[P],'caps':[P,U,P,N],'begin':[P,U,U,U,C.c_char_p,I,I,C.c_uint,C.c_uint],
                    'state':[P,U,U,U,P,N],'barge':[P,U,U,U],'window':[P,U,U,U,I,P,N],
                    'work':[P,U,U,U,U,I,I,P,N],'resumed':[P,U,U,U,U],'official':[P,U,U,I],
                    'disconnect':[P,U,U,U],'poll':[P,U,U],'option':[P,C.c_uint,I],
                    'get':[P,C.c_uint],'count':[P,C.c_uint],'frame':[P,C.c_uint]}
        for n in ('clear','forget','erased','clean','restored','request','error'):signatures[n]=[P]
        for n,args in signatures.items():getattr(cls.lib,'fixture_'+n).argtypes=args
        for n in ('restored','request','error'):getattr(cls.lib,'fixture_'+n).restype=C.c_char_p
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.s=C.create_string_buffer(self.lib.fixture_size());self.assertEqual(self.call('init'),1)
        self.caps=json.loads((ROOT/'caps.fixture.json').read_bytes())
        self.caps['apps'][0]['session']={'cancel':'pause_hold'}
        self.load()
    def call(self,n,*args):return getattr(self.lib,'fixture_'+n)(self.s,*args)
    def load(self):
        b=encoded(self.caps);self.assertEqual(self.call('caps',7,b,len(b)),1)
    def begin(self,run=1,now=100,declared=1,end=0,app=b'demo',start=5000,max_ms=10000):
        return self.call('begin',run,7,now,app,declared,end,start,max_ms)
    def get(self,k=0):return self.call('get',k)
    def count(self,k):return self.call('count',k)
    def option(self,k,value):self.call('option',k,value)
    def poll(self,now=102,run=1):return self.call('poll',run,now)
    def frames(self):return [self.call('frame',i) for i in range(self.get(2))]
    def snapshot(self,state,now=100,run=1,epoch=7):
        b=state if isinstance(state,bytes) else encoded(state)
        return self.call('state',run,epoch,now,b,len(b))
    def barge(self,now=100,cycle=1,run=1):return self.call('barge',run,cycle,now)
    def listening(self,state=None,end=0):
        self.assertEqual(self.begin(end=end),1)
        if state is not None:self.assertEqual(self.snapshot(state),1)
        self.assertEqual(self.barge(),QUIET);self.assertEqual(self.poll(100),WINDOW)
    def event(self,kind=TIMEOUT,request=None,now=101,run=1,cycle=1):
        b=None if request is None else request if isinstance(request,bytes) else encoded(request)
        return self.call('window',run,cycle,now,kind,b,0 if b is None else len(b))
    def request(self,action='demo.search',**patch):
        return dict(action=action,epoch=7,script_id='fixture',command_id='01939000-0000-7000-8000-000000000001',
                    wake_source='local',params={'query':'fixture'},**patch)
    def working(self,action='demo.search',params=None,end=0):
        self.listening(end=end)
        req=self.request(action)
        if params is not None:req['params']=params
        self.assertEqual(self.event(OP,req),RELEASE);self.assertEqual(self.poll(101),WORK)
    def result(self,proof=READY,state=None,now=102,ended=0,job=1,cycle=1,run=1):
        b=None if state is None else state if isinstance(state,bytes) else encoded(state)
        return self.call('work',run,cycle,job,now,proof,ended,b,0 if b is None else len(b))
    def resumed(self,now=103,cycle=1,run=1,epoch=7):return self.call('resumed',run,cycle,epoch,now)

    def test_undeclared_keeps_legacy_with_no_io(self):
        self.assertEqual(self.begin(declared=0),1);self.assertEqual(self.barge(),0)
        self.assertEqual(self.poll(),ACTIVE);self.assertEqual(self.frames(),[])
        self.assertEqual(sum(self.count(i) for i in range(8)),0)

    def test_effective_config_bounds_and_current_session_cancel(self):
        for patch in ({'declared':2},{'end':-1},{'start':999},{'start':15001},{'max_ms':2999},{'max_ms':15001},{'app':b'unknown'}):
            self.assertEqual(self.begin(**patch),-1)
        del self.caps['apps'][0]['session'];self.load();self.assertEqual(self.begin(),-1)
        self.assertEqual(self.begin(declared=0),1)

    def test_quiesce_before_window_and_no_repeated_cancel(self):
        self.begin();self.option(1,0);self.assertEqual(self.barge(),QUIET)
        self.assertEqual(self.count(0),1);self.assertEqual(self.frames(),[3]);self.assertEqual(self.poll(),QUIET)
        self.assertEqual(self.barge(now=103,cycle=2),-1);self.assertEqual(self.count(1),0)
        self.option(1,1);self.assertEqual(self.poll(104),WINDOW);self.assertEqual(self.frames(),[3])
        self.assertEqual((self.get(3),self.get(4)),(5000,10000))

    def test_quiet_timeout_actual_owned_cleanup_not_false_release(self):
        self.begin();self.option(1,0);self.option(8,0);self.barge()
        self.assertEqual(self.poll(1100),DRAINING);self.assertEqual(self.count(1),0)
        self.assertEqual(self.frames(),[3,5]);self.assertEqual(self.call('error'),b'op_timeout')
        self.assertEqual(self.poll(7100),DRAINING);self.assertEqual(self.call('clear'),0)
        self.option(8,1);self.assertEqual(self.poll(7101),CLOSED)

    def test_timeout_preserves_opaque_s0_and_waits_resumed(self):
        for state in (b'{ "mode" : "playing", "unknown": [1,true] }',b'{"mode":"paused"}'):
            self.setUp();self.listening(state);self.event();self.assertEqual(self.poll(),RESUMING)
            self.assertEqual(self.frames(),[3,4]);self.assertEqual(self.count(5),0)
            self.assertEqual(self.resumed(),ACTIVE);self.assertEqual(self.call('restored'),state)
            self.assertEqual(self.count(7),0);self.assertEqual(self.call('clean'),1)

    def test_window_release_before_resume_and_one_close(self):
        self.listening({'opaque':1});self.option(3,0);self.event()
        self.assertEqual(self.count(2),1);self.assertEqual(self.poll(),RELEASE);self.assertEqual(self.frames(),[3])
        self.assertEqual(self.poll(103),RELEASE);self.assertEqual(self.count(2),1)
        self.option(3,1);self.assertEqual(self.poll(104),RESUMING)

    def test_window_release_timeout_keeps_draining_until_actual_reap(self):
        self.listening();self.option(3,0);self.event();self.assertEqual(self.poll(1101),DRAINING)
        self.assertEqual(self.count(2),1);self.assertEqual(self.count(3),0);self.assertEqual(self.count(5),0)
        self.assertEqual(self.poll(7101),DRAINING);self.option(3,1);self.assertEqual(self.poll(7102),CLOSED)

    def test_window_release_is_required_before_any_open(self):
        self.listening();self.option(3,0);self.event(OP,self.request());self.assertEqual(self.poll(),RELEASE)
        self.assertEqual(self.count(3),0);self.assertEqual(self.count(2),1)
        self.option(3,1);self.assertEqual(self.poll(103),WORK);self.assertEqual(self.count(3),1)

    def test_open_uncertainty_closes_and_waits_window_reaped(self):
        self.begin();self.option(2,-1);self.option(3,0);self.barge();self.assertEqual(self.poll(100),DRAINING)
        self.assertEqual(self.count(2),1);self.option(3,1);self.assertEqual(self.poll(101),CLOSED)

    def test_outer_watchdog_delegates_speech_timer_to_A(self):
        self.listening();self.assertEqual(self.poll(15099),WINDOW)
        self.assertEqual(self.poll(15100),RESUMING);self.assertEqual(self.count(2),1)
        self.assertEqual(self.frames(),[3,4])

    def test_miss_and_asr_failure_enqueue_notice_then_configured_fallback(self):
        for kind in (MISS,ASR):
            self.setUp();self.listening();self.event(kind);self.assertEqual(self.poll(),RESUMING)
            self.assertEqual(self.count(7),1);self.assertEqual(self.count(8),kind)
        self.setUp();self.listening(end=1);self.event(MISS);self.assertEqual(self.poll(),CLOSED)
        self.assertEqual(self.frames(),[3,5])

    def test_full_open_shared_caps_admission_scope_and_exact_params(self):
        bad=[dict(action='alien.search'),dict(params={'query':True}),dict(script_id='other'),dict(epoch=8),dict(target='other')]
        for patch in bad:
            self.setUp();self.listening();req=self.request();req.update(patch)
            self.assertEqual(self.event(OP,req),RELEASE);self.assertEqual(self.poll(),RESUMING)
            self.assertEqual(self.count(3),0);self.assertEqual(self.call('error'),b'unsupported')
        self.setUp();self.working();self.assertEqual(json.loads(self.call('request'))['params'],{'query':'fixture'})

    def test_ready_keep_actual_result_and_work_reap_before_resume(self):
        self.working();self.option(5,0);self.assertEqual(self.result(state={'actual':'target'}),WORK_DRAIN)
        self.assertEqual(self.poll(),WORK_DRAIN);self.assertEqual(self.frames(),[3])
        self.option(5,1);self.assertEqual(self.poll(103),RESUMING)
        self.assertEqual(self.resumed(104),ACTIVE);self.assertEqual(json.loads(self.call('restored')),{'actual':'target'})
        self.assertEqual(self.count(4),0)

    def test_ack_progress_invalid_proof_never_terminal(self):
        self.working()
        for proof in (0,99,LEDGER,FLOW_DONE):self.assertEqual(self.result(proof),-1)
        self.assertEqual(self.get(),WORK);self.assertEqual(self.frames(),[3])

    def test_oneway_needs_original_durable_ledger_attestation(self):
        self.caps['apps'][0]['ops'][0].update(oneway=True,**{'async':True});self.load();self.working()
        self.assertEqual(self.result(READY),-1);self.assertEqual(self.result(LEDGER),WORK_DRAIN)
        self.assertEqual(self.poll(),RESUMING)

    def test_end_session_is_caps_driven_and_no_resume(self):
        self.working('demo.choose',{'index':1});self.result();self.assertEqual(self.poll(),CLOSED)
        self.assertEqual(self.frames(),[3,5]);self.assertEqual(self.count(5),0)

    def test_explicit_exit_end_op_once_then_teardown(self):
        self.caps['apps'][0]['session']['end_op']='choose';self.load();self.listening();self.event(EXIT)
        self.assertEqual(self.poll(),WORK);self.assertEqual(self.call('request'),b'choose');self.assertEqual(self.count(10),END)
        self.result();self.assertEqual(self.poll(),CLOSED);self.assertEqual(self.count(3),1)

    def test_end_op_timeout_waits_reap_without_resume_or_retry(self):
        self.caps['apps'][0]['session']['end_op']='choose';self.load();self.listening();self.event(EXIT)
        self.assertEqual(self.poll(),WORK);self.option(5,0);self.assertEqual(self.poll(10102),WORK_DRAIN)
        self.assertEqual(self.count(4),1);self.assertEqual(self.count(3),1);self.assertEqual(self.frames(),[3])
        self.option(5,1);self.assertEqual(self.poll(10103),CLOSED);self.assertEqual(self.frames(),[3,5])

    def test_already_executing_end_op_is_not_duplicated(self):
        self.caps['apps'][0]['session']['end_op']='choose';self.load();self.working('demo.choose',{'index':1})
        self.result();self.assertEqual(self.poll(),CLOSED);self.assertEqual(self.count(3),1)

    def test_oneway_end_op_requires_ledger_and_timeout_does_not_retry(self):
        self.caps['apps'][0]['session']['end_op']='choose';self.caps['apps'][0]['ops'][1]['oneway']=True
        self.load();self.listening();self.event(EXIT);self.assertEqual(self.poll(),WORK)
        self.assertEqual(self.result(READY),-1);self.assertEqual(self.result(LEDGER),WORK_DRAIN)
        self.assertEqual(self.poll(),CLOSED);self.assertEqual(self.count(3),1)

    def test_op_timeout_resume_and_end_wait_for_cancel_reap(self):
        for end in (0,1):
            self.setUp();self.working(end=end);self.option(5,0)
            self.assertEqual(self.poll(5101),WORK_DRAIN);self.assertEqual(self.count(4),1)
            self.assertEqual(self.poll(5102),WORK_DRAIN);self.assertEqual(self.count(4),1)
            self.option(5,1);self.assertEqual(self.poll(5103),CLOSED if end else RESUMING)

    def test_busy_until_deadline_and_uncertainty_not_retried(self):
        self.listening();self.event(OP,self.request());self.option(4,0);self.assertEqual(self.poll(),START)
        self.assertEqual(self.get(5),5000);self.assertEqual(self.poll(103),START);self.assertEqual(self.count(3),2)
        self.assertEqual(self.poll(5102),RESUMING);self.assertEqual(self.count(3),2)
        self.setUp();self.listening();self.event(OP,self.request());self.option(4,-1);self.option(5,0)
        self.assertEqual(self.poll(),WORK_DRAIN);self.assertEqual(self.poll(103),WORK_DRAIN)
        self.assertEqual(self.count(3),1);self.assertEqual(self.count(4),1)

    def test_flow_terminal_adapter_and_end_boundary(self):
        self.listening();self.event(FLOW);self.assertEqual(self.poll(),WORK)
        self.assertEqual(self.result(READY),-1);self.assertEqual(self.result(FLOW_DONE,ended=1),WORK_DRAIN)
        self.assertEqual(self.poll(),CLOSED);self.assertEqual(self.count(10),FLOW)

    def test_completed_ending_flow_does_not_repeat_declared_end_op(self):
        self.caps['apps'][0]['session']['end_op']='choose';self.load()
        self.listening();self.event(FLOW);self.assertEqual(self.poll(),WORK)
        self.assertEqual(self.result(FLOW_DONE,ended=1),WORK_DRAIN)
        self.assertEqual(self.poll(),CLOSED)
        self.assertEqual(self.count(3),1);self.assertNotIn(4,self.frames())

    def test_official_switch_off_ignored_and_enabled_preempts_window(self):
        self.listening();self.assertEqual(self.call('official',1,101,0),0);self.assertEqual(self.get(),WINDOW)
        self.option(3,0);self.assertEqual(self.call('official',1,101,1),DRAINING)
        self.assertEqual(self.count(2),1);self.assertEqual(self.frames(),[3,46])
        self.call('official',1,102,1);self.assertEqual(self.frames(),[3,46]);self.assertEqual(self.count(6),1)
        self.assertEqual(self.poll(103),DRAINING);self.option(3,1);self.assertEqual(self.poll(104),CLOSED)

    def test_official_work_preemption_cancels_once_and_skips_end_op(self):
        self.caps['apps'][0]['session']['end_op']='choose';self.load();self.working();self.option(5,0)
        self.call('official',1,103,1);self.assertEqual(self.count(4),1);self.assertEqual(self.count(3),1)
        self.assertEqual(self.poll(104),DRAINING);self.option(5,1);self.assertEqual(self.poll(105),CLOSED)
        self.assertEqual(self.frames(),[3,46]);self.assertEqual(self.call('erased'),1)

    def test_official_priority_during_local_failure_drain(self):
        self.begin();self.option(1,0);self.option(8,0);self.barge();self.assertEqual(self.poll(1100),DRAINING)
        self.assertEqual(self.call('official',1,1101,1),DRAINING);self.assertEqual(self.frames(),[3,5,46])
        self.assertEqual(self.count(6),1);self.assertEqual(self.count(0),2)
        self.call('official',1,1102,1);self.assertEqual(self.frames(),[3,5,46])

    def test_send_and_restore_failure_keep_local_gates_closed(self):
        self.begin();self.option(6,-1);self.assertEqual(self.barge(),DRAINING)
        self.assertEqual(self.count(1),0);self.assertEqual(self.poll(),CLOSED)
        self.setUp();self.listening();self.event();self.option(6,-1);self.assertEqual(self.poll(),CLOSED)
        self.assertEqual(self.count(5),0)
        self.setUp();self.listening();self.event();self.poll();self.option(7,-1)
        self.assertEqual(self.resumed(),DRAINING);self.assertEqual(self.poll(104),CLOSED)

    def test_disconnect_or_caps_loss_never_restores_state(self):
        for phase in ('active','window','work','resuming'):
            self.setUp()
            if phase=='work':self.working()
            else:
                self.listening({'opaque':1})
                if phase=='resuming':self.event();self.poll()
            self.call('forget');self.assertEqual(self.poll(104),CLOSED)
            self.assertNotIn(5,self.frames());self.assertEqual(self.count(5),0);self.assertEqual(self.call('erased'),1)

    def test_stale_run_cycle_epoch_job_cannot_mutate_clock_or_current_work(self):
        self.working();huge=2**64-1
        self.assertEqual(self.result(now=huge,job=2),-1);self.assertEqual(self.result(now=huge,cycle=2),-1)
        self.assertEqual(self.result(now=huge,run=2),-1);self.assertEqual(self.poll(huge,run=2),-1)
        self.assertEqual(self.snapshot({},now=huge,epoch=8),-1)
        self.assertEqual(self.call('disconnect',1,8,huge),-1)
        self.assertEqual(self.result(now=103),WORK_DRAIN);self.assertEqual(self.poll(104),RESUMING)

    def test_resumed_deadline_and_clock_rollback_close_without_restoring(self):
        self.listening();self.event();self.poll();self.assertEqual(self.resumed(6102),DRAINING)
        self.assertEqual(self.count(5),0);self.assertEqual(self.poll(6103),CLOSED)
        self.setUp();self.listening();self.assertEqual(self.poll(99),CLOSED);self.assertEqual(self.count(5),0)

    def test_uint64_time_near_limit_no_overflow(self):
        near=2**64-100;self.assertEqual(self.begin(now=near),1);self.assertEqual(self.barge(now=near),QUIET)
        self.assertEqual(self.poll(near),WINDOW);self.event(now=near+1)
        self.assertEqual(self.poll(near+2),RESUMING);self.assertEqual(self.resumed(near+3),ACTIVE)

    def test_snapshot_json_privacy_bounds_and_transactional_rejection(self):
        self.begin();original=b'{ "keep" : [1,2] }';self.assertEqual(self.snapshot(original),1)
        for bad in (b'[]',b'{"x":1,"x":2}',b'{"token":"fixture"}',b'{"nested":{"PHONE_TOKEN":"fixture"}}',b'{"x":"\xff"}',b'{'+b' '*8192+b'}'):
            self.assertEqual(self.snapshot(bad),-1);self.assertEqual(self.call('clean'),1)
        self.barge();self.poll(100);self.event();self.poll();self.resumed()
        self.assertEqual(self.call('restored'),original)

    def test_repeated_cycles_no_window_leak_and_monotonic_identity(self):
        self.begin()
        for i in range(1,21):
            now=100+i*4;self.assertEqual(self.barge(now=now,cycle=i),QUIET);self.assertEqual(self.poll(now),WINDOW)
            self.event(now=now+1,cycle=i);self.assertEqual(self.poll(now+2),RESUMING)
            self.assertEqual(self.resumed(now+3,cycle=i),ACTIVE)
        self.assertEqual(self.count(1),20);self.assertEqual(self.count(2),20)
        self.call('disconnect',1,7,185);self.poll(185);self.assertEqual(self.call('clear'),1)
        self.assertEqual(self.begin(run=1,now=186),-1);self.assertEqual(self.begin(run=2,now=186),1)
        self.assertEqual(self.barge(now=187,cycle=20,run=2),-1)

    def test_all_owner_callbacks_refuse_nested_exit_barge_and_clear(self):
        seen=0
        for point in range(13):
            for outcome in ('keep','exit','timeout','official','miss'):
                with self.subTest(point=point,outcome=outcome):
                    self.setUp();self.option(20,1<<point);self.listening()
                    if outcome=='miss':
                        self.event(MISS);self.assertEqual(self.poll(),RESUMING)
                        self.assertEqual(self.resumed(),ACTIVE)
                        self.call('disconnect',1,7,104);self.poll(104)
                    elif outcome=='exit':
                        self.event(EXIT);self.assertEqual(self.poll(),CLOSED)
                        self.assertEqual(self.frames(),[3,5])
                    else:
                        self.event(OP,self.request());self.assertEqual(self.poll(),WORK)
                        if outcome=='official':
                            self.call('official',1,103,1);self.assertEqual(self.poll(104),CLOSED)
                            self.assertEqual(self.frames(),[3,46])
                        else:
                            if outcome=='timeout':self.assertEqual(self.poll(5102),RESUMING);now=5103
                            else:self.result();self.assertEqual(self.poll(),RESUMING);now=103
                            self.assertEqual(self.resumed(now),ACTIVE)
                            self.call('disconnect',1,7,now+1);self.poll(now+1)
                    seen|=self.get(6)
                    self.assertEqual(self.get(8),0)
                    self.assertEqual(self.get(9),0)
                    self.assertEqual(self.get(),CLOSED)
                    self.assertEqual(self.call('erased'),1)
        self.assertEqual(seen,(1<<13)-1)

    def test_repeated_exit_and_barge_never_resubmit_ending_work(self):
        self.caps['apps'][0]['session']['end_op']='choose';self.load()
        self.option(20,(1<<13)-1);self.listening();self.event(EXIT)
        self.assertEqual(self.poll(),WORK);self.option(5,0)
        for _ in range(32):
            self.assertEqual(self.event(EXIT,now=103),-1)
            self.assertEqual(self.barge(now=103,cycle=2),-1)
            self.assertEqual(self.poll(103),WORK)
        self.assertEqual(self.count(3),1);self.assertEqual(self.count(0),1)
        self.assertEqual(self.result(now=104),WORK_DRAIN)
        for _ in range(32):
            self.event(EXIT,now=105);self.barge(now=105,cycle=2);self.poll(105)
        self.assertEqual(self.get(),WORK_DRAIN);self.assertEqual(self.frames(),[3])
        self.option(5,1);self.assertEqual(self.poll(106),CLOSED)
        self.assertEqual(self.frames(),[3,5]);self.assertEqual(self.count(6),1)
        self.assertEqual(self.get(8),0);self.assertEqual(self.get(9),0)

    def test_guard_does_not_replace_strict_reap_or_six_second_diagnostic(self):
        self.option(20,(1<<13)-1);self.working();self.option(5,0);self.option(8,0)
        self.call('official',1,103,1)
        for proof in (0,-1,2):
            self.option(5,proof);self.assertEqual(self.poll(6103),DRAINING)
            self.assertEqual(self.count(4),1);self.assertEqual(self.count(6),1)
        self.option(5,1);self.assertEqual(self.poll(6104),DRAINING)
        self.assertEqual(self.call('clear'),0);self.option(8,1)
        self.assertEqual(self.poll(6105),CLOSED);self.assertEqual(self.call('clear'),1)
        self.assertEqual(self.frames(),[3,46]);self.assertEqual(self.get(8),0)
        self.assertEqual(self.get(9),0)

    def test_dead_connection_discovered_by_reap_closes_after_callback(self):
        for proof in (0,-1,1,2):
            with self.subTest(proof=proof):
                self.setUp();self.option(20,(1<<13)-1);self.working();self.result()
                self.option(9,2);self.option(5,proof);self.option(8,0)
                self.assertEqual(self.poll(103),DRAINING)
                self.assertEqual(self.get(10),1)
                self.assertEqual(self.frames(),[3]);self.assertEqual(self.count(5),0)
                self.assertEqual(self.count(4),1);self.assertEqual(self.count(6),1)
                self.assertEqual(self.poll(104),DRAINING)
                self.assertEqual(self.get(10),0 if proof==1 else 1)
                self.option(5,1);self.option(8,1);self.assertEqual(self.poll(105),CLOSED)
                self.assertEqual(self.get(8),0);self.assertEqual(self.get(9),0)
                self.assertEqual(self.call('erased'),1)

    def test_callback_guard_resets_for_a_new_command_in_same_session(self):
        self.option(20,(1<<13)-1);self.begin()
        for cycle in range(1,9):
            now=100+cycle*4
            self.assertEqual(self.barge(now=now,cycle=cycle),QUIET);self.poll(now)
            request=self.request();request['command_id']=f'01939000-0000-7000-8000-{cycle:012x}'
            self.event(OP,request,now=now+1,cycle=cycle);self.assertEqual(self.poll(now+1),WORK)
            self.result(now=now+2,cycle=cycle);self.assertEqual(self.poll(now+2),RESUMING)
            self.assertEqual(self.resumed(now+3,cycle=cycle),ACTIVE)
        self.assertEqual(self.count(3),8);self.assertEqual(self.count(5),8)
        self.assertEqual(self.count(0),8);self.assertEqual(self.count(6),0)
        self.assertEqual(self.get(8),0);self.assertEqual(self.get(9),0)

    def arm_loss(self,point,mode):
        self.option(20,(1<<13)-1);self.option(22,1<<point);self.option(23,mode)
        self.option(8,0)  # Keep the original teardown obligation observable.

    def assert_lost(self,point,mode,frames,window=0,work=0):
        self.assertEqual(self.get(),DRAINING)
        self.assertEqual(self.call('error'),b'bridge_unreachable')
        self.assertEqual(self.get(12),1<<point);self.assertEqual(self.frames(),frames)
        self.assertEqual((self.get(11),self.get(10)),(window,work))
        self.assertEqual(self.count(6),1);self.assertEqual(self.get(8),0);self.assertEqual(self.get(9),0)
        self.assertEqual(self.call('clear'),0)
        # No replacement caps are polled/erased while old resources drain.
        self.assertEqual(self.get(13),8 if mode in (2,3) else 7 if mode==1 else 0)
        self.option(3,0);self.option(5,0)
        self.assertEqual(self.poll(104),DRAINING)
        self.assertEqual(self.frames(),frames)
        self.option(3,1);self.option(5,1);self.option(8,1)
        self.assertEqual(self.poll(105),CLOSED);self.assertEqual(self.call('erased'),1)
        self.assertEqual(self.frames(),frames);self.assertEqual(self.count(6),1)

    def test_callback_loss_before_window_or_work_never_advances(self):
        for point in (0,1,2,3,4,12):
            for mode in range(4):
                for proof in (0,-1,1,2):
                    with self.subTest(point=point,mode=mode,proof=proof):
                        self.setUp()
                        if point==0:
                            self.begin();self.arm_loss(point,mode);self.option(0,proof);self.barge()
                        elif point in (1,2):
                            self.begin();self.barge();self.arm_loss(point,mode)
                            self.option(1 if point==1 else 2,proof);self.poll(100)
                        else:
                            self.listening();self.arm_loss(point,mode)
                            if point==4:self.option(3,proof)
                            self.event(MISS if point==12 else OP,self.request() if point!=12 else None)
                            if point!=3:self.poll(102)
                        self.assertEqual(self.count(3),0);self.assertEqual(self.count(5),0)
                        self.assertEqual(self.count(1),1 if point in (2,3,4,12) else 0)
                        self.assert_lost(point,mode,[] if point==0 else [3],
                                         window=int(point in (2,3,4)))

    def test_callback_loss_on_start_preserves_possible_send_without_retry(self):
        for mode in range(4):
            for proof in (0,-1,1,2):
                with self.subTest(mode=mode,proof=proof):
                    self.setUp();self.listening();self.event(OP,self.request())
                    self.arm_loss(5,mode);self.option(4,proof);self.poll(102)
                    self.assertEqual(self.count(3),1);self.assertEqual(self.count(4),int(proof!=0))
                    self.assertEqual(self.count(5),0)
                    if proof not in (0,1):
                        self.assertEqual(self.get(),WORK_DRAIN);self.assertEqual(self.get(10),1)
                        self.option(5,0);self.assertEqual(self.poll(103),DRAINING)
                    self.assert_lost(5,mode,[3],work=int(proof!=0))
                    self.assertEqual(self.count(3),1)

    def test_callback_loss_during_restore_cannot_reactivate_or_erase_s0(self):
        for mode in range(4):
            for proof in (0,-1,1,2):
                with self.subTest(mode=mode,proof=proof):
                    self.setUp();self.listening({'original':'paused'});self.event();self.poll(102)
                    self.arm_loss(9,mode);self.option(7,proof);self.resumed(103)
                    self.assertEqual(self.count(5),1);self.assertEqual(self.call('erased'),0)
                    self.assert_lost(9,mode,[3,4])

    def test_callback_loss_during_control_never_resumes_or_sends_close(self):
        for stage in ('cancel','resume','close','wake'):
            for mode in range(4):
                for proof in (0,-1,1,2):
                    with self.subTest(stage=stage,mode=mode,proof=proof):
                        self.setUp()
                        if stage=='cancel':
                            self.begin();self.arm_loss(8,mode);self.option(6,proof);self.barge()
                        else:
                            self.listening()
                            if stage=='resume':self.event()
                            elif stage=='close':self.event(EXIT)
                            self.arm_loss(8,mode);self.option(6,proof)
                            if stage=='wake':self.call('official',1,102,1)
                            else:self.poll(102)
                        self.assertEqual(self.count(5),0)
                        expected=[3] if stage=='cancel' else [3,4 if stage=='resume' else 5 if stage=='close' else 46]
                        self.assert_lost(8,mode,expected,window=int(stage=='wake'))

    def test_callback_loss_in_official_cleanup_gates_wake_but_drains_once(self):
        for point in (0,3,6):
            for mode in range(4):
                with self.subTest(point=point,mode=mode):
                    self.setUp()
                    if point==6:self.working()
                    else:self.listening()
                    self.arm_loss(point,mode);self.call('official',1,103,1)
                    self.assertEqual(self.count(5),0)
                    self.assert_lost(point,mode,[3,46] if point==6 else [3],
                                     window=int(point!=6),work=int(point==6))

    def test_callback_loss_on_timeout_cancel_does_not_resume_or_repeat_work(self):
        for mode in range(4):
            for entry in ('poll','result'):
                with self.subTest(mode=mode,entry=entry):
                    self.setUp();self.working();self.arm_loss(6,mode)
                    if entry=='poll':self.poll(5101)
                    else:self.result(now=5101)
                    self.assertEqual(self.get(),DRAINING);self.assertEqual(self.get(10),1)
                    self.assertEqual(self.frames(),[3]);self.assertEqual(self.count(4),1)
                    self.option(5,0);self.assertEqual(self.poll(5102),DRAINING)
                    self.option(5,1);self.option(8,1);self.assertEqual(self.poll(5103),CLOSED)
                    self.assertEqual(self.count(3),1);self.assertEqual(self.count(5),0)

    def test_callback_loss_after_uncertain_start_cancel_retains_original_work(self):
        for mode in range(4):
            for proof in (-1,2):
                with self.subTest(mode=mode,proof=proof):
                    self.setUp();self.listening();self.event(OP,self.request())
                    self.arm_loss(6,mode);self.option(4,proof);self.poll(102)
                    self.assertEqual(self.count(3),1);self.assertEqual(self.count(4),1)
                    self.assert_lost(6,mode,[3],work=1)

    def test_callback_loss_at_window_deadline_retains_window_until_strict_reap(self):
        for mode in range(4):
            for entry in ('poll','route'):
                with self.subTest(mode=mode,entry=entry):
                    self.setUp();self.listening();self.arm_loss(3,mode);self.option(3,0)
                    if entry=='poll':self.poll(15100)
                    else:self.event(now=15100)
                    self.assertEqual(self.get(),DRAINING);self.assertEqual(self.get(11),1)
                    self.assertEqual(self.frames(),[3]);self.assertEqual(self.count(3),0)
                    self.assertEqual(self.count(5),0);self.assertEqual(self.count(2),1)
                    self.option(3,1);self.option(8,1);self.assertEqual(self.poll(15101),CLOSED)

    def test_real_control_wire_c11_sanitizers_and_arm_reproducibility(self):
        self.listening();self.event();self.poll();self.assertEqual(self.frames(),[3,4])
        self.assertLess(self.lib.fixture_ctl_size(),32*1024)
        out=Path(self.tmp.name)/'sanitize'
        subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g','-fsanitize=address,undefined',
                        '-fno-omit-frame-pointer','-DCTL_SANITIZE_MAIN',*self.sources,'-o',str(out)],check=True,capture_output=True)
        run=subprocess.run([str(out)],capture_output=True,text=True);self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('ctl sanitize: pass',run.stdout)
        self.assertIn('ctl authority cases: 224',run.stdout)
        script=ROOT.parents[2]/'scripts/parallel_contracts.py'
        spec=importlib.util.spec_from_file_location('ctl_guard',script);guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
        objects=[]
        for source in self.production:
            hashes=[]
            for attempt in (1,2):
                obj=Path(self.tmp.name)/f'{source.stem}-{attempt}.o';objects.append(obj)
                subprocess.run(['arm-linux-gnueabihf-gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fstack-usage',
                                '-c',str(source),'-o',str(obj)],check=True,capture_output=True)
                hashes.append(hashlib.sha256(obj.read_bytes()).hexdigest())
                elf=subprocess.run(['arm-linux-gnueabihf-readelf','-h','-A',str(obj)],check=True,capture_output=True,text=True).stdout
                self.assertIn('ELF32',elf);self.assertIn('Version5 EABI',elf);self.assertIn('VFP registers',elf)
                for row in obj.with_suffix('.su').read_text().splitlines():self.assertLess(int(row.split('\t')[1]),1024,row)
            self.assertEqual(*hashes,source.name)
        guard.audit_production_inputs(self.production+objects)
        with self.assertRaises(ValueError):guard.audit_production_inputs([FIXTURE])

if __name__=='__main__':unittest.main()
