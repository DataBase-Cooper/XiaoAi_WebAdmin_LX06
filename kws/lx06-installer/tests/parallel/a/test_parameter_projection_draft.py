"""Same retained record -> full per-B reply projection -> original single WINDOW."""
import ctypes as C
import inspect
import os
import subprocess
import unittest

import test_parameter_reply_draft as prior

DRAFT=prior.DRAFT


class ParameterProjection(unittest.TestCase):
    HEADER_STAGE=True
    for _name,_fn in tuple(prior.ParameterReply.__dict__.items()):
        if (callable(_fn) or isinstance(_fn,(classmethod,staticmethod))) and not _name.startswith('test_') and _name not in ('setUpClass','tearDownClass','setUp','tearDown'):
            locals()[_name]=inspect.getattr_static(prior.ParameterReply,_name)

    @classmethod
    def setUpClass(cls):
        prior.ParameterReply.setUpClass.__func__(cls)
        for name in ('parameter-projection.h','parameter-projection.inc','test-parameter-projection.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-parameter-projection.c"\n')
        cls.command+=['-DLX06_PARAMETER_PROJECTION_FIXTURE']
        old=cls.lib;cls.projection_runners=[]
        for name,flags in (('parameter-projection.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('parameter-projection-runner',['-DPARAMETER_PROJECTION_RUNNER']),
            ('parameter-projection-sanitized',['-DPARAMETER_PROJECTION_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.projection_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        cls.lib.px_rule.argtypes=[C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_char_p]
        cls.lib.px_extra.argtypes=[C.c_char_p]*3

    def setUp(self):
        prior.ParameterReply.setUp(self);self.lib.px_reset()
        self.script_for('demo.sh','固定,(播放 OR 点播){query},(从{from} OR 出发{who}),'
                        '选项甲,从{from}走{channel},改{query}从{from},'
                        '(目的{to} AND 目的{rest}),(选东 OR 选西)')

    def tearDown(self):
        # Reply callbacks borrow the projection; both borrow the request/source.
        self.assertEqual(self.lib.pt_dispose(),0);self.assertEqual(self.lib.px_dispose(),0)
        prior.ParameterReply.tearDown(self)

    def rule(self,index=2,line=2,branch=0,target='from',capture='from',constant=''):
        self.assertEqual(self.lib.px_rule(index,line,branch,target.encode(),capture.encode(),constant.encode()),0)

    def bindings(self):
        self.rule();self.rule(branch=1,capture='who')
        self.rule(3,3,-1,capture='',constant='示例固定选项')

    def begin(self):
        self.assertEqual(self.lib.px_prepare(),0);self.assertEqual(self.lib.px_begin(),0)

    def test_branch_specific_capture_aliases_raw_text_and_original_hit(self):
        for text in ('从 A => B，C！','出发 A => B，C！'):
            with self.subTest(text=text):
                self.setUp();self.pending();self.bindings()
                hit=prior.prior.Delivery();self.lib.ps_hit(C.byref(hit));self.begin()
                self.assertEqual(self.answer(text),1);self.assertEqual(self.lib.ps_take(),0)
                self.assertEqual(self.output()[1],{'value':'A => B，C','origin':'A => B，C'})
                self.assertEqual((hit.match.index,hit.line),(1,1));self.assertEqual(self.stats()[-1],2)

    def test_exact_reply_uses_only_explicit_constant(self):
        self.pending();self.bindings();self.begin();self.assertEqual(self.answer('选项甲'),1)
        self.assertEqual(self.lib.ps_take(),0);self.assertEqual(self.output()[1]['origin'],'示例固定选项')

    def test_regex_literal_branches_keep_separate_explicit_constants(self):
        for text,value in (('选东','示例东'),('选西','示例西')):
            self.setUp();self.pending()
            self.rule(7,7,0,capture='',constant='示例东')
            self.rule(7,7,1,capture='',constant='示例西')
            self.begin();self.assertEqual(self.answer(text),1);self.assertEqual(self.lib.ps_take(),0)
            self.assertEqual(self.output()[1]['origin'],value)

    def test_unbound_matching_original_command_cannot_reroute_reply(self):
        self.pending();self.bindings();self.begin()
        self.assertLess(self.answer('点播新任务'),0);self.assert_reply_failed()
        self.assertEqual(self.stats()[-1],2)

    def test_missing_branch_duplicate_branch_or_wrong_line_refuses_before_prompt(self):
        for mode in range(3):
            with self.subTest(mode=mode):
                self.setUp();self.pending();self.rule(line=99 if mode==2 else 2)
                if mode==1:self.rule()
                self.assertLess(self.lib.px_prepare(),0);self.assert_failed()
                self.assertEqual((self.lib.pt_stat(2),self.stats()[1]),(0,0))

    def test_branch_may_not_borrow_other_branch_capture(self):
        self.pending();self.rule(capture='who');self.rule(branch=1,capture='who')
        self.assertLess(self.lib.px_prepare(),0);self.assert_failed()

    def test_unknown_or_noncompletion_target_refuses(self):
        for target in ('unknown','query'):
            self.setUp();self.pending();self.rule(target=target);self.rule(branch=1,capture='who')
            self.assertLess(self.lib.px_prepare(),0);self.assert_failed()

    def test_duplicate_targets_and_mixed_capture_constant_refuse(self):
        for mixed in (False,True):
            self.setUp();self.pending()
            self.rule(constant='ambiguous' if mixed else '')
            if not mixed:self.assertEqual(self.lib.px_extra(b'from',b'from',b''),0)
            self.rule(branch=1,capture='who');self.assertLess(self.lib.px_prepare(),0);self.assert_failed()

    def test_invalid_branch_or_candidate_refuses(self):
        for index,branch in ((99,0),(2,2),(2,-1),(3,0)):
            self.setUp();self.pending();self.rule(index=index,line=index,branch=branch)
            self.assertLess(self.lib.px_prepare(),0);self.assert_failed()

    def test_multiple_fields_project_once_without_changing_route_or_constant(self):
        self.pending(True);self.rule(4,4,0)
        self.assertEqual(self.lib.px_extra(b'channel',b'channel',b''),0)
        self.begin();self.assertEqual(self.answer('从示例地点走示例通道'),1)
        self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C','origin':'示例地点','transport':'示例通道'})

    def test_declared_correction_updates_field_without_replacing_first_hit(self):
        p=self.plan();p.field[0].completion=1;i=self.add_field(p,'from',required=1)
        self.add_arg(p,'origin',i,required=1);self.stage(p);self.rule(5,5,0)
        self.assertEqual(self.lib.px_extra(b'query',b'query',b''),0)
        self.begin();self.assertEqual(self.answer('改新内容从示例地点'),1)
        self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'新内容','origin':'示例地点'})

    def test_condition_only_capture_may_be_ignored_but_not_invented(self):
        p=self.plan();i=self.add_field(p,'to',required=1);self.add_arg(p,'destination',i,required=1)
        self.stage(p);self.rule(6,6,0,'to','to')
        self.begin();self.assertEqual(self.answer('目的示例地点'),1);self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C','destination':'示例地点'})

    def test_missing_remaining_required_field_ends_without_second_question(self):
        self.pending(True);self.bindings();self.begin();self.assertLess(self.answer('从示例地点'),0)
        self.assert_reply_failed();self.assertEqual(self.lib.pt_stat(2),1)

    def test_rules_snapshot_precedes_owner_callback(self):
        self.pending();self.bindings();self.lib.px_option(0,5);self.begin()
        self.assertEqual(self.answer('选项甲'),1);self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1]['origin'],'示例固定选项')

    def test_resolver_missing_cancel_or_source_change_erases(self):
        for mode in (1,2,3):
            self.setUp();self.pending();self.bindings();self.lib.px_option(0,mode)
            self.assertLess(self.lib.px_prepare(),0);self.assert_failed()

    def test_changed_projection_before_prompt_never_plays_or_opens(self):
        self.pending();self.bindings();self.assertEqual(self.lib.px_prepare(),0)
        self.lib.px_option(0,6);self.assertLess(self.lib.px_begin(),0);self.assert_reply_failed()
        self.assertEqual((self.lib.pt_stat(2),self.stats()[1]),(0,0))

    def test_source_revoked_by_prompt_cannot_open_window(self):
        self.pending();self.bindings();self.assertEqual(self.lib.px_prepare(),0)
        self.lib.pt_option(0,3);self.assertLess(self.lib.px_begin(),0);self.assert_reply_failed()
        self.assertEqual((self.lib.pt_stat(2),self.stats()[1]),(1,0))

    def test_record_must_own_its_exact_cfg(self):
        self.pending();self.bindings();self.lib.px_option(3,0)
        self.assertLess(self.lib.px_prepare(),0);self.assert_failed()

    def test_resolved_scope_or_record_changes_during_reply_refuse(self):
        for mode in (7,8):
            self.setUp();self.pending();self.bindings();self.begin();self.lib.px_option(0,mode)
            self.assertLess(self.answer('从示例地点'),0);self.assert_reply_failed()

    def test_fixed_only_policy_does_not_accept_regex_completion(self):
        self.policy({'recognition':{'fixed_enabled':True,'regex_enabled':False}})
        p=self.plan(False);p.index=p.line=0;p.branch=-1;p.field[0].required=1
        self.stage(p,text='固定');self.rule(3,3,-1,'query','', '示例固定选项')
        self.begin();self.assertLess(self.answer('从示例地点'),0);self.assert_reply_failed()

    def test_fixed_only_explicit_reply_completes_missing_original_fixed_field(self):
        self.policy({'recognition':{'fixed_enabled':True,'regex_enabled':False}})
        p=self.plan(False);p.index=p.line=0;p.branch=-1;p.field[0].required=1
        self.stage(p,text='固定');self.rule(3,3,-1,'query','', '示例固定选项')
        self.begin();self.assertEqual(self.answer('选项甲'),1);self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'示例固定选项'})

    def test_projection_reentry_close_refuses(self):
        self.pending();self.bindings();self.lib.px_option(0,4);self.begin()
        self.assertEqual(self.answer('从示例地点'),1);self.assertLess(self.lib.px_stat(1),0)
        self.assertEqual(self.lib.ps_take(),0)

    def test_own_allocation_failures_erase_without_readers(self):
        for allocation in (1,2,3):
            self.setUp();self.pending();self.bindings();self.lib.px_option(1,allocation)
            self.assertLess(self.lib.px_prepare(),0);self.assert_failed();self.assertEqual(self.stats()[1],0)

    def test_source_change_before_answer_prevents_match_or_export(self):
        self.pending();self.bindings();self.begin();matches=self.stats()[-1]
        self.put(self.persistent/'other.sh',b'# changed\n')
        self.assertLess(self.answer('从示例地点'),0);self.assert_reply_failed()
        self.assertEqual(self.stats()[-1],matches)

    def test_normal_and_sanitized_projection_cycles(self):
        for runner in self.projection_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=120,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'projection cycles=60 raw/fixed/revoke/source/caps/unbound; one_match_per_final=1 FD_stable=1',p.stdout)

    def test_fixture_macro_is_mandatory(self):
        p=subprocess.run([*[v for v in self.command if v!='-DLX06_PARAMETER_PROJECTION_FIXTURE'],
            '-shared','-fPIC','-o',str(self.work/'must-refuse-projection.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'parameter projection is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
