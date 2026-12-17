"""Original multi-step uninstall reviews surviving saved recognition each lock."""
import ctypes as C
import errno
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest

import test_recognition_catalog_draft as prior
import test_web_uninstall_draft as old
import test_web_writer_draft as writers
import selection_catalog_draft as selector

DRAFT = prior.DRAFT


class RecognitionUninstall(unittest.TestCase):
    build = prior.RecognitionCatalog.__dict__['build']
    run_patch = prior.RecognitionCatalog.__dict__['run_patch']
    for _method in ('seed', 'configure', 'callbacks', 'begin', 'attempt', 'run_owner', 'response',
                    'state', 'assert_released'):
        locals()[_method] = getattr(old.WebUninstall, _method)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionCatalog.setUpClass.__func__(cls)
        cls.hcls = SimpleNamespace(store=cls.store)
        cls.uploads, cls.persistent, cls.metadata = [cls.work/n for n in ('uploads','persistent','metadata')]
        cls.logs, cls.oldlogs, cls.backup = [cls.work/n for n in ('logs','oldlogs','backup')]
        cls.webd = prior.prior.ROOT/'kws/lx06-installer/hooks/webd/webd.c'
        cls.writer_pins = writers.extractor.extract(cls.webd,cls.work/'web-writers.generated.h',
            cls.uploads,cls.persistent,cls.metadata,uninstall_paths=True,uninstall_report=True)
        selector.write_appmeta_adapter(cls.webd,cls.work/'selection-appmeta.generated.h')
        spec = importlib.util.spec_from_file_location('recognition_uninstall_extract',DRAFT/'extract-web-uninstall.py')
        cls.extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.uninstall_pins = cls.extractor.extract(cls.webd,cls.work/'web-uninstall.generated.h',
            cls.logs,cls.oldlogs,cls.backup,uninstall_paths=True,uninstall_report=True,recognition=True)
        with cls.wrapper.open('a') as out:
            out.write('#define app_name_safe rec_selection_app_name_safe\n'
                '#define appmeta_count rec_selection_meta_count\n#define appmeta_get rec_selection_meta_get\n'
                '#include "ctl-selection.inc"\n#undef app_name_safe\n#undef appmeta_count\n#undef appmeta_get\n'
                '#include "recognition-selection.inc"\n#include "ctl-writer.inc"\n#include "ctl-bootstrap.inc"\n'
                '#include "web-writers.generated.h"\n#include "ctl-web-writer.inc"\n#include "ctl-request.h"\n'
                '#include "test-web-uninstall-hooks.c"\n#include "ctl-web-uninstall.inc"\n'
                '#define calloc ro_calloc\n#define free ro_free\n#include "recognition-uninstall.inc"\n'
                '#undef calloc\n#undef free\n#define WEB_UNINSTALL_NO_MAIN\n#include "test-web-uninstall.c"\n'
                '#include "test-recognition-uninstall.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_SELECTION_FIXTURE','-DLX06_RECOGNITION_UNINSTALL_FIXTURE',
            '-DLX06_UNINSTALL_PATHS_FIXTURE','-DLX06_UNINSTALL_REPORT_FIXTURE','-I'+str(cls.work),
            '-I'+str(prior.prior.ROOT/'kws/lx06-installer/hooks/robust'),'-Wl,--wrap=unlinkat']
        cls.sources[-1] = str(DRAFT/'test-recognition-uninstall-io.c')
        cls.sources.append(str(DRAFT/'ctl-request.c'))
        cls.build('recognition-uninstall.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.uninstall_library=cls.work/'recognition-uninstall.so'
        cls.runners=[]
        # Each executable starts with fresh private management roots.
        for name,flags in [('uninstall-rec-runner',[]),('uninstall-rec-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_UNINSTALL_RUNNER',*flags]);cls.runners.append(cls.work/name)

    def setUp(self):
        old.WebUninstall.setUp(self)
        self.lib.ru_run.argtypes=self.lib.uninst_run.argtypes;self.lib.ru_run.restype=C.c_int
        self.lib.uninst_run=self.lib.ru_run
        self.lib.rr_config.argtypes=[C.c_int]*3;self.lib.rr_config(1,0,0)
        self.lib.ro_fault(0);self.lib.wo_fault(0);self.lib.ru_unlink_fault(0);self.lib.ru_model_cancel(0)
        for record in self.store.glob('*.json'):
            if record!=self.record:record.unlink()

    def peer(self,root=None,name='peer.sh',raw=None):
        p=(root or self.persistent)/name
        p.write_bytes(raw if raw is not None else
            '# LX06-LOCAL-CHANNEL: 播放{query}\n# 小爱通道唤醒词: 暂停\nexit 2\n'.encode())
        p.chmod(0o755);return p

    def policy(self,name='peer.sh',policy=None,raw=None):
        p=self.store/(name+'.json')
        p.write_bytes(raw if raw is not None else json.dumps({'fixture_rec':json.dumps(policy or {})}).encode())
        p.chmod(0o600);return p

    def test_complete_uninstall_keeps_peer_bytes_inode_and_record(self):
        p=self.peer();r=self.policy();before=[(f.read_bytes(),f.stat().st_ino) for f in (p,r)]
        self.assertEqual(self.run_owner(),(0,1,0));self.assertEqual(self.state(),(False,False,False,False))
        self.assertEqual([(f.read_bytes(),f.stat().st_ino) for f in (p,r)],before)
        self.assertEqual(len(self.reviews),6);self.assertTrue(self.response()['ok']);self.assert_released()
        self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2),self.lib.ru_live()),(0,0,0))

    def test_invalid_surviving_last_app_refuses_before_first_file_delete(self):
        self.peer(raw=('# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n'
            '# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n').encode())
        self.policy(policy={'recognition':{'regex_enabled':False}})
        before=self.record.read_bytes();self.assertEqual(self.run_owner(),(0,0,0))
        self.assertEqual(self.state(),(True,True,True,True));self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(self.reviews,[]);self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_invalid_target_policy_can_be_uninstalled_without_restoring_defaults(self):
        self.peer(name=self.name,raw=b'# malformed declaration \xff\nexit 2\n')
        self.policy(name=self.name,policy={'recognition':{'fixed_enabled':False,'regex_enabled':False}})
        self.assertEqual(self.run_owner(),(0,1,0));self.assertEqual(self.state(),(False,False,False,False))

    def test_persistent_wins_bad_shadow_is_not_reparsed(self):
        self.peer(self.uploads,raw=b'# broken \xff\n');self.peer()
        self.assertEqual(self.run_owner(),(0,1,0));self.assertTrue(self.response()['ok'])

    def test_bad_selected_peer_and_late_declaration_are_not_prefix_accepted(self):
        for raw in (b'# bad \xff\n',b'# padding\n'*1000+
                '# LX06-PHONE-APPS: last\n# LX06-LAST-CTL: 播放{query} => play value={query}\n'.encode()):
            with self.subTest(late=len(raw)>8192):
                self.seed();self.peer(raw=raw);self.policy(policy={'recognition':{'regex_enabled':False}})
                self.assertEqual(self.run_owner(),(0,0,0));self.assertEqual(self.state(),(True,True,True,True))
                self.assertEqual(self.lib.uninst_status(),503)

    def test_fresh_review_after_both_scripts_gone_still_checks_full_peers(self):
        p=self.peer();r=self.policy();calls=0
        def review(scope):
            nonlocal calls
            calls+=1
            if calls==3:r.write_bytes(b'{"fixture_rec":"{\\"recognition\\":{\\"fixed_enabled\\":false,\\"regex_enabled\\":false}}"}')
            return 0
        self.assertEqual(self.run_owner(review=review),(0,0,0))
        self.assertEqual(self.state(),(False,False,True,True));self.assertEqual(self.lib.uninst_status(),503)
        self.assertTrue(p.exists());self.assert_released()

    def test_peer_body_record_or_metadata_mutation_during_review_refuses(self):
        for what in ('body','record','metadata','target_record','target_body'):
            with self.subTest(what=what):
                self.seed();p=self.peer();r=self.policy();before=self.record.read_bytes()
                def review(scope):
                    if what=='body':p.write_bytes(p.read_bytes()+b'# change\n')
                    elif what=='record':r.write_bytes(b'{"opaque":"changed"}')
                    elif what=='metadata':self.meta.write_text('peer.sh|1\n')
                    elif what=='target_record':self.record.write_text('{"model":"changed"}')
                    else:(self.persistent/self.name).write_text('# changed\n')
                    return 0
                self.assertEqual(self.run_owner(review=review),(0,0,0));self.assertTrue((self.uploads/self.name).exists())
                self.assertTrue((self.persistent/self.name).exists());self.assertEqual(self.lib.uninst_status(),503)
                if what!='target_record':self.assertEqual(self.record.read_bytes(),before)
                self.assert_released()

    def test_absent_and_explicit_empty_peer_record_do_not_compare_equal(self):
        for initially_present in (False,True):
            with self.subTest(initially_present=initially_present):
                self.seed();self.peer();r=self.store/'peer.sh.json';r.unlink(missing_ok=True)
                if initially_present:self.policy(raw=b'{}')
                def review(scope):
                    if initially_present:r.unlink()
                    else:r.write_bytes(b'{}');r.chmod(0o600)
                    return 0
                self.assertEqual(self.run_owner(review=review),(0,0,0));self.assertTrue(self.record.exists())
                self.assertEqual(self.lib.uninst_status(),503)

    def test_full_8192_record_deleted_8193_refused(self):
        for size in (8192,8193):
            with self.subTest(size=size):
                self.seed();raw=b'{"opaque":"'+b'x'*(size-13)+b'"}'
                self.assertEqual(len(raw),size);self.record.write_bytes(raw)
                self.assertEqual(self.run_owner(),(0,int(size==8192),0))
                self.assertEqual(self.record.exists(),size==8193)

    def test_fsync_uncertainty_and_cancel_after_delete_are_partial_not_retry(self):
        seen=[]
        def event(stage):
            if stage>=1000 and not self.record.exists() and not seen:
                seen.append(stage);self.lib.uninst_cancel()
        self.assertEqual(self.run_owner(event=event),(0,1,0))
        self.assertTrue(seen);self.assertEqual(self.state(),(False,False,False,True))
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()
        self.assertEqual(self.run_owner(),(0,1,0));self.assertFalse('uninstall.sh|' in self.meta.read_text())

    def test_all_observed_new_allocation_faults_release_before_next_step(self):
        self.peer();self.lib.ro_fault(0);self.assertEqual(self.run_owner(),(0,1,0))
        count=self.lib.ro_memory(0);self.assertGreater(count,12)
        for at in range(1,count+1):
            self.seed();self.peer();self.lib.ro_fault(at)
            rc,removed,sync=self.run_owner();self.assertEqual((rc,sync),(0,0))
            self.assertIn(removed,(0,1));self.assertEqual(self.record.exists(),not bool(removed))
            self.assertEqual(self.lib.uninst_status(),503)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2),self.lib.ru_live()),(0,0,0))
            self.assert_released()
        self.lib.ro_fault(0)

    def test_final_record_mutation_and_final_review_refusal_keep_current_record(self):
        for mutate in (False,True):
            with self.subTest(mutate=mutate):
                self.seed();before=self.record.read_bytes();calls=0
                def review(scope):
                    nonlocal calls
                    calls+=1
                    if calls==6:
                        if mutate:self.record.write_bytes(b'{"model":"changed late"}');return 0
                        return -1
                    return 0
                self.assertEqual(self.run_owner(review=review),(0,0,0))
                self.assertEqual(self.state(),(False,False,True,True));self.assertEqual(self.lib.uninst_status(),503)
                self.assertEqual(self.record.read_bytes(),b'{"model":"changed late"}' if mutate else before)
                self.assert_released()

    def test_peer_record_replaced_after_settings_unlink_blocks_metadata_publish(self):
        self.peer();r=self.policy();changed=False
        def event(stage):
            nonlocal changed
            if stage>=1000 and not self.record.exists() and not changed:
                changed=True;r.write_bytes(b'{"opaque":"new peer value"}')
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(changed)
        self.assertEqual(self.state(),(False,False,False,True));self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.lib.ru_trace(4),1);self.assertEqual(self.lib.ru_trace(5),0);self.assert_released()

    def test_peer_change_after_metadata_temp_fsync_blocks_original_rename(self):
        self.peer();r=self.policy();changed=False
        def event(stage):
            nonlocal changed
            if stage>=1000 and list(self.metadata.glob('.webd-*')) and not changed:
                changed=True;r.write_bytes(b'{"opaque":"new peer value"}')
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(changed)
        self.assertEqual(self.state(),(False,False,False,True));self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.lib.ru_trace(5),0);self.assertFalse(list(self.metadata.glob('.webd-*')))

    def test_settings_sync_failure_keeps_original_success_with_separate_uncertainty(self):
        stages=[]
        def observe(stage):
            if stage>=1000 and not self.record.exists() and not stages:stages.append(stage-1000)
        self.assertEqual(self.run_owner(event=observe),(0,1,0));self.assertTrue(stages)
        self.seed();self.configure(fault=stages[0])
        self.assertEqual(self.run_owner(),(0,1,1));self.assertEqual(self.lib.uninst_status(),200)
        self.assertEqual(self.state(),(False,False,False,False));self.assertTrue(self.lib.ru_trace(2))
        self.assertTrue(self.lib.ru_trace(3));self.assert_released()

    def test_actual_settings_unlink_failure_keeps_record_and_metadata_after_script_removal(self):
        before=self.record.read_bytes();self.lib.ru_unlink_fault(errno.EACCES)
        self.assertEqual(self.run_owner(),(0,0,0));self.assertEqual(self.state(),(False,False,True,True))
        self.assertEqual(self.record.read_bytes(),before);self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.lib.ru_trace(4),0);self.assert_released()

    def test_target_record_created_by_final_fsync_is_not_silently_forgotten_again(self):
        made=False
        def event(stage):
            nonlocal made
            if stage>=1000 and not self.record.exists() and not made:
                made=True;self.record.write_bytes(b'{"model":"external replacement"}');self.record.chmod(0o600)
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(made)
        self.assertEqual(self.state(),(False,False,True,True));self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.record.read_bytes(),b'{"model":"external replacement"}')

    def test_source_directory_replacement_in_review_refuses_before_delete(self):
        moved=self.work/'moved-persistent'
        def review(scope):
            self.persistent.rename(moved);self.persistent.mkdir(mode=0o755);return 0
        try:
            self.assertEqual(self.run_owner(review=review),(0,0,0))
            self.assertTrue((self.uploads/self.name).exists());self.assertTrue((moved/self.name).exists())
            self.assertTrue(self.record.exists());self.assertEqual(self.lib.uninst_status(),503)
        finally:
            self.persistent.rmdir();moved.rename(self.persistent)

    def test_snapshot_capacity_includes_selected_target_and_rejects_without_truncation(self):
        unit=1024*1024
        raw=b'# fixture\n';target=self.persistent/self.name
        target.write_bytes(raw+b' '*(unit-len(raw)))
        header='# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n'.encode()
        self.peer(raw=header+b' '*(unit-len(header)))
        self.assertEqual(self.run_owner(),(0,1,0));self.assertTrue(self.response()['ok'])
        self.seed();target.write_bytes(raw+b' '*(unit-len(raw)))
        self.peer(raw=header+b' '*(unit-len(header)));self.peer(name='over.sh',raw=b'#')
        self.assertEqual(self.run_owner(),(0,0,0));self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_32_unique_names_include_target_ghost_metadata_does_not_expand_budget(self):
        for i in range(31):self.peer(name=f'p{i:02}.sh')
        self.meta.write_text('ghost.sh|1\n'+self.meta.read_text())
        self.assertEqual(self.run_owner(),(0,1,0));self.assertTrue(self.response()['ok'])
        self.seed()
        for i in range(32):self.peer(name=f'p{i:02}.sh')
        self.assertEqual(self.run_owner(),(0,0,0));self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.lib.uninst_status(),503)

    def test_cancel_in_review_is_observed_before_first_delete(self):
        def review(scope):self.lib.uninst_cancel();return 0
        self.assertEqual(self.run_owner(review=review),(0,0,0));self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_old_unconfigured_entry_cannot_bypass_new_audit_in_opt_in_build(self):
        self.callbacks();self.begin();removed=C.c_int(777);sync=C.c_int(888)
        original=C.CDLL(str(self.uninstall_library)).uninst_run
        original.argtypes=self.lib.ru_run.argtypes
        self.assertEqual(original(self.name.encode(),self.review_callback,C.byref(removed),C.byref(sync)),0)
        self.assertEqual((removed.value,sync.value),(0,0));self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_reentrant_request_is_refused_without_retiring_outer_request(self):
        nested=[]
        def review(scope):
            nested.append(self.attempt());self.assertTrue(self.lib.uninst_active());return 0
        self.assertEqual(self.run_owner(review=review),(0,1,0));self.assertEqual(len(nested),6)
        for rc,removed,sync in nested:
            self.assertEqual(rc,3);self.assertEqual((removed,sync),(777,888))  # original CTL_REQUEST_CONTROL
        self.assert_released()

    def test_model_readiness_revocation_in_review_refuses_before_delete(self):
        self.peer();self.policy(policy={'model_understanding':{'enabled':True},
            'channels':{'local':{'mode':'model','connection_id':'example'}}})
        def review(scope):self.lib.rr_config(0,0,0);return 0
        self.assertEqual(self.run_owner(review=review),(0,0,0));self.assertEqual(len(self.reviews),1)
        self.assertEqual(self.state(),(True,True,True,True));self.assertEqual(self.lib.uninst_status(),503)
        self.assert_released()

    def test_cancellation_during_model_callback_after_review_refuses_before_syscall(self):
        self.peer();self.policy(policy={'model_understanding':{'enabled':True},
            'channels':{'local':{'mode':'model','connection_id':'example'}}})
        def review(scope):self.lib.ru_model_cancel(1);return 0
        self.assertEqual(self.run_owner(review=review),(0,0,0));self.assertEqual(len(self.reviews),1)
        self.assertEqual(self.state(),(True,True,True,True));self.assertEqual(self.lib.uninst_status(),503)
        self.assert_released()

    def test_build_without_opt_in_macro_refuses(self):
        flags=[f for f in self.flags if f!='-DLX06_RECOGNITION_UNINSTALL_FIXTURE']
        result=subprocess.run([*flags,'-shared','-fPIC',*self.sources,'-o',str(self.work/'must-not-build.so')],
            capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('recognition uninstall is fixture-only',result.stderr)

    def test_native_ordinary_and_sanitized_complete_boundary_matrices(self):
        # Runner requires absent management roots; these are only class-owned
        # private TMP children, not device or repository paths.
        import shutil
        for runner in self.runners:
            for root in (self.uploads,self.persistent,self.metadata,self.logs,self.oldlogs,self.backup):
                shutil.rmtree(root)
            result=subprocess.run([str(runner)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('20 retained recognition uninstall cycles',result.stdout)
            print(runner.name+': '+result.stdout.strip(),flush=True)


if __name__=='__main__':unittest.main()
