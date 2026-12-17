"""LX06_TEST_FIXTURE_ONLY: typed definitions + real C flow/operation/system."""
from copy import deepcopy
import ctypes as C
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from test_contracts import ROOT

BRIDGE=ROOT.parents[2]/'runtime/dialogue-core/bridge'
FIXTURE=Path(__file__).parent/'shared/flow_fixture.c'
NEXT,WAIT,DRAIN,DONE,FAIL,CANCEL=1,2,3,4,5,6

class Value(C.Structure):
    _fields_=[('source',C.c_int),('literal',C.c_char_p),('step',C.c_char_p),('key',C.c_char_p)]
class Binding(C.Structure):
    _fields_=[('key',C.c_char_p),('value',Value)]
class Step(C.Structure):
    _fields_=[('id',C.c_char_p),('action',C.c_char_p),('target',C.c_char_p),('peer_op',C.c_char_p),
              ('params',C.POINTER(Binding)),('set',C.POINTER(Binding)),('param_count',C.c_size_t),
              ('set_count',C.c_size_t),('audio',C.c_uint)]
class Definition(C.Structure):
    _fields_=[('steps',C.POINTER(Step)),('count',C.c_size_t),('output',C.POINTER(Value))]

def encoded(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()
def command(n):return f'01939000-0000-7000-8000-{n:012x}'.encode()
def ref(key,step=None,text=False):return Value(1 if step is None else 3 if text else 2,None,step.encode() if step else None,key.encode() if key else None)
def literal(v):return Value(0,encoded(v),None,None)
def wire(kind,value,epoch=7):
    payload=encoded(value)
    return struct.pack('<IHHIIQQQQ',0x31474344,1,kind,len(payload),0,epoch,0,0,0)+payload

class FlowC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp')
        cls.production=[ROOT/n for n in ('caps.c','caps_json.c','describe.c')]+[
            BRIDGE/n for n in ('wire.c','discovery.c','operation.c','system_op.c','system_file.c','flow.c')]
        cls.sources=[str(p) for p in cls.production]+[str(FIXTURE)]
        lib=Path(cls.tmp.name)/'flow.so'
        subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-shared','-fPIC',*cls.sources,'-o',str(lib)],check=True,capture_output=True)
        cls.lib=C.CDLL(str(lib));cls.lib.fixture_size.restype=C.c_size_t;cls.lib.fixture_flow_size.restype=C.c_size_t
        sig={
            'init':[C.c_void_p], 'caps':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t],
            'begin':[C.c_void_p,C.POINTER(Definition),C.POINTER(Binding),C.c_size_t,C.c_uint64,C.c_uint64,C.c_char_p,C.c_char_p],
            'silent':[C.c_void_p,C.c_uint64,C.c_int],
            'dispatch':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64,C.c_char_p],
            'receive':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t],
            'task':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t],
            'local':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64],
            'poll':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_int], 'io':[C.c_void_p,C.c_int,C.c_int,C.c_int],
            'get':[C.c_void_p,C.c_uint], 'output':[C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]}
        for n in ('clear','forget','clean','erased','remaining','request','error'):sig[n]=[C.c_void_p]
        for n,args in sig.items():getattr(cls.lib,'fixture_'+n).argtypes=args
        cls.lib.fixture_remaining.restype=C.c_uint64
        for n in ('request','error'):getattr(cls.lib,'fixture_'+n).restype=C.c_char_p

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.state=C.create_string_buffer(self.lib.fixture_size());self.assertEqual(self.call('init'),1);self.keep=[]
        self.caps=json.loads((ROOT/'caps.fixture.json').read_bytes())
        self.caps['apps'][0]['ops'][0]['returns']={'json_fields':['index','note']}
        self.caps['peer_ops']=[{'op':'accept','params':{}},{'op':'say','params':{'text':{'type':'string'}}}]
        self.accept_caps()
    def call(self,name,*args):return getattr(self.lib,'fixture_'+name)(self.state,*args)
    def accept_caps(self,epoch=7,now=100):
        raw=encoded(self.caps);self.assertEqual(self.call('caps',epoch,now,raw,len(raw)),1)
    def bindings(self,values):
        b=(Binding*len(values))(*(Binding(k.encode(),v if isinstance(v,Value) else literal(v)) for k,v in values.items()))
        self.keep.append(b);return b
    def definition(self,steps=None,output=None):
        if steps is None:steps=[dict(id='one',action='demo.search',params={'query':ref('query')}),
                                dict(id='two',action='demo.choose',params={'index':ref('index','one')})]
        typed=[]
        for s in steps:
            p=self.bindings(s.get('params',{}));b=self.bindings(s.get('set',{}))
            typed.append(Step(s['id'].encode(),s['action'].encode(),s.get('target','').encode() or None,
                              s.get('peer_op','').encode() or None,p,b,len(p),len(b),s.get('audio',0)))
        array=(Step*len(typed))(*typed);self.keep.append(array)
        out=C.pointer(output) if output is not None else None
        d=Definition(array,len(array),out);self.keep.append(d);return d
    def begin(self,d=None,inputs=None,run=1,now=100,source=b'scheduled',wake=None):
        d=self.definition() if d is None else d;b=self.bindings({'query':'合成测试'} if inputs is None else inputs)
        self.keep.append((source,wake))
        rc=self.call('begin',C.byref(d),b,len(b),run,now,source,wake);self.assertEqual(self.call('clean'),1);return rc
    def dispatch(self,ticket=1,epoch=7,now=100,run=1,cmd=None):
        rc=self.call('dispatch',run,ticket,epoch,now,command(ticket) if cmd is None else cmd)
        self.assertEqual(self.call('clean'),1);return rc
    def receive(self,kind,value,now=101,ticket=1,epoch=7,run=1):
        raw=wire(kind,value,epoch);rc=self.call('receive',run,ticket,epoch,now,raw,len(raw));self.assertEqual(self.call('clean'),1);return rc
    def poll(self,now=102,run=1,preempt=0):
        rc=self.call('poll',run,now,preempt);self.assertEqual(self.call('clean'),1);return rc
    def task(self,value=None,now=103,ticket=1,run=1):
        value=value or dict(kind='result',epoch=7,command_id=command(1).decode(),task_id='task-one',
                            app_version='1',hook_version='1',json={'index':1},text='合成完成')
        raw=encoded(value);rc=self.call('task',run,ticket,now,raw,len(raw));self.assertEqual(self.call('clean'),1);return rc
    def one_step(self,**extra):return self.definition([dict(id='one',action='demo.search',params={'query':'合成'},**extra)])
    def ready(self,value=None,**kw):return self.receive(32,value or {'kind':'result','json':{'index':1},'text':'合成完成'},**kw)
    def ack(self,**kw):return self.receive(6,{'state':'started','task_id':'task-one','command_id':command(1).decode()},**kw)
    def get(self,k):return self.call('get',k)

    def test_real_wire_two_step_refs_and_output(self):
        self.assertLess(self.lib.fixture_flow_size(),48*1024)
        self.assertEqual(self.begin(),1);self.assertEqual(self.dispatch(),WAIT)
        request=json.loads(self.call('request'));self.assertEqual(request['params'],{'query':'合成测试'})
        self.assertEqual(request['audio'],{'mic':'close','speaker':'close','ring':'close'})
        self.assertEqual(self.ready(),DRAIN);self.assertEqual(self.poll(),NEXT)
        self.accept_caps(8,103);self.assertEqual(self.dispatch(2,8,103),WAIT)
        request=json.loads(self.call('request'));self.assertEqual(request['params'],{'index':1})
        self.assertEqual(request['command_id'],command(2).decode())
        self.assertEqual(self.ready(now=104,ticket=2,epoch=8),DRAIN);self.assertEqual(self.poll(105),DONE)
        out=C.create_string_buffer(8192);n=C.c_size_t(99)
        self.assertEqual(self.call('output',out,len(out),C.byref(n)),1);self.assertEqual(json.loads(out.raw[:n.value]),'合成完成')
        self.assertEqual(self.call('clear'),1);self.assertEqual(self.call('erased'),1)

    def test_silent_flow_rechecks_each_step_caps_before_any_side_effect(self):
        self.caps['apps'][0]['ops'][0]['silent']=True;self.accept_caps()
        self.begin();self.assertEqual(self.call('silent',1,0),1);self.assertEqual(self.dispatch(),WAIT)
        self.ready();self.poll();self.accept_caps(8,103)
        self.assertEqual(self.dispatch(2,8,103),FAIL);self.assertEqual(self.get(1),1)
        self.assertEqual(self.call('error'),b'unsupported')

    def test_silent_flow_missing_declaration_and_audio_open_rejected(self):
        self.begin(self.one_step());self.call('silent',1,0)
        self.assertEqual(self.dispatch(),FAIL);self.assertEqual(self.get(1),0)
        self.call('init');self.caps['apps'][0]['ops'][0]['silent']=True;self.accept_caps()
        self.begin(self.one_step(audio=2));self.call('silent',1,0)
        self.assertEqual(self.dispatch(),FAIL);self.assertEqual(self.get(1),0)

    def test_silent_flow_system_needs_explicit_ack_allowlist(self):
        d=self.definition([dict(id='one',action='system.op',target='system',peer_op='accept')])
        self.begin(d);self.call('silent',1,0);self.assertEqual(self.dispatch(),FAIL);self.assertEqual(self.get(1),0)
        self.call('init');self.accept_caps();self.begin(d)
        self.assertEqual(self.call('silent',1,3),1);self.assertEqual(self.dispatch(),WAIT)
        self.assertEqual(self.call('local',1,1,101),DRAIN);self.assertEqual(self.poll(),DONE)
        self.call('init');self.accept_caps()
        d=self.definition([dict(id='one',action='system.op',target='system',peer_op='say',params={'text':'fixture'})])
        self.begin(d);self.assertEqual(self.call('silent',1,1),-1)
        self.assertEqual(self.call('silent',1,3),1);self.assertEqual(self.dispatch(),FAIL);self.assertEqual(self.get(1),0)

    def test_silent_policy_only_hardens_scheduled_run_before_first_dispatch(self):
        self.begin();self.assertEqual(self.call('silent',2,0),-1)
        self.assertEqual(self.call('silent',1,0),1);self.assertEqual(self.call('silent',1,0),-1)
        self.call('init');self.accept_caps();self.begin(source=b'local')
        self.assertEqual(self.call('silent',1,0),-1)
        self.call('init');self.accept_caps();self.begin();self.dispatch()
        self.assertEqual(self.call('silent',1,0),-1)

    def test_ack_state_text_do_not_advance_or_extend_deadline(self):
        self.begin();self.dispatch();self.assertEqual(self.ack(),WAIT)
        self.assertEqual(self.receive(44,{'step':{'n':1,'text':'fixture'}},now=102),WAIT)
        self.assertEqual(self.receive(35,{'text':'diagnostic'},now=103),WAIT);self.assertEqual(self.get(3),0)
        self.call('io',1,0,1);self.assertEqual(self.poll(5100),DRAIN);self.assertEqual(self.call('error'),b'op_timeout')
        self.call('io',1,1,1)
        self.assertEqual(self.poll(5101),FAIL);self.assertEqual(self.get(1),1)

    def test_actual_reap_before_next_and_no_automatic_successor(self):
        self.begin();self.dispatch();self.call('io',1,0,1)
        self.assertEqual(self.ready(),DRAIN);self.assertEqual(self.poll(),DRAIN)
        self.assertEqual(self.dispatch(2,8,103),DRAIN);self.assertEqual(self.get(1),1)
        self.call('io',1,1,1);self.assertEqual(self.poll(104),NEXT);self.assertEqual(self.get(1),1)

    def test_oneway_ack_disconnect_durable_ledger_original_identity(self):
        self.caps['apps'][0]['ops'][0]['oneway']=True;self.accept_caps()
        self.begin();self.dispatch();self.ack();self.assertEqual(self.receive(32,{'kind':'result'},now=102),WAIT)
        # READY is not accepted for oneway: operation closes, but ACK remains bound.
        self.call('io',1,1,0);self.assertEqual(self.task(),WAIT);self.assertEqual(self.get(3),0)
        self.call('io',1,1,1);self.assertEqual(self.task(now=104),DRAIN);self.assertEqual(self.poll(105),NEXT)
        self.assertEqual(self.task(now=106),NEXT);self.assertEqual(self.get(3),1)

    def test_foreign_historical_tasks_and_receipt_rejection(self):
        self.caps['apps'][0]['ops'][0]['oneway']=True;self.accept_caps();self.begin();self.dispatch();self.ack()
        v=dict(kind='result',epoch=7,command_id=command(1).decode(),task_id='task-one',json={'index':1})
        for patch in ({'epoch':8},{'command_id':command(2).decode()},{'task_id':'other'},{'kind':'state'}):
            self.assertEqual(self.task(dict(v,**patch)),WAIT)
        self.call('io',1,1,-1);self.assertEqual(self.task(),DRAIN);self.assertEqual(self.poll(104),FAIL)
        self.assertEqual(self.get(3),0)

    def test_quota_terminal_stops_and_cannot_be_success(self):
        self.begin();self.dispatch();self.assertEqual(self.receive(40,{'code':'quota_exhausted','msg':'原额度话术'}),DRAIN)
        self.assertEqual(self.poll(),FAIL);self.assertEqual(self.call('error'),b'quota_exhausted');self.assertEqual(self.get(1),1)

    def test_async_error_code_is_terminal_and_raw_json_not_success(self):
        self.caps['apps'][0]['ops'][0]['oneway']=True;self.accept_caps();self.begin();self.dispatch();self.ack()
        v=dict(kind='result',epoch=7,command_id=command(1).decode(),task_id='task-one',code='quota_exhausted',text='原话')
        self.assertEqual(self.task(v),DRAIN);self.assertEqual(self.poll(104),FAIL);self.assertEqual(self.call('error'),b'quota_exhausted')

    def test_task_before_ack_and_stale_row_clock_cannot_complete_current(self):
        self.caps['apps'][0]['ops'][0]['oneway']=True;self.accept_caps();self.begin();self.dispatch()
        self.assertEqual(self.task(now=2**64-1),WAIT);self.ack()
        stale=dict(kind='result',epoch=6,command_id=command(1).decode(),task_id='task-one')
        self.assertEqual(self.task(stale,now=2**64-1),WAIT);self.assertEqual(self.task(now=102),DRAIN)

    def test_async_unknown_code_and_secret_payload_rejected_without_success(self):
        for patch in ({'code':'new_wire_error'},{'json':{'Authorization':'synthetic-only'}}):
            self.call('init');self.caps['apps'][0]['ops'][0]['oneway']=True;self.accept_caps();self.begin();self.dispatch();self.ack()
            v=dict(kind='result',epoch=7,command_id=command(1).decode(),task_id='task-one',**patch)
            self.assertEqual(self.task(v),DRAIN);self.assertEqual(self.poll(104),FAIL);self.assertEqual(self.get(3),0)

    def test_session_end_middle_rejected_before_side_effects(self):
        self.caps['apps'][0]['ops'][0]['session']='end';self.accept_caps();self.begin()
        self.assertEqual(self.dispatch(),FAIL);self.assertEqual(self.get(1),0)

    def test_snapshot_cannot_run_or_changed_caps_authorize_next_step(self):
        self.begin();self.call('forget');self.assertEqual(self.dispatch(),FAIL);self.assertEqual(self.get(1),0)
        self.call('init');self.accept_caps();self.begin();self.dispatch();self.ready();self.poll()
        self.caps['apps'][0]['ops'][1]['params']['index']['values']=[2];self.accept_caps(8,103)
        self.assertEqual(self.dispatch(2,8,103),FAIL);self.assertEqual(self.get(1),1)

    def test_missing_undeclared_or_non_scalar_refs_cannot_dispatch(self):
        for result in ({'json':{}},{'json':{'index':{}}},{'json':{'index':True}},{'json':{'index':'1'}}):
            self.call('init');self.accept_caps();self.begin();self.dispatch();self.ready(dict(kind='result',**result));self.poll()
            self.accept_caps(8,103);self.assertEqual(self.dispatch(2,8,103),FAIL);self.assertEqual(self.get(1),1)
        self.call('init');self.caps['apps'][0]['ops'][0]['returns']={'json_fields':[]};self.accept_caps()
        self.begin();self.dispatch();self.ready();self.poll();self.accept_caps(8,103)
        self.assertEqual(self.dispatch(2,8,103),FAIL)

    def test_returns_are_original_execution_declarations(self):
        self.begin();self.dispatch();self.ready();self.poll()
        self.caps['apps'][0]['ops'][0]['returns']={'json_fields':[]};self.accept_caps(8,103)
        self.assertEqual(self.dispatch(2,8,103),WAIT)

    def test_forward_recursive_duplicate_and_bad_typed_definitions(self):
        invalid=[[],[dict(id='one',action='flow:nested')],
                 [dict(id='one',action='demo.search',params={'query':ref('index','two')}),dict(id='two',action='demo.choose')],
                 [dict(id='one',action='demo.search'),dict(id='one',action='demo.choose')],
                 [dict(id='bad.id',action='demo.search')],
                 [dict(id='one',action='system.op',peer_op='accept')],
                 [dict(id='one',action='demo.search',peer_op='accept')]]
        for steps in invalid:self.assertEqual(self.begin(self.definition(steps)), -1,steps)
        self.assertEqual(self.get(1),0);self.assertEqual(self.begin(inputs={'query':{'not':'scalar'}}),-1)

    def test_input_refs_and_set_use_shared_caps_types_and_audio_rules(self):
        self.assertEqual(self.begin(inputs={}),1);self.assertEqual(self.dispatch(),FAIL);self.assertEqual(self.get(1),0)
        self.call('init');self.accept_caps();self.begin(self.one_step(audio=1));self.assertEqual(self.dispatch(),FAIL)
        self.call('init');self.accept_caps();self.begin(self.one_step(set={'unlisted':1}));self.assertEqual(self.dispatch(),FAIL)
        self.call('init');self.accept_caps();self.begin(self.one_step(audio=2));self.assertEqual(self.dispatch(),WAIT)
        self.assertEqual(json.loads(self.call('request'))['audio']['speaker'],'open')

    def test_busy_does_not_consume_ticket_and_no_retry_after_uncertainty(self):
        self.begin();self.call('io',0,1,1);self.assertEqual(self.dispatch(),NEXT)
        self.call('io',-1,0,1);self.assertEqual(self.dispatch(now=101),DRAIN)
        self.assertEqual(self.get(1),2);self.assertEqual(self.get(2),1)
        self.assertEqual(self.poll(102,preempt=1),DRAIN);self.assertEqual(self.get(2),1)
        self.assertEqual(self.call('error'),b'bridge_unreachable')
        self.call('io',1,1,1);self.assertEqual(self.poll(103),FAIL);self.assertEqual(self.call('erased'),1)

    def test_preemption_cancels_once_waits_reap_and_erases(self):
        self.begin();self.dispatch();self.call('io',1,0,1)
        self.assertEqual(self.poll(preempt=1),DRAIN);self.assertEqual(self.poll(103,preempt=1),DRAIN)
        self.assertEqual(self.get(2),1);self.assertEqual(self.call('clear'),0)
        self.call('io',1,1,1);self.assertEqual(self.poll(104),CANCEL);self.assertEqual(self.call('erased'),1)
        self.assertEqual(self.get(1),1)

    def test_old_run_and_ticket_cannot_affect_clock_or_new_step(self):
        self.begin();self.dispatch();self.assertEqual(self.poll(run=2,now=2**64-1,preempt=1),-1)
        self.assertEqual(self.task(ticket=2,now=2**64-1),WAIT);self.assertEqual(self.get(2),0)
        self.assertEqual(self.ready(),DRAIN);self.assertEqual(self.poll(),NEXT)
        self.accept_caps(8,103);self.dispatch(2,8,103)
        self.assertEqual(self.task(ticket=1,now=0),WAIT);self.assertEqual(self.get(2),0)

    def test_reused_epoch_command_or_ticket_cannot_dispatch(self):
        for epoch,ticket,cmd in ((7,2,command(2)),(8,2,command(1)),(8,1,command(2))):
            self.call('init');self.accept_caps();self.begin();self.dispatch();self.ready();self.poll();self.accept_caps(epoch,103)
            self.assertEqual(self.dispatch(ticket,epoch,103,cmd=cmd),FAIL);self.assertEqual(self.get(1),1)

    def test_overall_deadline_includes_idle_caps_wait_and_no_overflow(self):
        self.begin();self.assertEqual(self.poll(900100),FAIL);self.assertEqual(self.get(1),0)
        self.call('init');near=2**64-30;self.accept_caps(now=near);self.begin(self.one_step(),now=near)
        self.assertEqual(self.dispatch(now=near),WAIT);self.assertEqual(self.poll(2**64-1),WAIT)
        self.call('io',1,0,1)
        self.assertEqual(self.poll(2**64-2),DRAIN);self.assertEqual(self.call('error'),b'bridge_unreachable')

    def test_local_system_ack_routes_real_executor_without_phone_open(self):
        d=self.definition([dict(id='one',action='system.op',target='system',peer_op='accept')])
        self.begin(d);self.assertEqual(self.dispatch(),WAIT);request=json.loads(self.call('request'))
        self.assertEqual(request['params'],{'op':'accept','params':{}});self.assertNotIn('audio',request)
        self.assertEqual(self.call('local',1,1,101),DRAIN);self.assertEqual(self.poll(),DONE)
        out=C.create_string_buffer(10);n=C.c_size_t(99);self.assertEqual(self.call('output',out,len(out),C.byref(n)),0)
        self.assertEqual(n.value,99)

    def test_local_peer_declaration_cannot_expand_owner_allowlist(self):
        self.caps['peer_ops'].append({'op':'remote_only','params':{}});self.accept_caps()
        self.begin(self.definition([dict(id='one',action='system.op',target='system',peer_op='remote_only')]))
        self.assertEqual(self.dispatch(),DRAIN);self.assertEqual(self.poll(),FAIL)

    def test_text_escape_literal_exact_number_and_explicit_output(self):
        self.caps['apps'][0]['ops'][1]['params']={'index':{'type':'string'}};self.accept_caps()
        d=self.definition([dict(id='one',action='demo.search',params={'query':'"\\\n😀'}),
                           dict(id='two',action='demo.choose',params={'index':ref(None,'one',text=True)})],output=ref('index','one'))
        self.begin(d);self.dispatch();self.assertEqual(json.loads(self.call('request'))['params']['query'],'"\\\n😀')
        self.ready({'kind':'result','json':{'index':10**70},'text':'"\\\n😀'});self.poll();self.accept_caps(8,103);self.dispatch(2,8,103)
        self.assertEqual(json.loads(self.call('request'))['params']['index'],'"\\\n😀')
        self.ready(now=104,ticket=2,epoch=8);self.poll(105)
        out=C.create_string_buffer(100);n=C.c_size_t();self.assertEqual(self.call('output',out,len(out),C.byref(n)),1)
        self.assertEqual(json.loads(out.raw[:n.value]),10**70)

    def test_explicit_missing_output_fails_and_short_output_transactional(self):
        self.begin(self.definition([dict(id='one',action='demo.search',params={'query':'fixture'})],output=ref('missing','one')))
        self.dispatch();self.ready();self.assertEqual(self.poll(),FAIL)
        self.call('init');self.accept_caps();self.begin(self.one_step());self.dispatch();self.ready();self.poll()
        out=C.create_string_buffer(b'abc');n=C.c_size_t(123)
        self.assertEqual(self.call('output',out,2,C.byref(n)),-1);self.assertEqual(out.value,b'abc');self.assertEqual(n.value,123)

    def test_result_arena_full_stops_without_truncation(self):
        self.caps['apps'][0]['ops'][0]['timeout_ms']=100000
        steps=[dict(id=f's{i}',action='demo.search',params={'query':'fixture'}) for i in range(6)]
        self.accept_caps();self.begin(self.definition(steps))
        for i in range(5):
            epoch=7+i;now=100+i*3
            if i:self.accept_caps(epoch,now)
            self.assertEqual(self.dispatch(i+1,epoch,now),WAIT)
            status=self.ready({'kind':'result','text':'x'*7500},now=now+1,ticket=i+1,epoch=epoch)
            self.assertEqual(status,DRAIN)
            if i<4:self.assertEqual(self.poll(now+2),NEXT)
        self.assertEqual(self.poll(115),FAIL);self.assertEqual(self.get(1),5);self.assertEqual(self.call('erased'),1)

    def test_run_counter_survives_clear_and_invalid_identity_not_dispatched(self):
        self.begin(self.one_step());self.dispatch();self.ready();self.poll();self.call('clear')
        self.assertEqual(self.begin(self.one_step(),run=1),-1)
        self.assertEqual(self.begin(self.one_step(),run=2,now=103),1)
        self.assertEqual(self.dispatch(run=2,now=103,cmd=b'not-a-uuid'),FAIL)

    def test_asan_ubsan_and_real_arm_object_stack(self):
        out=Path(self.tmp.name)/'flow-sanitize'
        subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g',
                        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-DFLOW_SANITIZE_MAIN',
                        *self.sources,'-o',str(out)],check=True,capture_output=True)
        run=subprocess.run([str(out)],capture_output=True,text=True);self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('flow sanitize: pass',run.stdout)
        obj=Path(self.tmp.name)/'flow.o'
        subprocess.run(['arm-linux-gnueabihf-gcc','-std=c11','-Wall','-Wextra','-Werror','-O2',
                        '-fstack-usage','-c',str(BRIDGE/'flow.c'),'-o',str(obj)],check=True,capture_output=True)
        for row in obj.with_suffix('.su').read_text().splitlines():self.assertLess(int(row.split('\t')[1]),1024,row)

    def test_reproducible_arm_closure_and_explicit_production_guard(self):
        script=ROOT.parents[2]/'scripts/parallel_contracts.py'
        spec=importlib.util.spec_from_file_location('flow_guard',script);guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
        objects=[]
        for source in self.production:
            outputs=[]
            for attempt in (1,2):
                path=Path(self.tmp.name)/f'{source.stem}-{attempt}.o';objects.append(path)
                subprocess.run(['arm-linux-gnueabihf-gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fstack-usage',
                                '-c',str(source),'-o',str(path)],check=True,capture_output=True)
                outputs.append(hashlib.sha256(path.read_bytes()).hexdigest())
                elf=subprocess.run(['arm-linux-gnueabihf-readelf','-h','-A',str(path)],check=True,capture_output=True,text=True).stdout
                self.assertIn('ELF32',elf);self.assertIn('Version5 EABI',elf);self.assertIn('VFP registers',elf)
            self.assertEqual(*outputs,source.name)
        guard.audit_production_inputs(self.production+objects)
        with self.assertRaises(ValueError):guard.audit_production_inputs([FIXTURE])

if __name__=='__main__':unittest.main()
