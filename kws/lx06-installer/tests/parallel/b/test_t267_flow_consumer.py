"""t268 B05: actual fixed A C parser -> B original flow and caps, HOST ONLY."""
import ctypes as C
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_flow_c as prior
from shared.t268_objects_build import build, BRIDGE


class FlowConsumer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lx06-t268-flow-')
        cls.addClassCleanup(cls.tmp.cleanup)
        sources = [prior.ROOT/n for n in ('caps.c','caps_json.c','describe.c')]+[
            BRIDGE/n for n in ('wire.c','discovery.c','operation.c','system_op.c','system_file.c','flow.c','object_flow.c')]
        cls.sources=sources
        cls.fixture=Path(__file__).parent/'shared/t268_flow_fixture.c'
        cls.lib = C.CDLL(str(build(Path(cls.tmp.name), cls.fixture, sources)))
        cls.lib.consumer_size.restype = C.c_size_t
        for name, args in {
            'init':[C.c_void_p], 'load':[C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint64],
            'copy':[C.c_void_p,C.c_char_p,C.c_int], 'begin':[C.c_void_p],
            'revoke':[C.c_void_p], 'close':[C.c_void_p], 'zero':[C.c_void_p],
        }.items():getattr(cls.lib,'consumer_'+name).argtypes=args
        for name, args in {
            'caps':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t],
            'dispatch':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64,C.c_char_p],
            'receive':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t],
            'poll':[C.c_void_p,C.c_uint64,C.c_uint64,C.c_int],
            'get':[C.c_void_p,C.c_uint], 'request':[C.c_void_p], 'forget':[C.c_void_p],
        }.items():getattr(cls.lib,'fixture_'+name).argtypes=args
        cls.lib.fixture_request.restype=C.c_char_p

    def setUp(self):
        self.f=C.create_string_buffer(self.lib.consumer_size())
        self.assertEqual(self.lib.consumer_init(self.f),1)
        self.addCleanup(self.lib.consumer_close,self.f)

    def doc(self,steps=None,**kw):
        return dict(version=1,flows=[dict(name='sample',steps=steps or [dict(id='s0',action='demo.search',params={'query':'fixture'})],**kw)])

    def load(self,doc,rev=1):
        data=prior.encoded(doc)
        return self.lib.consumer_load(self.f,data,len(data),rev)

    def copy(self,name=b'sample',wrong=0):return self.lib.consumer_copy(self.f,name,wrong)
    def caps(self,value=None,epoch=7):
        value=value or dict(kind='caps',bridge=True,bridge_version='2.0',apps=[dict(app='demo',
            hook_protocol=dict(min='1.0',max='1.0'),audio=dict(mic='none',speaker='output',ring='none'),
            ops=[dict(name='search',params={'query':{'type':'string'}},timeout_ms=5000,session='keep')])])
        data=prior.encoded(value)
        return self.lib.fixture_caps(self.f,epoch,100,data,len(data))
    def begin(self):return self.lib.consumer_begin(self.f)
    def dispatch(self,ticket=1,epoch=7,now=100):
        return self.lib.fixture_dispatch(self.f,1,ticket,epoch,now,prior.command(ticket))
    def event(self,kind,value,ticket=1,epoch=7,now=101):
        data=prior.wire(kind,value,epoch)
        return self.lib.fixture_receive(self.f,1,ticket,epoch,now,data,len(data))
    def poll(self,now=102,preempt=0):return self.lib.fixture_poll(self.f,1,now,preempt)
    def get(self,k):return self.lib.fixture_get(self.f,k)

    def test_actual_borrow_copy_survives_revoke_and_original_dispatch(self):
        self.assertEqual(self.load(self.doc()),0);self.assertEqual(self.copy(),1)
        self.assertEqual(self.lib.consumer_revoke(self.f),0)
        self.assertEqual(self.begin(),1);self.assertEqual(self.caps(),1)
        self.assertEqual(self.dispatch(),prior.WAIT)
        self.assertEqual(json.loads(self.lib.fixture_request(self.f))['params'],{'query':'fixture'})
        self.assertEqual(self.get(1),1)

    def test_scalar_exact_types_and_escaping_use_existing_caps(self):
        for literal in (True,1,None,'"\\\n文本'):
            with self.subTest(value=literal):
                self.assertEqual(self.load(self.doc([dict(id='s0',action='demo.search',params={'query':literal})]),
                                           1 if literal is True else 2 if literal==1 else 3 if literal is None else 4),0)
                self.assertEqual(self.copy(),1)
        self.assertEqual(self.begin(),1);self.caps();self.assertEqual(self.dispatch(),prior.WAIT)
        self.assertEqual(json.loads(self.lib.fixture_request(self.f))['params']['query'],'"\\\n文本')

    def test_wrong_type_refuses_with_zero_io(self):
        self.load(self.doc([dict(id='s0',action='demo.search',params={'query':True})]))
        self.assertEqual(self.copy(),1);self.begin();self.caps()
        self.assertEqual(self.dispatch(),prior.FAIL);self.assertEqual(self.get(1),0)

    def test_no_caps_or_describe_snapshot_cannot_authorize(self):
        self.load(self.doc());self.assertEqual(self.copy(),1);self.begin()
        self.assertEqual(self.dispatch(),prior.FAIL);self.assertEqual(self.get(1),0)

    def test_stale_origin_and_missing_name_erase_candidate(self):
        self.load(self.doc());self.assertEqual(self.copy(wrong=1),-1)
        self.assertEqual(self.lib.consumer_zero(self.f),1)
        self.assertEqual(self.copy(name=b'absent'),-1)

    def test_enhanced_policy_never_silently_downgrades(self):
        steps=[dict(id='s0',action='demo.search',policy='force-restart',restart={'action':'demo.restart'})]
        self.assertEqual(self.load(self.doc(steps)),0)
        self.assertEqual(self.copy(),-2);self.assertEqual(self.get(1),0)

    def test_name_only_json_returns_and_inputs_remain_unverified(self):
        self.load(self.doc([dict(id='s0',action='demo.search'),
            dict(id='s1',action='demo.search',params={'query':{'$ref':'steps.s0.json.query'}})]))
        self.assertEqual(self.copy(),-3)
        self.assertEqual(self.load(self.doc(inputs={'TEXT':{'type':'string'}}),2),0)
        self.assertEqual(self.copy(),-3);self.assertEqual(self.get(1),0)

    def test_a_rejects_forward_reference_and_c1_empty_keys(self):
        self.assertEqual(self.load(self.doc([dict(id='s0',action='demo.search',params={'query':{'$ref':'steps.future.text'}})])),-1)
        d=self.doc();d['flows'][0]['name']='sample\u0085'
        self.assertEqual(self.load(d),-1)
        d=self.doc();d['flows'][0]['steps'][0]['']=''
        self.assertEqual(self.load(d),-1)

    def test_ack_not_terminal_and_text_reference_advances_only_after_ready(self):
        self.load(self.doc([dict(id='s0',action='demo.search',params={'query':'first'}),
            dict(id='s1',action='demo.search',params={'query':{'$ref':'steps.s0.text'}})]))
        self.assertEqual(self.copy(),1);self.begin();self.caps();self.assertEqual(self.dispatch(),prior.WAIT)
        self.assertEqual(self.event(6,{'state':'started','task_id':'synthetic','command_id':prior.command(1).decode()}),prior.WAIT)
        self.assertEqual(self.poll(),prior.WAIT);self.assertEqual(self.get(1),1)
        self.assertEqual(self.event(32,{'kind':'result','text':'next'},now=103),prior.DRAIN)
        self.assertEqual(self.poll(104),prior.NEXT);self.caps(epoch=8)
        self.assertEqual(self.dispatch(2,8,105),prior.WAIT)
        self.assertEqual(json.loads(self.lib.fixture_request(self.f))['params']['query'],'next')

    def test_remote_error_stops_and_never_dispatches_followup(self):
        self.load(self.doc([dict(id='s0',action='demo.search',params={'query':'one'}),
                            dict(id='s1',action='demo.search',params={'query':'two'})]))
        self.copy();self.begin();self.caps();self.dispatch()
        self.assertEqual(self.event(40,{'code':'unsupported','msg':'synthetic'}),prior.DRAIN)
        self.assertEqual(self.poll(),prior.FAIL);self.assertEqual(self.get(1),1)

    def test_all_16_named_flows_with_16_steps_use_original_bounded_object(self):
        d=dict(version=1,flows=[dict(name='f'+str(i),steps=[dict(id='s'+str(k),action='demo.search')
            for k in range(16)]) for i in range(16)])
        self.assertEqual(self.load(d),0)
        for i in range(16):self.assertEqual(self.copy(name=('f'+str(i)).encode()),1)

    def test_array_and_explicit_literal_output_are_not_silently_changed(self):
        self.assertEqual(self.load(self.doc([dict(id='s0',action='demo.search',params={'query':[{'name':'synthetic'}]})])),0)
        self.assertEqual(self.copy(),-2)
        self.assertEqual(self.load(self.doc(output='literal'),2),0)
        self.assertEqual(self.copy(),-2)

    def test_actual_a_to_b_lifecycle_with_asan_ubsan_and_leak_checks(self):
        work=Path(self.tmp.name)/'sanitized';work.mkdir()
        binary=build(work,self.fixture,self.sources,extra=['-DOBJECT_NATIVE_MAIN','-O1','-g',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'],native=True)
        carrier=work/'synthetic.json';carrier.write_bytes(prior.encoded(self.doc()))
        run=subprocess.run([str(binary),str(carrier)],capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('actual A-to-B flow lifecycle: pass',run.stdout)

    def test_consumer_sources_and_compiled_binary_reject_production_inputs(self):
        script=prior.ROOT.parents[2]/'scripts/parallel_contracts.py'
        spec=importlib.util.spec_from_file_location('t268_guard',script)
        guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
        for path in (BRIDGE/'object_flow.c',BRIDGE/'object_flow.h',Path(self.tmp.name)/'consumer.so'):
            with self.assertRaises(ValueError):guard.audit_production_inputs([path])


if __name__=='__main__':unittest.main()
