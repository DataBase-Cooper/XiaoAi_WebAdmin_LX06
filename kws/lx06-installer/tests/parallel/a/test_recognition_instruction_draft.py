"""Original official FINAL/dedup/gate/cancel + retained recognition result."""
import ctypes as C
import fcntl
import importlib.util
import inspect
import json
import os
import subprocess
import unittest

import test_recognition_router_draft as prior

DRAFT=prior.DRAFT


class RecognitionInstruction(unittest.TestCase):
    HEADER_STAGE=True
    for _name in ('run_patch','multipart','wire','receive_all','values','attempt','attach',
                  'decode','peer','record_for','bind','send','done','unchanged','hook','put',
                  'source_acquire','source_release','source_send','snapshot_files','assert_free',
                  'effects','run_caller','fixture','poll','take','script_for','policy','start','stats'):
        locals()[_name]=inspect.getattr_static(prior.RecognitionRouter,_name)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionRouter.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('instruction_extract',DRAFT/'extract-recognition-instruction.py')
        cls.extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.marker,cls.gate_file,cls.canceled=[cls.work/n for n in ('ri-marker','ri-gate','ri-canceled')]
        cls.generated=cls.work/'recognition-instruction.generated.h'
        root=DRAFT.parents[4]/'kws/lx06-installer/hooks/xiaoai'
        cls.router=root/'official-router.c';cls.session=root/'session-owner.h'
        cls.block_pins=cls.extractor.extract(cls.router,cls.session,cls.generated,
            cls.marker,cls.gate_file,cls.canceled)
        for name in ('recognition-instruction.inc','test-recognition-instruction.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-instruction.c"\n')
        cls.command+=['-DLX06_RECOGNITION_INSTRUCTION_FIXTURE']
        old=cls.lib;cls.instruction_runners=[]
        for name,flags in (('recognition-instruction.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('recognition-instruction-runner',['-DREC_INSTRUCTION_RUNNER']),
            ('recognition-instruction-sanitized',['-DREC_INSTRUCTION_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.instruction_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        cls.lib.oi_run.argtypes=[C.c_char_p,C.c_size_t]
        cls.lib.oi_option.argtypes=[C.c_int,C.c_int]
        cls.lib.oi_dialog_state.argtypes=[C.c_char_p]
        cls.lib.oi_saved_copy.argtypes=[C.POINTER(prior.Delivery)]
        cls.lib.oi_prepared_copy.argtypes=[C.POINTER(prior.Delivery)]

    def setUp(self):
        prior.RecognitionRouter.setUp(self)
        self.lib.oi_reset();self.lib.wm_config(0,1,0,0)
        for p in (self.marker,self.gate_file,self.canceled,self.canceled.with_name('ri-canceled.new')):
            if p.is_dir():p.rmdir()
            else:p.unlink(missing_ok=True)
        self.put(self.marker,b'official 1 0\n');self.put(self.binding,b'')
        self.assertEqual(self.lib.oi_gate_file(),0)

    def tearDown(self):prior.RecognitionRouter.tearDown(self)

    def run_event(self,text='点播 A => B，C！',id='one',final=True,raw=None,expected=0):
        data=raw if raw is not None else json.dumps({'header':{
            'namespace':'SpeechRecognizer','name':'RecognizeResult','dialog_id':id},
            'payload':{'is_final':final,'results':[{'text':text}]}},ensure_ascii=False).encode()
        self.assertEqual(self.lib.oi_run(data,len(data)),expected)

    def counts(self):return tuple(self.lib.oi_stat(i) for i in range(4))

    def saved(self):
        out=prior.Delivery();self.lib.oi_saved_copy(C.byref(out));return out

    def test_same_original_final_delivers_raw_capture_and_persists_cancel(self):
        self.start();self.run_event()
        self.assertEqual(self.counts(),(1,1,0,2));self.assertEqual(self.stats()[-1],1)
        d=self.saved();self.assertEqual((d.script,d.source,d.line,d.match.index),
            (b'demo.sh',b'official',1,1))
        self.assertEqual(d.text,'点播 A => B，C！'.encode())
        self.assertEqual(d.match.vars[0].value,'A => B，C'.encode())
        prepared=prior.Delivery();self.lib.oi_prepared_copy(C.byref(prepared))
        self.assertEqual((prepared.consumed,d.consumed),(0,1))
        d.consumed=0  # Original take changes only this lifecycle field.
        self.assertEqual(bytes(prepared),bytes(d));self.assertEqual(self.lib.oi_stat(10),1)
        self.assertEqual(self.lib.oi_dialog_state(b'one'),3)
        self.assertEqual(len(self.canceled.read_bytes()),104)
        self.lib.oi_reload();self.assertEqual(self.lib.oi_dialog_state(b'one'),3)

    def test_duplicate_final_and_new_recognition_object_keep_original_dedup(self):
        self.start();self.run_event();receipt=self.canceled.read_bytes(),self.canceled.stat().st_ino
        self.lib.rr_release();self.start();self.run_event()
        self.assertEqual(self.counts(),(2,1,0,2));self.assertEqual(self.stats()[-1],1)
        self.assertEqual((self.canceled.read_bytes(),self.canceled.stat().st_ino),receipt)

    def test_unmatched_final_is_deduplicated_across_recognition_objects(self):
        self.start();self.run_event('未声明')
        self.lib.rr_release();self.start();self.run_event()
        self.assertEqual(self.counts(),(2,0,0,1));self.assertEqual(self.stats()[-1],1)
        self.assertFalse(self.canceled.exists())

    def test_partial_and_auxiliary_asr_never_match_or_cancel(self):
        self.start();self.run_event(final=False);self.run_event(id='lx06-ctrl-fixture')
        self.assertEqual(self.counts(),(2,0,0,0));self.assertEqual(self.stats()[-1],0)
        self.run_event();self.assertEqual(self.counts(),(3,1,0,2))

    def test_wake_marker_change_after_partial_refuses_late_final(self):
        self.start();self.run_event(final=False);self.put(self.marker,b'official 2 0\n')
        self.run_event();self.assertEqual(self.stats()[-1],0);self.assertFalse(self.canceled.exists())

    def test_expired_partial_refuses_late_final(self):
        self.start();self.run_event(final=False);self.lib.oi_option(3,31001);self.run_event()
        self.assertEqual(self.stats()[-1],0);self.assertFalse(self.canceled.exists())

    def test_missing_marker_refuses_without_matching_or_cancellation(self):
        self.start();self.marker.unlink();self.run_event()
        self.assertEqual(self.stats()[-1],0);self.assertFalse(self.canceled.exists())

    def test_original_speech_buffer_limit_is_not_silently_truncated(self):
        self.start(('demo.sh',));self.run_event('a'*512)
        self.assertEqual(self.stats()[-1],0);self.assertFalse(self.canceled.exists())
        self.lib.rr_release();self.start(('demo.sh',));self.run_event('a'*511,id='two')
        self.assertEqual(self.stats()[-1],1);self.assertEqual(self.counts(),(2,0,0,1))

    def test_non_user_namespace_malformed_results_and_final_false_do_not_match(self):
        self.start()
        for raw in (b'not JSON',b'{}',b'{"header":{"namespace":"SpeechSynthesizer"}}',
            b'{"header":{"namespace":"SpeechRecognizer","name":"RecognizeResult","dialog_id":"bad"},'
            b'"payload":{"is_final":true,"results":{}}}'):
            self.run_event(raw=raw)
        self.assertEqual(self.stats()[-1],0);self.assertFalse(self.canceled.exists())

    def test_binding_is_never_forwarded_to_unbound_recognition(self):
        self.start();self.put(self.binding,b'demo.sh\n');self.run_event(expected=-1)
        self.assertEqual(self.counts(),(0,0,0,0));self.assertEqual(self.stats()[-1],0)
        self.assertEqual(self.binding.read_bytes(),b'demo.sh\n')

    def test_malformed_binding_is_not_cleaned_or_forwarded(self):
        self.start();self.put(self.binding,b'../invalid\n');self.run_event(expected=-1)
        self.assertEqual(self.stats()[-1],0);self.assertEqual(self.binding.read_bytes(),b'../invalid\n')

    def test_kws_disabled_and_active_session_do_not_consume_final(self):
        self.start()
        for option in (0,1):
            self.lib.oi_option(option,0);self.run_event(expected=-1)
            self.lib.oi_option(option,1)
        self.assertEqual(self.counts(),(0,0,0,0));self.run_event()
        self.assertEqual(self.counts(),(1,1,0,2))

    def test_dead_recycled_missing_malformed_gate_and_busy_worker_refuse(self):
        for mode in ('dead','ticks','missing','malformed','busy','disabled'):
            with self.subTest(mode=mode):
                self.setUp();self.start()
                if mode=='dead':self.put(self.gate_file,b'2147483647 1')
                elif mode=='ticks':self.put(self.gate_file,f'{os.getpid()} 1'.encode())
                elif mode=='missing':self.gate_file.unlink()
                elif mode=='malformed':self.put(self.gate_file,b'bad')
                elif mode=='busy':self.lib.oi_option(2,1)
                else:self.lib.wm_config(0,0,0,0)
                self.run_event();self.assertEqual(self.stats()[-1],0)
                self.assertFalse(self.canceled.exists());self.assertEqual(self.counts()[1],0)

    def test_cancel_rename_failure_preserves_final_without_delivery_or_retry(self):
        self.start();self.lib.wm_config(0,1,1,0);self.run_event()
        self.assertEqual(self.lib.oi_dialog_state(b'one'),1)
        self.assertEqual(self.counts(),(1,0,0,2));self.assertFalse(self.canceled.exists())
        self.run_event();self.assertEqual(self.counts(),(2,0,0,2));self.assertEqual(self.stats()[-1],1)

    def test_late_owner_source_gate_marker_or_binding_change_blocks_cancel_commit(self):
        for failure in range(1,6):
            with self.subTest(failure=failure):
                self.setUp();self.start();self.lib.oi_option(4,failure);self.run_event()
                self.assertEqual(self.counts(),(1,0,0,2));self.assertFalse(self.canceled.exists())
                self.assertEqual(self.lib.oi_dialog_state(b'one'),1)

    def test_changed_nonselected_source_refuses_before_event_consumption(self):
        self.start();self.put(self.persistent/'other.sh',b'# changed\n');self.run_event(expected=-1)
        self.assertEqual(self.counts(),(0,0,0,0));self.assertEqual(self.stats()[-1],0)

    def test_model_only_pending_and_incomplete_do_not_cancel_or_fake_business(self):
        self.policy({'model_understanding':{'enabled':True},'channels':{'official':{
            'mode':'model','connection_id':'example'}}})
        self.start(('demo.sh',));self.run_event('示例请求')
        self.assertEqual(self.counts(),(1,0,0,4));self.assertFalse(self.canceled.exists())
        self.lib.rr_reset();self.lib.oi_reset();self.start(('other.sh',));self.run_event('呼叫')
        self.assertEqual(self.counts(),(1,0,0,3));self.assertFalse(self.canceled.exists())

    def test_cross_script_conflict_cancels_without_business_delivery(self):
        self.script_for('other.sh','固定');self.start();self.run_event('固定')
        self.assertEqual(self.counts(),(1,0,1,3));self.assertEqual(self.stats()[-1],1)
        self.assertEqual(self.lib.oi_dialog_state(b'one'),3)

    def test_sink_failure_is_consumed_with_original_cancel_record_retained(self):
        self.start();self.lib.es_config(0,0,0,-1);self.run_event()
        self.assertEqual(self.counts(),(1,1,0,2));self.assertEqual(self.lib.oi_dialog_state(b'one'),3)
        self.assertLess(self.lib.rr_take(3,4),0);self.assertEqual(self.stats()[-1],1)

    def test_sink_reentrancy_cannot_duplicate_delivery(self):
        self.start();self.lib.oi_option(5,1);self.run_event()
        self.assertLess(self.lib.oi_stat(4),0);self.assertEqual(self.counts()[1],1)

    def test_missing_owner_preparation_or_sink_refuses_without_consuming_final(self):
        self.start()
        for missing in (1,2,3):
            self.lib.oi_option(8,missing);self.run_event(expected=-1)
            self.assertEqual(self.counts(),(0,0,0,0))
        self.lib.oi_option(8,0);self.run_event();self.assertEqual(self.counts()[1],1)

    def test_unprepared_capture_never_cancels_or_delivers(self):
        self.start();self.lib.oi_option(6,-1);self.run_event()
        self.assertEqual(self.lib.oi_stat(9),1);self.assertEqual(self.stats()[-1],1)
        self.assertEqual(self.counts(),(1,0,0,2));self.assertFalse(self.canceled.exists())
        self.assertEqual(self.lib.oi_dialog_state(b'one'),0)

    def test_preparation_callback_revocation_cannot_cancel_or_deliver(self):
        for change in range(1,7):
            with self.subTest(change=change):
                self.setUp();self.start();self.lib.oi_option(7,change);self.run_event()
                self.assertEqual(self.lib.oi_stat(9),1);self.assertFalse(self.canceled.exists())
                self.assertEqual(self.counts()[1],0);self.assertEqual(self.stats()[-1],1)

    def test_preparation_reentrancy_cannot_take_result_before_cancel(self):
        self.start();self.lib.oi_option(7,7);self.run_event()
        self.assertLess(self.lib.oi_stat(4),0);self.assertEqual(self.counts()[1],1)
        self.assertEqual(self.stats()[3],0)

    def test_missing_and_busy_wake_lock_do_not_consume_final(self):
        self.start()
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);self.run_event(expected=-1)
        self.lock.unlink();self.run_event(expected=-1);self.assertFalse(self.lock.exists())
        self.assertEqual(self.counts(),(0,0,0,0));self.put(self.lock,b'');self.run_event()
        self.assertEqual(self.counts()[1],1)

    def test_release_failure_reports_completed_operation_without_replay(self):
        self.start();self.lib.wm_config(0,1,0,1);self.run_event()
        self.assertEqual(tuple(self.lib.oi_stat(i) for i in (5,6,7)),(1,0,1))
        self.assertEqual(self.counts()[1],1);self.run_event();self.assertEqual(self.counts()[1],1)

    def test_pinned_extractor_rejects_input_drift_and_non_private_output(self):
        bad=self.work/'drift-router.c';bad.write_bytes(self.router.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'input drift'):
            self.extractor.extract(bad,self.session,self.work/'unused.generated.h',
                self.marker,self.gate_file,self.canceled)
        with self.assertRaisesRegex(ValueError,'private TMP'):
            self.extractor.extract(self.router,self.session,'/var/tmp/invalid-output.h',
                self.marker,self.gate_file,self.canceled)

    def test_normal_and_sanitized_cycles(self):
        for runner in self.instruction_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=120,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'instruction success=30 duplicate=30 reload=30 cancel_guard_refusal=30 FD_stable=1 no_ASR=1',p.stdout)

    def test_fixture_macro_required(self):
        p=subprocess.run([*[v for v in self.command if v!='-DLX06_RECOGNITION_INSTRUCTION_FIXTURE'],
            '-shared','-fPIC','-o',str(self.work/'must-refuse-instruction.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'recognition instruction is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
