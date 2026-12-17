"""Bounded original state decoding and same-grant immutable observations."""
import ctypes as C
import json
import os
import subprocess
import unittest

import test_recognition_extension_state_access_draft as access
import test_recognition_extension_exchange_draft as exchange


class View(C.Structure):
    _fields_=[('state',C.POINTER(access.View)),('event',C.c_void_p),('length',C.c_size_t),
              ('running',C.c_int),('exitcode',C.c_int),('values_updated',C.c_int),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_=[(n,C.c_int) for n in ('attempted','read','valid','entered','observer_result','current_failed')]


class Decoded(C.Structure):
    _fields_=[('running',C.c_int),('exitcode',C.c_int),('values_updated',C.c_int),
              ('length',C.c_size_t),('event',C.c_char*8193)]


Observe=C.CFUNCTYPE(C.c_int,C.POINTER(View),C.c_void_p)


class RecognitionExtensionOutput(unittest.TestCase):
    prepare_file='prepare-extension-output.py'
    client_file='test-extension-budget-client.c'
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean',
                  'resource_stage','launch_stage','build','control','session_peer','probe','repair_private_fixture'):
        locals()[_name]=access.RecognitionExtensionStateAccess.__dict__[_name]

    @classmethod
    def compile(cls,command):
        access.RecognitionExtensionStateAccess.compile.__func__(cls,
            [*command[:1],'-DLX06_RECOGNITION_EXTENSION_OUTPUT_FIXTURE',*command[1:]])

    @classmethod
    def setUpClass(cls):
        access.RecognitionExtensionStateAccess.setUpClass.__func__(cls)
        cls.lib.rxot_consume.argtypes=[C.POINTER(access.View),Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxot_current.argtypes=[C.POINTER(View)]
        cls.lib.rxot_decode.argtypes=[C.c_void_p,C.c_int,C.POINTER(Decoded)]

    def setUp(self):
        access.RecognitionExtensionStateAccess.setUp(self)
        self.lib.rxot_config(0)

    def stage(self,*,observe=None,before=None,after=None,repeat=False,read_fault=0,**kwargs):
        errors=[];seen=[];receipt=Receipt(*([77]*6))
        def granted(p,control):
            try:
                if before:before(p,control)
                @Observe
                def observer(v,ctx):
                    try:
                        self.assertEqual(self.lib.rxot_current(v),0)
                        seen.append(C.cast(v,C.c_void_p).value)
                        return 0 if observe is None else observe(v,control)
                    except BaseException as error:errors.append(error);return -1
                self.lib.rxot_config(read_fault)
                rc=self.lib.rxot_consume(p,observer,None,C.byref(receipt))
                if repeat:
                    again=Receipt(*([77]*6))
                    self.assertLess(self.lib.rxot_consume(p,observer,None,C.byref(again)),0)
                    self.assertEqual(again.attempted,77)
                if after:after(p,control)
                return rc
            except BaseException as error:errors.append(error);return -1
        result=access.RecognitionExtensionStateAccess.stage(self,observe=granted,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxot_active(),0)
        self.executed.append(dict(method=self.id(),output_receipt={n:getattr(receipt,n) for n,_ in receipt._fields_}))
        return result,receipt,seen

    def decode(self,raw):
        if isinstance(raw,str):raw=raw.encode()
        buf=C.create_string_buffer(raw);out=Decoded()
        return self.lib.rxot_decode(buf,len(raw),C.byref(out)),out

    def test_initial_observation_same_grant_three_cache_branches(self):
        for kind in ('cached','missing','stale'):
            def observer(p,c):
                v=p.contents
                self.assertEqual((v.running,v.exitcode,v.values_updated),(1,0,0))
                self.assertEqual(json.loads(C.string_at(v.event,v.length)),{'message':'正在启动…'})
                self.assertEqual(self.lib.rxsat_current(v.state),0)
                return 0
            result,r,seen=self.stage(kind=kind,observe=observer,repeat=True)
            self.assertEqual((result[0][0][0],r.read,r.valid,r.entered,r.current_failed),(0,1,1,1,0))
            self.assertEqual(result[1].restored,1)
            self.assertLess(self.lib.rxot_current(C.cast(seen[0],C.POINTER(View))),0);self.assert_free()

    def test_original_decoder_preserves_events_and_terminal_artifacts_without_exit_authority(self):
        for running,exitcode,updated in ((True,0,False),(False,0,True),(False,65,False),(False,125,False)):
            event={'message':'合成状态 "原文"','code':'synthetic'}
            rc,out=self.decode(json.dumps(dict(running=running,exit=exitcode,values_updated=updated,event=event)))
            self.assertEqual((rc,out.running,out.exitcode,out.values_updated),(0,int(running),exitcode,int(updated)))
            self.assertEqual(json.loads(out.event),event)
        rc,out=self.decode('{"running":false,"exit":0,"event":{}}')
        self.assertEqual((rc,out.values_updated),(0,0))

    def test_missing_wrong_boolean_duplicate_unknown_and_private_event_rejected(self):
        cases=['{"exit":0,"event":{}}', '{"running":"false","exit":0,"event":{}}',
               '{"running":0,"exit":0,"event":{}}','{"running":null,"exit":0,"event":{}}',
               '{"running":false,"running":true,"exit":0,"event":{}}',
               '{"running":false,"exit":0,"event":{},"unknown":1}',
               '{"running":false,"exit":0,"event":{},"values_updated":1}',
               '{"running":false,"exit":0,"event":{"private":"synthetic"}}',
               '{"running":false,"event":{}}','{"running":false,"exit":"0","event":{}}',
               '{"running":false,"exit":0,"event":[]}',
               '{"running":false,"exit":0,"event":{"message":"x"},"event":{}}']
        for raw in cases:
            with self.subTest(raw=raw):self.assertLess(self.decode(raw)[0],0)

    def test_whole_buffer_nul_trailing_data_and_size_boundaries(self):
        raw=b'{"running":true,"exit":0,"event":{}}'
        for bad in (b'',raw+b'\0',raw+b'\0garbage',raw+b'{}',b' '*8447,b' '*8448):
            self.assertLess(self.decode(bad)[0],0)
        # Original public-event bound (message <=2048) still governs content.
        raw=b'{"running":false,"exit":0,"event":{"message":"'+b'a'*2048+b'"}}'
        self.assertEqual(self.decode(raw)[0],0)
        self.assertLess(self.decode(raw.replace(b'a'*2048,b'a'*2049))[0],0)
        padded=raw+b' '*(8446-len(raw));self.assertEqual(self.decode(padded)[0],0)
        self.assertLess(self.decode(padded+b' ')[0],0)

    def test_observer_failure_latches_and_restores_owned_resources(self):
        result,r,_=self.stage(observe=lambda p,c:-9,repeat=True)
        self.assertEqual((result[0][0][0],r.observer_result,r.current_failed,result[1].restored),(1,-9,1,1));self.clean()

    def test_forged_nested_and_stale_views_do_not_touch_receipts(self):
        @Observe
        def forbidden(v,ctx):raise AssertionError('nested output observer')
        def observer(p,c):
            r=Receipt(*([77]*6))
            self.assertLess(self.lib.rxot_consume(p.contents.state,forbidden,None,C.byref(r)),0)
            self.assertEqual(r.attempted,77)
            self.assertLess(self.lib.rxot_current(C.cast(1,C.POINTER(View))),0);return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0][0][0],r.current_failed),(0,0));self.clean()

    def test_view_and_event_mutation_cannot_redirect_or_reauthorize(self):
        for field in ('state','event','length','running','exitcode','values_updated','current','bytes'):
            def observer(p,c):
                v=p.contents
                if field=='bytes':
                    address=v.event;old=C.string_at(address,1);C.memmove(address,b'X',1)
                else:
                    old=getattr(v,field)
                    if field=='state':old=C.cast(old,C.c_void_p).value
                    setattr(v,field,C.cast(1,C.POINTER(access.View)) if field=='state' else 1 if field!='running' else 0)
                self.assertLess(self.lib.rxot_current(p),0)
                if field=='bytes':C.memmove(address,old,1)
                else:setattr(v,field,C.cast(old,C.POINTER(access.View)) if field=='state' else old)
                self.assertLess(self.lib.rxot_current(p),0);return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0][0][0],r.current_failed,result[1].restored),(1,1,1));self.clean()

    def test_source_and_same_job_ticks_uid_revoke_during_observation(self):
        for kind in ('source','ticks-change','uid-change'):
            def observer(p,c):
                if kind=='source':
                    raw=self.script.read_bytes();self.script.write_bytes(raw+b'# revoked\n')
                    self.assertLess(self.lib.rxot_current(p),0);self.script.write_bytes(raw)
                    self.assertLess(self.lib.rxot_current(p),0)
                else:self.control(c,'mode:'+kind)
                return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0][0][0],r.current_failed,result[1].restored),(1,1,1));self.clean()

    def test_clock_and_rpc_budget_remain_shared(self):
        for kind in ('clock','rpc'):
            def observer(p,c):
                if kind=='clock':self.lib.rxb_fault(1,10000)
                else:
                    for _ in range(512):
                        if self.lib.rxot_current(p)<0:break
                    self.assertGreaterEqual(self.lib.rxb_value(1),1)
                return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0][0][0],r.current_failed,result[1].restored),(1,1,1));self.clean()

    def test_changed_state_is_not_adopted_as_runner_output(self):
        result,r,_=self.stage(observe=lambda p,c:(self.cache/'state.json').write_bytes(
            b'{"running":false,"exit":0,"event":{}}') and 0)
        self.assertEqual((result[0][0][0],r.current_failed,result[1].restored),(1,1,0))
        self.assertTrue((self.cache/'state.json').exists());self.repair_private_fixture()

    def test_preexisting_drift_rejects_without_observer_or_receipt(self):
        result,r,seen=self.stage(before=lambda p,c:(self.cache/'state.json').chmod(0o640))
        self.assertEqual((result[0][0][0],r.attempted,len(seen)),(1,77,0));self.repair_private_fixture()

    def test_read_failure_corruption_and_late_budget_never_enter_observer(self):
        for fault in (1,2,3):
            result,r,seen=self.stage(read_fault=fault,repeat=True)
            self.assertEqual((result[0][0][0],r.attempted,r.read,r.valid,r.entered,r.current_failed,len(seen)),
                             (1,1,0,0,0,1,0))
            self.assertEqual(result[1].restored,1);self.clean()

    def test_root_job_and_repeated_borrows_leave_fd_count_stable(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        before=len(os.listdir('/proc/self/fd'))
        for _ in range(4):
            result,r,_=self.stage(repeat=True)
            self.assertEqual((result[0][0][0],r.entered,r.current_failed),(0,1,0));self.clean()
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)

    def test_decoder_source_drift_refuses_without_creating_output(self):
        extractor=self.prepare.module('output_extract_test','extract-extension-output.py')
        api=exchange.KEEPER.parent.parent/'webd/app-extension-api.h'
        fake=self.work/'wrong-output-api.h';fake.write_bytes(api.read_bytes()+b'\n')
        destination=self.work/'refused-decoder.h'
        with self.assertRaisesRegex(ValueError,'output decoder source drift'):extractor.extract(fake,destination)
        self.assertFalse(destination.exists())
        with self.assertRaises(ValueError):extractor.replace('x x','x','y')

    def test_original_owner_native_and_sanitizers_execute_output_observation(self):
        for runner,server in zip([*self.runners,*self.seed_runners],self.servers*2):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],pass_fds=(control.fileno(),),
                    capture_output=True,text=True,timeout=90,
                    env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                        ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertEqual(p.stdout.count('output_observation_native=1 original_decoder=1 job_exit_proven=0 executor=0'),
                                 10 if runner in self.seed_runners else 4)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout,
                                          stats=self.control(control,'stats')))

    def test_new_output_and_exact_seams_required(self):
        with self.assertRaises(ValueError):self.prepare.prepare(exchange.KEEPER,self.wrapper,self.composed)
        with self.assertRaises(ValueError):self.prepare.replace('x x','x','y')

    def test_full_dependency_drift_refused_before_output(self):
        fake=self.work/'output-dependency-drift';fake.mkdir()
        for name in self.prepare.PINS:(fake/name).write_bytes((exchange.DRAFT/name).read_bytes())
        original=self.prepare.DRAFT
        try:
            self.prepare.DRAFT=fake
            for name in self.prepare.PINS:
                path=fake/name;raw=path.read_bytes();path.write_bytes(raw+b'\n')
                destination=self.work/('refused-output-'+name)
                with self.assertRaisesRegex(ValueError,'output dependency drift'):
                    self.prepare.prepare(exchange.KEEPER,self.wrapper,destination)
                self.assertFalse(destination.exists());path.write_bytes(raw)
        finally:self.prepare.DRAFT=original
