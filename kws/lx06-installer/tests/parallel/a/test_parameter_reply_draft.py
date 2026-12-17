"""Same scalar request -> shared single question -> original WINDOW -> same take."""
import ctypes as C
import inspect
import os
import subprocess
import unittest

import test_parameter_preparation_draft as prior

DRAFT=prior.DRAFT


class ParameterReply(unittest.TestCase):
    HEADER_STAGE=True
    for _name in ('run_patch','multipart','wire','receive_all','values','attempt','attach',
                  'decode','peer','record_for','bind','send','done','unchanged','hook','put',
                  'source_acquire','source_release','source_send','snapshot_files','assert_free',
                  'effects','run_caller','fixture','poll','take','script_for','policy','start','stats',
                  'run_event','final','plan','add_field','add_arg','stage','output','assert_failed'):
        locals()[_name]=inspect.getattr_static(prior.ParameterPreparation,_name)

    @classmethod
    def setUpClass(cls):
        prior.ParameterPreparation.setUpClass.__func__(cls)
        for name in ('parameter-reply.h','parameter-reply.inc','test-parameter-reply.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-parameter-reply.c"\n')
        cls.command+=['-DLX06_PARAMETER_REPLY_FIXTURE']
        old=cls.lib;cls.reply_runners=[]
        for name,flags in (('parameter-reply.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('parameter-reply-runner',['-DPARAMETER_REPLY_RUNNER']),
            ('parameter-reply-sanitized',['-DPARAMETER_REPLY_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.reply_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        cls.lib.pt_poll.argtypes=[C.c_char_p,C.c_uint64]
        cls.lib.pt_feed.argtypes=[C.c_uint64]
        cls.lib.pt_config.argtypes=[C.c_char_p,C.c_int,C.c_int]
        cls.lib.pt_question.restype=C.c_char_p

    def setUp(self):
        prior.ParameterPreparation.setUp(self);self.lib.pt_reset()

    def tearDown(self):
        self.assertEqual(self.lib.pt_dispose(),0)
        prior.ParameterPreparation.tearDown(self)

    def pending(self,two=False):
        p=self.plan();i=self.add_field(p,'from',required=1)
        self.add_arg(p,'origin',i,required=1)
        if two:
            j=self.add_field(p,'channel',required=1);self.add_arg(p,'transport',j,required=1)
        p.prompt='请补充示例出发地和通道' .encode()
        self.stage(p);self.assertEqual(self.lib.ps_stat(0),2)
        return p

    def answer(self,text='出发示例地点',now=60001):
        return self.lib.pt_poll(text.encode() if text is not None else None,now)

    def assert_reply_failed(self):
        self.assertEqual(self.lib.pt_stat(0),3);self.assert_failed()
        self.assertEqual(self.lib.pt_data_erased(),1)
        self.assertEqual(self.stats()[0],0)
        self.assertLess(self.lib.pt_begin(),0);self.assertLess(self.lib.ps_take(),0)

    def test_one_prompt_original_window_raw_answer_same_original_delivery(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0)
        self.assertEqual(self.lib.pt_question(),'请补充示例出发地和通道'.encode())
        self.assertEqual(self.stats()[:3],(1,1,0))
        self.assertEqual(self.answer('出发 A => B，C！'),1)
        self.assertEqual(self.stats()[:3],(0,1,1));self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C','origin':'A => B，C'})
        self.assertEqual(self.stats()[-1],2);self.assertEqual(self.lib.pt_stat(1),1)
        self.assertLess(self.lib.ps_take(),0);self.assertLess(self.lib.pt_begin(),0)
        self.assertEqual(self.lib.pt_data_erased(),1)

    def test_shared_budget_already_spent_never_plays_or_attaches(self):
        self.pending();self.lib.pt_option(1,1)
        self.assertLess(self.lib.pt_begin(),0)
        self.assertEqual((self.lib.pt_stat(2),self.stats()[1]),(0,0))

    def test_invalid_shared_budget_refuses(self):
        self.pending();self.lib.pt_option(1,2);self.assertLess(self.lib.pt_begin(),0)
        self.assertEqual(self.lib.pt_stat(2),0)

    def test_prompt_failure_cancel_source_change_or_backwards_time_prevent_attach(self):
        for mode in (1,2,3,13):
            with self.subTest(mode=mode):
                self.setUp();self.pending();self.lib.pt_option(0,mode)
                self.assertLess(self.lib.pt_begin(),0);self.assert_reply_failed()
                self.assertEqual((self.lib.pt_stat(1),self.lib.pt_stat(2),self.stats()[1]),(1,1,0))

    def test_no_reader_allowed_before_or_after_prompt(self):
        self.pending();self.lib.pt_option(2,1);self.assertLess(self.lib.pt_begin(),0)
        self.assert_reply_failed();self.assertEqual(self.lib.pt_stat(2),0)

    def test_asr_attach_failure_is_terminal(self):
        self.pending();self.lib.pt_option(0,12);self.assertLess(self.lib.pt_begin(),0)
        self.assert_reply_failed();self.assertEqual(self.lib.pt_stat(2),1)

    def test_reader_appearing_during_prompt_prevents_attach(self):
        self.pending();self.lib.pt_option(0,22);self.assertLess(self.lib.pt_begin(),0)
        self.assert_reply_failed();self.assertEqual(self.stats()[1],0)

    def test_cancel_close_callback_cannot_dispose_window(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0);self.lib.pt_option(0,21)
        self.lib.pt_cancel();self.assert_reply_failed();self.assertLess(self.lib.pt_stat(4),0)

    def test_start_deadline_begins_after_prompt_completes(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0)
        self.assertEqual(self.answer(None,64999),0)
        self.assertLess(self.answer(None,65000),0);self.assert_reply_failed()
        self.assertEqual(self.stats()[:3],(0,1,1))

    def test_speech_start_uses_original_ten_second_limit(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0);self.lib.pt_option(3,64000)
        self.assertEqual(self.lib.pt_feed(64000),0)
        self.assertEqual(self.answer(None,73999),0)
        self.assertLess(self.answer(None,74000),0);self.assert_reply_failed()

    def test_incomplete_answer_never_grants_second_reask(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0)
        self.assertLess(self.answer('出发'),0);self.assert_reply_failed()
        self.assertEqual((self.lib.pt_stat(2),self.lib.pt_stat(3),self.stats()[1]),(1,1,1))

    def test_miss_or_unfilled_other_required_field_ends_whole_request(self):
        for text,two in (('未声明',False),('出发示例地点',True)):
            self.setUp();self.pending(two);self.assertEqual(self.lib.pt_begin(),0)
            self.assertLess(self.answer(text),0);self.assert_reply_failed()

    def test_combined_reply_fills_multiple_fields_once(self):
        self.pending(True);self.assertEqual(self.lib.pt_begin(),0)
        self.assertEqual(self.answer('从示例地点走示例通道'),1)
        self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C','origin':'示例地点','transport':'示例通道'})
        self.assertEqual(self.lib.pt_stat(2),1)

    def test_explicit_reply_overrides_defaults_and_updates_all_mapped_targets(self):
        p=self.plan();i=self.add_field(p,'from',required=1)
        j=self.add_field(p,'channel',default='示例默认通道')
        self.add_arg(p,'origin',i,required=1);self.add_arg(p,'transport',j,required=1)
        self.add_arg(p,'mirror',j,required=1);self.stage(p)
        self.assertEqual(self.lib.pt_begin(),0);self.assertEqual(self.answer('从示例地点走新通道'),1)
        self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C','origin':'示例地点',
                                         'transport':'新通道','mirror':'新通道'})

    def test_declared_reply_correction_changes_params_without_replacing_original_hit(self):
        p=self.plan();p.field[0].completion=1;i=self.add_field(p,'from',required=1)
        self.add_arg(p,'origin',i,required=1);self.stage(p)
        hit=prior.Delivery();self.lib.ps_hit(C.byref(hit))
        self.assertEqual(self.lib.pt_config('# LX06-LOCAL-CHANNEL: 改{query}从{from}\n'.encode(),1,1),0)
        self.assertEqual(self.lib.pt_begin(),0);self.assertEqual(self.answer('改新内容从示例地点'),1)
        same=prior.Delivery();self.lib.ps_hit(C.byref(same));self.assertEqual(bytes(same),bytes(hit))
        self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'新内容','origin':'示例地点'})

    def test_bad_answer_projection_and_invalid_value_fail_closed(self):
        for mode in (5,6,7,8,17,18,19,20):
            with self.subTest(mode=mode):
                self.setUp();self.pending();self.assertEqual(self.lib.pt_begin(),0)
                self.lib.pt_option(0,mode);self.assertLess(self.answer(),0);self.assert_reply_failed()

    def test_cancel_source_change_during_recognition_refuses(self):
        for mode in (9,10):
            self.setUp();self.pending();self.assertEqual(self.lib.pt_begin(),0)
            self.lib.pt_option(0,mode);self.assertLess(self.answer(),0);self.assert_reply_failed()

    def test_cancel_while_waiting_releases_reader_and_erases(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0);self.lib.pt_cancel();self.assert_reply_failed()

    def test_source_change_while_waiting_blocks_feed_and_releases(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0)
        self.put(self.persistent/'other.sh',b'# changed\n')
        self.assertLess(self.lib.pt_feed(60001),0);self.assert_reply_failed()

    def test_owner_validation_rechecks_after_answer_and_before_export(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0);self.lib.ps_option(9)
        self.assertLess(self.answer(),0);self.assert_reply_failed()

    def test_changed_source_after_ready_blocks_original_export(self):
        for direct in (False,True):
            with self.subTest(direct=direct):
                self.setUp();self.pending();self.assertEqual(self.lib.pt_begin(),0)
                self.assertEqual(self.answer(),1);self.put(self.persistent/'other.sh',b'# changed\n')
                if direct:
                    # Enter this object's final guard with the ORIGINAL hit.
                    self.assertLess(self.lib.ps_export_mutated(0),0)
                else:
                    # Router refuses BEFORE the sink; owner must then cancel
                    # its pending object. No background notification is implied.
                    self.assertLess(self.lib.ps_take(),0);self.lib.pt_cancel()
                self.assert_failed();self.assertEqual(self.lib.pt_data_erased(),1)

    def test_source_change_during_reader_close_revokes_ready(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0);self.lib.es_config(4,1,0,0)
        self.assertLess(self.answer(),0);self.assert_reply_failed()

    def test_remaining_reader_after_hit_prevents_ready(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0);self.lib.pt_option(2,1)
        self.assertLess(self.answer(),0);self.assert_reply_failed()

    def test_callback_reentry_dispose_poll_and_export_are_refused(self):
        for mode in (4,14,15,16):
            with self.subTest(mode=mode):
                self.setUp();self.pending();self.lib.pt_option(0,mode)
                self.assertEqual(self.lib.pt_begin(),0);self.assertEqual(self.answer(),1)
                self.assertLess(self.lib.pt_stat(4),0);self.assertEqual(self.lib.ps_take(),0)

    def test_fixed_only_reply_uses_declared_option_without_regex(self):
        self.pending();self.assertEqual(self.lib.pt_config(b'# LX06-LOCAL-CHANNEL: fixed|from{from}\n',1,0),0)
        self.assertEqual(self.lib.pt_begin(),0);self.assertEqual(self.answer('fixed'),1)
        self.assertEqual(self.lib.ps_take(),0);self.assertEqual(self.output()[1]['origin'],'示例固定选项')

    def test_disabled_regex_reply_cannot_fill_arbitrary_text(self):
        self.pending();self.assertEqual(self.lib.pt_config(b'# LX06-LOCAL-CHANNEL: fixed|from{from}\n',1,0),0)
        self.assertEqual(self.lib.pt_begin(),0);self.assertLess(self.answer('fromExample'),0);self.assert_reply_failed()

    def test_reply_dispose_before_answer_cancels_original_request(self):
        self.pending();self.assertEqual(self.lib.pt_begin(),0);self.assertEqual(self.lib.pt_dispose(),0)
        self.assert_failed();self.assertEqual(self.stats()[:3],(0,1,1))

    def test_normal_and_sanitized_once_reply_cycles(self):
        for runner in self.reply_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=120,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'reply cycles=60 success/revoke/source/caps/incomplete; one_question=1 FD_stable=1',p.stdout)

    def test_fixture_macro_is_mandatory(self):
        p=subprocess.run([*[v for v in self.command if v!='-DLX06_PARAMETER_REPLY_FIXTURE'],
            '-shared','-fPIC','-o',str(self.work/'must-refuse-reply.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'parameter reply is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
