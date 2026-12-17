"""Original official FINAL -> one reply -> guarded original cancel/take."""
import ctypes as C
import fcntl
import inspect
import json
import os
import subprocess
import unittest

import test_parameter_projection_draft as prior

DRAFT=prior.DRAFT


class OfficialContinuation(unittest.TestCase):
    HEADER_STAGE=True
    for _name,_fn in tuple(prior.ParameterProjection.__dict__.items()):
        if (callable(_fn) or isinstance(_fn,(classmethod,staticmethod))) and not _name.startswith('test_') and _name not in ('setUpClass','tearDownClass','setUp','tearDown','begin'):
            locals()[_name]=inspect.getattr_static(prior.ParameterProjection,_name)

    @classmethod
    def setUpClass(cls):
        prior.ParameterProjection.setUpClass.__func__(cls)
        (cls.work/'test-official-continuation.c').write_bytes((DRAFT/'test-official-continuation.c').read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-official-continuation.c"\n')
        old=cls.lib;cls.continuation_runners=[]
        for name,flags in (('official-continuation.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('official-continuation-runner',['-DOFFICIAL_CONTINUATION_RUNNER']),
            ('official-continuation-sanitized',['-DOFFICIAL_CONTINUATION_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.continuation_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        cls.lib.oc_event.argtypes=[C.c_char_p,C.c_size_t]

    def setUp(self):
        prior.ParameterProjection.setUp(self);self.lib.oc_reset()

    def tearDown(self):
        self.lib.oc_cancel();self.assertEqual(self.lib.oc_dispose(),0)
        prior.ParameterProjection.tearDown(self)

    def event(self,text='点播 A => B，C！',id='one',expected=0,final=True):
        raw=json.dumps({'header':{'namespace':'SpeechRecognizer','name':'RecognizeResult','dialog_id':id},
            'payload':{'is_final':final,'results':[{'text':text}]}},ensure_ascii=False).encode()
        self.assertEqual(self.lib.oc_event(raw,len(raw)),expected)

    def stage_official(self,default=None):
        p=self.plan();i=self.add_field(p,'from',required=1,default=default)
        self.add_arg(p,'origin',i,required=1);p.prompt='请补充示例出发地'.encode()
        self.lib.ps_set(C.byref(p));self.start();self.event()
        return p

    def reply(self,text='出发示例地点'):
        self.bindings();self.assertEqual(self.lib.px_prepare(),0)
        self.assertEqual(self.lib.px_begin(),0);self.assertEqual(self.answer(text),1)

    def assert_no_cancel(self):
        self.assertFalse(self.canceled.exists());self.assertEqual(self.lib.oc_stat(2),0)

    def test_deferred_same_hit_reply_then_original_cancel_take_and_reload(self):
        self.stage_official();self.assertEqual(self.lib.oc_stat(0),1)
        self.assertEqual(self.lib.oi_dialog_state(b'one'),1);self.assert_no_cancel()
        self.assertEqual(self.stats()[:3],(0,0,0))
        self.reply('出发 A => B，C！');self.assert_no_cancel()
        self.assertEqual(self.lib.oc_resume(),0)
        self.assertEqual(self.lib.oc_stat(0),2);self.assertEqual(self.lib.oc_erased(),1)
        self.assertEqual(self.output()[1],{'value':'A => B，C','origin':'A => B，C'})
        self.assertEqual(self.lib.oi_dialog_state(b'one'),3);self.assertEqual(len(self.canceled.read_bytes()),104)
        self.lib.oi_reload();self.assertEqual(self.lib.oi_dialog_state(b'one'),3)
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.stats()[-1],2)

    def test_ready_defaults_keep_original_immediate_delivery(self):
        self.stage_official('示例默认');self.assertEqual(self.lib.oc_stat(2),1)
        self.assertEqual(self.output()[1]['origin'],'示例默认')
        self.assertEqual(self.lib.oi_dialog_state(b'one'),3)
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.stats()[1],0)

    def test_early_resume_preserves_pending_without_prompt_or_rematch(self):
        self.stage_official()
        for _ in range(3):self.assertEqual(self.lib.oc_resume(),1)
        self.assertEqual(self.lib.oc_stat(0),1);self.assert_no_cancel()
        self.assertEqual((self.stats()[-1],self.lib.pt_stat(2)),(1,0))
        self.reply();self.assertEqual(self.lib.oc_resume(),0)

    def test_active_continuation_rejects_new_event_without_consuming_it(self):
        self.stage_official();self.event(id='two',expected=-1)
        self.assertEqual(self.lib.oi_dialog_state(b'two'),0)
        self.reply();self.assertEqual(self.lib.oc_resume(),0);self.assertEqual(self.stats()[-1],2)

    def test_duplicate_original_final_is_still_consumed_after_dispose(self):
        self.stage_official();self.reply();self.assertEqual(self.lib.oc_resume(),0)
        self.lib.oc_dispose();self.event();self.assertEqual(self.stats()[-1],2)
        self.assertEqual(self.lib.oc_stat(2),1)

    def test_marker_binding_gate_worker_permission_and_owner_change_refuse_resume(self):
        for change in range(7):
            with self.subTest(change=change):
                self.setUp();self.stage_official();self.reply()
                if change==0:self.put(self.marker,b'official 2 0\n')
                elif change==1:self.put(self.binding,b'demo.sh\n')
                elif change==2:self.gate_file.unlink()
                elif change==3:self.lib.oi_option(2,1)
                elif change==4:self.lib.oi_option(0,0)
                elif change==5:self.lib.oi_option(1,0)
                else:self.lib.rr_option(0,0)
                self.assertLess(self.lib.oc_resume(),0);self.assert_no_cancel()
                self.assertEqual(self.lib.oc_erased(),1)

    def test_source_change_after_answer_refuses_before_cancel(self):
        self.stage_official();self.reply();self.put(self.persistent/'other.sh',b'# changed\n')
        self.assertLess(self.lib.oc_resume(),0);self.assert_no_cancel()

    def test_caps_refusal_at_resume_never_cancels_or_exports(self):
        self.stage_official();self.reply();self.lib.ps_option(9)
        self.assertLess(self.lib.oc_resume(),0);self.assert_no_cancel()
        self.assertEqual(self.lib.ps_stat(3),0)

    def test_failed_timeout_or_incomplete_reply_cannot_resume(self):
        for text,now in ((None,65000),('出发',60001),('点播另一任务',60001)):
            self.setUp();self.stage_official();self.bindings()
            self.assertEqual(self.lib.px_prepare(),0);self.assertEqual(self.lib.px_begin(),0)
            self.assertLess(self.answer(text,now),0);self.assertLess(self.lib.oc_resume(),0)
            self.assert_no_cancel();self.assertEqual(self.lib.pt_stat(2),1)

    def test_explicit_cancel_erases_snapshot_and_closes_reply(self):
        self.stage_official();self.bindings();self.assertEqual(self.lib.px_prepare(),0)
        self.assertEqual(self.lib.px_begin(),0);self.lib.oc_cancel()
        self.assertEqual(self.lib.oc_erased(),1);self.assertEqual(self.stats()[:3],(0,1,1))
        self.assertLess(self.lib.oc_resume(),0);self.assert_no_cancel()

    def test_pending_snapshot_or_branch_tamper_refuses(self):
        for key in (2,3):
            self.setUp();self.stage_official();self.reply();self.lib.oc_option(key,99)
            self.assertLess(self.lib.oc_resume(),0);self.assert_no_cancel()

    def test_prepare_reentry_and_dispose_are_rejected(self):
        for mode in (2,3):
            self.setUp();self.lib.oc_option(0,mode);self.stage_official()
            self.assertLess(self.lib.oc_stat(3),0);self.reply()
            self.assertEqual(self.lib.oc_resume(),0);self.assertLess(self.lib.oc_stat(3),0)

    def test_cancel_from_prepare_is_terminal_without_cancel_record(self):
        self.lib.oc_option(0,1);self.stage_official();self.assert_no_cancel()
        self.assertEqual(self.lib.oc_stat(0),3);self.assertEqual(self.lib.oc_erased(),1)

    def test_sink_reentry_refuses_and_delivers_once(self):
        self.stage_official();self.reply();self.lib.oc_option(0,4)
        self.assertEqual(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(2),1)
        self.assertLess(self.lib.oc_stat(3),0)

    def test_sink_positive_or_negative_failure_never_becomes_wait_or_retries(self):
        for result in (1,-1):
            self.setUp();self.stage_official();self.reply();self.lib.oc_option(1,result)
            self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(0),3)
            self.assertEqual(self.lib.oc_stat(2),1);self.assertEqual(self.lib.oi_dialog_state(b'one'),3)
            self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(2),1)

    def test_cancel_in_sink_keeps_committed_record_and_consumed_export(self):
        self.stage_official();self.reply();self.lib.oc_option(0,5)
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(2),1)
        self.assertEqual(self.lib.oi_dialog_state(b'one'),3);self.assertEqual(self.lib.ps_stat(3),1)

    def test_original_cancel_save_failure_is_terminal_and_no_sink(self):
        self.stage_official();self.reply();self.canceled.mkdir()
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(2),0)
        self.assertEqual(self.lib.oi_dialog_state(b'one'),1);self.assertEqual(self.lib.oc_erased(),1)

    def test_post_rename_owner_refusal_preserves_cancel_but_not_delivery(self):
        self.stage_official();self.reply();self.lib.oc_option(0,7)
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(2),0)
        self.assertEqual(self.lib.oi_dialog_state(b'one'),3);self.assertTrue(self.canceled.exists())

    def test_lost_original_dialog_refuses_without_recreating_it(self):
        self.stage_official();self.reply();self.lib.oi_reload()
        self.assertLess(self.lib.oc_resume(),0);self.assert_no_cancel()
        self.assertEqual(self.lib.oi_dialog_state(b'one'),0)

    def test_owner_callback_cannot_bypass_prepare_with_original_take(self):
        self.stage_official();self.reply();self.lib.oc_option(0,6)
        self.assertEqual(self.lib.oc_resume(),0);self.assertLess(self.lib.oc_stat(3),0)
        self.assertEqual(self.lib.oc_stat(2),1)

    def test_wake_lock_contention_is_terminal_without_commit(self):
        self.stage_official();self.reply()
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertLess(self.lib.oc_resume(),0)
        self.assert_no_cancel();self.assertEqual(self.lib.oc_stat(4),0)
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_erased(),1)

    def test_release_failure_reports_consumed_delivery_without_replay(self):
        self.stage_official();self.reply();self.lib.wm_config(0,1,0,1)
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(6),1)
        self.assertEqual(self.lib.oc_stat(2),1);self.assertEqual(self.lib.oi_dialog_state(b'one'),3)
        self.assertLess(self.lib.oc_resume(),0);self.assertEqual(self.lib.oc_stat(2),1)

    def test_ready_with_residual_reader_refuses_before_cancel(self):
        self.stage_official();self.reply();self.lib.pt_option(2,1)
        self.assertLess(self.lib.oc_resume(),0);self.assert_no_cancel()

    def test_legacy_nonzero_preparation_still_refuses_without_deferral(self):
        self.start();self.lib.oi_option(6,1);self.run_event()
        self.assertEqual(self.lib.oi_stat(1),0);self.assert_no_cancel()

    def test_normal_and_sanitized_continuation_cycles(self):
        for runner in self.continuation_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=120,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'continuation cycles=30 success/marker/caps/cancel/positive_sink; FD_stable=1 original_match_count=2',p.stdout)


if __name__=='__main__':unittest.main()
