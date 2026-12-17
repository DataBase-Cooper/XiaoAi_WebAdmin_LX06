"""LX06_TEST_FIXTURE_ONLY: sole driver; real CTL/FLOW/session/fence modules."""
import ctypes as C
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_flow_c as flow
from test_ctl_flow_c import PRODUCTION, BRIDGE
from test_ctl_c import ACTIVE, QUIET, WINDOW, RELEASE, START, WORK, WORK_DRAIN, RESUMING, DRAINING, CLOSED
from test_contracts import ROOT
from test_session_c import packet, uuid

TICK,STATE,BARGE,ROUTE,FENCE,DISPATCH,RECEIVE,FINISH,OFFICIAL,DISCONNECT,CLEAR=range(1,12)
FIXTURE=Path(__file__).parent/'shared/ctl_flow_driver_fixture.c'
SOURCES=PRODUCTION+[BRIDGE/'ctl_flow_driver.c']
U=C.c_uint64;P=C.c_void_p;N=C.c_size_t
class Route(C.Structure):
    _fields_=[('kind',C.c_int),('open',P),('length',N),('flow',C.POINTER(flow.Definition)),
              ('inputs',C.POINTER(flow.Binding)),('input_count',N)]
class Event(C.Structure):
    _fields_=[('kind',C.c_int)]+[(n,U) for n in ('run','epoch','cycle','job','generation','now_ms','ticket','next_cycle')]+[
        ('data',P),('length',N),('route',C.POINTER(Route)),('command',C.c_char_p),('enabled',C.c_int)]

