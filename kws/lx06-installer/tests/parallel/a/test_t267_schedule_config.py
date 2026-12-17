"""A14 initial config + trusted clock + in-flight definition retention."""
import copy
import ctypes as C
import os
import subprocess
import unittest

import test_t267_flow_object as prior
from extension_objects_draft import Clock, Consumer, Origin, origin
from settings_draft import Invalid


def schedules(count=1):
    return dict(version=1,items=[dict(id='sample_'+str(i),calendar={'kind':'daily'},
        time={'kind':'fixed','at':'09:30'},run={'action':'sample.status'}) for i in range(count)])


class ScheduleConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse the same compiler/harness without collecting FlowObjects twice.
        prior.FlowObjects.setUpClass.__func__(cls)

    def setUp(self):prior.FlowObjects.setUp(self)

    @classmethod
    def tearDownClass(cls):prior.emit_report(cls,'A14-clock')

    def load(self,value,revision=1):
        raw=value if type(value) is bytes else prior.encoded(value)
        source=origin(b'retained schedule fixture',b'{}',raw,revision)
        self.owner.load(raw,source,schedule=True)
        return source

    def native_consume(self,source,clock):
        fn=self.owner.lib.eo_test_schedule_consume
        fn.argtypes=[C.c_void_p,C.POINTER(Origin),C.POINTER(Clock)]
        return fn(self.owner.handle,C.byref(source),C.byref(clock))

    def test_32_including_disabled_and_minimum_b_consumer(self):
        source=self.load(schedules(32));clock=Clock(1,1,1794660000000,500)
        self.assertEqual(self.native_consume(source,clock),32)
        self.assertEqual(len(self.owner.consume(source,clock=clock)['items']),32)
        with self.assertRaises(Invalid):self.load(schedules(33),2)
        self.assertEqual(self.native_consume(source,clock),32)

    def test_four_calendars_fixed_and_same_day_random(self):
        value=schedules(4)
        value['items'][1]['calendar']=dict(kind='every_n_days',anchor_date='2024-02-29',interval_days=365)
        value['items'][2]['calendar']=dict(kind='weekly',days=[1,7])
        value['items'][3]['calendar']=dict(kind='monthly',days=[1,31])
        value['items'][3]['time']=dict(kind='random',start='00:00',end='23:59')
        value['items'][3]['run']=dict(flow='sample_flow',inputs={'TEXT':'sample'})
        source=self.load(value)
        self.assertEqual(self.native_consume(source,Clock(1,1,1794660000000,100)),4)

    def test_untrusted_bad_clock_busy_and_stale_source_refuse(self):
        source=self.load(schedules())
        for clock in [Clock(0,1,1794660000000,500),Clock(2,1,1794660000000,500),
                      Clock(1,0,1794660000000,500),Clock(1,2,1794660000000,500),
                      Clock(1,1,0,500),Clock(1,1,1794660000000,0)]:
            with self.subTest(clock=clock),self.assertRaises(Invalid):self.owner.consume(source,clock=clock)
        changed=Origin.from_buffer_copy(source);changed.script=b'd'*64
        self.assertEqual(self.native_consume(changed,Clock(1,1,1794660000000,500)),-1)

    def test_in_flight_edit_delete_revoke_and_false_closure_keep_original(self):
        source=self.load(schedules());lib=self.owner.lib
        self.assertEqual(lib.eo_hold(self.owner.handle,C.byref(source)),0)
        self.assertEqual(lib.eo_revoke(self.owner.handle),-1)
        with self.assertRaises(Invalid):self.load(schedules(0),2)
        with self.assertRaises(Invalid):self.owner.close()
        self.assertEqual(self.owner.consume(source)['items'][0]['id'],'sample_0')
        self.assertEqual(self.native_consume(source,Clock(1,1,1794660000000,500)),-1)
        @Consumer
        def unresolved(*_):return 0
        @Consumer
        def fixture_closure(*_):return 1  # synthetic; not a K6/real owner receipt
        self.assertEqual(lib.eo_release(self.owner.handle,C.byref(source),unresolved,None),-1)
        self.assertEqual(lib.eo_release(self.owner.handle,C.byref(source),fixture_closure,None),0)
        self.load(schedules(0),2)
        with self.assertRaises(Invalid):self.owner.consume(source)

    def test_config_64k_exact_over_limit_and_8192_source_mismatch(self):
        raw=prior.encoded(schedules());raw+=b' '*(65536-len(raw))
        source=self.load(raw)
        with self.assertRaises(Invalid):self.load(raw+b' ',2)
        changed=Origin.from_buffer_copy(source);changed.settings=b'a'*64
        with self.assertRaises(Invalid):self.owner.consume(changed)
        self.assertEqual(len(self.owner.consume(source)['items']),1)

    def test_unicode_c1_flow_reference_names_refuse_and_keep_original(self):
        source=self.load(schedules())
        for cp in range(0x80,0xa0):
            value=schedules();value['items'][0]['run']={'flow':'sample'+chr(cp)}
            for raw in (prior.encoded(value),prior.json.dumps(value,ensure_ascii=True).encode()):
                with self.subTest(codepoint=hex(cp),escaped=b'\\u' in raw):
                    with self.assertRaises(Invalid):self.load(raw,2)
                    self.assertEqual(self.native_consume(source,Clock(1,1,1794660000000,100)),1)
        value=schedules();value['items'][0]['run']={'flow':'sample\u00a0\u00a1'}
        self.load(value,2)

    def test_bad_calendar_time_types_unknown_and_duplicates_keep_old(self):
        source=self.load(schedules())
        bads=[('timezone','UTC'),('enabled',1),('audible','false'),('grace_s',True),('announce_ttl_s',59),
              ('calendar',dict(kind='every_n_days',anchor_date='2023-02-29',interval_days=1)),
              ('calendar',dict(kind='every_n_days',anchor_date='2024-01-01',interval_days=0)),
              ('calendar',dict(kind='weekly',days=[1,1])),('calendar',dict(kind='monthly',days=[32])),
              ('calendar',dict(kind='daily',extra=1)),('time',dict(kind='fixed',at='24:00')),
              ('time',dict(kind='random',start='23:00',end='01:00')),('run',dict(shell='never')),
              ('run',dict(action='sample.status',flow='other'))]
        for key,bad in bads:
            value=schedules();value['items'][0][key]=bad
            with self.subTest(key=key,bad=bad),self.assertRaises(Invalid):self.load(value,2)
        value=schedules(2);value['items'][1]['id']=value['items'][0]['id']
        with self.assertRaises(Invalid):self.load(value,2)
        self.assertEqual(self.native_consume(source,Clock(1,1,1794660000000,100)),1)

    def test_empty_unknown_keys_refuse_at_each_schema_object_and_keep_original(self):
        revision=1
        for flow in (False,True):
            value=schedules()
            if flow:value['items'][0]['run']={'flow':'sample_flow','inputs':{'TEXT':''}}
            else:value['items'][0]['run']['params']={'TEXT':''}
            for path in ((),('items',0),('items',0,'calendar'),('items',0,'time'),('items',0,'run')):
                for unknown in (None,{},[]):
                    source=self.load(schedules(),revision)
                    bad=copy.deepcopy(value);node=bad
                    for key in path:node=node[key]
                    node['']=unknown
                    with self.subTest(flow=flow,path=path,value=unknown):
                        with self.assertRaises(Invalid):self.load(bad,revision+1)
                        self.assertEqual(self.native_consume(source,Clock(1,1,1794660000000,100)),1)
                    revision+=2
        new=self.load(value,revision)
        self.assertEqual(self.owner.consume(new)['items'][0]['run']['inputs']['TEXT'],'')

    def test_native_normal_and_sanitizer_schedule_lifecycles(self):
        path=self.work/'schedule.json';path.write_bytes(prior.encoded(schedules(32)))
        for name in ('objects-native','objects-asan'):
            result=subprocess.run([str(self.work/name),str(path),'schedule'],capture_output=True,text=True,timeout=60,
                                  env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'})
            self.native_runs.append(dict(command=[str(self.work/name),str(path),'schedule'],exit_code=result.returncode,
                                         stdout=result.stdout,stderr=result.stderr))
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('20 schedule 32-task',result.stdout)


if __name__=='__main__':unittest.main()
