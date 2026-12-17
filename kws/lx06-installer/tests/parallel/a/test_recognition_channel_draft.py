"""Same retained record and independent bound official/local text entries."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest

import test_recognition_source_draft as prior
from test_expression_source_draft import Delivery
from test_expression_window_draft import Outcome

DRAFT=prior.DRAFT


class RecognitionChannel(unittest.TestCase):
    HEADER_STAGE=True
    # Reuse fixture setup/helpers, without inheriting CTL-specific assertions.
    for _name in ('run_patch','multipart','wire','receive_all','values','attempt','attach',
                  'decode','peer','record_for','bind','send','done','unchanged','hook','put',
                  'source_acquire','source_release','source_send','snapshot_files','assert_free',
                  'effects','run_caller','fixture','poll','take'):
        locals()[_name]=prior.RecognitionSource.__dict__.get(_name,
            prior.prior.ExpressionSource.__dict__[_name])

    @classmethod
    def setUpClass(cls):
        prior.RecognitionSource.setUpClass.__func__(cls)
        for name in ('recognition-channel.h','recognition-channel-adapter.inc',
                     'recognition-channel-source.inc','test-recognition-channel.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.run_patch(DRAFT/'rev12-recognition-channel.patch')
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-channel.c"\n')
        cls.command+=['-DLX06_RECOGNITION_CHANNEL_FIXTURE']
        cls.channel_runners=[]
        for name,flags in (('recognition-channel.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('recognition-channel-runner',['-DREC_CHANNEL_RUNNER']),
            ('recognition-channel-sanitized',['-DREC_CHANNEL_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.channel_runners.append(cls.work/name)
        lib=cls.lib
        lib.ce_prepare.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p]
        lib.ce_poll.argtypes=[C.c_char_p,C.c_uint64,C.POINTER(Outcome)]
        lib.ce_prompt.argtypes=[C.c_int,C.c_uint64,C.c_uint64]
        lib.ce_take.argtypes=[C.c_uint64,C.c_uint64]
        lib.ce_option.argtypes=[C.c_int,C.c_int]
        lib.ce_stat.argtypes=[C.c_int]
        lib.ce_saved_copy.argtypes=[C.POINTER(Delivery)]
        lib.es_stat.argtypes=[C.c_int]
        lib.es_config.argtypes=[C.c_int]*4
        lib.rw_policy.argtypes=[C.c_int,C.c_int]

    def setUp(self):
        self.lib.ce_reset()
        prior.prior.prior.BoundSource.setUp(self)
        self.header=('# LX06-PHONE-APPS: demo\n# LX06-OFFICIALWAKEUP: on\n'
            '# LX06-LOCALWAKEUP: on\n'
            '# 小爱通道唤醒词: 官方固定,(官方 OR 官用){query}\n'
            '# LX06-LOCAL-CHANNEL: 本地固定|(本地 OR 本用){query}\n').encode()
        self.put(self.script,self.header+b'exit 2\n')

    def tearDown(self):
        self.lib.ce_release()
        prior.prior.prior.BoundSource.tearDown(self)

    def policy(self,obj):
        self.put(self.record,json.dumps({'opaque':'fixture_private',
            'fixture_rec':json.dumps(obj,ensure_ascii=False)},ensure_ascii=False).encode())

    def start(self,source='local',expected=0):
        self.assertEqual(self.lib.ce_prepare(os.fsencode(self.persistent),b'demo',source.encode()),expected)

    def final(self,text=None,now=10):
        out=Outcome();rc=self.lib.ce_poll(text.encode() if text is not None else None,now,C.byref(out))
        return rc,out

    def stats(self):return tuple(self.lib.es_stat(i) for i in range(6))

    def saved(self):
        d=Delivery();self.lib.ce_saved_copy(C.byref(d));return d

    def test_independent_channel_candidates_and_original_branch_values(self):
        for source,text in [('official','官用 A => B，C！'),('local','本用 A => B，C！')]:
            self.lib.ce_reset();self.start(source);o=self.final(text)[1]
            self.assertEqual((o.status,o.match.index,o.branch),(1,1,1))
            self.assertEqual(self.lib.ce_take(3,4),0);d=self.saved()
            self.assertEqual((d.source,d.script,d.text),(source.encode(),b'demo.sh',text.encode()))
            self.assertEqual(d.match.vars[0].value,'A => B，C'.encode())
            self.assertEqual(self.stats()[-1],1)

    def test_bound_official_does_not_borrow_local_candidates(self):
        self.start('official');self.assertEqual(self.final('本地示例')[1].status,4)
        self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[3],0)

    def test_official_off_does_not_affect_local_entry(self):
        self.policy({'channels':{'official':{'mode':'off'}}})
        self.start('official',expected=-1)
        self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[-1],0)
        self.assertEqual(self.stats()[:3],(0,0,0))
        self.lib.ce_reset();self.start();self.assertEqual(self.final('本地固定')[1].status,1)
        self.assertEqual(self.lib.ce_take(3,4),0)

    def test_local_archived_listen_off_becomes_direct_without_disabling_official(self):
        self.policy({'channels':{'local':{'mode':'off','wake_dispatch':'listen'}}})
        for source in ('local','official'):
            self.lib.ce_reset();self.start(source)
            self.assertEqual(self.stats()[:3],(0,0,0))
            self.assertEqual(self.lib.ce_take(3,4),0)
            self.assertEqual((self.saved().legacy,self.saved().source),(1,source.encode()))
            self.assertEqual(self.stats()[-1],0)

    def test_both_off_allow_local_direct_and_refuse_official_binding(self):
        self.policy({'channels':{'official':{'mode':'off'},
            'local':{'mode':'off','wake_dispatch':'listen'}}})
        self.start();self.assertEqual(self.lib.ce_take(3,4),0)
        self.assertEqual((self.saved().legacy,self.stats()[-1]),(1,0))
        self.lib.ce_reset();self.start('official',expected=-1)
        self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_explicit_direct_off_keeps_legacy_without_second_sentence(self):
        self.policy({'channels':{'local':{'mode':'off','wake_dispatch':'direct'},
            'official':{'mode':'regex'}}})
        for source in ('local','official'):
            self.lib.ce_reset();self.start(source);self.assertEqual(self.stats()[:3],(0,0,0))
            self.assertEqual(self.lib.ce_take(3,4),0);d=self.saved()
            self.assertEqual((d.legacy,d.source,d.text),(1,source.encode(),'唤醒'.encode()))
            self.assertLess(self.lib.ce_take(3,4),0)

    def test_legacy_empty_local_key_is_read_only_direct(self):
        self.put(self.script,self.header.split(b'# LX06-LOCAL-CHANNEL:')[0]+b'exit 2\n')
        for source in ('local','official'):
            self.lib.ce_reset();raw=self.script.read_bytes();self.start(source)
            self.assertEqual(self.lib.ce_take(3,4),0);self.assertEqual(self.saved().legacy,1)
            self.assertEqual(self.stats()[:3],(0,0,0));self.assertFalse(self.record.exists())
            self.assertEqual(self.script.read_bytes(),raw)

    def test_regex_enabled_overrides_saved_direct_shape_to_listen(self):
        self.policy({'channels':{'local':{'mode':'regex','wake_dispatch':'direct'}}})
        self.start();self.assertLess(self.lib.ce_take(3,4),0)
        self.assertEqual(self.final('本地示例')[1].status,1);self.assertEqual(self.lib.ce_take(3,4),0)
        self.assertEqual(self.saved().legacy,0)

    def test_new_mode_without_dispatch_and_empty_regex_are_direct_without_asr(self):
        for local,empty in [({'mode':'off'},False),({'mode':'regex'},True)]:
            self.lib.ce_reset();self.put(self.script,self.header+b'exit 2\n')
            if empty:
                self.put(self.script,self.header.split(b'# LX06-LOCAL-CHANNEL:')[0]+b'exit 2\n')
            self.policy({'channels':{'local':local}})
            before=(self.script.read_bytes(),self.record.read_bytes(),self.record.stat().st_ino)
            self.start();self.assertEqual(self.stats()[:3],(0,0,0))
            self.assertEqual(self.lib.ce_take(3,4),0)
            self.assertEqual((self.saved().legacy,self.saved().text),(1,'唤醒'.encode()))
            self.assertEqual(self.stats()[-1],0)
            self.assertEqual((self.script.read_bytes(),self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_official_off_cannot_bypass_via_either_derived_local_shape(self):
        for mode in ('off','regex'):
            self.lib.ce_reset()
            self.policy({'channels':{'official':{'mode':'off'},'local':{'mode':mode}}})
            self.start('official',expected=-1)
            self.assertEqual(self.stats(),(0,0,0,0,1,0))
            self.assertLess(self.lib.ce_take(3,4),0)

    def test_empty_official_legacy_cannot_be_bound_even_with_marker(self):
        for keep_local in (False,True):
            self.lib.ce_reset()
            header=b'# LX06-PHONE-APPS: demo\n# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n'
            if keep_local:header+='# LX06-LOCAL-CHANNEL: 本地{query}\n'.encode()
            self.put(self.script,header+b'exit 2\n')
            self.start('official',expected=-1);self.assertEqual(self.stats()[:4],(0,0,0,0))
            self.start();self.assertEqual(self.stats()[1],int(keep_local))

    def test_direct_still_checks_source_epoch_and_is_once_only(self):
        self.policy({'channels':{'local':{'mode':'off'}}})
        self.start();self.assertLess(self.lib.ce_take(3,5),0)
        self.assertEqual(self.lib.ce_take(3,4),0);self.assertLess(self.lib.ce_take(3,4),0)
        self.assertEqual(self.stats(),(0,0,0,1,1,0))
        self.lib.ce_reset();self.start()
        self.put(self.record,self.record.read_bytes()+b' ')
        self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_direct_cancel_and_owner_revocation_never_deliver(self):
        for cancel in (True,False):
            self.lib.ce_reset();self.policy({'channels':{'local':{'mode':'off'}}});self.start()
            if cancel:self.lib.ce_option(3,1)
            else:self.lib.es_config(7,3,0,0)
            self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_empty_model_local_has_no_window_or_model_resolution(self):
        self.policy({'channels':{'local':{'mode':'model','connection_id':'　','prompt_override':' '}}})
        self.start();self.assertEqual(self.stats(),(0,0,0,0,1,0))
        self.assertEqual(self.lib.ce_take(3,4),0);self.assertEqual(self.saved().legacy,1)

    def test_listen_miss_never_reenters_direct(self):
        self.start();self.assertEqual(self.final('完全不匹配')[1].status,4)
        self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[:4],(0,1,1,0))

    def test_only_fixed_stops_regex_without_removing_original_indices(self):
        self.policy({'recognition':{'regex_enabled':False}})
        self.start();self.assertEqual(self.final('本地示例')[1].status,4)
        self.lib.ce_reset();self.start();o=self.final('本地固定')[1]
        self.assertEqual((o.status,o.match.index,o.branch),(1,0,-1))
        self.assertEqual(self.lib.ce_take(3,4),0)

    def test_only_regex_keeps_original_index_and_one_match(self):
        self.policy({'recognition':{'fixed_enabled':False}})
        self.start();o=self.final('本用示例')[1]
        self.assertEqual((o.status,o.match.index,o.branch),(1,1,1))
        self.assertEqual(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[-1],1)

    def test_one_reply_retains_selected_scope_policy_and_source(self):
        self.policy({'recognition':{'fixed_enabled':False}})
        self.start('official');self.assertEqual(self.final('官方')[1].pending,1)
        self.assertEqual(self.stats()[:3],(0,1,1))
        self.assertEqual(self.lib.ce_prompt(1,3,4),0)
        o=self.final('官用 A B，C！',21)[1];self.assertEqual((o.status,o.branch),(1,1))
        self.assertEqual(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[:4],(0,2,2,1))
        self.assertEqual(self.saved().source,b'official');self.assertEqual(self.stats()[-1],2)

    def test_reply_cannot_use_other_channel_or_disabled_fixed_path(self):
        # The default fixed phrase also matches the declared regex with
        # query=固定. Use a genuinely disjoint fixed phrase for this boundary.
        self.put(self.script,self.header.replace('官方固定'.encode(),'独立口令'.encode())+b'exit 2\n')
        self.policy({'recognition':{'fixed_enabled':False}})
        for text in ('本地示例','独立口令'):
            self.lib.ce_reset();self.start('official');self.final('官方')
            self.assertEqual(self.lib.ce_prompt(1,3,4),0)
            self.assertEqual(self.final(text,21)[1].status,4);self.assertLess(self.lib.ce_take(3,4),0)

    def test_second_incomplete_never_reasks_again(self):
        self.start();self.assertEqual(self.final('本地')[1].pending,1)
        self.assertEqual(self.lib.ce_prompt(1,3,4),0)
        o=self.final('本用',21)[1];self.assertEqual((o.status,o.pending),(4,0))
        self.assertLess(self.lib.ce_prompt(1,3,4),0);self.assertEqual(self.stats()[:4],(0,2,2,0))

    def test_failed_or_stale_played_ack_cannot_remount(self):
        self.start();self.final('本地')
        self.assertLess(self.lib.ce_prompt(1,3,5),0);self.assertEqual(self.stats()[:3],(0,1,1))
        self.assertLess(self.lib.ce_prompt(0,3,4),0)
        self.assertEqual(self.stats()[:3],(0,1,1));self.assertLess(self.lib.ce_take(3,4),0)

    def test_timeouts_do_not_fall_back_to_direct(self):
        self.start();self.assertEqual(self.final(now=5000)[1].status,2)
        self.assertEqual(self.stats()[:4],(0,1,1,0));self.assertLess(self.lib.ce_take(3,4),0)

    def test_source_changes_before_final_during_callbacks_or_after_hit_revoke(self):
        for event in (1,2,3,4,5,6,7):
            self.lib.ce_reset();self.put(self.script,self.header+b'exit 2\n')
            if event==1:
                self.lib.es_config(event,1,0,0);self.start(expected=-1)
            else:
                self.start();self.lib.es_config(event,1,0,0)
                if event==2:self.assertLess(self.lib.ce_feed(),0)
                else:self.assertEqual(self.final('本地示例')[1].status,6)
                self.assertLess(self.lib.ce_take(3,4),0)
            self.assertEqual(self.stats()[3],0);self.assertEqual(self.stats()[0],0)
        self.lib.ce_reset();self.put(self.script,self.header+b'exit 2\n');self.start()
        self.assertEqual(self.final('本地示例')[1].status,1)
        self.policy({'recognition':{'fixed_enabled':False}})
        self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[-1],1)

    def test_policy_change_during_detached_prompt_cannot_reopen(self):
        self.start();self.final('本地');self.policy({'recognition':{'regex_enabled':False}})
        self.assertLess(self.lib.ce_prompt(1,3,4),0);self.assertEqual(self.stats()[:3],(0,1,1))

    def test_channels_and_recognition_use_one_captured_overlay_record(self):
        record={'opaque':'fixture_private','fixture_rec':json.dumps({
            'recognition':{'fixed_enabled':False}},ensure_ascii=False),
            'lx06_ctl_v1':json.dumps({'LX06-LOCAL-CHANNEL':'用户{query}',
                '小爱通道唤醒词':'官改{query}'},ensure_ascii=False)}
        self.put(self.record,json.dumps(record,ensure_ascii=False).encode())
        before=self.record.read_bytes();inode=self.record.stat().st_ino
        for source,text in [('local','用户 A => B，C！'),('official','官改 A => B，C！')]:
            self.lib.ce_reset();self.start(source);self.assertEqual(self.final(text)[1].status,1)
            self.assertEqual(self.lib.ce_take(3,4),0)
            self.assertEqual(self.saved().match.vars[0].value,'A => B，C'.encode())
            self.assertNotIn(b'fixture_private',bytes(self.saved()))
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(before,inode))

    def test_replaced_record_inode_or_script_inode_stays_revoked_after_restore(self):
        for target in (self.record,self.script):
            self.lib.ce_reset();self.policy({});self.start()
            old=target.with_suffix('.before');target.rename(old)
            self.put(target,old.read_bytes())
            self.assertEqual(self.final('本地示例')[1].status,6)
            target.unlink();old.rename(target)
            self.assertEqual(self.final('本地示例')[1].status,6)
            self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[3],0)

    def test_explicit_cancel_detaches_and_rejects_late_final(self):
        self.start();self.lib.ce_option(3,1)
        self.assertEqual(self.stats()[:3],(0,1,1))
        self.assertEqual(self.final('本地示例')[1].status,6)
        self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[-1],0)

    def test_unknown_app_is_not_inferred_and_invalid_whole_record_unlocks(self):
        self.assertEqual(self.lib.ce_prepare(os.fsencode(self.persistent),b'other',b'local'),-1)
        self.assertEqual(self.stats()[1],0)
        self.put(self.record,b'{"fixture_rec":"{}","fixture_rec":"{}"}')
        self.start(expected=-1);self.assertEqual(self.stats()[1],0)
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_sink_error_is_preserved_and_delivery_is_consumed(self):
        self.start();self.final('本地示例');self.lib.es_config(0,0,0,-17)
        self.assertEqual(self.lib.ce_take(3,4),-17);self.assertLess(self.lib.ce_take(3,4),0)
        self.assertEqual(self.stats()[3],1)

    def test_retained_lock_survives_original_writer_return_and_reader_close(self):
        self.start()
        with (self.store/'.lock').open('rb') as fd:
            with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.final('本地示例');self.assertEqual(self.lib.ce_take(3,4),0)
        self.lib.ce_release()
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_nonzero_window_readers_after_close_cannot_deliver_hit(self):
        self.start();self.lib.ce_option(4,1);o=self.final('本地示例')[1]
        self.assertEqual((o.status,o.match.index,o.branch,o.text),(6,-1,-1,b''))
        self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[3],0)

    def test_only_model_without_regex_has_listen_but_no_fabricated_hit(self):
        self.put(self.script,('# LX06-PHONE-APPS: demo\n# LX06-LOCALWAKEUP: on\n'
            '# LX06-OFFICIALWAKEUP: on\nexit 2\n').encode())
        self.policy({'recognition':{'fixed_enabled':False,'regex_enabled':False},
            'model_understanding':{'enabled':True},'channels':{
                'official':{'mode':'model','connection_id':'example'},
                'local':{'mode':'model','wake_dispatch':'direct','connection_id':'example'}}})
        for source in ('local','official'):
            self.lib.ce_reset();self.start(source);self.assertEqual(self.stats()[0],1)
            self.assertEqual(self.final('示例请求')[1].status,3)
            self.assertEqual(self.lib.ce_stat(0),4);self.assertEqual(self.stats()[-1],0)
            self.assertLess(self.lib.ce_take(3,4),0);self.assertEqual(self.stats()[:4],(0,1,1,0))

    def test_model_scope_fixed_first_no_regex_fallback_on_miss(self):
        self.policy({'model_understanding':{'enabled':True},'channels':{
            'official':{'mode':'model','connection_id':'example'}}})
        self.start('official');self.assertEqual(self.final('官方固定')[1].status,1)
        self.assertEqual(self.lib.ce_take(3,4),0)
        self.lib.ce_reset();self.start('official');self.assertEqual(self.final('官用示例')[1].status,3)
        self.assertEqual(self.lib.ce_stat(0),4);self.assertLess(self.lib.ce_take(3,4),0)

    def test_model_owner_revocation_mutation_or_cancellation_refuses(self):
        self.policy({'model_understanding':{'enabled':True}})
        self.start();self.lib.es_config(0,2,0,0);self.lib.rw_policy(1,1)
        self.assertEqual(self.final('本地示例')[1].status,6);self.assertLess(self.lib.ce_take(3,4),0)
        self.lib.ce_reset();self.policy({'model_understanding':{'enabled':True}})
        self.start();self.lib.ce_option(1,1)
        self.assertEqual(self.final('本地示例')[1].status,6);self.assertEqual(self.stats()[3],0)

    def test_busy_owner_reentry_and_sink_reentry_are_refused(self):
        self.start();self.lib.ce_option(0,1)
        self.assertEqual(self.final('本地示例')[1].status,1);self.assertLess(self.lib.ce_stat(2),0)
        self.lib.ce_option(0,2);self.assertEqual(self.lib.ce_take(3,4),0)
        self.assertLess(self.lib.ce_stat(2),0);self.assertEqual(self.stats()[3],1)
        self.assertLess(self.lib.ce_take(3,4),0)

    def test_polling_terminal_does_not_rearm_consumed_delivery(self):
        self.start();self.final('本地示例');self.assertEqual(self.lib.ce_take(3,4),0)
        for _ in range(3):
            self.assertEqual(self.final('本地固定')[1].status,1);self.assertLess(self.lib.ce_take(3,4),0)
        self.assertEqual(self.stats()[3],1);self.assertEqual(self.stats()[-1],1)

    def test_invalid_policy_marker_or_identity_refuses_before_reader(self):
        self.policy({'recognition':{'fixed_enabled':False,'regex_enabled':False}})
        self.start(expected=-1);self.assertEqual(self.stats()[1],0)
        self.lib.ce_reset();self.policy({})
        self.put(self.script,self.header.replace(b'LX06-LOCALWAKEUP: on',b'LX06-LOCALWAKEUP: off')+b'exit 2\n')
        self.start(expected=-1);self.assertEqual(self.stats()[1],0)
        self.lib.ce_reset();self.start('scheduled',-1);self.assertEqual(self.stats()[1],0)

    def test_new_allocation_failure_releases_original_lock(self):
        self.lib.ce_option(2,1);self.start(expected=-1);self.assertEqual(self.stats()[1],0)
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_normal_and_sanitized_cycles(self):
        for runner in self.channel_runners:
            p=subprocess.run([str(runner)],capture_output=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'},timeout=120)
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'channel cycles=60 sink=60 revoke=60 fd_stable=1',p.stdout)

    def test_new_fixture_macro_is_required(self):
        p=subprocess.run([*[v for v in self.command if v!='-DLX06_RECOGNITION_CHANNEL_FIXTURE'],
            '-shared','-fPIC','-o',str(self.work/'must-refuse-channel.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'recognition channel is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
