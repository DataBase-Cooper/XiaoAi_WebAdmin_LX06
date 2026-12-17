"""LX06_TEST_FIXTURE_ONLY: real serial session with shared caps/Wire/operation."""
import ctypes as C
import hashlib
import json
import random
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from test_contracts import ROOT

BRIDGE=ROOT.parents[2]/'runtime/dialogue-core/bridge'
FIXTURE=Path(__file__).parent/'shared/session_fixture.c'
HEADER=struct.Struct('<IHHIIQQQIHH')
def uuid(n=1):return f'01939000-0000-7000-8000-{n:012x}'
def encoded(value):return json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()
def packet(kind,value=None,epoch=7,generation=5,**patch):
    raw=value if isinstance(value,bytes) else encoded({} if value is None else value)
    h=dict(magic=0x31474344,version=1,type=kind,length=len(raw),flags=0,epoch=epoch,
           generation=generation,sequence=0,rate=0,channels=0,reserved=0)
    h.update(patch);return HEADER.pack(*h.values())+raw

class SessionC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp')
        cls.sources=[ROOT/n for n in ('caps.c','caps_json.c','describe.c')]+[
            BRIDGE/n for n in ('wire.c','discovery.c','operation.c','session.c')]+[FIXTURE]
        out=Path(cls.tmp.name)/'session.so'
        run=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared',
            *map(str,cls.sources),'-o',str(out)],capture_output=True,text=True)
        if run.returncode:raise RuntimeError(run.stderr)
        cls.lib=C.CDLL(str(out));P=C.c_void_p;U=C.c_uint64;N=C.c_size_t;I=C.c_int
        cls.lib.session_fixture_size.restype=cls.lib.session_state_size.restype=N
        args={'session_start':[P,U,U,P,N],'session_connect':[P,U,U,P,N],'session_begin':[P,U,U,C.c_uint],
            'session_prepare':[P,U,U,U,U,P,N,P,N,C.POINTER(N)],'session_receive':[P,U,U,U,P,N],
            'session_poll':[P,U,U,U],'session_release':[P,U,U,U],'session_ledger':[P,U,U,U],
            'session_close':[P,U,U],'session_option':[P,C.c_uint,I],'session_get':[P,C.c_uint],
            'session_text':[P,C.c_uint],'session_clean':[P],'session_replace':[P,U,U],
            'session_legacy':[P,P,N],'session_compete':[P,U],'session_heartbeat':[P,U],
            'session_fingerprint':[P,P,N,P],'session_hash':[P,N,N,P]}
        for name,signature in args.items():getattr(cls.lib,name).argtypes=signature
        cls.lib.session_get.restype=U;cls.lib.session_text.restype=C.c_char_p
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.s=C.create_string_buffer(self.lib.session_fixture_size())
        self.caps=json.loads((ROOT/'caps.fixture.json').read_bytes())
        self.caps.setdefault('features',[]).append('session.command_id');self.start()
    def call(self,name,*args):return getattr(self.lib,name)(self.s,*args)
    def start(self,epoch=7,now=100):
        raw=encoded(self.caps);self.assertEqual(self.call('session_start',epoch,now,raw,len(raw)),1)
    def begin(self,run=1,now=100,missing=0):return self.call('session_begin',run,now,missing)
    def get(self,key):return self.call('session_get',key)
    def text(self,key=0):return self.call('session_text',key)
    def option(self,key,value):self.call('session_option',key,value)
    def request(self,n=1,**patch):
        d=dict(action='demo.search',epoch=7,command_id=uuid(n),script_id='fixture',wake_source='local',params={'query':'测试😀'})
        d.update(patch);return d
    def prepare(self,n=1,now=100,generation=5,capacity=8240,run=1,epoch=7,value=None,**patch):
        raw=encoded(self.request(n,**patch) if value is None else value) if not isinstance(value,bytes) else value
        out=C.create_string_buffer(b'!'*8240);written=C.c_size_t(77)
        rc=self.call('session_prepare',run,epoch,generation,now,raw,len(raw),out,capacity,C.byref(written))
        if rc!=1:self.assertEqual(out.raw[:8240],b'!'*8240);self.assertEqual(written.value,77)
        self.assertEqual(self.call('session_clean'),1)
        return rc,out.raw[:written.value] if rc==1 else b''
    def receive(self,kind=32,value=None,now=101,run=1,epoch=7,**patch):
        raw=packet(kind,value,**patch);rc=self.call('session_receive',run,epoch,now,raw,len(raw))
        self.assertEqual(self.call('session_clean'),1);return rc
    def ready(self,n=1,task=None,now=101,**patch):
        d=dict(kind='result',command_id=uuid(n),task_id=task or f'task-{n}',text='合成结果',json={'value':1});d.update(patch)
        return self.receive(32,d,now)
    def ack(self,n=1,task=None,now=101,**patch):
        d=dict(command_id=uuid(n),task_id=task or f'task-{n}',state='started');d.update(patch)
        return self.receive(6,d,now)
    def release(self,now=102,**patch):return self.call('session_release',patch.get('run',1),patch.get('epoch',7),now)
    def ledger(self,now=102):return self.call('session_ledger',1,7,now)
    def prime(self):self.assertEqual(self.begin(),1);self.assertEqual(self.prepare()[0],1)
    def second(self):
        self.prime();self.assertEqual(self.ready(),3);self.assertEqual(self.release(),1)
        self.assertEqual(self.prepare(2,now=103)[0],1)
    def oneway(self):
        self.caps['apps'][0]['ops'][0]['oneway']=True
        self.start();self.prime()
    def test_requires_feature_and_all_three_owner_callbacks(self):
        self.caps['features'].remove('session.command_id');self.start();self.assertEqual(self.begin(),-1);self.assertEqual(self.get(13),0)
        self.assertEqual(self.text(),b'unsupported')
        self.setUp()
        for missing in (1,2,3):self.assertEqual(self.begin(missing=missing),-1);self.assertEqual(self.get(13),0)
        self.assertEqual(self.begin(),1)
    def test_claim_is_exclusive_across_reinit_legacy_and_second_consumer(self):
        self.prime();self.assertEqual(self.begin(run=2),-1);self.assertEqual(self.call('session_compete',100),-1)
        raw=encoded(self.request(2));self.assertEqual(self.call('session_legacy',raw,len(raw)),-1)
    def test_open_exact_generation_payload_and_no_audio_authority_from_request(self):
        self.begin();rc,wire=self.prepare(audio={'speaker':'open'});self.assertEqual(rc,1)
        h=HEADER.unpack(wire[:48]);self.assertEqual((h[2],h[4],h[5],h[6],h[7]),(1,0,7,5,0))
        self.assertEqual(json.loads(wire[48:]),self.request(audio={'speaker':'open'}));self.assertEqual(self.get(7),0)
    def test_same_wss_second_open_only_after_terminal_and_actual_reaped(self):
        self.prime();self.assertEqual(self.prepare(2)[0],-1);self.assertEqual(self.release(100),-1)
        self.assertEqual(self.ready(),3);self.option(1,0);self.assertEqual(self.release(),0)
        self.assertEqual(self.prepare(2,now=102)[0],-1);self.option(1,1);self.assertEqual(self.release(),1)
        self.assertEqual(self.prepare(2,now=103)[0],1);self.assertEqual(self.get(1),2);self.assertEqual(self.get(20),7)
    def test_missing_unknown_or_non_string_command_closes(self):
        for command in (None,'',uuid(3),19,{},'01939000-0000-7000-8000-00000000000A'):
            with self.subTest(command=command):
                self.setUp();self.prime();d=dict(kind='result',task_id='task-1')
                if command is not None:d['command_id']=command
                self.assertEqual(self.receive(32,d),-2);self.assertEqual(self.get(14),1);self.assertEqual(self.get(7),0)
    def test_each_command_control_requires_current_generation(self):
        for kind in (6,32,40,44):
            for gen in (0,4,6):
                with self.subTest(kind=kind,gen=gen):
                    self.setUp();self.prime();d=dict(command_id=uuid(),task_id='task-1',kind='result',state='started',code='unsupported')
                    self.assertEqual(self.receive(kind,d,generation=gen),-2)
    def test_old_ready_state_error_and_grant_cannot_affect_current_op(self):
        for kind in (6,32,40,44):
            with self.subTest(kind=kind):
                self.setUp();self.second();before=[self.get(i) for i in (3,5,6,7,9,10,12)]
                if kind==32:
                    self.assertEqual(self.ready(now=104),0)
                    self.assertEqual([self.get(i) for i in (3,5,6,7,9,10,12)],before);continue
                d=dict(command_id=uuid(),task_id='task-1',kind='result',state='started',code='token_invalid',audio={'speaker':'open'})
                if kind==40:
                    self.assertEqual(self.receive(kind,d,now=104),-2);self.assertEqual(self.get(2),1);continue
                self.assertEqual(self.receive(kind,d,now=104),0);self.assertEqual(self.get(0),1)
                self.assertEqual([self.get(i) for i in (3,5,6,7,9,10,12)],before);self.assertEqual(self.text(1),b'')
    def test_terminal_duplicates_drop_without_reaped_or_receipt(self):
        self.prime();self.ready();self.assertEqual(self.ready(now=102),0)
        self.assertEqual(self.ack(now=103),0);self.assertEqual(self.get(16),0);self.assertEqual(self.get(15),0)
    def test_terminal_content_conflicts_close_before_or_after_retirement(self):
        patches=[{'text':'different'},{'json':{'value':2}},{'set':{'x':1}},
            {'audio':{'speaker':'open'}},{'kind':'state'},{'extra':None},{'json':{'value':True}}]
        for phase in ('terminal','released','next'):
            for patch in patches:
                with self.subTest(phase=phase,patch=patch):
                    self.setUp();self.prime();self.ready()
                    if phase!='terminal':self.release(now=102)
                    if phase=='next':self.prepare(2,now=103,generation=6)
                    before=(self.get(15),self.get(16))
                    self.assertEqual(self.ready(now=104,**patch),-2)
                    self.assertEqual((self.get(0),self.get(2),self.get(14)),(0,int(phase!='released'),1))
                    self.assertEqual((self.get(15),self.get(16)),before)
                    self.assertEqual(self.text(),b'unsupported')
    def test_error_result_replay_must_keep_original_code_msg_and_extensions(self):
        original=dict(command_id=uuid(),code='quota_exhausted',msg='原文',extra={'a':[1,'x']})
        for phase in ('terminal','released','next'):
            for patch in ({},{'code':'unsupported'},{'msg':'改写'},{'extra':{'a':['x',1]}},{'text':'new'}):
                with self.subTest(phase=phase,patch=patch):
                    self.setUp();self.prime();self.assertEqual(self.receive(40,original),-4)
                    if phase!='terminal':self.release(now=102)
                    if phase=='next':self.prepare(2,now=103,generation=6)
                    rc=self.receive(40,dict(original,**patch),now=104)
                    self.assertEqual(rc,-2 if patch else 0);self.assertEqual(self.get(15),0)
    def test_different_terminal_types_never_replace_the_first_result(self):
        for first,second in ((32,40),(40,32)):
            self.setUp();self.prime();self.ack(now=100)
            value=dict(kind='result',command_id=uuid(),task_id='task-1',code='unsupported')
            self.assertEqual(self.receive(first,value),3 if first==32 else -4)
            self.assertEqual(self.receive(second,value,now=102),-2)
            self.assertEqual((self.get(14),self.get(15),self.get(16),self.get(2)),(1,0,0,1))
    def test_terminal_canonical_replay_does_not_change_deadline_or_audio(self):
        self.prime();value=dict(kind='result',command_id=uuid(),task_id='task-1',text='合成😀',
            json={'nested':{'z':-0,'a':['x\0y',True,None]},'empty':[]},audio={'speaker':'open'})
        self.assertEqual(self.receive(32,value),3);self.release(now=102);self.prepare(2,now=103,generation=6)
        body=json.dumps(dict(reversed(list(value.items()))),ensure_ascii=True,indent=2).encode()
        for now in range(104,136):
            before=[self.get(i) for i in (1,2,3,5,6,7,9,10,12,14,15,16)]
            self.assertEqual(self.receive(32,body,now=now),0)
            self.assertEqual([self.get(i) for i in (1,2,3,5,6,7,9,10,12,14,15,16)],before)
            self.assertEqual(self.text(1),b'')
    def test_oneway_ledger_receipt_does_not_invent_wire_terminal_evidence(self):
        for kind in (32,40):
            self.setUp();self.oneway();self.ack();self.assertEqual(self.ledger(),1)
            self.assertEqual(self.receive(kind,dict(command_id=uuid(),task_id='task-1',kind='result',code='unsupported'),now=103),-2)
            self.assertEqual((self.get(15),self.get(16),self.get(2)),(1,0,1))
    def test_maximum_terminal_content_is_fingerprinted_without_truncation(self):
        for offset in (0,4000,7999):
            self.setUp();self.prime();value=dict(kind='result',command_id=uuid(),task_id='task-1',text='')
            room=8192-len(encoded(value));value['text']='x'*room
            self.assertEqual(len(encoded(value)),8192);self.assertEqual(self.receive(32,value),3)
            self.assertEqual(self.receive(32,value,now=102),0)
            i=min(offset,room-1);value['text']=value['text'][:i]+'y'+value['text'][i+1:]
            self.assertEqual(self.receive(32,value,now=103),-2)
    def test_all_thirty_two_terminal_fingerprints_survive_without_eviction(self):
        self.begin()
        for n in range(1,33):
            self.assertEqual(self.prepare(n,now=100)[0],1)
            self.assertEqual(self.ready(n,now=100),3);self.assertEqual(self.release(now=100),1)
        for n in range(32,0,-1):self.assertEqual(self.ready(n,now=101),0)
        self.assertEqual((self.get(1),self.get(2),self.get(16)),(32,0,32))
        self.assertEqual(self.ready(1,now=102,text='changed'),-2)
    def fingerprint(self,value):
        raw=value if isinstance(value,bytes) else encoded(value);out=C.create_string_buffer(32)
        self.assertEqual(self.call('session_fingerprint',raw,len(raw),out),1)
        return out.raw
    def test_hash_standard_vectors_and_arbitrary_chunk_boundaries(self):
        for raw in (b'',b'abc',b'a'*1000000,*[bytes((i*37)%256 for i in range(n)) for n in (55,56,63,64,65,119,120,127,128,129,8192)]):
            for chunk in (0,1,3,55,64,65,1024):
                out=C.create_string_buffer(32);self.lib.session_hash(raw,len(raw),chunk,out)
                self.assertEqual(out.raw,hashlib.sha256(raw).digest())
    def test_fingerprint_independent_typed_stream_oracle(self):
        def stream(v):
            if isinstance(v,dict):return b'\1'+b''.join(b'\4'+len(k.encode()).to_bytes(2,'little')+k.encode()+stream(v[k]) for k in sorted(v,key=lambda k:k.encode()))+b'\0'
            if isinstance(v,list):return b'\2'+b''.join(map(stream,v))+b'\0'
            if isinstance(v,str):tag=3;raw=v.encode()
            elif v is True:tag=7;raw=b'true'
            elif v is False:tag=8;raw=b'false'
            elif v is None:tag=9;raw=b'null'
            elif isinstance(v,int):tag=5;raw=str(v).encode()
            else:tag=6;raw=json.dumps(v).encode()
            return bytes([tag])+len(raw).to_bytes(2,'little')+raw
        rng=random.Random(2053)
        values=[{},[],None,False,True,'','\0😀',-11,1.25,{'z':[],'a':{'a':None,'z':True}}]
        values += [{f'key-{i}':[rng.randrange(-100000,100000),'😀\0',rng.choice([None,False,True]),{str(i):'x'*i}]
                    for i in rng.sample(range(30),rng.randrange(1,20))} for _ in range(50)]
        for value in values:
            self.assertEqual(self.fingerprint(value),hashlib.sha256(stream(value)).digest())
    def test_fingerprint_preserves_types_order_boundaries_and_nul(self):
        values=[{},[],None,False,True,0,1,-1,1.0,'1','\0','',{'x':[]},{'x':{}},
            ['ab','c'],['a','bc'],['a','b'],['b','a'],{'x':None},{'y':None},{'x':{'a':1}},{'x.a':1}]
        hashes=[self.fingerprint(v) for v in values];self.assertEqual(len(hashes),len(set(hashes)))
        self.assertEqual(self.fingerprint(b'{"a":-0,"b":"\\u0061"}'),self.fingerprint({'b':'a','a':0}))
        self.assertNotEqual(self.fingerprint(b'1.0'),self.fingerprint(b'1.00'))
    def test_fingerprint_max_depth_max_tokens_and_nested_key_reordering(self):
        for raw in (b'['*64+b'0'+b']'*64,b'['+b'0,'*2047+b'0]',encoded({f'{i:04}':i for i in range(500)})):
            self.assertEqual(len(self.fingerprint(raw)),32)
        a={'z':{'z':[{'a':1,'b':2},{}],'a':{'y':'y','x':'x'}},'a':None}
        b={'a':None,'z':{'a':{'x':'x','y':'y'},'z':[{'b':2,'a':1},{}]}}
        self.assertEqual(self.fingerprint(a),self.fingerprint(b))
    def test_grant_binds_once_and_repeat_must_match_task(self):
        self.prime();self.assertEqual(self.ack(),2);self.assertEqual(self.ack(now=102),0)
        self.assertEqual(self.ack(task='task-other',now=103),-2)
    def test_duplicate_ack_has_no_new_event_or_terminal_resource_authority(self):
        self.prime();self.assertEqual(self.ack(),2)
        before=[self.get(k) for k in (1,2,3,5,6,7,9,10,12,14,15,16)]
        for now in range(102,122):
            self.assertEqual(self.ack(now=now),0)
            self.assertEqual([self.get(k) for k in (1,2,3,5,6,7,9,10,12,14,15,16)],before)
            self.assertEqual(self.text(1),b'')
        self.assertEqual(self.ready(now=122),3);self.assertEqual(self.release(now=123),1)
    def test_duplicate_ack_does_not_extend_original_operation_deadline(self):
        self.caps['apps'][0]['ops'][0]['timeout_ms']=1000;self.start();self.prime()
        self.assertEqual(self.ack(now=300),2);self.assertEqual(self.ack(now=1099),0)
        self.assertEqual((self.get(10),self.get(12)),(100,100))
        self.assertEqual(self.ack(now=1100),-3);self.assertEqual(self.text(),b'op_timeout')
    def test_grant_state_must_still_be_started_after_ack_terminal_and_retirement(self):
        for phase in ('acked','terminal','released','next'):
            for state in (None,'ready','',False,1,{},[]):
                with self.subTest(phase=phase,state=state):
                    self.setUp();self.prime();self.ack()
                    if phase!='acked':self.ready(now=102)
                    if phase in ('released','next'):self.release(now=103)
                    if phase=='next':self.prepare(2,now=104,generation=6)
                    value=dict(command_id=uuid(),task_id='task-1')
                    if state is not None:value['state']=state
                    self.assertEqual(self.receive(6,value,now=105),-2)
                    self.assertEqual((self.get(0),self.get(14)),(0,1))
    def test_terminal_and_retired_controls_cannot_hide_changed_task_identity(self):
        for phase in ('terminal','released','next'):
            for kind in (6,32,40,44):
                for task in (None,'other','',False,17,{},[], 'bad\nname'):
                    with self.subTest(phase=phase,kind=kind,task=task):
                        self.setUp();self.prime();self.ready()
                        if phase!='terminal':self.release(now=102)
                        if phase=='next':self.prepare(2,now=103,generation=6)
                        value=dict(command_id=uuid(),kind='result',state='started',code='unsupported')
                        if task is not None:value['task_id']=task
                        self.assertEqual(self.receive(kind,value,now=104),-2)
                        self.assertEqual((self.get(14),self.get(15)),(1,0))
                        self.assertEqual(self.get(2),int(phase!='released'))
    def test_retired_exact_ack_drops_without_stealing_next_task_or_audio(self):
        self.second();self.assertEqual(self.get(6),0)
        for now in range(104,124):
            self.assertEqual(self.ack(now=now),0)
            self.assertEqual((self.get(0),self.get(1),self.get(2),self.get(3),self.get(6),self.get(7)),(1,2,1,0,0,0))
        self.assertEqual(self.ack(2,now=124),2);self.assertEqual(self.ready(2,now=125),3)
    def test_unbound_failed_ticket_cannot_late_bind_task_before_or_after_retirement(self):
        for phase in ('terminal','released','next'):
            for kind in (6,32):
                with self.subTest(phase=phase,kind=kind):
                    self.setUp();self.prime()
                    self.assertEqual(self.receive(40,dict(command_id=uuid(),code='unsupported')),-4)
                    if phase!='terminal':self.assertEqual(self.release(now=102),1)
                    if phase=='next':self.assertEqual(self.prepare(2,now=103)[0],1)
                    self.assertEqual(self.receive(kind,dict(command_id=uuid(),task_id='late',state='started',kind='result'),now=104),-2)
                    self.assertEqual(self.get(15),0)
    def test_unbound_failed_ticket_exact_error_still_drops_with_no_new_proof(self):
        self.prime();value=dict(command_id=uuid(),code='unsupported')
        self.assertEqual(self.receive(40,value),-4);self.assertEqual(self.receive(40,value,now=102),0)
        self.assertEqual(self.release(now=103),1);self.assertEqual(self.prepare(2,now=104)[0],1)
        self.assertEqual(self.receive(40,value,now=105),0)
        self.assertEqual((self.get(2),self.get(3),self.get(6),self.get(16)),(1,0,0,1))
    def test_grant_entire_payload_conflicts_in_every_original_ticket_phase(self):
        variants=[{'extra':None},{'json':{'value':2}},{'json':{'value':True}},
            {'audio':{'speaker':'open'}},{'step':{'n':2,'text':'changed'}},
            {'items':[2,1]},{'text':'changed'},{'state':'ready'}]
        base=dict(command_id=uuid(),task_id='task-1',state='started',json={'value':1},
                  items=[1,2],text='合成确认')
        for phase in ('pending','terminal','released','next','oneway'):
            for patch in variants:
                with self.subTest(phase=phase,patch=patch):
                    self.setUp()
                    if phase=='oneway':self.oneway()
                    else:self.prime()
                    self.assertEqual(self.receive(6,base),2)
                    if phase in ('terminal','released','next'):self.ready(now=102)
                    if phase in ('released','next'):self.release(now=103)
                    if phase=='next':self.prepare(2,now=104,generation=6)
                    proofs=[self.get(k) for k in (15,16)]
                    self.assertEqual(self.receive(6,{**base,**patch},now=105),-2)
                    self.assertEqual(self.get(14),1);self.assertEqual(self.text(),b'unsupported')
                    self.assertEqual(self.get(2),int(phase!='released'))
                    self.assertEqual([self.get(k) for k in (15,16)],proofs)
    def test_grant_canonical_equivalence_uses_original_full_json_comparison(self):
        self.prime()
        base=dict(command_id=uuid(),task_id='task-1',state='started',
            extra={'中':'合成😀','arr':[0,True,None,{'a':1,'b':'\x00'}]})
        self.assertEqual(self.receive(6,base),2)
        replay={'extra':{'arr':[0,True,None,{'b':'\x00','a':1}],'中':'合成😀'},
            'state':'started','task_id':'task-1','command_id':uuid()}
        raw=json.dumps(replay,ensure_ascii=True,indent=2).encode()
        before=[self.get(k) for k in (2,3,5,6,7,9,10,12,14,15,16)]
        for now in range(102,134):
            self.assertEqual(self.receive(6,raw,now=now),0)
            self.assertEqual([self.get(k) for k in (2,3,5,6,7,9,10,12,14,15,16)],before)
            self.assertEqual(self.text(1),b'')
    def test_late_first_grant_keeps_baseline_without_ack_or_new_authority(self):
        for phase in ('terminal','released','next'):
            with self.subTest(phase=phase):
                self.setUp();self.prime();self.ready()
                if phase!='terminal':self.release(now=102)
                if phase=='next':self.prepare(2,now=103,generation=6)
                before=[self.get(k) for k in (1,2,3,5,6,7,9,10,12,14,15,16)]
                self.assertEqual(self.ack(now=104,extra={'value':1}),0)
                self.assertEqual(self.ack(now=105,extra={'value':1}),0)
                self.assertEqual([self.get(k) for k in (1,2,3,5,6,7,9,10,12,14,15,16)],before)
                self.assertEqual(self.ack(now=106,extra={'value':2}),-2)
                self.assertEqual(self.get(2),int(phase!='released'))
    def test_each_ticket_has_its_own_grant_baseline_without_eviction(self):
        self.begin()
        for i in range(1,33):
            self.assertEqual(self.prepare(i,now=100+4*i)[0],1)
            self.assertEqual(self.ack(i,now=101+4*i,extra=i),2)
            self.assertEqual(self.ready(i,now=102+4*i),3)
            self.assertEqual(self.release(now=103+4*i),1)
        for i in range(32,0,-1):self.assertEqual(self.ack(i,now=232,extra=i),0)
        self.assertEqual(self.ack(1,now=233,extra=2),-2)
        self.assertEqual((self.get(1),self.get(2),self.get(15),self.get(16)),(32,0,0,32))
    def test_grant_replays_do_not_extend_op_or_heartbeat_deadline(self):
        self.caps['apps'][0]['ops'][0]['timeout_ms']=1000;self.start();self.prime();self.ack(extra=1)
        self.assertEqual(self.ack(now=1099,extra=1),0)
        self.assertEqual(self.ack(now=1100,extra=1),-3);self.assertEqual(self.text(),b'op_timeout')
        self.setUp();self.prime();self.ack(extra=1)
        self.caps['apps'][0]['ops'][0]['timeout_ms']=10000;self.start();self.prime();self.ack(extra=1)
        self.assertEqual(self.ack(now=6099,extra=1),0)
        self.assertEqual(self.ack(now=6100,extra=1),-2);self.assertEqual(self.text(),b'bridge_unreachable')
    def test_state_changes_remain_mutable_progress_and_cannot_change_grant(self):
        self.prime();self.ack(extra={'source':'fixed'})
        for now,n in enumerate((1,1,2,3,2),102):
            value=dict(command_id=uuid(),task_id='task-1',step={'n':n,'text':f'合成阶段{n}'})
            self.assertEqual(self.receive(44,value,now=now),5)
            self.assertEqual(json.loads(self.text(1)),value)
            self.assertEqual([self.get(k) for k in (2,3,5,6,7,10,12,15,16)], [1,0,1,1,0,100,100,0,0])
        self.assertEqual(self.ack(now=107,extra={'source':'fixed'}),0)
        self.assertEqual(self.ready(now=108),3)
        self.assertEqual(self.receive(44,dict(command_id=uuid(),task_id='task-1',step={'n':4,'text':'late'}),now=109),0)
        self.assertEqual(self.ack(now=110,extra={'source':'changed'}),-2)
    def test_full_size_grant_and_repeated_grant_keep_shared_boundaries(self):
        self.prime();base=dict(command_id=uuid(),task_id='task-1',state='started',padding='')
        base['padding']='x'*(8192-len(encoded(base)));self.assertEqual(len(encoded(base)),8192)
        self.assertEqual(self.receive(6,base),2);self.assertEqual(self.receive(6,base,now=102),0)
        base['padding']=base['padding'][:-1]+'y';self.assertEqual(self.receive(6,base,now=103),-2)
    def test_grant_evidence_is_reset_only_for_accepted_new_session(self):
        self.prime();self.ack(extra=1);self.ready(now=102);self.release(now=103)
        self.call('session_close',1,7);raw=encoded(self.caps)
        self.assertEqual(self.call('session_connect',8,200,raw,len(raw)),1)
        self.assertEqual(self.begin(run=2,now=200),1)
        self.assertEqual(self.prepare(run=2,epoch=8,now=200,value=self.request(epoch=8))[0],1)
        value=dict(command_id=uuid(),task_id='task-1',state='started',extra=2)
        for now,expected in ((201,2),(202,0)):
            raw=packet(6,value,epoch=8)
            self.assertEqual(self.call('session_receive',2,8,now,raw,len(raw)),expected)
            self.assertEqual(self.call('session_clean'),1)
    def test_ready_before_ack_binds_task_and_late_ack_drops(self):
        self.prime();self.assertEqual(self.ready(),3);self.assertEqual(self.ack(now=102),0)
        self.assertEqual(self.release(103),1);self.assertEqual(self.text(3),b'task-1')
    def test_ready_requires_task_even_before_ack(self):
        self.prime();self.assertEqual(self.receive(32,dict(kind='result',command_id=uuid())), -2)
    def test_ready_state_error_after_ack_require_exact_task(self):
        for kind in (32,44,40):
            for task in (None,'task-other','',17):
                with self.subTest(kind=kind,task=task):
                    self.setUp();self.prime();self.ack();d=dict(command_id=uuid(),kind='result',code='unsupported')
                    if task is not None:d['task_id']=task
                    self.assertEqual(self.receive(kind,d,now=102),-2)
    def test_progress_before_ack_cannot_bind_unconfirmed_task(self):
        self.prime();self.assertEqual(self.receive(44,dict(command_id=uuid(),step={'n':1,'text':'合成进度'})),5)
        self.assertEqual(self.receive(44,dict(command_id=uuid(),task_id='unbound'),now=102),-2)
    def test_task_id_cannot_be_reused_by_different_command(self):
        for kind in (6,32):
            with self.subTest(kind=kind):
                self.setUp();self.second();d=dict(command_id=uuid(2),task_id='task-1',state='started',kind='result')
                self.assertEqual(self.receive(kind,d,now=104),-2)
    def test_pre_ack_error_keeps_no_task_and_cannot_make_later_scalar_task_valid(self):
        self.prime();self.assertEqual(self.receive(40,dict(command_id=uuid(),code='unsupported')),-4)
        self.assertEqual(self.release(),1);self.assertEqual(self.text(3),b'')
        self.assertEqual(self.prepare(2,now=103)[0],1)
        self.assertEqual(self.ack(2,task=17,now=104),-2)
    def test_sync_error_terminal_requires_reaped_and_keeps_original_message(self):
        self.prime();d=dict(command_id=uuid(),code='quota_exhausted',msg='合成额度原话')
        self.assertEqual(self.receive(40,d),-4);self.assertEqual(self.text(),b'quota_exhausted')
        self.assertEqual(json.loads(self.text(1)),d);self.assertEqual(self.get(3),1);self.assertEqual(self.release(),1)
    def test_current_token_or_version_error_closes(self):
        for code in ('token_invalid','bridge_version_mismatch'):
            self.setUp();self.prime();self.assertEqual(self.receive(40,dict(command_id=uuid(),code=code)),-2)
            self.assertEqual(self.get(14),1)
    def test_ack_and_task_never_count_as_durable_oneway_completion(self):
        self.oneway();self.assertEqual(self.ledger(100),-1);self.assertEqual(self.ack(),2)
        d=dict(kind='result',command_id=uuid(),task_id='task-1',epoch=7,app_version='fixture',hook_version='1.0',text='原结果')
        self.assertEqual(self.receive(45,d,now=102),4);self.assertEqual(json.loads(self.text(1)),d)
        self.assertEqual(self.get(5),1);self.assertEqual(self.get(3),0);self.assertEqual(self.get(15),0)
    def test_oneway_only_original_receipt_then_actual_reaped(self):
        self.oneway();self.ack();self.option(0,0);self.assertEqual(self.ledger(),0);self.assertEqual(self.get(5),1)
        self.option(0,1);self.assertEqual(self.ledger(),1);self.assertEqual((self.get(18),self.get(19)),(1,7))
        self.assertEqual((self.text(2),self.text(3)),(uuid().encode(),b'task-1'))
        self.option(1,0);self.assertEqual(self.release(),0);self.option(1,1);self.assertEqual(self.release(),1)
    def test_non_strict_receipt_and_reaped_proofs_close(self):
        for proof in (-1,2):
            self.setUp();self.oneway();self.ack();self.option(0,proof);self.assertEqual(self.ledger(),-2)
            self.setUp();self.prime();self.ready();self.option(1,proof);self.assertEqual(self.release(),-2)
    def test_receipt_not_allowed_for_sync_or_without_original_ack(self):
        self.prime();self.assertEqual(self.ledger(100),-1);self.assertEqual(self.get(15),0)
        self.setUp();self.oneway();self.assertEqual(self.ledger(100),-1);self.assertEqual(self.get(15),0)
    def test_historical_task_keeps_original_identity_without_touching_pending(self):
        self.prime();d=dict(kind='result',command_id=uuid(90),task_id='historical',epoch=3,
            app_version='old',hook_version='1.0',text='历史结果')
        self.assertEqual(self.receive(45,d),4);self.assertEqual(json.loads(self.text(1)),d)
        self.assertEqual(self.get(5),1);self.assertEqual(self.get(6),0);self.assertEqual(self.get(7),0)
    def test_notify_does_not_become_ready_or_receipt(self):
        self.prime();self.assertEqual(self.receive(45,dict(kind='notify',text='合成通知')),4)
        self.assertEqual(self.get(5),1);self.assertEqual(self.get(3),0);self.assertEqual(self.get(15),0)
    def test_bad_task_is_rejected_by_original_operation_schema(self):
        self.prime();self.assertEqual(self.receive(45,dict(kind='result',epoch=7)),-2)
    def test_caps_session_end_prevents_further_open_after_reaped(self):
        self.caps['apps'][0]['ops'][0]['session']='end';self.start();self.prime();self.ready()
        self.assertEqual(self.release(),2);self.assertEqual(self.prepare(2,now=103)[0],-1)
    def test_no_business_name_branch_and_silent_ready_cannot_open_audio(self):
        self.caps['apps'][0]['ops'][0]['name']='arbitrary';self.start();self.begin()
        self.assertEqual(self.prepare(action='demo.arbitrary')[0],1);self.assertEqual(self.ready(),3)
        self.setUp();self.oneway();self.assertEqual(self.ready(),-2)
    def test_bad_open_reuse_and_other_script_do_not_consume_or_write(self):
        self.begin()
        for patch in ({'action':'demo.missing'},{'epoch':8},{'command_id':'bad'},{'params':{'query':99}},{'script_id':''}):
            self.assertEqual(self.prepare(**patch)[0],-1);self.assertEqual(self.get(1),0)
        self.assertEqual(self.prepare()[0],1);self.ready();self.release()
        self.assertEqual(self.prepare(now=103)[0],-1);self.assertEqual(self.prepare(2,now=103,script_id='other')[0],-1)
        self.assertEqual(self.get(1),1)
    def test_bad_capacity_and_generation_do_not_consume(self):
        self.begin()
        for kw in ({'capacity':47},{'capacity':100},{'generation':0}):self.assertEqual(self.prepare(**kw)[0],-1);self.assertEqual(self.get(1),0)
        self.assertEqual(self.prepare()[0],1);self.ready();self.release()
        self.assertEqual(self.prepare(2,now=103,generation=4)[0],-1);self.assertEqual(self.get(1),1)
    def test_missing_live_caps_not_replaced_by_previous_plan(self):
        self.begin();self.option(3,1);self.assertEqual(self.prepare()[0],-1);self.assertEqual(self.get(1),0)
    def test_thirty_two_serial_commands_and_bounded_history(self):
        self.begin()
        for n in range(1,33):
            self.assertEqual(self.prepare(n,now=100)[0],1);self.assertEqual(self.ready(n,now=100),3)
            self.assertEqual(self.release(100),1)
        self.assertEqual(self.get(1),32);self.assertEqual(self.prepare(33)[0],-1)
        self.assertEqual(self.prepare(1)[0],-1);self.assertEqual(self.get(1),32)
    def test_op_deadline_not_extended_by_ack_progress_task_or_ping(self):
        self.caps['apps'][0]['ops'][0]['timeout_ms']=1000;self.start();self.prime();self.ack(now=300)
        self.assertEqual(self.receive(44,dict(command_id=uuid(),task_id='task-1'),now=900),5)
        self.assertEqual(self.receive(42,b'',now=1099,generation=0),7)
        self.assertEqual(self.call('session_poll',1,7,1100),-3);self.assertEqual(self.get(14),1)
    def test_connection_timeout_uses_caps_and_closes_at_exact_boundary(self):
        self.caps['apps'][0]['connection']={'op':'search','ready_signal':'fixture','timeout_ms':30}
        self.start();self.prime();self.assertEqual(self.get(9),30)
        self.assertEqual(self.call('session_poll',1,7,129),0)
        self.assertEqual(self.call('session_poll',1,7,130),-3);self.assertEqual(self.text(),b'bridge_connect_timeout')
    def test_silent_ready_and_absent_hook_still_use_original_caps_policy(self):
        self.caps['apps'][0]['ops'][0]['silent']=True;self.start();self.prime()
        self.assertEqual(self.ready(audio={'speaker':'open'}),-2)
        self.setUp();self.caps['apps'][0].update(compat='absent',reason='protocol');self.start();self.begin()
        self.assertEqual(self.prepare()[0],-1);self.assertEqual(self.text(),b'hook_version_mismatch')
    def test_heartbeat_only_ping_pong_and_boundary_closes(self):
        self.begin();self.assertEqual(self.receive(35,{},now=5999),6);self.assertEqual(self.get(12),100)
        self.assertEqual(self.call('session_poll',1,7,6100),-2)
        self.setUp();self.begin();self.assertEqual(self.call('session_heartbeat',6000),7)
        self.assertEqual(self.call('session_poll',1,7,11999),0);self.assertEqual(self.call('session_poll',1,7,12000),-2)
    def test_old_local_callbacks_cannot_advance_clock_or_close_replacement(self):
        self.prime();before=C.string_at(self.s,C.sizeof(self.s))
        self.assertEqual(self.receive(32,{},run=99,now=0),-1);self.assertEqual(C.string_at(self.s,C.sizeof(self.s)),before)
        self.assertEqual(self.call('session_replace',8,200),1)
        self.assertEqual(self.call('session_poll',1,7,0),-1);self.assertEqual(self.get(20),8);self.assertEqual(self.get(14),0)
    def test_current_clock_regression_closes_once(self):
        self.prime();self.assertEqual(self.call('session_poll',1,7,99),-2);self.assertEqual(self.get(14),1)
        self.assertEqual(self.call('session_close',1,7),-1);self.assertEqual(self.get(14),1)
    def test_reentry_during_receipt_reaped_and_close_is_refused(self):
        self.oneway();self.ack();self.option(2,1);self.assertEqual(self.ledger(),1)
        self.assertEqual(self.get(17),2**64-1);self.assertEqual(self.release(),1);self.assertEqual(self.get(17),2**64-1)
        self.assertEqual(self.call('session_close',1,7),-2);self.assertEqual(self.get(17),2**64-1)
    def test_malformed_wire_and_private_payload_close_without_response(self):
        for raw in (b'',packet(32,b'{'),packet(32,dict(command_id=uuid(),task_id='task-1',kind='result',nested={'ToKeN':'fixture'})),
                    packet(32,{},version=2),packet(32,{},epoch=8),packet(32,{},flags=1),packet(32,{},sequence=1)):
            self.setUp();self.prime();self.assertEqual(self.call('session_receive',1,7,101,raw,len(raw)),-2)
            self.assertEqual(self.call('session_clean'),1);self.assertEqual(self.text(1),b'')
    def test_shared_ready_validation_and_audio_confirmation_preserved(self):
        self.prime();self.assertEqual(self.ready(audio={'speaker':'open'}),3);self.assertEqual(self.get(7),2)
        self.setUp();self.prime();self.assertEqual(self.ready(audio={'speaker':'input'}),-2)
    def test_response_erased_on_next_current_api_call(self):
        self.prime();self.ready();self.assertTrue(self.text(1));self.release();self.assertEqual(self.text(1),b'')
        self.setUp();self.prime();self.ready();self.assertTrue(self.text(1))
        self.assertEqual(self.call('session_poll',1,7,102),0);self.assertEqual(self.text(1),b'')
    def test_next_generation_responses_do_not_accept_previous_generation(self):
        self.prime();self.ready();self.release();self.assertEqual(self.prepare(2,now=103,generation=6)[0],1)
        old=dict(kind='result',command_id=uuid(),task_id='task-1',text='合成结果',json={'value':1})
        self.assertEqual(self.receive(32,old,now=104,generation=5),0)
        current=dict(kind='result',command_id=uuid(2),task_id='task-2')
        self.assertEqual(self.receive(32,current,now=105,generation=6),3);self.assertEqual(self.get(3),1)
    def test_correlated_state_after_ack_is_preserved_but_does_not_complete(self):
        self.prime();self.ack();d=dict(command_id=uuid(),task_id='task-1',step={'n':2,'text':'进度'})
        self.assertEqual(self.receive(44,d,now=102),5);self.assertEqual(json.loads(self.text(1)),d)
        self.assertEqual(self.get(5),1);self.assertEqual(self.get(3),0)
    def test_shared_semantics_reject_bad_grant_and_unknown_error(self):
        for kind,d in ((6,dict(command_id=uuid(),task_id='task-1',state='ready')),
                       (40,dict(command_id=uuid(),code='invented')),
                       (44,dict(command_id=uuid(),step={'n':0,'text':'bad'}))):
            self.setUp();self.prime();self.assertEqual(self.receive(kind,d),-2)
    def test_stale_control_does_not_extend_heartbeat_or_deadline(self):
        self.caps['apps'][0]['ops'][0]['timeout_ms']=10000;self.start()
        self.second();d=dict(kind='result',command_id=uuid(),task_id='task-1',text='合成结果',json={'value':1})
        self.assertEqual(self.receive(32,d,now=6000),0);self.assertEqual(self.get(12),100)
        self.assertEqual(self.call('session_poll',1,7,6100),-2)
    def test_released_closed_handle_rejects_same_or_lower_run_and_can_begin_fresh_epoch(self):
        self.prime();self.ready();self.assertEqual(self.release(),1);self.call('session_close',1,7)
        # Install fresh authenticated caps without resetting the session highwater.
        raw=encoded(self.caps);self.assertEqual(self.call('session_connect',8,200,raw,len(raw)),1)
        self.assertEqual(self.begin(run=1,now=200),-1)
        self.assertEqual(self.begin(run=0,now=200),-1)
        self.assertEqual(self.get(14),1)
        self.assertEqual(self.begin(run=2,now=200),1);self.assertEqual(self.get(1),0)
        self.assertEqual(self.prepare(run=2,epoch=8,now=200,value=self.request(epoch=8))[0],1)
    def test_closed_owned_handle_cannot_reset_into_authenticated_successor(self):
        self.prime();self.call('session_close',1,7)
        raw=encoded(self.caps);self.assertEqual(self.call('session_connect',8,200,raw,len(raw)),1)
        before=self.s.raw
        self.assertEqual(self.begin(run=2,now=200),-1)
        self.assertEqual(self.s.raw,before)
        self.assertEqual((self.get(0),self.get(1),self.get(2),self.get(13)),(0,1,1,0))
    def test_real_wire_every_truncation_and_mutation_with_sanitizers(self):
        caps=Path(self.tmp.name)/'caps.json';caps.write_bytes(encoded(self.caps));out=Path(self.tmp.name)/'sanitize'
        oneway=Path(self.tmp.name)/'oneway.json'
        value=json.loads(encoded(self.caps));value['apps'][0]['ops'][0]['oneway']=True
        oneway.write_bytes(encoded(value))
        run=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-fno-pie','-no-pie','-DSESSION_SANITIZE_MAIN',
            f'-DSESSION_CAPS="{caps}"',f'-DSESSION_ONEWAY_CAPS="{oneway}"',
            *map(str,self.sources),'-o',str(out)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr);run=subprocess.run([str(out)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr);self.assertIn('session sanitize: pass',run.stdout)
        self.assertLess(self.lib.session_state_size(),65536)

    def test_release_proof_cannot_authorize_a_lost_connection(self):
        for fault in range(1,5):
            for proof in (0,1,-1,2):
                with self.subTest(fault=fault,proof=proof):
                    self.setUp();self.prime();self.ready()
                    self.option(1,proof);self.option(5,fault)
                    self.assertEqual(self.release(),-2)
                    self.assertEqual((self.get(0),self.get(2),self.get(3),self.get(14)),(0,1,1,1))
                    self.assertEqual((self.get(18),self.get(19)),(1,7))
                    self.assertEqual((self.text(2),self.text(3)),(uuid().encode(),b'task-1'))
                    self.assertEqual(self.prepare(2,now=103)[0],-1)
                    if fault==2:self.assertEqual(self.get(20),8)

    def test_ledger_proof_cannot_complete_a_lost_connection(self):
        for fault in range(1,5):
            for proof in (0,1,-1,2):
                with self.subTest(fault=fault,proof=proof):
                    self.setUp();self.oneway();self.ack()
                    self.option(0,proof);self.option(5,fault)
                    self.assertEqual(self.ledger(),-2)
                    self.assertEqual((self.get(0),self.get(2),self.get(3),self.get(21)),(0,1,0,0))
                    self.assertEqual((self.get(14),self.get(15),self.get(16)),(1,1,0))
                    if fault==2:self.assertEqual(self.get(20),8)

if __name__=='__main__':unittest.main()
