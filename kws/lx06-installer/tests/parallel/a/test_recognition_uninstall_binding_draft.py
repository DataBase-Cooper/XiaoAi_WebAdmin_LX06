"""Same original uninstall plus conditional binding writer, private TMP only."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import test_recognition_uninstall_draft as prior

DRAFT = prior.DRAFT


class RecognitionUninstallBinding(unittest.TestCase):
    build = prior.RecognitionUninstall.__dict__['build']
    run_patch = prior.RecognitionUninstall.__dict__['run_patch']
    for _method in ('seed', 'configure', 'callbacks', 'begin', 'attempt', 'run_owner',
                    'response', 'state', 'peer', 'policy'):
        locals()[_method] = getattr(prior.RecognitionUninstall, _method)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionUninstall.setUpClass.__func__(cls)
        cls.official = cls.webd.parents[1]/'xiaoai/official-bind.h'
        spec = importlib.util.spec_from_file_location('ub_extract', DRAFT/'extract-recognition-unbind.py')
        cls.binding_extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.binding_extractor)
        cls.binding_pins = cls.binding_extractor.extract(cls.webd, cls.official, cls.work/'ub-original.generated.h', owned_temp=True)
        cls.reader_pins = cls.binding_extractor.readers.extract(cls.webd, cls.official, cls.work/'ub-readers.generated.h')
        generated = cls.work/'web-uninstall.generated.h';generated.unlink()  # this class's private TMP
        cls.uninstall_pins = cls.extractor.extract(cls.webd, generated, cls.logs, cls.oldlogs, cls.backup,
            uninstall_paths=True, uninstall_report=True, recognition=True, recognition_binding=True)
        raw = cls.wrapper.read_text()
        raw = raw.replace('#include "test-web-uninstall-hooks.c"',
            '#define __wrap_fsync ub_prior_fsync\n#include "test-web-uninstall-hooks.c"\n#undef __wrap_fsync')
        raw = raw.replace('#include "ctl-web-uninstall.inc"',
            '#include "ub-readers.generated.h"\n#define app_regular ub_original_regular\n'
            '#define app_open_file ub_original_open_file\n#include "ub-original.generated.h"\n'
            '#undef app_regular\n#undef app_open_file\n#define LX06_STATBUF struct stat\n#define LX06_FSTAT fstat\n'
            '#define LX06_WEB_DECLARATION_CATALOG_FIXTURE\n#include "ctl-wake-review.inc"\n'
            '#undef LX06_WEB_DECLARATION_CATALOG_FIXTURE\n'
            '#include "ctl-web-uninstall.inc"')
        cls.wrapper = cls.work/'uninstall-binding.c'
        cls.wrapper.write_text(raw+'\n#include "test-recognition-uninstall-binding.c"\n')
        cls.sources[1] = str(cls.wrapper)
        cls.flags += ['-DLX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE', '-DLX06_WAKE_REVIEW_FIXTURE',
            '-DLX06_RECOGNITION_UNBIND_FIXTURE', '-Wl,--wrap=rename']
        cls.build('uninstall-binding.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.uninstall_library = cls.work/'uninstall-binding.so'
        cls.joint_runners=[];cls.runner_outputs=[]
        for name, flags in [('uninstall-binding-runner', []), ('uninstall-binding-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DUNINSTALL_BINDING_RUNNER', *flags]);cls.joint_runners.append(cls.work/name)
        if os.environ.get('LX06_UNINSTALL_BINDING_REPORT'):
            def report():
                names=('uninstall-binding.c','ub-original.generated.h','ub-readers.generated.h',
                       'web-uninstall.generated.h','uninstall-binding.so',*[p.name for p in cls.joint_runners])
                Path(os.environ['LX06_UNINSTALL_BINDING_REPORT']).write_text(json.dumps(dict(
                    original_binding_sha256=cls.binding_pins,reader_sha256=cls.reader_pins,
                    original_uninstall_sha256=cls.uninstall_pins,
                    private_build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    executed_runners=cls.runner_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionUninstall.setUp(self)
        tmp=tempfile.TemporaryDirectory(prefix='binding-',dir=self.work);self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name);self.wake=self.base/'wake';self.locks=self.base/'locks'
        self.wake.mkdir(mode=0o700);self.locks.mkdir(mode=0o700)
        self.lock=self.locks/'lx06-ww-mutate.lock';self.lock.write_bytes(b'');self.lock.chmod(0o600)
        self.binding=self.wake/'official_bind';self.binding.write_bytes(b'uninstall.sh\n');self.binding.chmod(0o600)
        self.lib.ub_config.argtypes=[C.c_char_p,C.c_int];self.lib.ub_value.argtypes=[C.c_int]
        self.lib.ub_run.argtypes=[*self.lib.ru_run.argtypes,C.c_char_p];self.lib.ub_run.restype=C.c_int
        self.lib.ub_config(os.fsencode(self.wake),0)

    def attempt(self,name=None):
        removed,sync=C.c_int(777),C.c_int(888)
        rc=self.lib.ub_run((name or self.name).encode(),self.review_callback,C.byref(removed),C.byref(sync),os.fsencode(self.locks))
        if self.errors:raise self.errors[0]
        return rc,removed.value,sync.value

    def receipt(self):return [self.lib.ub_value(i) for i in range(7)]

    def assert_released(self):
        prior.RecognitionUninstall.assert_released(self)
        self.assertEqual((self.lib.ub_value(10),self.lib.ru_live(),self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0,0,0))
        with self.lock.open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_complete_clears_only_target_under_both_original_locks(self):
        self.peer();peer=self.policy();before=peer.read_bytes(),peer.stat().st_ino
        protected=[self.wake/'wakeword.conf',self.wake/'official_xiaoai']
        for p,raw in zip(protected,('word=测试词语|threshold=0.18|enabled=1\n'.encode(),b'0\n')):p.write_bytes(raw)
        preserved=[(p.read_bytes(),p.stat().st_ino) for p in protected]
        def review(scope):
            with self.lock.open('rb') as fd:
                with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            return 0
        self.assertEqual(self.run_owner(review=review),(0,1,0));self.assertEqual(self.state(),(False,False,False,False))
        self.assertEqual(self.receipt(),[6,1,1,1,0,0,0]);self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(self.binding.stat().st_mode&0o777,0o600)
        self.assertEqual((peer.read_bytes(),peer.stat().st_ino),before)
        self.assertEqual([(p.read_bytes(),p.stat().st_ino) for p in protected],preserved)
        self.assertNotIn(11,self.events);self.assertNotIn(12,self.events)
        self.assertEqual(self.lib.rec_test_calls(),0);self.assert_released()

    def test_other_empty_and_absent_binding_are_never_created_or_replaced(self):
        for raw in (b'peer.sh\n',b'',None):
            with self.subTest(raw=raw):
                self.seed()
                if raw is None:self.binding.unlink()
                else:self.binding.write_bytes(raw)
                before=None if raw is None else (self.binding.read_bytes(),self.binding.stat().st_ino)
                self.assertEqual(self.run_owner(),(0,1,0));self.assertEqual(self.receipt(),[6,0,0,0,-1,-1,0])
                self.assertEqual(None if not self.binding.exists() else (self.binding.read_bytes(),self.binding.stat().st_ino),before)
                self.assert_released()

    def test_temp_collision_and_binding_write_failures_are_partial_not_success(self):
        for mode in (1,2,3,0):
            with self.subTest(mode=mode):
                self.seed();self.binding.write_bytes(b'uninstall.sh\n');self.lib.ub_config(os.fsencode(self.wake),mode)
                temp=self.wake/'official_bind.tmp'
                if mode==0:temp.write_bytes(b'preserve me')
                self.assertEqual(self.run_owner(),(0,1,0));self.assertEqual(self.lib.uninst_status(),503)
                self.assertEqual(self.state(),(False,False,False,True));self.assertEqual(self.receipt()[1:4],[1,1,int(mode==2)])
                self.assertEqual(self.binding.read_bytes(),b'' if mode==2 else b'uninstall.sh\n')
                if mode==0:self.assertEqual(temp.read_bytes(),b'preserve me');temp.unlink()
                else:self.assertFalse(temp.exists())
                self.assert_released()

    def test_busy_wake_lock_refuses_before_first_script_delete(self):
        before=self.record.read_bytes(),self.binding.read_bytes()
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.run_owner(),(0,0,0))
        self.assertEqual(self.state(),(True,True,True,True));self.assertEqual((self.record.read_bytes(),self.binding.read_bytes()),before)
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_binding_change_in_any_managed_review_is_not_adopted(self):
        for at in range(1,7):
            with self.subTest(at=at):
                self.seed();self.binding.write_bytes(b'uninstall.sh\n');calls=0
                def review(scope):
                    nonlocal calls
                    calls+=1
                    if calls==at:self.binding.write_bytes(b'peer.sh\n')
                    return 0
                self.assertEqual(self.run_owner(review=review),(0,0,0));self.assertEqual(calls,at)
                self.assertEqual(self.binding.read_bytes(),b'peer.sh\n');self.assertTrue(self.record.exists())
                self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_binding_changes_between_steps_are_freshly_observed_and_peer_is_preserved(self):
        def event(stage):
            if stage==8:self.binding.write_bytes(b'peer.sh\n')
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(self.receipt()[1:4],[0,0,0])
        self.assertEqual(self.binding.read_bytes(),b'peer.sh\n');self.assert_released()

    def test_settings_fsync_uncertainty_prevents_second_commit(self):
        seen=[]
        def event(stage):
            if stage>=1000 and stage<2000 and not self.record.exists() and not seen:seen.append(stage-1000)
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(seen)
        self.seed();self.binding.write_bytes(b'uninstall.sh\n');self.configure(fault=seen[0])
        self.assertEqual(self.run_owner(),(0,1,1));self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.receipt()[1:4],[1,0,0]);self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
        self.assertTrue('uninstall.sh|' in self.meta.read_text());self.assert_released()

    def test_cancel_after_binding_rename_keeps_commit_and_sync_but_not_meta_publication(self):
        def event(stage):
            if stage==2001:self.lib.uninst_cancel()
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.receipt(),[6,1,1,1,0,0,0]);self.assertEqual(self.binding.read_bytes(),b'')
        self.assertTrue('uninstall.sh|' in self.meta.read_text());self.assert_released()

    def test_cancel_during_binding_temp_fsync_prevents_rename(self):
        def event(stage):
            if 1000<=stage<2000 and (self.wake/'official_bind.tmp').exists():self.lib.uninst_cancel()
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.receipt()[1:4],[1,1,0]);self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
        self.assertFalse((self.wake/'official_bind.tmp').exists());self.assert_released()

    def test_unsafe_binding_and_lock_nodes_fail_without_opening_or_deleting_them(self):
        for kind in ('symlink','fifo','oversized','lock_symlink'):
            with self.subTest(kind=kind):
                self.seed();self.binding.unlink(missing_ok=True);self.lock.unlink(missing_ok=True)
                self.lock.write_bytes(b'');self.lock.chmod(0o600)
                if kind=='symlink':self.binding.symlink_to(self.record)
                elif kind=='fifo':os.mkfifo(self.binding)
                elif kind=='oversized':self.binding.write_bytes(b'x'*80)
                else:
                    self.binding.write_bytes(b'uninstall.sh\n');self.lock.unlink();self.lock.symlink_to(self.record)
                before=self.record.read_bytes()
                self.assertEqual(self.run_owner(),(0,0,0));self.assertEqual(self.record.read_bytes(),before)
                self.assertEqual(self.state(),(True,True,True,True));self.assertEqual(self.lib.uninst_status(),503)
                if kind=='lock_symlink':self.lock.unlink();self.lock.write_bytes(b'');self.lock.chmod(0o600)
                self.assert_released()

    def test_explicit_new_request_observes_partial_state_without_replaying_old_request(self):
        self.lib.ub_config(os.fsencode(self.wake),3)
        self.assertEqual(self.run_owner(),(0,1,0));self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
        # Used request cannot repeat the mutation, and output sentinels survive.
        previous=self.receipt();self.assertEqual(self.attempt(),(4,777,888));self.assertEqual(self.receipt(),previous)
        self.lib.ub_config(os.fsencode(self.wake),0)
        self.assertEqual(self.run_owner(),(0,1,0));self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(self.lib.uninst_status(),200);self.assert_released()

    def test_native_ordinary_and_sanitized_joint_boundaries(self):
        for runner in self.joint_runners:
            for root in (self.uploads,self.persistent,self.metadata,self.logs,self.oldlogs,self.backup):
                shutil.rmtree(root)  # class-owned TMP roots only
            result=subprocess.run([str(runner)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(result.stderr,'')
            self.assertIn('20 joint uninstall cycles; 80 commit/failure cases',result.stdout)
            self.runner_outputs.append(dict(name=runner.name,stdout=result.stdout.strip(),stderr_empty=True))
            print(runner.name+': '+result.stdout.strip(),flush=True)

    def test_gate_cannot_replace_or_rewrite_owned_temp_before_rename(self):
        self.lib.ub_enable_gate_events.argtypes=[C.c_int]
        for replace in (False,True):
            with self.subTest(replace=replace):
                self.seed();self.binding.write_bytes(b'uninstall.sh\n');changed=[]
                self.lib.ub_config(os.fsencode(self.wake),0);self.lib.ub_enable_gate_events(1)
                def event(stage):
                    if stage==2002 and not changed:
                        changed.append(True);temp=self.wake/'official_bind.tmp'
                        if replace:temp.unlink()
                        temp.write_bytes(b'peer.sh\n')
                self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(changed)
                self.assertEqual(self.lib.uninst_status(),503);self.assertEqual(self.receipt()[1:4],[1,1,0])
                self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n');self.assert_released()
                temp=self.wake/'official_bind.tmp'
                if replace:self.assertEqual(temp.read_bytes(),b'peer.sh\n');temp.unlink()
                else:self.assertFalse(temp.exists())

    def test_postrename_replacement_is_not_adopted_as_our_empty_binding(self):
        changed=[]
        def event(stage):
            if stage==2001 and not changed:
                changed.append(True);self.binding.unlink();self.binding.write_bytes(b'peer.sh\n')
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(changed)
        self.assertEqual(self.lib.uninst_status(),503);self.assertEqual(self.receipt()[1:4],[1,1,1])
        self.assertEqual(self.binding.read_bytes(),b'peer.sh\n');self.assertTrue('uninstall.sh|' in self.meta.read_text())
        self.assert_released()

    def test_no_binding_commit_when_settings_unlink_fails(self):
        self.lib.ru_unlink_fault(5)
        self.assertEqual(self.run_owner(),(0,0,0));self.assertTrue(self.record.exists())
        self.assertEqual(self.receipt()[1:4],[1,0,0]);self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_nested_owner_refuses_without_touching_outer_receipt_or_request(self):
        nested=[]
        def review(scope):
            old=self.receipt();nested.append(self.attempt());self.assertEqual(self.receipt(),old)
            return 0
        self.assertEqual(self.run_owner(review=review),(0,1,0));self.assertEqual(nested,[(3,777,888)]*6)
        self.assertEqual(self.receipt(),[6,1,1,1,0,0,0]);self.assert_released()

    def test_binding_fixture_macro_is_required(self):
        flags=[f for f in self.flags if f!='-DLX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE']
        result=subprocess.run([*flags,'-shared','-fPIC',*self.sources,'-o',str(self.work/'must-not-build.so')],
                              capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)

    test_full_8192_record_deleted_8193_refused = prior.RecognitionUninstall.test_full_8192_record_deleted_8193_refused
    test_model_readiness_revocation_in_review_refuses_before_delete = prior.RecognitionUninstall.test_model_readiness_revocation_in_review_refuses_before_delete
    test_cancellation_during_model_callback_after_review_refuses_before_syscall = prior.RecognitionUninstall.test_cancellation_during_model_callback_after_review_refuses_before_syscall

    def test_invalid_last_peer_refuses_before_deletion_or_binding_write(self):
        self.peer();self.policy(policy={'recognition':{'fixed_enabled':False,'regex_enabled':False}})
        before=self.binding.read_bytes(),self.binding.stat().st_ino
        self.assertEqual(self.run_owner(),(0,0,0));self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.lib.uninst_status(),503);self.assertEqual(self.receipt()[2:4],[0,0])
        self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),before);self.assert_released()


if __name__=='__main__':unittest.main()
