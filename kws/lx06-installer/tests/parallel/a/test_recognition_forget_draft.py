"""Whole-record forget audits retained default/peer recognition under one lock."""
import ctypes as C
import fcntl
import importlib.util
import json
import os
import subprocess
import unittest

import test_recognition_selection_draft as prior
import recognition_forget_draft as api
from recognition_transaction_draft import Resolve, Ready
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionForget(unittest.TestCase):
    build = prior.RecognitionSelection.__dict__['build']
    run_patch = prior.RecognitionSelection.__dict__['run_patch']
    for _method in ('peer', 'policy', 'audit', 'meta_write'):
        locals()[_method] = getattr(prior.RecognitionSelection, _method)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionSelection.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('forget_extract', DRAFT/'extract-helper-forget.py')
        cls.extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.helper_source = prior.prior.prior.ROOT/'kws/lx06-installer/runtime/model-adapter/script-settings.c'
        cls.forget_pins = cls.extractor.extract(cls.helper_source,cls.work/'recognition-forget.generated.h')
        with cls.wrapper.open('a') as out:
            out.write('#include "ctl-writer.inc"\n#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-forget.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-forget.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_FORGET_FIXTURE']
        cls.flags += ['-Wl,--wrap=unlinkat']
        cls.sources += [str(DRAFT/'test-recognition-forget-io.c')]
        cls.build('recognition-forget.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.library = cls.work/'recognition-forget.so';cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int]*3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p,C.c_int]
        cls.forget_runners=[]
        for name,flags in [('forget-runner',[]),('forget-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_FORGET_RUNNER',*flags]);cls.forget_runners.append(cls.work/name)

    def setUp(self):
        self.lib.rf_io_fault(0)
        prior.RecognitionSelection.setUp(self)

    def new_session(self):
        session = api.ForgettableRecognitionTransaction(self.library,self.persistent,self.uploads,
            self.metadata,'target.sh',field='fixture_rec',app=None,
            resolve=Resolve(('ro_resolve',self.lib)),ready=Ready(('ro_ready',self.lib)))
        self.addCleanup(session.close);return session

    def forget(self, audit=None, gate=None):
        return self.session.forget_record(audit or self.audit,gate=gate or (lambda: True))

    def reload(self):
        self.session.load()

    def test_forget_removes_whole_record_preserves_scripts_metadata_and_peer(self):
        self.policy(name='target.sh',policy={'channels':{'local':{'mode':'off'}}},opaque='fixture_private')
        peer = self.peer(self.persistent)
        record = self.policy(name='peer.sh',policy={})
        self.meta_write(b'peer.sh|1\ntarget.sh|2\n')
        before = [(p.read_bytes(),p.stat().st_ino) for p in (self.script,peer,record,self.meta)]
        self.reload();out = self.forget()
        self.assertEqual(out['rc'],0)
        self.assertEqual(out['receipt'],dict(helper_result=0,unlinked=1,sync_failed=0))
        self.assertFalse(self.record.exists())
        self.assertEqual([(p.read_bytes(),p.stat().st_ino) for p in (self.script,peer,record,self.meta)],before)
        self.assertEqual(self.audits,1)
        self.assertEqual(self.lib.rec_test_calls(),0)
        self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))

    def test_missing_record_success_does_not_create_empty_record(self):
        out = self.forget();self.assertEqual(out['rc'],0)
        self.assertEqual(out['receipt']['unlinked'],0)
        self.assertFalse(self.record.exists())

    def test_old_loaded_record_cannot_delete_new_saved_values(self):
        self.policy(name='target.sh',policy={})
        before = self.record.read_bytes(),self.record.stat().st_ino
        out=self.forget();self.assertEqual(out['rc'],-2);self.assertIsNone(out['receipt'])
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
        self.assertEqual(self.audits,0)

    def test_candidate_uses_restored_defaults_instead_of_deleted_overrides(self):
        self.policy(name='target.sh',policy={'channels':{'local':{'mode':'off'}}},
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':''}))
        self.reload()
        observed=[]
        def reject(candidate):
            observed.append(candidate)
            return False
        before=self.record.read_bytes();out=self.forget(reject)
        self.assertLess(out['rc'],0);self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(len(observed),1)
        self.assertEqual(observed[0]['channel']['local'],'播放{query}')
        self.assertEqual(observed[0]['overridden'],[])

    def test_invalid_last_peer_app_blocks_delete_without_rewriting_peer(self):
        self.peer(self.persistent,raw=(b'# LX06-PHONE-APPS: first,last\n'
            b'# LX06-FIRST-CTL: pause => pause\n# LX06-LAST-CTL: play{query} => play q={query}\nexit 2\n'))
        p=self.policy(policy={'recognition':{'regex_enabled':False}})
        self.policy(name='target.sh',policy={});self.reload()
        before=[p.read_bytes(),self.record.read_bytes()]
        self.assertLess(self.forget()['rc'],0);self.assertEqual(self.audits,0)
        self.assertEqual([p.read_bytes(),self.record.read_bytes()],before)

    def test_selected_peer_shadows_invalid_upload_and_metadata_ghost(self):
        self.peer(self.uploads,raw=b'bad\xff\n');self.peer(self.persistent)
        self.meta_write(b'ghost.sh|1\npeer.sh|2\ntarget.sh|3\n')
        self.assertEqual(self.forget()['rc'],0)

    def test_declared_peer_beyond_prefix_is_audited(self):
        self.peer(self.persistent,raw=b'# padding\n'*1000+
            b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n')
        self.policy(policy={'recognition':{'regex_enabled':False}})
        self.assertLess(self.forget()['rc'],0);self.assertEqual(self.audits,0)

    def test_changed_target_selection_requires_new_session(self):
        self.peer(self.persistent,'target.sh')
        self.assertLess(self.forget()['rc'],0);self.assertFalse(self.record.exists())

    def test_same_original_lock_is_held_and_nested_writers_refuse(self):
        def review(candidate):
            with (self.store/'.lock').open('rb') as lock:
                with self.assertRaises(BlockingIOError): fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(Invalid): self.forget()
            nested=self.new_session()
            with self.assertRaises(Invalid):nested.load()
            return True
        self.assertEqual(self.forget(review)['rc'],0)

    def test_callback_mutation_of_peer_record_metadata_or_target_refuses(self):
        for which in ('peer','record','metadata','target'):
            with self.subTest(which=which):
                self.setUp();p=self.peer(self.persistent);r=self.policy()
                self.policy(name='target.sh',policy={});self.reload();before=self.record.read_bytes()
                def review(candidate):
                    if which=='peer':p.write_bytes(p.read_bytes()+b'# changed\n')
                    elif which=='record':r.write_text('{"opaque":"changed"}')
                    elif which=='metadata':self.meta_write(b'peer.sh|1\n')
                    else:self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                    return True
                self.assertLess(self.forget(review)['rc'],0)
                self.assertEqual(self.record.read_bytes(),before)

    def test_gate_revocation_after_audit_preserves_record(self):
        self.policy(name='target.sh',policy={});self.reload();allowed=True
        def review(candidate):
            nonlocal allowed
            allowed=False;return True
        self.assertLess(self.forget(review,lambda:allowed)['rc'],0)
        self.assertTrue(self.record.exists())

    def test_fsync_uncertainty_keeps_helper_success_and_invalidates_old_editor(self):
        self.policy(name='target.sh',policy={});self.reload();self.lib.wo_fault(2)
        try:
            out=self.forget();self.assertEqual(out['rc'],1)
            self.assertEqual(out['receipt'],dict(helper_result=0,unlinked=1,sync_failed=1))
            self.assertFalse(self.record.exists())
            self.assertLess(self.forget()['rc'],0)
            self.assertLess(self.session.edit_recognition({},self.audit)['rc'],0)
        finally:self.lib.wo_fault(0)
        self.reload();self.assertEqual(self.forget()['rc'],0)

    def test_confirmed_forget_also_invalidates_same_session_until_reload(self):
        self.assertEqual(self.forget()['rc'],0)
        self.assertLess(self.forget()['rc'],0)
        self.reload();self.assertEqual(self.forget()['rc'],0)

    def test_all_new_observed_allocations_fail_before_delete_and_are_wiped(self):
        self.policy(name='target.sh',policy={});self.reload();before=self.record.read_bytes()
        self.lib.ro_fault(0)
        self.assertEqual(self.forget()['rc'],0)
        count=self.lib.ro_memory(0);self.assertGreater(count,5)
        for at in range(1,count+1):
            self.record.write_bytes(before);self.record.chmod(0o600);self.reload()
            self.lib.ro_fault(at)
            self.assertLess(self.forget()['rc'],0)
            self.assertEqual(self.record.read_bytes(),before)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.lib.ro_fault(0)
        self.assertEqual(self.forget()['rc'],0)

    def test_extractor_rejects_helper_drift_and_nonprivate_output(self):
        source=self.work/'changed-helper.c';source.write_bytes(self.helper_source.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.extractor.extract(source,self.work/'bad.generated.h')
        with self.assertRaises(ValueError):self.extractor.extract(self.helper_source,self.helper_source)

    def test_native_normal_and_sanitizer_fault_lifecycle(self):
        for binary in self.forget_runners:
            result=subprocess.run([str(binary),str(self.work)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'},timeout=90)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('20 native forget cycles',result.stdout)
            print(binary.name+': '+result.stdout.strip())

    def test_complete_record_8192_is_deleted_and_8193_refused(self):
        for size in (8192,8193):
            self.setUp()
            raw=b'{"opaque":"'+b'x'*(size-len(b'{"opaque":""}'))+b'"}'
            self.assertEqual(len(raw),size);self.record.write_bytes(raw);self.record.chmod(0o600)
            if size==8192:
                self.reload();self.assertEqual(self.forget()['rc'],0)
                self.assertFalse(self.record.exists())
            else:
                self.assertLess(self.forget()['rc'],0)
                self.assertEqual(self.record.read_bytes(),raw)

    def test_replaced_settings_root_cannot_delete_equal_record(self):
        self.policy(name='target.sh',policy={});self.reload()
        moved=self.work/'forget-old-store'
        self.store.rename(moved);self.store.mkdir(mode=0o700)
        try:
            self.record.write_bytes((moved/self.record.name).read_bytes());self.record.chmod(0o600)
            self.assertLess(self.forget()['rc'],0)
            self.assertTrue(self.record.exists());self.assertTrue((moved/self.record.name).exists())
        finally:
            for p in self.store.iterdir():p.unlink()
            self.store.rmdir();moved.rename(self.store)

    def test_actual_unlink_refusal_preserves_record_and_loaded_editor(self):
        self.policy(name='target.sh',policy={});self.reload();before=self.record.read_bytes()
        self.lib.rf_io_fault(1)
        try:
            out=self.forget();self.assertLess(out['rc'],0);self.assertIsNone(out['receipt'])
            self.assertEqual(self.record.read_bytes(),before)
        finally:self.lib.rf_io_fault(0)
        self.assertEqual(self.forget()['rc'],0)  # explicit new action, never automatic

    def test_final_guard_rejection_with_stale_enoent_is_not_missing_record_success(self):
        self.policy(name='target.sh',policy={});self.reload();before=self.record.read_bytes()
        after=False;calls=0
        def audit(candidate):
            nonlocal after
            after=True;return True
        def gate():
            nonlocal calls
            if after:
                calls+=1
                if calls==2:
                    self.lib.rf_stale_errno();return False
            return True
        out=self.forget(audit,gate)
        self.assertEqual(calls,2);self.assertLess(out['rc'],0);self.assertIsNone(out['receipt'])
        self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(self.forget()['rc'],0)

    def test_native_entry_requires_fixture_guard(self):
        source=self.work/'forbidden-forget.c'
        source.write_text('#include "'+str(DRAFT/'recognition-forget.inc')+'"\n')
        result=subprocess.run(['gcc','-fsyntax-only',str(source)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('recognition forget is fixture-only',result.stderr)


if __name__=='__main__':unittest.main()
