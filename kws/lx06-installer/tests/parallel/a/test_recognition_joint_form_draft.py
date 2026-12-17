"""Actual retained readback/save -> staged form adoption, no automatic repair."""
import ctypes as C
from copy import deepcopy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time
import unittest

import test_recognition_readback_draft as prior
from recognition_joint_service_draft import JointRecognitionTransaction, JointRecognitionFormService
from settings_draft import Invalid


class RecognitionJointForm(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session', 'assert_free'):
        locals()[_name] = prior.RecognitionReadback.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionReadback.setUpClass.__func__(cls)
        cls.joint_outputs = []
        if os.environ.get('LX06_JOINT_FORM_REPORT'):
            def report():
                names = ('recognition-readback.inc', 'recognition-unbind.inc', 'unbind-original.generated.h',
                         'wake-readers.generated.h', cls.wrapper.name, 'recognition-readback.so')
                Path(os.environ['LX06_JOINT_FORM_REPORT']).write_text(json.dumps(dict(
                    extracted_original_sha256=cls.pins, reader_sha256=cls.reader_pins,
                    private_build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    actually_executed_runners=cls.joint_outputs), indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionReadback.setUp(self)
        self.session = JointRecognitionTransaction(self.library, self.persistent, self.uploads,
            self.metadata, 'target.sh', wake=self.wake, locks=self.locks, fixture_only=True)
        self.addCleanup(self.session.close)
        self.service = self.make_service()
        self.loaded = self.service.load()

    def make_service(self, audit=None, gate=None):
        service = JointRecognitionFormService(self.session, audit or self.audit, fixture_only=True, gate=gate)
        self.addCleanup(service.dispose)
        return service

    def request(self, changes=None, restore=None, view=None):
        result = dict(revision=(view or self.loaded)['revision'], changes=changes or {})
        if restore is not None: result['restore'] = restore
        return result

    def visible(self):
        return [(p.read_bytes(), p.stat().st_ino, p.stat().st_mtime_ns) if p.exists() else None
                for p in (self.record, self.binding, self.script)]

    def test_joint_load_does_not_write_and_repeat_load_cannot_replace_editor(self):
        self.assertEqual(self.loaded['effective']['official'], 'regex')
        before = self.visible()
        with self.assertRaises(Invalid): self.service.load()
        self.assertEqual(self.visible(), before)
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_partial_unbind_receipt_and_staged_readback_never_repair_or_revive_old_editor(self):
        self.lib.ru_io_config(os.fsencode(self.wake), 1)
        result = self.service.write_observed(self.request({'official.mode':'off'}))
        self.assertEqual(result, dict(fixture_only=True, rc=2))
        self.lib.ru_io_config(os.fsencode(self.wake), 0)
        before = self.visible(); staged = self.service.readback()
        self.assertEqual(staged['observation'], dict(binding=2, official_mode=0, official_kws_enabled=1, unbind_required=1))
        self.assertEqual(self.visible(), before)
        for v in (self.loaded, staged['view']):
            with self.assertRaises(Invalid): self.service.write_observed(self.request(view=v))
        self.assertEqual(self.visible(), before)
        self.service.adopt_readback(dict(revision=staged['view']['revision']))
        self.assertEqual(self.visible(), before)
        # A distinct explicit edit goes through the original guarded save again.
        result = self.service.write_observed(self.request({'local.mode':'off'}, view=staged['view']))
        self.assertEqual(result['rc'], 0); self.assertEqual(self.binding.read_bytes(), b'')
        self.assertEqual(result['view']['effective']['official'], 'off'); self.assert_free()

    def test_sync_uncertainty_is_not_changed_into_success_by_readback(self):
        self.lib.ru_io_config(os.fsencode(self.wake), 2)
        self.assertEqual(self.service.write_observed(self.request({'official.mode':'off'}))['rc'], 1)
        self.lib.ru_io_config(os.fsencode(self.wake), 0); before = self.visible()
        r = self.service.readback()
        self.assertEqual(r['observation']['binding'], 1); self.assertEqual(self.visible(), before)
        self.assertNotIn('success', r); self.assertNotIn('durability', r)

    def test_replacement_readback_retires_previous_handle_without_dropping_current_revision(self):
        old = self.session.revision.value
        first = self.service.readback(); first_pointer = self.session._pending.value
        second = self.service.readback()
        self.assertNotEqual(first['view']['revision'], second['view']['revision'])
        self.assertTrue(first_pointer); self.assertEqual(self.session.revision.value, old)
        with self.assertRaises(Invalid): self.service.adopt_readback(dict(revision=first['view']['revision']))
        self.service.adopt_readback(dict(revision=second['view']['revision']))
        self.assertFalse(self.session._pending.value)
        with self.assertRaises(Invalid): self.service.adopt_readback(dict(revision=second['view']['revision']))

    def test_failed_readback_invalidates_both_staged_and_old_form_handle(self):
        staged = self.service.readback(); self.binding.write_bytes(b'{broken\x00'); before = self.visible()
        with self.assertRaises(Invalid): self.service.readback()
        self.assertFalse(self.session._pending.value)
        for req in (self.request(), self.request(view=staged['view'])):
            with self.assertRaises(Invalid): self.service.review(req)
        with self.assertRaises(Invalid): self.service.adopt_readback(dict(revision=staged['view']['revision']))
        self.assertEqual(self.visible(), before)

    def test_later_user_edit_after_response_loss_is_observed_without_replay(self):
        self.assertEqual(self.service.write_observed(self.request({'official.mode':'off'}))['rc'], 0)
        self.policy({}, name='target.sh', opaque='other-edit')
        before = self.visible(); r = self.service.readback()
        self.assertEqual(r['view']['effective']['official'], 'regex'); self.assertEqual(self.visible(), before)
        self.assertNotIn('other-edit', json.dumps(r)); self.assertNotIn('target.sh', json.dumps(r))

    def test_adoption_does_not_authorize_stale_source_and_next_save_revalidates(self):
        staged = self.service.readback(); self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
        self.service.adopt_readback(dict(revision=staged['view']['revision']))
        before = self.visible()
        self.assertLess(self.service.write_observed(self.request({'local.mode':'off'}, view=staged['view']))['rc'], 0)
        self.assertEqual(self.visible(), before); self.assert_free()

    def test_native_review_keeps_both_locks_and_cannot_reenter_service(self):
        service = None; calls = []
        def audit(raw):
            for path in (self.lock, self.store/'.lock'):
                with path.open('rb') as fd:
                    with self.assertRaises(BlockingIOError): fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
            for method in (service.readback, lambda:service.review(self.request())):
                with self.assertRaises(Invalid): method()
            calls.append(1); return self.audit(raw)
        service = self.make_service(audit=audit)
        before = self.visible(); r = service.readback()
        self.assertEqual(len(calls), 1); self.assertEqual(self.visible(), before)
        service.adopt_readback(dict(revision=r['view']['revision'])); self.assert_free()

    def test_callback_disposal_refuses_publication_and_releases_candidate(self):
        service = None
        def audit(raw): service.dispose(); return True
        service = self.make_service(audit=audit); before = self.visible()
        with self.assertRaises(Invalid): service.readback()
        self.assertFalse(self.session._pending.value); self.assertEqual(self.visible(), before); self.assert_free()

    def test_restore_request_still_uses_original_composed_native_transaction(self):
        self.policy(dict(channels=dict(local=dict(mode='off'))), name='target.sh', opaque='kept')
        staged = self.service.readback(); self.service.adopt_readback(dict(revision=staged['view']['revision']))
        req = self.request(restore=['local'], view=staged['view'])
        before = self.visible(); self.assertTrue(self.service.review(req)['saveable'])
        self.assertEqual(self.visible(), before)
        result = self.service.write_observed(req)
        self.assertEqual(result['rc'], 0); self.assertEqual(result['view']['effective']['dispatch'], 'listen')
        stored = json.loads(self.record.read_bytes()); self.assertEqual(stored['opaque'], 'kept')
        self.assertNotIn('local', json.loads(stored.get('fixture_rec', '{}')).get('channels', {}))

    def test_fixture_guard_and_native_source_copies_remain_pinned(self):
        with self.assertRaises(Invalid):
            JointRecognitionTransaction(self.library,self.persistent,self.uploads,self.metadata,
                'target.sh',wake=self.wake,locks=self.locks)
        with self.assertRaises(Invalid): JointRecognitionFormService(self.session,self.audit)
        with self.assertRaises(Invalid):
            JointRecognitionFormService(self.new_session(),self.audit,fixture_only=True)
        for name in ('recognition-readback.inc','recognition-unbind.inc','test-recognition-readback.c'):
            self.assertEqual((self.work/name).read_bytes(),(prior.DRAFT/name).read_bytes())
        src=self.work/'joint-guard.c'; src.write_text('#include "recognition-readback.inc"\n')
        result=subprocess.run(['gcc','-E','-I'+str(prior.DRAFT),str(src)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0); self.assertIn('fixture-only',result.stderr)

    def test_malformed_adoption_never_discards_pending_or_changes_loaded_revision(self):
        staged=self.service.readback(); old=self.session.revision.value; pending=self.session._pending.value
        for request in (None,{},dict(revision=self.loaded['revision']),dict(revision=True),
                        dict(revision=staged['view']['revision'],extra=True)):
            with self.assertRaises(Invalid): self.service.adopt_readback(request)
            self.assertEqual((self.session.revision.value,self.session._pending.value),(old,pending))
        self.service.adopt_readback(dict(revision=staged['view']['revision']))

    def test_busy_lock_and_unsafe_node_refuse_observation_without_repair(self):
        for path in (self.lock,self.store/'.lock'):
            with path.open('rb') as fd:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB); before=self.visible()
                with self.assertRaises(Invalid): self.service.readback()
                self.assertEqual(self.visible(),before)
        self.binding.unlink(); os.mkfifo(self.binding,0o600); ino=self.binding.lstat().st_ino
        with self.assertRaises(Invalid): self.service.readback()
        self.assertEqual(self.binding.lstat().st_ino,ino); self.assertFalse(self.session._pending.value)
        self.binding.unlink(); self.binding.write_bytes(b'target.sh\n'); self.binding.chmod(0o600)
        self.assertEqual(self.service.readback()['observation']['binding'],2); self.assert_free()

    def test_encoded_record_capacity_remains_native_and_private_values_never_escape(self):
        overhead=len(json.dumps({'opaque':''},separators=(',',':')).encode())
        for size in (8192,8193):
            raw=json.dumps({'opaque':'x'*(size-overhead)},separators=(',',':')).encode()
            self.record.write_bytes(raw); self.record.chmod(0o600); before=self.visible()
            if size==8192:
                result=self.service.readback(); self.assertNotIn('opaque',json.dumps(result))
            else:
                with self.assertRaises(Invalid): self.service.readback()
            self.assertEqual(self.visible(),before)

    def test_gate_refusal_at_adoption_cannot_reenable_writes(self):
        allowed=[True]; service=self.make_service(gate=lambda:allowed[0]); staged=service.readback()
        allowed[0]=False; before=self.visible()
        with self.assertRaises(Invalid): service.adopt_readback(dict(revision=staged['view']['revision']))
        with self.assertRaises(Invalid): service.write_observed(self.request(view=staged['view']))
        self.assertEqual(self.visible(),before)

    def test_repeated_read_adopt_dispose_releases_fds_and_never_runs_matcher(self):
        before = len(os.listdir('/proc/self/fd')); visible = self.visible()
        for _ in range(40):
            r = self.service.readback(); self.service.adopt_readback(dict(revision=r['view']['revision']))
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)
        self.assertEqual(self.visible(), visible); self.assertEqual(self.lib.rec_test_calls(), 0)
        self.service.readback(); self.service.dispose(); self.assertFalse(self.session._pending.value)

    def test_real_node_controller_consumes_native_partial_save_and_explicit_adoption(self):
        node = shutil.which('node') or shutil.which('node.exe'); self.assertIsNotNone(node)
        driver = Path(__file__).with_name('recognition_joint_form_integration.cjs')
        name = subprocess.check_output(['wslpath','-w',str(driver)],text=True).strip() if node.endswith('.exe') else str(driver)
        process = subprocess.Popen([node,name],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                   text=True,encoding='utf-8')
        self.addCleanup(lambda:process.kill() if process.poll() is None else None)
        selector = selectors.DefaultSelector(); self.addCleanup(selector.close)
        selector.register(process.stdout,selectors.EVENT_READ); done = None; counts = {}
        deadline = time.monotonic()+35
        while time.monotonic() < deadline:
            self.assertTrue(selector.select(max(0,deadline-time.monotonic())), 'Node RPC timed out')
            line = process.stdout.readline()
            if not line: break
            req = json.loads(line)
            if req.get('done'): done = req; break
            kind, payload = req['kind'], req.get('payload'); counts[kind] = counts.get(kind,0)+1
            try:
                if kind == 'load': result = deepcopy(self.loaded)
                elif kind == 'fault': self.lib.ru_io_config(os.fsencode(self.wake),payload); result = True
                else:
                    fn = dict(review=self.service.review, write=self.service.write_observed,
                              readback=self.service.readback, adopt=self.service.adopt_readback)[kind]
                    result = fn() if kind == 'readback' else fn(payload)
                response = dict(ok=True,result=result)
            except Invalid: response = dict(ok=False)
            process.stdin.write(json.dumps(response,ensure_ascii=False)+'\n'); process.stdin.flush()
        process.stdin.close(); process.wait(timeout=10)
        self.assertEqual(process.returncode,0,process.stderr.read()); process.stdout.close(); process.stderr.close()
        self.assertEqual(done,dict(done=True,joint_native='passed',runtime_authorized=False))
        self.assertEqual((counts['write'],counts['readback'],counts['adopt']),(2,2,2))
        self.assertEqual(self.binding.read_bytes(), b''); self.assertEqual(self.lib.rec_test_calls(),0)

    def test_actual_native_plain_and_sanitized_readback_drivers(self):
        for runner in self.runners:
            environment = dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            result = subprocess.run([runner,str(self.work)],capture_output=True,text=True,env=environment,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr); self.assertEqual(result.stderr,'')
            self.assertIn('observed=80 refused=80',result.stdout)
            self.joint_outputs.append(dict(name=runner.name,stdout=result.stdout,stderr=result.stderr,exit_code=result.returncode))


if __name__ == '__main__': unittest.main()
