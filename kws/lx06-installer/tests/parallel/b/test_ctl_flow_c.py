"""LX06_TEST_FIXTURE_ONLY: real CTL/FLOW/session/fence; injected owner IO.

Full CTL composition includes the compact JSON layout; device RSS pending.
"""
import ctypes as C
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_flow_c as flow
from test_ctl_c import ACTIVE,QUIET,WINDOW,RELEASE,START,WORK,WORK_DRAIN,RESUMING,DRAINING,CLOSED
from test_contracts import ROOT
from test_session_c import packet,uuid

BRIDGE=ROOT.parents[2]/'runtime/dialogue-core/bridge'
FIXTURE=Path(__file__).parent/'shared/ctl_flow_fixture.c'
PRODUCTION=[ROOT/n for n in ('caps.c','caps_json.c','describe.c')]+[BRIDGE/n for n in
    ('wire.c','discovery.c','operation.c','session.c','system_op.c','system_file.c','flow.c',
     'flow_session.c','ctl.c','ctl_fence.c','ctl_flow.c')]

class CtlFlowC(unittest.TestCase):
    bindings=flow.FlowC.bindings
    definition=flow.FlowC.definition
    one_step=flow.FlowC.one_step
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp');out=Path(cls.tmp.name)/'ctl-flow.so'
        r=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared',
            *map(str,PRODUCTION),str(FIXTURE),'-o',str(out)],capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr)
        cls.lib=C.CDLL(str(out));P=C.c_void_p;U=C.c_uint64;N=C.c_size_t
        cls.lib.cf_size.restype=N;cls.lib.cf_binding_size.restype=N
        sig={'init':[P,P,N],'barge':[P,U,U],'ctl_poll':[P,U],
            'route':[P,U,U,C.POINTER(flow.Definition),C.POINTER(flow.Binding),N],
            'fence':[P,U,U,U,P,N],'dispatch':[P,U,U,U,U,U,C.c_char_p],
            'receive':[P,U,U,U,U,U,P,N],'poll':[P,U,U,U,U],'cancel_api':[P,U,U,U,U],
            'finish':[P,U,U,U,U,P,N],'reaped':[P,U,U,U],'clear':[P],
            'start_api':[P,U,U,U,U,U],'official':[P,U],'heartbeat':[P,U],
            'output':[P,P,N,C.POINTER(N)],'clean':[P],
            'state':[P,U,P,N],'buffer':[P,C.c_uint,C.POINTER(N)],
            'option':[P,C.c_uint,C.c_int],'get':[P,C.c_uint],'text':[P,C.c_uint]}
        for name,args in sig.items():getattr(cls.lib,'cf_'+name).argtypes=args
        cls.lib.cf_get.restype=U;cls.lib.cf_text.restype=C.c_char_p
        cls.lib.cf_buffer.restype=P
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.state=C.create_string_buffer(self.lib.cf_size());self.keep=[]
        self.caps=json.loads((ROOT/'caps.fixture.json').read_bytes())
        self.caps['features'].append('session.command_id')
        self.caps['apps'][0]['session']={'cancel':'pause_hold','end_op':'choose'}
        self.caps['apps'][0]['ops'][0]['returns']={'json_fields':['index']}
        self.init()
    def call(self,name,*args):return getattr(self.lib,'cf_'+name)(self.state,*args)
    def init(self):
        raw=flow.encoded(self.caps);self.assertEqual(self.call('init',raw,len(raw)),1)
    def get(self,k):return self.call('get',k)
    def option(self,k,v):self.call('option',k,v)
    def listening(self,ack=True,cycle=1,now=101,gen=5,sequence=1):
        self.assertEqual(self.call('barge',cycle,now),QUIET)
        self.assertEqual(self.call('ctl_poll',now),WINDOW)
        if ack:self.assertEqual(self.fence(39,now=now+1,cycle=cycle,generation=gen,sequence=sequence),3)
    def fence(self,kind,now=102,run=91,cycle=1,**kw):
        raw=packet(kind,b'',**kw);return self.call('fence',run,cycle,now,raw,len(raw))
    def route(self,d=None,cycle=1,now=103):
        d=d or self.one_step();self.keep.append(d)
        return self.call('route',cycle,now,C.byref(d),None,0)
    def working(self,d=None,ack=True):
        self.listening(ack=ack);self.assertEqual(self.route(d),RELEASE)
        self.assertEqual(self.call('ctl_poll',103),WORK if ack else START)
    def dispatch(self,ticket=1,now=104,run=91,cycle=1,job=1):
        r=self.call('dispatch',run,cycle,job,ticket,now,uuid(ticket).encode())
        self.assertEqual(self.call('clean'),1);self.assertEqual(self.get(28),0);return r
    def receive(self,kind,value=None,ticket=1,now=105,run=91,cycle=1,job=1,**kw):
        raw=packet(kind,value,**kw);r=self.call('receive',run,cycle,job,ticket,now,raw,len(raw))
        self.assertEqual(self.call('clean'),1);return r
    def ready(self,ticket=1,now=105,**kw):
        value=dict(kind='result',command_id=uuid(ticket),task_id=f'task-{ticket}',json={'index':1},text='合成完成')
        value.update(kw);return self.receive(32,value,ticket=ticket,now=now)
    def poll(self,now=106,run=91,cycle=1,job=1):return self.call('poll',run,cycle,job,now)
    def finish(self,now=106,state=None,run=91,cycle=1,job=1):
        data=state if isinstance(state,bytes) else flow.encoded(state) if state is not None else None
        return self.call('finish',run,cycle,job,now,data,len(data) if data else 0)
    def prime(self,d=None):self.working(d);self.assertEqual(self.dispatch(),flow.WAIT)
    def complete(self):self.prime();self.assertEqual(self.ready(),flow.DRAIN);self.assertEqual(self.poll(),flow.DONE)
    def test_complete_composition_includes_all_live_state_within_budget(self):
        self.assertLessEqual(self.lib.cf_binding_size(),104)
        self.assertLessEqual(self.lib.cf_size(),262144) # real combined fixture, no overlay
    def buffer(self,key):
        n=C.c_size_t();p=self.call('buffer',key,C.byref(n));return p,n.value
    def test_all_live_buffers_are_disjoint_without_lifetime_overlay(self):
        spans=[self.buffer(key) for key in range(10)]
        self.assertEqual([size for _,size in spans[:3]],[8193]*3)
        self.assertEqual([size for _,size in spans[3:7]],[40974]*4)
        for i,(a,n) in enumerate(spans):
            for b,m in spans[i+1:]:self.assertTrue(a+n<=b or b+m<=a)
    def test_maximum_original_s0_survives_work_and_new_state_until_resumed(self):
        original=b'{"s":"'+b'x'*8184+b'"}';replacement=b'{"s":"'+b'y'*8184+b'"}'
        self.assertEqual(len(original),8192)
        self.assertEqual(self.call('state',100,original,len(original)),1)
        caps=C.string_at(*self.buffer(3))
        self.complete()
        self.assertEqual(C.string_at(self.buffer(1)[0],8192),original)
        self.assertEqual(self.finish(state=replacement),WORK_DRAIN)
        self.assertEqual(C.string_at(self.buffer(0)[0],8192),replacement)
        self.assertEqual(C.string_at(self.buffer(1)[0],8192),original)
        self.assertEqual(C.string_at(*self.buffer(3)),caps)
        self.assertEqual(self.call('ctl_poll',107),RESUMING)
        self.assertEqual(self.fence(41,now=108,generation=6,sequence=1),4)
        self.assertEqual(self.get(0),ACTIVE)
        self.assertEqual(C.string_at(self.buffer(0)[0],8192),replacement)
        self.assertEqual(C.string_at(*self.buffer(1)),b'\0'*8193)
    def test_large_s0_is_not_erased_before_strict_cancel_drain(self):
        original=b'{"s":"'+b'x'*8184+b'"}'
        self.assertEqual(self.call('state',100,original,len(original)),1)
        self.prime();self.option(10,0)
        self.assertEqual(self.call('official',105),DRAINING)
        self.assertEqual(self.call('ctl_poll',106),DRAINING)
        self.assertEqual(C.string_at(self.buffer(1)[0],8192),original)
        self.assertEqual(self.get(3),1)
        self.option(10,1);self.assertEqual(self.call('ctl_poll',107),CLOSED)
        for key in (0,1,2):self.assertEqual(C.string_at(*self.buffer(key)),b'\0'*8193)
    def test_two_steps_use_original_single_session_and_result_references(self):
        d=self.definition([dict(id='one',action='demo.search',params={'query':'test'}),
            dict(id='two',action='demo.search',params={'query':flow.ref(None,'one',text=True)})])
        self.prime(d);self.assertEqual(self.ready(),flow.DRAIN);self.assertEqual(self.poll(),flow.NEXT)
        self.assertEqual(self.finish(),-1)
        self.assertEqual(self.dispatch(2,107),flow.WAIT);self.assertEqual(self.ready(2,108),flow.DRAIN)
        self.assertEqual(self.poll(109),flow.DONE);self.assertEqual((self.get(2),self.get(11)),(2,2))
        self.assertEqual(self.finish(109,{'position':4}),WORK_DRAIN)
        self.assertEqual(self.call('ctl_poll',110),RESUMING);self.assertEqual(self.get(35),1)
        self.assertEqual(self.fence(41,now=111,generation=6,sequence=1),4);self.assertEqual(self.get(0),ACTIVE)
        self.assertEqual(json.loads(self.call('text',0)),{'position':4})
    def test_success_does_not_finish_ctl_before_explicit_owner_state(self):
        self.complete();self.assertEqual((self.get(0),self.get(6)),(WORK,0))
        self.assertEqual(self.finish(state={'owner':'new'}),WORK_DRAIN)
        self.assertEqual(json.loads(self.call('text',0)),{'owner':'new'})
    def test_scalar_output_is_separate_from_ctl_state(self):
        self.complete();out=C.create_string_buffer(128);n=C.c_size_t()
        self.assertEqual(self.call('output',out,len(out),C.byref(n)),1)
        self.assertEqual(json.loads(out.raw[:n.value]),'合成完成')
        self.assertEqual(self.finish(state={}),WORK_DRAIN);self.assertEqual(self.call('text',0),b'{}')
    def test_finish_rejects_non_object_state_without_delivering(self):
        self.complete()
        for value in (b'"text"',b'[]',b'{',b'{"token":"fake"}',b'x'*8193):
            self.assertEqual(self.finish(state=value),-1);self.assertEqual(self.get(6),0)
        self.assertEqual(self.finish(state={}),WORK_DRAIN)
    def test_real_session_end_flow_never_invokes_end_op_twice(self):
        self.prime(self.definition([dict(id='one',action='demo.choose',params={'index':1})]))
        self.assertEqual(self.ready(),flow.DRAIN);self.assertEqual(self.poll(),flow.DONE)
        self.assertEqual((self.get(16),self.get(3)),(1,0));self.assertEqual(self.finish(),WORK_DRAIN)
        self.assertEqual(self.call('ctl_poll',107),CLOSED)
        self.assertEqual((self.get(33),self.get(2),self.get(35),self.get(36)),(1,1,0,1))
    def test_missing_cancel_ack_has_no_start_or_business_effect(self):
        self.working(ack=False);self.assertEqual((self.get(23),self.get(5),self.get(2)),(0,0,0))
        self.assertEqual(self.dispatch(),-1)
        self.assertEqual(self.fence(39,now=104,generation=5,sequence=1),3)
        self.assertEqual(self.call('ctl_poll',104),WORK);self.assertEqual(self.dispatch(now=105),flow.WAIT)
    def test_window_release_blocks_flow_admission(self):
        self.listening();self.option(1,0);self.route()
        self.assertEqual(self.call('ctl_poll',103),RELEASE)
        self.assertEqual(self.call('start_api',91,1,1,1,103),-1);self.assertEqual(self.get(23),0)
        self.option(1,1);self.assertEqual(self.call('ctl_poll',104),WORK)
    def test_wrong_job_cycle_and_run_cannot_advance_clocks(self):
        self.prime();before=(self.get(12),self.get(13),self.get(26))
        for run,cycle,job in ((0,1,1),(92,1,1),(91,0,1),(91,2,1),(91,1,0),(91,1,2)):
            self.assertEqual(self.poll(999999,run,cycle,job),-1)
            self.assertEqual(self.dispatch(2,999999,run,cycle,job),-1)
            self.assertEqual(self.finish(999999,run=run,cycle=cycle,job=job),-1)
            self.assertEqual(self.call('cancel_api',run,cycle,job,999999),-1)
        self.assertEqual((self.get(12),self.get(13),self.get(26)),before)
        self.assertEqual(self.get(9),0)
    def test_old_ticket_cannot_update_clocks_or_cancel_current_step(self):
        self.prime();before=self.get(12)
        self.assertEqual(self.ready(ticket=2,now=999999),-1)
        self.assertEqual(self.get(12),before);self.assertEqual(self.get(9),0)
    def test_backward_clock_refused_without_closing(self):
        self.prime();self.assertEqual(self.poll(103),-1);self.assertEqual(self.ready(now=103),-1)
        self.assertEqual(self.get(9),0);self.assertEqual(self.get(12),104)
    def test_ack_state_text_and_task_cannot_complete_flow(self):
        self.prime()
        messages=((6,dict(command_id=uuid(1),task_id='task-1',state='started')),
            (44,dict(command_id=uuid(1),task_id='task-1')), (35,dict(text='诊断')),
            (45,dict(kind='result',epoch=7,command_id=uuid(1),task_id='task-1',app_version='1',hook_version='1',text='结果')))
        for i,(kind,value) in enumerate(messages):self.assertEqual(self.receive(kind,value,now=105+i),flow.WAIT)
        self.assertEqual((self.get(0),self.get(6),self.get(2)),(WORK,0,1));self.assertEqual(self.get(22),4)
    def test_owner_reap_zero_blocks_next_step_and_ctl_result(self):
        self.prime();self.option(10,0);self.ready()
        self.assertEqual(self.poll(),flow.DRAIN);self.assertEqual(self.finish(),-1)
        self.assertEqual(self.call('reaped',91,1,1),-1)
        self.option(10,1);self.assertEqual(self.poll(107),flow.DONE);self.assertEqual(self.finish(107),WORK_DRAIN)
    def test_closed_non_one_proofs_preserve_original_owned_identity(self):
        self.prime();self.option(10,0);self.assertEqual(self.call('official',105),DRAINING)
        for proof in (0,2,-1):
            self.option(10,proof);self.assertEqual(self.call('ctl_poll',106),DRAINING)
            self.assertEqual(self.get(3),1);self.assertEqual(self.call('clear'),-1)
        self.option(10,1);self.assertEqual(self.call('ctl_poll',107),CLOSED)
        self.assertEqual((self.get(17),self.get(18)),(91,7))
        self.assertEqual(self.call('text',1),uuid(1).encode())
    def test_official_wake_cancels_once_and_late_ready_cannot_finish(self):
        self.prime();self.option(10,0);self.assertEqual(self.call('official',105),DRAINING)
        self.assertEqual(self.call('official',106),DRAINING)
        self.assertEqual(self.ready(now=107),-1);self.assertEqual(self.finish(107),-1)
        self.assertEqual((self.get(2),self.get(9),self.get(34),self.get(37)),(1,1,1,1))
        self.option(10,1);self.assertEqual(self.call('ctl_poll',108),CLOSED);self.assertEqual(self.get(35),0)
    def test_cancel_before_first_dispatch_sends_no_business_frame(self):
        self.working();self.assertEqual(self.call('cancel_api',91,1,1,104),flow.CANCEL)
        self.assertEqual(self.dispatch(now=105),-1);self.assertEqual(self.get(2),0)
        self.assertEqual(self.call('official',106),DRAINING);self.assertEqual(self.call('ctl_poll',107),CLOSED)
    def test_send_uncertain_zero_not_retried(self):self.uncertain(0)
    def test_send_uncertain_two_not_retried(self):self.uncertain(2)
    def test_send_uncertain_negative_not_retried(self):self.uncertain(-1)
    def uncertain(self,rc):
        self.working();self.option(11,rc);self.option(10,0)
        self.assertEqual(self.dispatch(),flow.DRAIN);self.assertEqual(self.poll(),flow.DRAIN)
        self.assertEqual(self.dispatch(2,107),-1);self.assertEqual(self.get(2),1)
        self.option(10,1);self.assertEqual(self.poll(108),flow.FAIL)
        self.assertEqual(self.finish(108),DRAINING);self.assertEqual(self.call('ctl_poll',109),CLOSED)
        self.assertEqual(self.get(35),0)
    def test_replaced_discovery_closes_and_reaps_original_only(self):
        self.prime();self.option(13,8);self.assertEqual(self.poll(200),flow.CANCEL)
        self.assertEqual((self.get(17),self.get(18),self.get(25)),(91,7,8));self.assertEqual(self.get(2),1)
        self.assertEqual(self.dispatch(2,201),-1)
    def test_caps_revoked_before_dispatch_never_sends(self):
        self.working();self.option(14,1);self.assertEqual(self.dispatch(),flow.FAIL)
        self.assertEqual(self.get(2),0);self.assertEqual(self.finish(105),DRAINING)
    def test_changed_fence_generation_preempts_original(self):
        self.prime();self.option(12,6);self.assertEqual(self.dispatch(2,105),-1)
        self.assertEqual(self.poll(),flow.CANCEL);self.assertEqual(self.get(9),1)
    def test_send_and_event_reentry_cannot_advance_identity(self):
        self.option(5,1);self.prime();self.assertEqual(self.get(19),2**64-1)
        self.assertEqual(self.ready(),flow.DRAIN);self.assertEqual(self.get(19),2**64-1)
        self.assertEqual(self.poll(),flow.DONE);self.assertEqual(self.get(9),0)
    def test_flow_error_requires_real_drain_and_never_resumes_closed_session(self):
        self.prime();self.option(10,0)
        self.assertEqual(self.receive(40,dict(command_id=uuid(1),code='quota_exhausted',msg='原错误')),flow.DRAIN)
        self.assertEqual(self.get(22),2**64-4);self.assertEqual(self.poll(),flow.DRAIN)
        self.assertEqual(self.finish(),-1);self.option(10,1);self.assertEqual(self.poll(107),flow.FAIL)
        self.assertEqual(self.finish(107),DRAINING);self.assertEqual(self.call('ctl_poll',108),CLOSED)
        self.assertEqual(self.get(35),0)
    def test_step_deadline_not_extended_by_heartbeat(self):
        self.prime();self.assertEqual(self.call('heartbeat',5103),7)
        self.assertEqual(self.poll(5104),flow.FAIL);self.assertEqual(self.finish(5104),DRAINING)
    def test_lost_heartbeat_cancels_and_drains_original(self):
        self.prime();self.assertEqual(self.poll(6100),flow.FAIL)
        self.assertEqual(self.finish(6100),DRAINING);self.assertEqual(self.get(35),0)
    def test_clear_requires_ctl_work_released_then_retains_highwaters(self):
        self.complete();self.assertEqual(self.call('clear'),-1);self.finish()
        self.assertEqual(self.call('clear'),-1);self.assertEqual(self.call('ctl_poll',107),RESUMING)
        self.assertEqual(self.call('clear'),1);self.assertEqual((self.get(23),self.get(24)),(1,1))
        self.assertEqual(self.call('text',3),None)
    def test_repeated_finish_rejected_without_extra_resume_or_delivery(self):
        self.complete();self.assertEqual(self.finish(),WORK_DRAIN)
        self.assertEqual(self.finish(107),-1);self.assertEqual(self.call('ctl_poll',108),RESUMING)
        self.assertEqual(self.get(35),1)
    def test_local_step_mode_refusal_can_be_cleared_without_send(self):
        d=self.definition([dict(id='one',action='system.op',target='system',peer_op='tts',params={'text':'x'})])
        self.listening();self.route(d);self.assertEqual(self.call('ctl_poll',103),RESUMING)
        self.assertEqual(self.get(2),0);self.assertEqual(self.call('clear'),1)
    def test_requested_audio_refusal_never_admits_or_sends(self):
        self.listening();self.route(self.one_step(audio=2))
        self.assertEqual(self.call('ctl_poll',103),RESUMING);self.assertEqual(self.get(2),0)
        self.assertEqual(self.call('clear'),1)
    def test_oneway_rejected_before_send(self):
        self.caps['apps'][0]['ops'][0]['oneway']=True;self.init();self.working()
        self.assertEqual(self.dispatch(),flow.FAIL);self.assertEqual(self.get(2),0)
    def test_current_flow_requires_new_run_after_resume_cycle(self):
        self.complete();self.finish();self.call('ctl_poll',107)
        self.assertEqual(self.fence(41,now=108,generation=6,sequence=1),4)
        self.assertEqual(self.call('clear'),1)
        self.listening(cycle=2,now=109,gen=6,sequence=2);self.route(cycle=2,now=111)
        self.assertEqual(self.call('ctl_poll',111),RESUMING) # old run refused, no send
        self.assertEqual(self.get(2),1)
    def test_second_cycle_new_flow_and_generation_reject_old_callbacks(self):
        self.complete();self.finish();self.call('ctl_poll',107)
        self.assertEqual(self.fence(41,now=108,generation=6,sequence=1),4);self.assertEqual(self.call('clear'),1)
        self.option(15,2);self.listening(cycle=2,now=109,gen=6,sequence=2);self.route(cycle=2,now=111)
        self.assertEqual(self.call('ctl_poll',111),WORK)
        self.assertEqual(self.dispatch(2,112,cycle=2),flow.WAIT)
        self.assertEqual(self.ready(now=999999),-1);self.assertEqual(self.get(12),112)
        value=dict(kind='result',command_id=uuid(2),task_id='second',text='new')
        self.assertEqual(self.receive(32,value,ticket=2,now=113,cycle=2,generation=6),flow.DRAIN)
        self.assertEqual(self.poll(114,cycle=2),flow.DONE)
        self.assertEqual(self.finish(114,cycle=2),WORK_DRAIN)
    def test_resume_requires_real_producer_release_and_resumed(self):
        self.complete();self.finish();self.call('ctl_poll',107);self.option(4,0)
        self.assertEqual(self.fence(41,now=108,generation=6,sequence=1),-1)
        self.assertNotEqual(self.get(0),ACTIVE);self.assertEqual(self.get(38),0)
    def test_finish_at_original_ctl_deadline_closes_instead_of_resuming(self):
        self.complete();self.assertEqual(self.finish(900103),DRAINING)
        self.assertEqual(self.call('ctl_poll',900104),CLOSED);self.assertEqual(self.get(35),0)
    def test_successful_reap_callback_cannot_clear_live_adapter(self):
        self.option(5,1);self.complete();self.assertEqual(self.get(19),2**64-1)
        self.assertEqual((self.get(3),self.get(4),self.get(5)),(0,0,1))
        self.assertEqual(self.finish(),WORK_DRAIN)
    def test_cancelled_reap_callback_cannot_clear_original_owned(self):
        self.option(5,1);self.prime();self.option(10,0)
        self.assertEqual(self.call('official',105),DRAINING);self.assertEqual(self.get(19),2**64-1)
        self.assertEqual(self.get(3),1);self.option(10,1)
        self.assertEqual(self.call('ctl_poll',106),CLOSED);self.assertEqual(self.get(19),2**64-1)
    def test_duplicate_cancel_does_not_close_twice(self):
        self.prime();self.option(10,0)
        self.assertEqual(self.call('cancel_api',91,1,1,105),flow.DRAIN)
        self.assertEqual(self.call('cancel_api',91,1,1,106),flow.DRAIN)
        self.assertEqual(self.get(9),1);self.option(10,1);self.assertEqual(self.poll(107),flow.CANCEL)
        self.assertEqual(self.finish(107),DRAINING)
    def test_bound_task_is_preserved_through_official_cancel_reap(self):
        self.prime();self.receive(6,dict(command_id=uuid(1),task_id='bound-task',state='started'))
        self.assertEqual(self.call('official',106),DRAINING);self.assertEqual(self.call('ctl_poll',107),CLOSED)
        self.assertEqual(self.call('text',2),b'bound-task');self.assertEqual((self.get(17),self.get(18)),(91,7))
    def test_wrong_generation_ready_closes_original_and_no_success_delivery(self):
        self.prime();value=dict(kind='result',command_id=uuid(1),task_id='bad')
        self.assertEqual(self.receive(32,value,generation=6),flow.DRAIN)
        self.assertEqual(self.poll(),flow.FAIL);self.assertEqual(self.finish(),DRAINING)
        self.assertEqual((self.get(2),self.get(9),self.get(35)),(1,1,0))
    def test_success_drain_accepts_original_task_without_second_step(self):
        self.prime();self.ready();self.option(10,0)
        value=dict(kind='result',epoch=6,command_id=uuid(9),task_id='old',app_version='1',hook_version='1',text='old')
        self.assertEqual(self.receive(45,value,now=106),flow.DRAIN);self.assertEqual(self.get(22),4)
        self.assertEqual(self.poll(107),flow.DRAIN);self.option(10,1);self.assertEqual(self.poll(108),flow.DONE)
        self.assertEqual(self.get(2),1)
    def test_sanitizer_truncation_mutation_and_strict_cancel_drain(self):
        caps=Path(self.tmp.name)/'caps.json';caps.write_bytes(flow.encoded(self.caps));out=Path(self.tmp.name)/'sanitize'
        r=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie',
            '-DCTL_FLOW_SANITIZE_MAIN',f'-DCTL_FLOW_CAPS="{caps}"',
            *map(str,PRODUCTION),str(FIXTURE),'-o',str(out)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        r=subprocess.run([str(out)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('ctl flow sanitize: pass',r.stdout)

if __name__=='__main__':unittest.main()
