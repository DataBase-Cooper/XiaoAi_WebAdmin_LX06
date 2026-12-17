"""LX06_TEST_FIXTURE_ONLY: fixed-epoch FLOW with actual serial session."""
import ctypes as C
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_flow_c as flow
import test_session_c as session
from test_contracts import ROOT

BRIDGE=ROOT.parents[2]/'runtime/dialogue-core/bridge'
FIXTURE=Path(__file__).parent/'shared/flow_session_fixture.c'

class FlowSessionC(unittest.TestCase):
    # Reuse only typed-definition constructors, not the legacy test cases.
    bindings=flow.FlowC.bindings
    definition=flow.FlowC.definition
    one_step=flow.FlowC.one_step
    begin=flow.FlowC.begin
    dispatch=flow.FlowC.dispatch
    poll=flow.FlowC.poll
    def call(self,name,*args):
        if name=='error':return self.lib.joint_text(self.state,0)
        return getattr(self.lib,'joint_'+name)(self.state,*args)
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp')
        cls.production=[ROOT/n for n in ('caps.c','caps_json.c','describe.c')]+[
            BRIDGE/n for n in ('wire.c','discovery.c','operation.c','session.c','system_op.c','system_file.c','flow.c')]
        cls.sources=cls.production+[FIXTURE]
        out=Path(cls.tmp.name)/'joint.so'
        result=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared',
            *map(str,cls.sources),'-o',str(out)],capture_output=True,text=True)
        if result.returncode:raise RuntimeError(result.stderr)
        cls.lib=C.CDLL(str(out));P=C.c_void_p;U=C.c_uint64;N=C.c_size_t
        cls.lib.joint_size.restype=N
        signatures={'init':[P,P,N],
            'begin':[P,C.POINTER(flow.Definition),C.POINTER(flow.Binding),N,U,U,C.c_char_p,C.c_char_p],
            'pin':[P,U,U,U],'checkpoint_set':[P,U],'dispatch':[P,U,U,U,U,C.c_char_p],
            'receive':[P,U,U,U,P,N],'poll':[P,U,U,C.c_int],
            'clear':[P],'output':[P,P,N,C.POINTER(N)],'silent':[P,U],
            'option':[P,C.c_uint,C.c_int],'get':[P,C.c_uint],'text':[P,C.c_uint],
            'wire':[P,P,N],'caps':[P,U,P,N],'heartbeat':[P,U],
            'clean':[P],'erased':[P]}
        for name,args in signatures.items():getattr(cls.lib,'joint_'+name).argtypes=args
        cls.lib.joint_get.restype=U;cls.lib.joint_text.restype=C.c_char_p;cls.lib.joint_wire.restype=N
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.state=C.create_string_buffer(self.lib.joint_size());self.keep=[]
        self.caps=json.loads((ROOT/'caps.fixture.json').read_bytes())
        self.caps['features'].append('session.command_id')
        self.caps['apps'][0]['ops'][0]['returns']={'json_fields':['index','note']}
        self.init()
    def init(self):
        raw=flow.encoded(self.caps);self.assertEqual(self.call('init',raw,len(raw)),1)
    def accept_caps(self,epoch=7):
        raw=flow.encoded(self.caps);self.assertEqual(self.call('caps',epoch,raw,len(raw)),1)
    def pin(self,run=1,epoch=7,generation=5):return self.call('pin',run,epoch,generation)
    def get(self,key):return self.call('get',key)
    def option(self,key,value):self.call('option',key,value)
    def receive(self,kind=32,value=None,now=101,ticket=1,run=1,**header):
        raw=session.packet(kind,value,**header)
        rc=self.call('receive',run,ticket,now,raw,len(raw));self.assertEqual(self.call('clean'),1);return rc
    def ready(self,n=1,now=101,**patch):
        v=dict(kind='result',command_id=session.uuid(n),task_id=f'task-{n}',json={'index':1},text=f'合成{n}')
        v.update(patch);return self.receive(32,v,now,ticket=n)
    def prime(self,d=None):
        self.assertEqual(self.begin(d),1);self.assertEqual(self.pin(),1);self.assertEqual(self.dispatch(),flow.WAIT)
    def second(self):
        self.prime();self.assertEqual(self.ready(),flow.DRAIN);self.assertEqual(self.poll(),flow.NEXT)
        self.assertEqual(self.dispatch(2,7,103),flow.WAIT)
    def test_actual_joint_storage_including_fixture_bookkeeping_fits_256kib(self):
        self.assertLessEqual(self.lib.joint_size(),262144)

    def test_nested_start_and_reap_borrows_may_overwrite_scratch_between_steps(self):
        self.option(4,1);self.second()
        self.assertEqual(self.call('clean'),1)
        self.assertEqual(json.loads(self.call('text',1))['params'],{'index':1})
        self.assertEqual(self.ready(2,104),flow.DRAIN)
        self.assertEqual(self.poll(105),flow.DONE);self.assertEqual(self.call('clean'),1)
        out=C.create_string_buffer(8240);n=C.c_size_t()
        self.assertEqual(self.call('output',out,len(out),C.byref(n)),1)
        self.assertEqual(json.loads(out.raw[:n.value]),'合成2')
        self.assertEqual(self.call('clean'),1)

    def test_output_reference_survives_nested_release_scratch_overwrite(self):
        definition=self.definition([dict(id='one',action='demo.search',
            params={'query':'test'})],output=flow.ref('index','one'))
        self.option(4,1);self.prime(definition)
        self.assertEqual(self.ready(json={'index':37}),flow.DRAIN)
        self.assertEqual(self.poll(),flow.DONE)
        out=C.create_string_buffer(8240);n=C.c_size_t()
        self.assertEqual(self.call('output',out,len(out),C.byref(n)),1)
        self.assertEqual(json.loads(out.raw[:n.value]),37)
        self.assertEqual(self.call('clean'),1)

    def test_same_epoch_two_real_session_steps_refs_and_original_output(self):
        self.second();self.assertEqual(json.loads(self.call('text',1))['params'],{'index':1})
        self.assertEqual(self.get(7),2);self.assertEqual(self.get(17),7);self.assertEqual(self.get(18),5)
        out=C.create_string_buffer(8240);n=self.call('wire',out,len(out))
        header=session.HEADER.unpack(out.raw[:48]);self.assertEqual((header[2],header[5],header[6]),(1,7,5))
        self.assertEqual(json.loads(out.raw[48:n])['command_id'],session.uuid(2))
        self.assertEqual(self.ready(2,104),flow.DRAIN);self.assertEqual(self.poll(105),flow.DONE)
        self.assertEqual((self.get(10),self.get(11),self.get(13)),(1,2,0))
        n=C.c_size_t(99);self.assertEqual(self.call('output',out,len(out),C.byref(n)),1)
        self.assertEqual(json.loads(out.raw[:n.value]),'合成2')
    def test_checkpoint_chosen_first_cannot_pin_and_default_is_unselected(self):
        self.assertEqual(self.begin(),1)
        # Legacy duplicate-epoch cases remain in the original test_flow_c.py.
        self.assertEqual((self.get(5),self.get(6)),(0,0))
        self.assertEqual(self.call('checkpoint_set',1),1);self.assertEqual(self.pin(),-1)
    def test_pin_rejects_zero_wrong_run_or_repeated_selection_without_mutation(self):
        self.begin()
        for args in ((0,7,5),(2,7,5),(1,0,5),(1,7,0)):
            self.assertEqual(self.call('pin',*args),-1);self.assertEqual((self.get(5),self.get(6)),(0,0))
        self.assertEqual(self.pin(),1)
        self.assertEqual(self.pin(epoch=8,generation=6),-1);self.assertEqual((self.get(5),self.get(6)),(7,5))
    def test_pin_requires_started_and_fresh_flow(self):
        self.assertEqual(self.pin(),-1);self.prime()
        self.assertEqual(self.pin(),-1);self.ready();self.poll();self.assertEqual(self.pin(),-1)
    def test_checkpoint_and_fixed_mode_are_mutually_exclusive(self):
        self.begin();self.pin();self.assertEqual(self.call('checkpoint_set',1),-1)
        self.assertEqual(self.get(19),0);self.assertEqual(self.dispatch(),flow.WAIT)
        self.assertEqual(self.get(19),0)
    def test_local_and_audio_steps_refused_before_choosing_mode(self):
        definitions=[self.one_step(audio=2),self.definition([
            dict(id='one',action='system.op',target='system',peer_op='accept')])]
        for d in definitions:
            self.init();self.begin(d);self.assertEqual(self.pin(),-1)
            self.assertEqual((self.get(5),self.get(6),self.get(1)),(0,0,0))
    def test_feature_checked_each_dispatch_even_when_already_chosen(self):
        self.begin();self.pin();self.caps['features'].remove('session.command_id');self.accept_caps()
        self.assertEqual(self.dispatch(),flow.FAIL);self.assertEqual(self.get(1),0)
    def test_snapshot_and_wrong_epoch_caps_cannot_authorize_mode(self):
        for forget in (True,False):
            self.init();self.begin();self.pin()
            if forget:self.option(2,0)
            else:
                # Fixed caps objects refuse rebranding a live connection.
                raw=flow.encoded(self.caps);self.assertEqual(self.call('caps',8,raw,len(raw)),-6)
            self.assertEqual(self.dispatch(),flow.FAIL);self.assertEqual(self.get(1),0)
    def test_different_dispatch_epoch_refused_without_start(self):
        self.begin();self.pin();self.assertEqual(self.dispatch(epoch=8),flow.FAIL);self.assertEqual(self.get(1),0)
    def test_distinct_command_and_monotonic_ticket_still_required(self):
        for ticket,cmd in ((2,flow.command(1)),(1,flow.command(2))):
            self.init();self.prime();self.ready();self.poll()
            self.assertEqual(self.dispatch(ticket,7,103,cmd=cmd),flow.FAIL);self.assertEqual(self.get(1),1)
    def test_oneway_rejected_before_session_prepare_or_send(self):
        self.caps['apps'][0]['ops'][0]['oneway']=True;self.init();self.begin();self.pin()
        self.assertEqual(self.dispatch(),flow.FAIL);self.assertEqual((self.get(1),self.get(7)),(0,0))
    def test_final_end_allowed_but_intermediate_end_refused(self):
        self.caps['apps'][0]['ops'][0]['session']='end';self.init();self.begin();self.pin()
        self.assertEqual(self.dispatch(),flow.FAIL);self.assertEqual(self.get(1),0)
    def test_current_caps_parameter_revocation_checked_for_successor(self):
        self.prime();self.ready();self.poll()
        self.caps['apps'][0]['ops'][1]['params']['index']['values']=[2];self.accept_caps()
        self.assertEqual(self.dispatch(2,7,103),flow.FAIL);self.assertEqual(self.get(1),1)
    def test_feature_removal_blocks_successor_in_existing_session(self):
        self.prime();self.ready();self.poll()
        self.caps['features'].remove('session.command_id');self.accept_caps()
        self.assertEqual(self.dispatch(2,7,103),flow.FAIL);self.assertEqual(self.get(7),1)
    def test_nondefault_generation_is_encoded_and_never_audio_authority(self):
        self.begin();self.assertEqual(self.pin(generation=9),1);self.assertEqual(self.dispatch(),flow.WAIT)
        out=C.create_string_buffer(8240);self.call('wire',out,len(out))
        header=session.HEADER.unpack(out.raw[:48]);self.assertEqual((header[5],header[6]),(7,9))
        value=dict(kind='result',command_id=session.uuid(),task_id='task-1',json={'index':1})
        self.assertEqual(self.receive(32,value,generation=9),flow.DRAIN)
        self.assertEqual(self.poll(),flow.NEXT);self.assertEqual(self.get(18),9)
    def test_references_keep_original_declarations_under_same_epoch(self):
        self.prime();self.ready();self.poll()
        self.caps['apps'][0]['ops'][0]['returns']={'json_fields':[]};self.accept_caps()
        self.assertEqual(self.dispatch(2,7,103),flow.WAIT)
    def test_ready_does_not_bypass_real_session_reap(self):
        self.prime();self.option(0,0);self.assertEqual(self.ready(),flow.DRAIN)
        self.assertEqual(self.poll(),flow.DRAIN);self.assertEqual(self.dispatch(2,7,103),flow.DRAIN)
        self.assertEqual((self.get(7),self.get(9),self.get(11)),(1,1,0))
        self.option(0,1);self.assertEqual(self.poll(104),flow.NEXT)
        self.assertEqual(self.call('text',2),flow.command(1));self.assertEqual(self.call('text',3),b'task-1')
        self.assertEqual(self.dispatch(2,7,105),flow.WAIT)
    def test_non_one_reap_proof_cannot_release_next_step(self):
        for proof in (-1,2):
            self.init();self.prime();self.ready();self.option(0,proof)
            self.assertEqual(self.poll(),flow.DRAIN);self.assertEqual(self.get(11),0)
            self.assertEqual(self.dispatch(2,7,103),flow.DRAIN);self.assertEqual(self.get(7),1)
    def test_retired_command_grant_ready_state_error_cannot_complete_successor(self):
        for kind in (6,32,44):
            self.init();self.second()
            value=dict(kind='result',state='started',command_id=session.uuid(1),task_id='task-1',
                       code='quota_exhausted',json={'index':2},audio={'speaker':'open'})
            if kind==32:value=dict(kind='result',command_id=session.uuid(1),task_id='task-1',json={'index':1},text='合成1')
            self.assertEqual(self.receive(kind,value,104,ticket=2),flow.WAIT)
            self.assertEqual((self.get(3),self.get(2),self.get(9)),(1,0,1))
            self.assertEqual(self.ready(2,105),flow.DRAIN);self.assertEqual(self.poll(106),flow.DONE)
    def test_retired_terminal_conflicts_drain_without_completing_successor(self):
        for kind,patch in ((32,{'text':'changed'}),(32,{'json':{'index':2}}),(40,{'code':'unsupported'})):
            self.init();self.second();value=dict(kind='result',command_id=session.uuid(1),task_id='task-1',json={'index':1},text='合成1')
            value.update(patch)
            self.assertEqual(self.receive(kind,value,104,ticket=2),flow.DRAIN)
            self.assertEqual(self.get(3),1);self.assertEqual(self.call('error'),b'bridge_unreachable')
            self.assertEqual(self.poll(105),flow.FAIL)
    def test_wrong_wire_generation_closes_original_without_progress(self):
        for gen in (0,4,6):
            self.init();self.prime();v=dict(kind='result',command_id=session.uuid(),task_id='task-1')
            self.assertEqual(self.receive(32,v,generation=gen),flow.DRAIN)
            self.assertEqual((self.get(3),self.get(8)),(0,0));self.assertEqual(self.poll(),flow.FAIL)
    def test_unexpected_confirmed_audio_fails_without_success_record(self):
        self.prime();self.assertEqual(self.ready(audio={'speaker':'open'}),flow.DRAIN)
        self.assertEqual(self.get(3),0);self.assertEqual(self.call('error'),b'unsupported')
        self.assertEqual(self.poll(),flow.FAIL);self.assertEqual(self.call('erased'),1)
    def test_ack_diagnostic_state_and_task_do_not_complete_step(self):
        self.prime()
        v=dict(command_id=session.uuid(),task_id='task-1',state='started')
        self.assertEqual(self.receive(6,v),flow.WAIT)
        self.assertEqual(self.receive(44,dict(v,step={'n':1,'text':'合成'}),102),flow.WAIT)
        self.assertEqual(self.receive(35,{'text':'diagnostic'},103),flow.WAIT)
        self.assertEqual(self.receive(45,dict(v,kind='result',epoch=7,app_version='1',hook_version='1'),104),flow.WAIT)
        self.assertEqual(self.get(3),0);self.assertEqual(self.ready(now=105),flow.DRAIN)
    def test_quota_error_is_original_terminal_failure_no_successor(self):
        self.prime();v=dict(command_id=session.uuid(),code='quota_exhausted',msg='原额度话术')
        self.assertEqual(self.receive(40,v),flow.DRAIN);self.assertEqual(self.call('error'),b'quota_exhausted')
        self.assertEqual(self.poll(),flow.FAIL);self.assertEqual((self.get(3),self.get(1)),(0,1))
    def test_task_binding_change_closes_without_false_success(self):
        self.prime();self.receive(6,dict(command_id=session.uuid(),task_id='task-1',state='started'))
        self.assertEqual(self.ready(now=102,task_id='other'),flow.DRAIN)
        self.assertEqual(self.poll(103),flow.FAIL);self.assertEqual(self.get(3),0)
    def test_local_old_run_or_ticket_cannot_change_current_clock(self):
        self.second();before=self.get(12)
        raw=session.packet(32,dict(kind='result',command_id=session.uuid(2),task_id='task-2'))
        for run,ticket in ((2,2),(1,1)):
            self.assertEqual(self.call('receive',run,ticket,2**64-1,raw,len(raw)),flow.WAIT)
            self.assertEqual(self.get(12),before)
    def test_single_step_deadline_and_cancel_reap_remain_required(self):
        self.prime();self.option(0,0);self.assertEqual(self.poll(5100),flow.DRAIN)
        self.assertEqual(self.call('error'),b'op_timeout');self.assertEqual(self.get(2),1)
        self.assertEqual(self.poll(5101),flow.DRAIN);self.assertEqual(self.get(2),1)
        self.option(0,1);self.assertEqual(self.poll(5102),flow.FAIL);self.assertEqual(self.get(11),1)
    def test_pinning_and_idle_wait_do_not_reset_overall_deadline(self):
        self.begin();self.pin();self.assertEqual(self.poll(900100),flow.FAIL)
        self.assertEqual(self.get(1),0);self.assertEqual(self.call('error'),b'op_timeout')
    def test_clock_rollback_cancels_once_without_dispatching_successor(self):
        self.second();self.option(0,0);self.assertEqual(self.poll(102),flow.DRAIN)
        self.assertEqual(self.call('error'),b'bridge_unreachable')
        self.assertEqual((self.get(2),self.get(1)),(1,2))
        self.option(0,1);self.assertEqual(self.poll(104),flow.FAIL)
    def test_preemption_does_not_fabricate_success_or_retry(self):
        self.prime();self.option(0,0);self.assertEqual(self.poll(102,preempt=1),flow.DRAIN)
        self.assertEqual(self.call('clear'),0);self.assertEqual(self.poll(103,preempt=1),flow.DRAIN)
        self.assertEqual(self.get(2),1);self.option(0,1);self.assertEqual(self.poll(104),flow.CANCEL)
        self.assertEqual(self.call('erased'),1);self.assertEqual(self.get(1),1)
    def test_busy_keeps_pinned_identity_and_does_not_consume_uuid(self):
        self.begin();self.pin();self.option(1,0);self.assertEqual(self.dispatch(),flow.NEXT)
        self.assertEqual((self.get(5),self.get(6),self.get(7)),(7,5,0))
        self.option(1,1);self.assertEqual(self.dispatch(now=101),flow.WAIT);self.assertEqual(self.get(7),1)
    def test_uncertain_start_requires_drain_and_never_retry(self):
        self.begin();self.pin();self.option(1,-1);self.option(0,0)
        self.assertEqual(self.dispatch(),flow.DRAIN);self.assertEqual(self.get(2),1)
        self.assertEqual(self.dispatch(2,7,101),flow.DRAIN);self.assertEqual(self.get(1),1)
        self.option(0,1);self.assertEqual(self.poll(),flow.FAIL)
    def test_clear_erases_mode_but_keeps_monotonic_identity_limits(self):
        self.prime(self.one_step());self.ready();self.assertEqual(self.poll(),flow.DONE)
        self.assertEqual(self.call('clear'),1);self.assertEqual((self.get(5),self.get(6)),(0,0))
        self.assertEqual(self.get(16),1);self.assertEqual(self.begin(run=1),-1)
        self.assertEqual(self.begin(run=2),1);self.assertEqual(self.pin(run=2,epoch=8,generation=6),1)
    def test_silent_policy_can_harden_fixed_mode_without_altering_identity(self):
        self.caps['apps'][0]['ops'][0]['silent']=True;self.init();self.begin(self.one_step());self.pin()
        self.assertEqual(self.call('silent',1),1);self.assertEqual(self.dispatch(),flow.WAIT)
        self.assertEqual((self.get(5),self.get(6)),(7,5))
    def test_session_reap_callback_reentry_cannot_close_live_session(self):
        self.prime();self.ready();self.option(3,1);self.assertEqual(self.poll(),flow.NEXT)
        self.assertEqual(self.get(21),2**64-1);self.assertEqual(self.get(8),1)
    def test_sanitized_real_joint_sequence_and_wire_boundaries(self):
        caps=Path(self.tmp.name)/'caps.json';caps.write_bytes(flow.encoded(self.caps))
        out=Path(self.tmp.name)/'sanitize'
        result=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie',
            '-DFLOW_SESSION_SANITIZE_MAIN',f'-DFLOW_SESSION_CAPS="{caps}"',
            *map(str,self.sources),'-o',str(out)],capture_output=True,text=True)
        if result.returncode:self.fail(result.stderr)
        result=subprocess.run([str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('flow session sanitize: pass',result.stdout)

if __name__=='__main__':unittest.main()