class CtlFlowDriverC(unittest.TestCase):
    definition=flow.FlowC.definition
    bindings=flow.FlowC.bindings
    one_step=flow.FlowC.one_step
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp');out=Path(cls.tmp.name)/'driver.so'
        r=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared',
            *map(str,SOURCES),str(FIXTURE),'-o',str(out)],capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr)
        cls.lib=C.CDLL(str(out));cls.lib.df_size.restype=N
        for name,args in {'init':[P,P,N],'apply':[P,C.POINTER(Event)],'envelope':[P,C.POINTER(Event)],
            'option':[P,C.c_uint,C.c_int],'get':[P,C.c_uint],'reinit':[P,U]}.items():
            getattr(cls.lib,'df_'+name).argtypes=args
        cls.lib.df_get.restype=U
        cls.lib.cf_heartbeat.argtypes=[P,U];cls.lib.cf_text.argtypes=[P,C.c_uint];cls.lib.cf_text.restype=C.c_char_p
        cls.lib.cf_buffer.argtypes=[P,C.c_uint,C.POINTER(N)];cls.lib.cf_buffer.restype=P
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.state=C.create_string_buffer(self.lib.df_size());self.keep=[]
        caps=json.loads((ROOT/'caps.fixture.json').read_bytes());caps['features'].append('session.command_id')
        caps['apps'][0]['session']={'cancel':'pause_hold','end_op':'choose'}
        caps['apps'][0]['ops'][0]['returns']={'json_fields':['index']}
        self.caps=caps;self.raw=flow.encoded(caps);self.assertEqual(self.lib.df_init(self.state,self.raw,len(self.raw)),1)
    def get(self,k):return self.lib.df_get(self.state,k)
    def option(self,k,v):self.lib.df_option(self.state,k,v)
    def event(self,kind,now=104,**kw):
        e=Event(kind=kind,now_ms=now);self.lib.df_envelope(self.state,C.byref(e))
        data=kw.pop('data',None)
        if data is not None:
            if not isinstance(data,bytes):data=flow.encoded(data)
            buf=C.create_string_buffer(data);self.keep.append(buf);e.data=C.addressof(buf);e.length=len(data)
        for k,v in kw.items():setattr(e,k,v)
        return e
    def apply(self,kind,now=104,**kw):return self.lib.df_apply(self.state,C.byref(self.event(kind,now,**kw)))
    def receive(self,kind=32,now=105,ticket=1,**overrides):
        data=dict(kind='result',command_id=uuid(ticket),task_id='task-'+str(ticket),json={'index':4},text='合成完成')
        data.update(overrides)
        return self.apply(RECEIVE,now,ticket=ticket,data=packet(kind,data,generation=5))
    def fence(self,kind=39,now=102,generation=5,sequence=1):
        return self.apply(FENCE,now,data=packet(kind,b'',generation=generation,sequence=sequence))
    def listening(self):
        self.assertEqual(self.apply(BARGE,101,next_cycle=1),QUIET)
        self.assertEqual(self.apply(TICK,102),WINDOW)
    def working(self,d=None,ack=True):
        self.listening()
        if ack:self.assertEqual(self.fence(),3)
        d=d or self.one_step();r=Route(kind=6,flow=C.pointer(d));self.keep.extend((d,r))
        self.assertEqual(self.apply(ROUTE,103,route=C.pointer(r)),RELEASE)
        self.assertEqual(self.apply(TICK,104),WORK if ack else START)
    def prime(self,d=None):
        self.working(d);self.assertEqual(self.apply(DISPATCH,104,ticket=1,command=uuid(1).encode()),flow.WAIT)
    def complete(self):
        self.prime();self.assertEqual(self.receive(),flow.DRAIN);self.assertEqual(self.apply(TICK,106),WORK)
        self.assertEqual(self.get(1),flow.DONE)
    def buffer(self,key):
        n=N();p=self.lib.cf_buffer(self.state,key,C.byref(n));return C.string_at(p,n.value)
    def test_full_driver_fixture_budget(self):self.assertLessEqual(self.lib.df_size(),262144)
    def test_event_abi_matches_real_c(self):
        self.assertEqual(C.sizeof(Event),self.get(96));self.assertEqual(C.sizeof(Route),self.get(95))
        self.assertLessEqual(self.get(94),48)
    def test_complete_keep_requires_explicit_state_and_real_resumed(self):
        self.complete();self.assertEqual(self.get(6),0)
        self.assertEqual(self.apply(FINISH,107,data={'owner':4}),WORK_DRAIN)
        self.assertEqual(self.apply(TICK,108),RESUMING)
        self.assertEqual(self.apply(CLEAR,108),1)
        self.assertEqual(self.fence(41,109,6),4);self.assertEqual(self.get(0),ACTIVE)
        self.assertEqual(self.lib.cf_text(self.state,0),b'{"owner":4}')
    def test_all_stale_envelope_fields_reject_before_any_clock_or_cleanup(self):
        self.prime()
        for key,val in [('run',92),('epoch',8),('cycle',2),('job',2),('generation',6)]:
            for kind in range(1,12):
                before=self.state.raw;e=self.event(kind,999999,enabled=1,**{key:val})
                self.assertEqual(self.lib.df_apply(self.state,C.byref(e)),-1,(key,kind));self.assertEqual(self.state.raw,before)
    def test_old_ticket_rejects_before_poll(self):
        self.prime();before=self.state.raw
        self.assertEqual(self.apply(RECEIVE,999999,ticket=2,data=b'bad'),-1);self.assertEqual(self.state.raw,before)
        self.assertEqual(self.apply(DISPATCH,999999,ticket=1,command=uuid(1).encode()),-1);self.assertEqual(self.state.raw,before)
    def test_backwards_clock_is_unchanged(self):
        self.prime();before=self.state.raw
        self.assertEqual(self.apply(TICK,103),-1);self.assertEqual(self.state.raw,before)
    def test_send_callback_cannot_reenter_driver_or_advance_clock(self):
        self.working();self.option(99,1)
        self.assertEqual(self.apply(DISPATCH,104,ticket=1,command=uuid(1).encode()),flow.WAIT)
        self.assertEqual(self.get(99),2**64-1);self.assertEqual(self.get(98),1);self.assertEqual(self.get(97),104)
        self.assertEqual(self.get(0),WORK);self.assertEqual(self.get(9),0)
    def test_missing_ack_never_sends_business(self):
        self.working(ack=False);self.assertEqual(self.get(2),0)
        self.assertEqual(self.apply(DISPATCH,105,ticket=1,command=uuid(1).encode()),-1)
        self.assertEqual(self.fence(now=105),3);self.assertEqual(self.apply(TICK,106),WORK)
        self.assertEqual(self.apply(DISPATCH,106,ticket=1,command=uuid(1).encode()),flow.WAIT)
    def test_window_release_is_real_and_bounded(self):
        self.listening();self.option(1,0);self.assertEqual(self.fence(),3)
        d=self.one_step();r=Route(kind=6,flow=C.pointer(d));self.keep.extend((d,r))
        self.assertEqual(self.apply(ROUTE,103,route=C.pointer(r)),RELEASE)
        self.assertEqual(self.apply(TICK,104),RELEASE);self.assertEqual(self.get(2),0)
        self.option(1,1);self.assertEqual(self.apply(TICK,105),WORK)
    def test_official_preempts_start_before_poll_admits_work(self):
        self.working(ack=False);self.assertEqual(self.fence(now=105),3)
        attempts=self.get(33)
        self.assertEqual(self.apply(OFFICIAL,106,enabled=1),CLOSED)
        self.assertEqual(self.get(33),attempts)
        self.assertEqual(self.get(2),0);self.assertEqual(self.get(37),1)
    def test_official_disabled_has_no_side_effects(self):
        self.prime();before=self.state.raw
        self.assertEqual(self.apply(OFFICIAL,999999,enabled=0),0);self.assertEqual(self.state.raw,before)
    def test_official_retains_original_ownership_until_strict_one(self):
        self.prime();self.option(10,0)
        self.assertEqual(self.apply(OFFICIAL,105,enabled=1),DRAINING)
        for proof in (0,2,-1):
            self.option(10,proof);self.assertEqual(self.apply(TICK,106),DRAINING)
            self.assertEqual(self.get(3),1);self.assertEqual(self.apply(CLEAR,106),-1)
        self.option(10,1);self.assertEqual(self.apply(TICK,107),CLOSED)
        self.assertEqual(self.apply(CLEAR,108),1);self.assertEqual(self.get(35),0)
    def test_disconnect_closes_idle_gate_and_session(self):
        self.assertEqual(self.apply(DISCONNECT,101),CLOSED);self.assertEqual(self.get(9),1)
        self.assertEqual(self.apply(BARGE,102,next_cycle=1),-1)
    def test_heartbeat_expiry_prevents_dispatch(self):
        self.working();self.assertEqual(self.apply(DISPATCH,6100,ticket=1,command=uuid(1).encode()),-1)
        self.assertEqual(self.get(2),0);self.assertEqual(self.get(0),CLOSED)
    def test_invalid_finish_state_does_not_deliver(self):
        self.complete();self.assertEqual(self.apply(FINISH,107,data=[]),-1);self.assertEqual(self.get(6),0)
    def test_uncertain_send_not_retried_and_tick_drains(self):
        for proof in (0,2,-1):
            with self.subTest(send=proof):
                self.setUp();self.working();self.option(11,proof);self.option(10,0)
                self.assertEqual(self.apply(DISPATCH,104,ticket=1,command=uuid(1).encode()),flow.DRAIN)
                self.assertEqual(self.apply(TICK,105),DRAINING)
                self.assertEqual(self.apply(DISPATCH,106,ticket=2,command=uuid(2).encode()),-1)
                self.assertEqual(self.get(2),1);self.option(10,1)
                self.assertEqual(self.apply(TICK,107),CLOSED);self.assertEqual(self.get(35),0)
    def test_reinit_only_accepts_initial_active_unbound_adapter(self):
        self.assertEqual(self.lib.df_reinit(self.state,100),1)
        self.assertEqual(self.lib.df_reinit(self.state,99),-1)
        self.prime();self.assertEqual(self.lib.df_reinit(self.state,105),-1)
    def test_unknown_event_does_not_touch_any_state(self):
        for kind in (0,12,999):
            before=self.state.raw;self.assertEqual(self.apply(kind,999999),-1);self.assertEqual(self.state.raw,before)
    def test_event_callback_reentry_refused_before_clock(self):
        self.prime();self.option(99,2);self.assertEqual(self.receive(),flow.DRAIN)
        self.assertEqual(self.get(99),2**64-1);self.assertEqual(self.get(97),105);self.assertEqual(self.get(37),0)
    def test_resource_callback_reentry_refused_before_clock(self):
        self.prime();self.option(99,3);self.receive();self.assertEqual(self.apply(TICK,106),WORK)
        self.assertEqual(self.get(99),2**64-1);self.assertEqual(self.get(97),106);self.assertEqual(self.get(3),0)
    def test_ctl_control_callback_reentry_refused(self):
        self.option(99,4);self.listening();self.assertEqual(self.get(99),2**64-1)
        self.assertEqual(self.get(98),1);self.assertEqual(self.get(37),0)
    def test_replaced_discovery_storage_untouched_by_old_owner(self):
        self.prime();self.option(13,8);before=self.state.raw
        for kind in (TICK,DISCONNECT,OFFICIAL,RECEIVE):
            self.assertEqual(self.apply(kind,999999,enabled=1,ticket=1,data=b'x'),-1)
            self.assertEqual(self.state.raw,before)
    def test_invalid_official_flag_does_not_mutate(self):
        for flag in (-1,2):
            before=self.state.raw;self.assertEqual(self.apply(OFFICIAL,999999,enabled=flag),-1)
            self.assertEqual(self.state.raw,before)
    def test_clear_preserves_flow_highwaters(self):
        self.complete();self.assertEqual(self.apply(FINISH,107),WORK_DRAIN)
        self.assertEqual(self.apply(TICK,108),RESUMING);self.assertEqual(self.apply(CLEAR,108),1)
        self.assertEqual((self.get(23),self.get(24)),(1,1))
    def test_uncleared_flow_refuses_new_barge_without_clock_change(self):
        self.complete();self.apply(FINISH,107);self.apply(TICK,108);self.assertEqual(self.fence(41,109,6),4)
        before=self.state.raw;self.assertEqual(self.apply(BARGE,999999,next_cycle=2),-1);self.assertEqual(self.state.raw,before)
    def test_second_cycle_uses_new_run_ticket_generation_and_rejects_old_envelope(self):
        self.complete();old=self.event(TICK,999999);self.apply(FINISH,107);self.apply(TICK,108)
        self.assertEqual(self.apply(CLEAR,108),1);self.assertEqual(self.fence(41,109,6),4);self.option(15,2)
        self.assertEqual(self.apply(BARGE,110,next_cycle=2),QUIET);self.assertEqual(self.apply(TICK,110),WINDOW)
        self.assertEqual(self.fence(now=111,generation=6,sequence=2),3)
        d=self.one_step();r=Route(kind=6,flow=C.pointer(d));self.keep.extend((d,r))
        self.assertEqual(self.apply(ROUTE,112,route=C.pointer(r)),RELEASE);self.assertEqual(self.apply(TICK,112),WORK)
        before=self.state.raw;self.assertEqual(self.lib.df_apply(self.state,C.byref(old)),-1);self.assertEqual(self.state.raw,before)
        self.assertEqual(self.apply(DISPATCH,113,ticket=2,command=uuid(2).encode()),flow.WAIT)
        raw=packet(32,dict(kind='result',command_id=uuid(2),task_id='second',text='ok'),generation=6)
        self.assertEqual(self.apply(RECEIVE,114,ticket=2,data=raw),flow.DRAIN);self.assertEqual(self.apply(TICK,115),WORK)
        self.assertEqual(self.get(1),flow.DONE);self.assertEqual(self.get(2),2)
    def test_step_deadline_is_not_extended_by_heartbeat(self):
        self.prime();self.assertEqual(self.lib.cf_heartbeat(self.state,5103),7)
        self.assertEqual(self.apply(TICK,5104),CLOSED);self.assertEqual(self.get(35),0)
    def test_real_end_flow_does_not_send_duplicate_end_op(self):
        self.prime(self.definition([dict(id='one',action='demo.choose',params={'index':1})]))
        self.receive();self.apply(TICK,106);self.assertEqual(self.get(16),1)
        self.assertEqual(self.apply(FINISH,107),WORK_DRAIN);self.assertEqual(self.apply(TICK,108),CLOSED)
        self.assertEqual(self.get(33),1);self.assertEqual(self.get(2),1);self.assertEqual(self.get(35),0)
    def test_no_implicit_finish_at_flow_success(self):
        self.complete();self.assertEqual(self.apply(TICK,107),WORK);self.assertEqual(self.get(6),0)
    def test_state_and_s0_remain_disjoint_through_driver_resume(self):
        original={'position':3};replacement={'position':9}
        self.assertEqual(self.apply(STATE,100,data=original),1);self.complete()
        self.assertEqual(self.apply(FINISH,107,data=replacement),WORK_DRAIN);self.apply(TICK,108)
        self.assertEqual(json.loads(self.buffer(0).rstrip(b'\0')),replacement)
        self.assertEqual(json.loads(self.buffer(1).rstrip(b'\0')),original)
        self.assertEqual(self.fence(41,109,6),4);self.assertEqual(self.buffer(1),b'\0'*8193)
    def test_resume_cannot_bypass_original_producer_proof(self):
        self.complete();self.apply(FINISH,107);self.apply(TICK,108);self.option(4,2)
        self.assertEqual(self.fence(41,109,6),-1);self.assertNotEqual(self.get(0),ACTIVE)
        self.assertEqual(self.get(38),0)
    def test_task_event_is_delivered_before_flow_result_and_never_finishes(self):
        self.prime();raw=packet(45,dict(kind='result',epoch=7,command_id=uuid(1),task_id='task-1',
            app_version='1',hook_version='1',text='old'))
        self.assertEqual(self.apply(RECEIVE,105,ticket=1,data=raw),flow.WAIT)
        self.assertEqual(self.get(22),4);self.assertEqual(self.get(6),0)
    def test_cancelled_receive_refusal_does_not_authorize_global_task_drop(self):
        self.prime();self.option(10,0);self.apply(OFFICIAL,105,enabled=1)
        self.assertEqual(self.receive(now=106),-1);self.assertEqual(self.get(6),0)
        self.assertEqual(self.get(3),1) # global transport/K6 remains external
    def test_same_session_two_steps_wait_for_exact_original_release(self):
        d=self.definition([dict(id='one',action='demo.search',params={'query':'test'}),
            dict(id='two',action='demo.search',params={'query':flow.ref(None,'one',text=True)})])
        self.prime(d);self.option(10,0);self.receive();self.apply(TICK,106)
        self.assertEqual(self.get(1),flow.DRAIN);self.assertEqual(self.get(2),1)
        self.assertEqual(self.apply(DISPATCH,107,ticket=2,command=uuid(2).encode()),flow.DRAIN)
        self.assertEqual(self.get(2),1);self.option(10,1);self.apply(TICK,108)
        self.assertEqual(self.get(1),flow.NEXT)
        self.assertEqual(self.apply(DISPATCH,109,ticket=2,command=uuid(2).encode()),flow.WAIT)
        self.assertEqual(self.receive(now=110,ticket=2),flow.DRAIN);self.apply(TICK,111)
        self.assertEqual(self.get(1),flow.DONE);self.assertEqual((self.get(2),self.get(11)),(2,2))
    def test_quota_error_text_reaches_original_event_before_drain(self):
        self.prime();raw=packet(40,dict(command_id=uuid(1),code='quota_exhausted',msg='原错误'))
        self.assertEqual(self.apply(RECEIVE,105,ticket=1,data=raw),flow.DRAIN)
        self.assertEqual(self.get(22),2**64-4);self.assertEqual(self.apply(TICK,106),CLOSED)
        self.assertEqual(self.get(35),0)
    def test_duplicate_finish_does_not_duplicate_resume(self):
        self.complete();self.apply(FINISH,107);self.assertEqual(self.apply(FINISH,108),-1)
        self.assertEqual(self.get(35),1);self.assertEqual(self.apply(TICK,109),RESUMING)
        self.assertEqual(self.get(35),1)
    def test_maximum_original_state_and_replacement_remain_intact(self):
        original=b'{"s":"'+b'x'*8184+b'"}';replacement=b'{"s":"'+b'y'*8184+b'"}'
        self.assertEqual(self.apply(STATE,100,data=original),1);self.complete()
        self.assertEqual(self.apply(FINISH,107,data=replacement),WORK_DRAIN);self.apply(TICK,108)
        self.assertEqual(self.buffer(0)[:8192],replacement);self.assertEqual(self.buffer(1)[:8192],original)
    def test_audio_uses_original_fence_permission_and_packet_borrow(self):
        raw=packet(37,b'\0\0',generation=5,sequence=1,flags=2,rate=16000,channels=1)
        self.assertEqual(self.apply(FENCE,101,data=raw),1)
        # Borrow expires at the next serialized event; frozen audio is dropped.
        self.assertEqual(self.apply(BARGE,102,next_cycle=1),QUIET)
        self.assertEqual(self.apply(FENCE,103,data=raw),0)
    def test_invalid_original_window_route_does_not_create_flow(self):
        self.listening();self.assertEqual(self.fence(),3);r=Route(kind=6)
        self.assertEqual(self.apply(ROUTE,103,route=C.pointer(r)),RELEASE)
        self.assertEqual(self.apply(TICK,104),RESUMING);self.assertEqual(self.get(2),0)
    def test_sanitizer_real_driver_truncation_mutation_and_cancel(self):
        caps=Path(self.tmp.name)/'driver-caps.json';caps.write_bytes(self.raw)
        out=Path(self.tmp.name)/'driver-sanitize'
        r=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie',
            '-DCTL_FLOW_DRIVER_SANITIZE_MAIN',f'-DCTL_FLOW_DRIVER_CAPS="{caps}"',
            *map(str,SOURCES),str(FIXTURE),'-o',str(out)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        r=subprocess.run([str(out)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('ctl flow driver sanitize: pass',r.stdout)

if __name__=='__main__':unittest.main()
