"""Owner-enumerated unbound official FINAL; one matcher, retained sources."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest

import test_recognition_source_draft as prior
from test_expression_guard_draft import Delivery
from test_expression_window_draft import Result

DRAFT=prior.DRAFT


class RecognitionResult(C.Structure):
    _fields_=[('status',C.c_int),('branch',C.c_int),('match',Result)]


class RecognitionRouter(unittest.TestCase):
    HEADER_STAGE=True
    for _name in ('run_patch','multipart','wire','receive_all','values','attempt','attach',
                  'decode','peer','record_for','bind','send','done','unchanged','hook','put',
                  'source_acquire','source_release','source_send','snapshot_files','assert_free',
                  'effects','run_caller','fixture','poll','take'):
        locals()[_name]=prior.RecognitionSource.__dict__.get(_name,
            prior.prior.ExpressionSource.__dict__[_name])

    @classmethod
    def setUpClass(cls):
        prior.RecognitionSource.setUpClass.__func__(cls)
        for name in ('recognition-router.inc','test-recognition-router.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-router.c"\n')
        cls.command+=['-DLX06_RECOGNITION_ROUTER_FIXTURE']
        cls.router_runners=[]
        for name,flags in (('recognition-router.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('recognition-router-runner',['-DREC_ROUTER_RUNNER']),
            ('recognition-router-sanitized',['-DREC_ROUTER_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.router_runners.append(cls.work/name)
        lib=cls.lib
        lib.rr_prepare.argtypes=[C.c_char_p,C.POINTER(C.c_char_p),C.c_size_t]
        lib.rr_final.argtypes=[C.c_char_p]
        lib.rr_take.argtypes=[C.c_uint64,C.c_uint64]
        lib.rr_result_copy.argtypes=[C.POINTER(RecognitionResult)]
        lib.rr_saved_copy.argtypes=[C.POINTER(Delivery)]
        lib.rr_option.argtypes=[C.c_int,C.c_int]
        lib.rr_stat.argtypes=[C.c_int]
        lib.es_stat.argtypes=[C.c_int]
        lib.es_config.argtypes=[C.c_int]*4
        lib.rw_policy.argtypes=[C.c_int,C.c_int]

    def setUp(self):
        self.lib.rr_reset()
        prior.prior.prior.BoundSource.setUp(self)
        self.script_for('demo.sh','固定,(播放 OR 点播){query}',local='本地{query}')
        self.script_for('other.sh','其它,(呼叫 OR 拨打){query}')

    def tearDown(self):
        self.lib.rr_release()
        prior.prior.prior.BoundSource.tearDown(self)

    def script_for(self,name,words,local='',apps=False):
        # LX06-OFFICIALWAKEUP permits binding; unbound forwarding does NOT
        # require it. Channel-only and multi-App scripts are both valid.
        text=('# LX06-PHONE-APPS: demo,peer\n' if apps else '')
        text+=f'# 小爱通道唤醒词: {words}\n'
        if local:text+=f'# LX06-LOCAL-CHANNEL: {local}\n'
        self.put(self.persistent/name,(text+'exit 2\n').encode())

    def policy(self,obj,name='demo.sh',overlay=None):
        record={'opaque':'fixture_private','fixture_rec':json.dumps(obj,ensure_ascii=False)}
        if overlay is not None:
            record['lx06_ctl_v1']=json.dumps(overlay,ensure_ascii=False)
        self.put(self.store/(name+'.json'),json.dumps(record,ensure_ascii=False).encode())

    def start(self,names=('demo.sh','other.sh'),expected=0):
        values=(C.c_char_p*len(names))(*(n.encode() for n in names))
        self.assertEqual(self.lib.rr_prepare(os.fsencode(self.persistent),values,len(names)),expected)

    def final(self,text,expected=0):
        raw=text.encode() if isinstance(text,str) else text
        self.assertEqual(self.lib.rr_final(raw),expected)
        out=RecognitionResult();self.lib.rr_result_copy(C.byref(out));return out

    def saved(self):
        out=Delivery();self.lib.rr_saved_copy(C.byref(out));return out

    def stats(self):return tuple(self.lib.es_stat(i) for i in range(6))

    def test_channel_only_scripts_without_binding_marker_share_one_matcher(self):
        self.start();o=self.final('拨打 A => B，C！')
        self.assertEqual((o.status,o.branch,o.match.index),(2,1,1))
        self.assertEqual(self.lib.rr_take(3,4),0);d=self.saved()
        self.assertEqual((d.script,d.source,d.text,d.match.index,d.line,d.legacy),
            (b'other.sh',b'official','拨打 A => B，C！'.encode(),1,1,0))
        self.assertEqual(d.match.vars[0].value,'A => B，C'.encode())
        self.assertEqual(self.stats(),(0,0,0,1,2,1))

    def test_multi_app_entry_uses_script_wide_projection_without_first_app(self):
        self.script_for('demo.sh','固定,(播放 OR 点播){query}',apps=True)
        self.start();self.assertEqual(self.final('点播示例').status,2)
        self.assertEqual(self.lib.rr_take(3,4),0);self.assertEqual(self.saved().script,b'demo.sh')

    def test_fixed_across_scripts_precedes_template_in_both_orders(self):
        self.script_for('other.sh','播放示例')
        for names in [('demo.sh','other.sh'),('other.sh','demo.sh')]:
            self.lib.rr_reset();self.start(names);o=self.final('播放示例')
            self.assertEqual((o.status,o.match.kind),(2,1));self.assertEqual(self.lib.rr_take(3,4),0)
            self.assertEqual(self.saved().script,b'other.sh');self.assertEqual(self.stats()[-1],1)

    def test_cross_script_duplicate_fixed_is_terminal_ambiguous(self):
        self.script_for('other.sh','固定')
        self.start();o=self.final('固定')
        self.assertEqual((o.status,o.match.kind,o.branch),(3,5,-1))
        self.assertLess(self.lib.rr_take(3,4),0);self.assertEqual(self.stats()[-1],1)

    def test_cross_script_equal_template_is_terminal_reject(self):
        self.script_for('other.sh','播放{query}')
        self.start();o=self.final('播放示例')
        self.assertEqual((o.status,o.match.kind),(3,3));self.assertLess(self.lib.rr_take(3,4),0)

    def test_longer_template_wins_across_scripts(self):
        self.script_for('other.sh','播放歌曲{query}')
        self.start();self.assertEqual(self.final('播放歌曲示例').status,2)
        self.assertEqual(self.lib.rr_take(3,4),0);self.assertEqual(self.saved().script,b'other.sh')
        self.assertEqual(self.saved().match.vars[0].value,'示例'.encode())

    def test_disabled_official_words_cannot_poison_other_script(self):
        self.script_for('other.sh','固定')
        self.policy({'channels':{'official':{'mode':'off'}}},'other.sh')
        self.start();self.assertEqual(self.final('固定').status,2)
        self.assertEqual(self.lib.rr_take(3,4),0);self.assertEqual(self.saved().script,b'demo.sh')

    def test_local_words_never_enter_unbound_official_scope(self):
        self.start();self.assertEqual(self.final('本地示例').status,1)
        self.assertLess(self.lib.rr_take(3,4),0);self.assertEqual(self.stats()[3],0)

    def test_per_script_fixed_filter_keeps_original_index_and_branch(self):
        self.policy({'recognition':{'fixed_enabled':False}})
        self.start();o=self.final('点播 A B，C！')
        self.assertEqual((o.match.index,o.branch),(1,1));self.assertEqual(self.lib.rr_take(3,4),0)
        self.assertEqual(self.saved().match.index,1)

    def test_regex_disabled_does_not_erase_saved_words_or_enable_local(self):
        # All enabled entries must retain a real path, including local. The
        # template-only local fixture is intentionally invalid for only-fixed.
        self.script_for('demo.sh','固定,(播放 OR 点播){query}',local='本地固定|本地{query}')
        self.policy({'recognition':{'regex_enabled':False}})
        before=(self.store/'demo.sh.json').read_bytes()
        self.start();self.assertEqual(self.final('播放示例').status,1)
        self.assertLess(self.lib.rr_take(3,4),0)
        self.assertEqual((self.store/'demo.sh.json').read_bytes(),before)

    def test_ctl_overlay_and_policy_use_same_retained_record(self):
        self.policy({'recognition':{'fixed_enabled':False}},overlay={
            '小爱通道唤醒词':'新固定,(切换 OR 换成){query}'})
        self.start();o=self.final('换成 A => B，C！')
        self.assertEqual((o.status,o.branch,o.match.index),(2,1,1))
        self.assertEqual(self.lib.rr_take(3,4),0)
        self.assertEqual(self.saved().match.vars[0].value,'A => B，C'.encode())

    def test_all_off_and_empty_candidate_set_do_not_match_or_dispatch(self):
        for name in ('demo.sh','other.sh'):self.policy({'channels':{'official':{'mode':'off'}}},name)
        self.start();self.assertEqual(self.final('固定').status,1)
        self.assertEqual(self.stats()[-1],0);self.assertLess(self.lib.rr_take(3,4),0)
        self.lib.rr_reset();self.start(())
        self.assertEqual(self.final('固定').status,1);self.assertEqual(self.stats()[-1],0)

    def test_model_without_regex_words_reports_pending_without_fake_hit(self):
        self.script_for('demo.sh','')
        self.policy({'recognition':{'fixed_enabled':False,'regex_enabled':False},
            'model_understanding':{'enabled':True},'channels':{
                'official':{'mode':'model','connection_id':'example'}}})
        self.start(('demo.sh',));self.assertEqual(self.final('示例请求').status,4)
        self.assertEqual(self.stats()[-1],0);self.assertLess(self.lib.rr_take(3,4),0)

    def test_deterministic_hit_stops_before_other_model_pending(self):
        self.policy({'model_understanding':{'enabled':True},'channels':{
            'official':{'mode':'model','connection_id':'example'}}},'other.sh')
        self.start();self.assertEqual(self.final('固定').status,2)
        self.assertEqual(self.lib.rr_take(3,4),0);self.assertEqual(self.saved().script,b'demo.sh')

    def test_incomplete_or_conflict_never_falls_through_to_model(self):
        self.policy({'model_understanding':{'enabled':True},'channels':{
            'official':{'mode':'model','connection_id':'example'}}},'other.sh')
        self.start();o=self.final('播放');self.assertEqual((o.status,o.match.kind),(3,4))
        self.assertLess(self.lib.rr_take(3,4),0)
        self.lib.rr_reset();self.script_for('other.sh','固定')
        self.start();self.assertEqual(self.final('固定').status,3)

    def test_model_mode_does_not_fall_back_to_its_regex_words(self):
        self.policy({'model_understanding':{'enabled':True},'channels':{
            'official':{'mode':'model','connection_id':'example'}}})
        self.start();self.assertEqual(self.final('点播示例').status,4)
        self.assertLess(self.lib.rr_take(3,4),0)

    def test_model_chain_revoked_before_final_is_terminal(self):
        self.policy({'model_understanding':{'enabled':True},'channels':{
            'official':{'mode':'model','connection_id':'example'}}})
        self.start();self.lib.rr_option(1,0);o=self.final('固定',-1)
        self.assertEqual(o.status,0);self.assertEqual(self.stats()[-1],0)
        self.assertLess(self.lib.rr_take(3,4),0)

    def test_model_callback_cancellation_or_source_mutation_prevents_match(self):
        for cancel in (False,True):
            self.lib.rr_reset();self.policy({'model_understanding':{'enabled':True}})
            self.start()
            if cancel:self.lib.rr_option(4,1)
            else:self.lib.es_config(0,2,0,0);self.lib.rw_policy(1,1)
            self.final('固定',-1);self.assertEqual(self.stats()[-1],0)
            self.assertLess(self.lib.rr_take(3,4),0)

    def test_changed_nonselected_script_still_revokes_snapshot(self):
        self.start();self.final('固定')
        with (self.persistent/'other.sh').open('ab') as fd:fd.write(b'# changed\n')
        self.assertLess(self.lib.rr_take(3,4),0);self.assertEqual(self.stats()[3],0)

    def test_same_bytes_new_inode_cannot_deliver_late_hit(self):
        self.start();self.final('固定');p=self.persistent/'demo.sh';data=p.read_bytes()
        p.rename(p.with_suffix('.old'));self.put(p,data)
        self.assertLess(self.lib.rr_take(3,4),0);self.assertEqual(self.stats()[3],0)

    def test_setting_record_created_after_capture_revokes_absent_record(self):
        self.start();self.final('固定');self.put(self.store/'other.sh.json',b'{}')
        self.assertLess(self.lib.rr_take(3,4),0)

    def test_unbound_registry_gate_revocation_blocks_final_and_take(self):
        self.start();self.lib.rr_option(0,0);self.final('固定',-1)
        self.assertLess(self.lib.rr_take(3,4),0)
        self.lib.rr_reset();self.start();self.final('固定');self.lib.rr_option(0,0)
        self.assertLess(self.lib.rr_take(3,4),0);self.lib.rr_option(0,1)
        self.assertLess(self.lib.rr_take(3,4),0)

    def test_later_owner_callback_cannot_modify_earlier_source(self):
        self.start();self.lib.rr_option(5,1);self.final('固定',-1)
        self.assertEqual(self.stats()[-1],0);self.assertLess(self.lib.rr_take(3,4),0)

    def test_original_settings_lock_retained_until_explicit_release(self):
        self.start();self.final('固定');self.assertEqual(self.lib.rr_take(3,4),0)
        with (self.store/'.lock').open('rb') as fd:
            with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.lib.rr_release();self.lib.rr_release()
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_one_final_and_one_sink_even_on_reentry(self):
        self.start();self.lib.rr_option(3,1);self.final('固定')
        self.assertLess(self.lib.rr_stat(3),0);self.final('其它',-1)
        self.lib.rr_option(3,2);self.assertEqual(self.lib.rr_take(3,4),0)
        self.assertLess(self.lib.rr_stat(3),0);self.assertLess(self.lib.rr_take(3,4),0)
        self.assertEqual(self.stats()[3],1);self.assertEqual(self.stats()[-1],1)

    def test_sink_error_is_consumed_and_not_automatically_retried(self):
        self.start();self.final('固定');self.lib.es_config(0,0,0,-7)
        self.assertEqual(self.lib.rr_take(3,4),-7);self.assertLess(self.lib.rr_take(3,4),0)
        self.assertEqual(self.stats()[3],1)

    def test_wrong_owner_epoch_does_not_consume_current_delivery(self):
        self.start();self.final('固定')
        self.assertLess(self.lib.rr_take(9,4),0);self.assertLess(self.lib.rr_take(3,9),0)
        self.assertEqual(self.lib.rr_take(3,4),0)

    def test_invalid_text_errors_and_empty_final_miss_never_dispatch(self):
        for text in (b'\xff',b'x'*513,None):
            self.lib.rr_reset();self.start()
            self.assertLess(self.lib.rr_final(text),0);self.assertLess(self.lib.rr_take(3,4),0)
            self.assertEqual(self.stats()[3],0)
        self.lib.rr_reset();self.start();self.assertEqual(self.final(b'').status,1)
        self.assertLess(self.lib.rr_take(3,4),0);self.assertEqual(self.stats()[3],0)

    def test_unusable_local_policy_is_not_hidden_by_official_projection(self):
        self.policy({'recognition':{'regex_enabled':False}})
        self.start(expected=-1)
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_duplicate_invalid_missing_scripts_or_invalid_policy_refuse_open(self):
        for names in (('demo.sh','demo.sh'),('../demo.sh',),('missing.sh',),('demo.sh','missing.sh')):
            self.start(names,-1);self.assertEqual(self.stats()[:4],(0,0,0,0))
        self.policy({'recognition':{'fixed_enabled':False,'regex_enabled':False}},'other.sh')
        self.start(expected=-1)
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_overfull_script_list_refuses_without_truncation(self):
        self.start(tuple(f'script{i}.sh' for i in range(65)),-1)
        self.assertEqual(self.stats()[4],0)

    def test_ordered_script_ids_are_copied_before_owner_callbacks(self):
        self.lib.rr_option(7,1);self.start();self.final('其它')
        self.assertEqual(self.lib.rr_take(3,4),0);self.assertEqual(self.saved().script,b'other.sh')

    def test_full_64_script_snapshot_keeps_last_target(self):
        names=tuple(f'script{i}.sh' for i in range(64))
        for i,name in enumerate(names):self.script_for(name,f'word{i}')
        self.start(names);self.assertEqual(self.final('word63').status,2)
        self.assertEqual(self.lib.rr_take(3,4),0);self.assertEqual(self.saved().script,b'script63.sh')
        self.assertEqual(self.stats()[-1],1)

    def test_denied_reviewer_and_cancelled_event_never_enter_sink(self):
        self.lib.es_config(0,0,-1,0);self.start(expected=-1)
        self.lib.rr_reset();self.start();self.lib.rr_option(6,1);self.final('固定',-1)
        self.assertLess(self.lib.rr_take(3,4),0);self.assertEqual(self.stats()[-1],0)

    def test_aggregate_capacity_is_atomic_even_when_early_exact_matches(self):
        # Each record fits 8192B and original per-channel 1024-candidate bound;
        # the aggregate exceeds that bound. Do not accept the early exact hit.
        for k in range(2):
            self.script_for(('demo.sh','other.sh')[k],','.join(f'w{k}_{i}' for i in range(600)))
        self.start();o=self.final('w0_0',-2)
        self.assertEqual(o.status,0);self.assertEqual(self.stats()[-1],0)
        self.assertLess(self.lib.rr_take(3,4),0)

    def test_full_aggregate_last_index_is_original_script_index(self):
        for k in range(2):
            self.script_for(('demo.sh','other.sh')[k],','.join(f'w{k}_{i}' for i in range(512)))
        self.start();o=self.final('w1_511')
        self.assertEqual((o.status,o.match.index,o.match.kind),(2,511,1))
        self.assertEqual(self.lib.rr_take(3,4),0);d=self.saved()
        self.assertEqual((d.script,d.match.index,d.line),(b'other.sh',511,511))
        self.assertEqual(self.stats()[-1],1)

    def test_new_allocation_failures_keep_output_and_release_lock(self):
        self.lib.rr_option(2,1);self.start(expected=-1)
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.lib.rr_reset();self.start();self.lib.rr_option(2,1)
        self.final('固定',-2);self.assertEqual(self.stats()[-1],0)
        self.assertLess(self.lib.rr_take(3,4),0)

    def test_normal_and_sanitized_cycles(self):
        for runner in self.router_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=120,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'official finals=60 sink=60 revoke=60 fd_stable=1 no_ASR=1',p.stdout)

    def test_fixture_macro_required(self):
        p=subprocess.run([*[v for v in self.command if v!='-DLX06_RECOGNITION_ROUTER_FIXTURE'],
            '-shared','-fPIC','-o',str(self.work/'must-refuse-router.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'recognition router is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
