"""Original form projection + complete retained target + original native writer."""
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time

import test_recognition_target_save_draft as prior
from recognition_target_form_draft import TargetRecognitionFormService
from settings_draft import Invalid


class RecognitionTargetFormTest(prior.RecognitionTargetSaveTest):
    def form(self, **kwargs):
        service = TargetRecognitionFormService(self.session, kwargs.pop('audit', self.audit),
            fixture_only=True, gate=kwargs.pop('gate', lambda: True), **kwargs)
        self.addCleanup(service.dispose)
        return service

    def request(self, view, changes=None, **kwargs):
        return dict(revision=view['revision'], changes=changes or {}, **kwargs)

    def adopt(self, service):
        result = service.readback()
        service.adopt_readback(dict(revision=result['view']['revision']))
        return result['view']

    def test_target_form_load_complete_and_recognition_share_one_snapshot(self):
        self.full(); self.policy(name='target.sh', opaque='synthetic_private',
            policy=dict(channels=dict(local=dict(mode='off'))))
        service = self.form(); old = self.session.revision.value
        loaded = service.load()
        self.assertEqual(len(loaded['ctl']['apps'][0]['rows']), 287)
        self.assertGreater(len(json.dumps(loaded).encode()), 8192)
        self.assertEqual(loaded['effective']['dispatch'], 'direct')
        self.assertNotIn('synthetic_private', json.dumps(loaded))
        self.assertEqual(self.session.revision.value, old)
        self.assertEqual(self.lib.rtv_test_live(), 1)
        loaded['ctl']['apps'][0]['rows'].clear()
        self.assertEqual(len(service._editor.snapshot.public['apps'][0]['rows']), 287)
        with self.assertRaises(Invalid): service.load()

    def test_target_form_preview_and_save_keep_identical_loaded_snapshot(self):
        self.full(); service = self.form(); loaded = service.load()
        handle = service._editor.snapshot.handle.value
        req = self.request(loaded, {'local.mode':'off'})
        for _ in range(2):
            result = service.review(req)
            self.assertTrue(result['saveable'])
            self.assertEqual(len(result['ctl']['apps'][0]['rows']), 287)
            self.assertEqual(result['effective']['dispatch'], 'direct')
            self.assertFalse(service._editor.spent)
            self.assertEqual(service._editor.snapshot.handle.value, handle)
            self.assertFalse(self.record.exists())
        saved = service.write_observed(req)
        self.assertEqual(saved['rc'], 0)
        self.assertEqual(saved['view']['ctl'], result['ctl'])
        self.assertEqual(saved['view']['effective'], result['effective'])
        self.assertTrue(saved['needs_readback'])
        for view in (loaded, saved['view']):
            with self.assertRaises(Invalid): service.write_observed(self.request(view))
        self.assertEqual(self.lib.rtv_test_live(), 0)
        reread = self.adopt(service)
        self.assertEqual(reread['effective'], saved['view']['effective'])

    def test_target_form_same_save_recognition_and_selected_ctl_restore(self):
        self.full(); self.policy(name='target.sh', opaque='synthetic_private',
            policy=dict(channels=dict(local=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':''}))
        service = self.form(); loaded = service.load()
        req = self.request(loaded, restore=['local'], ctl=dict(action='ctl-restore',
            body=dict(version=1, keys=['LX06-LOCAL-CHANNEL'])))
        self.assertTrue(service.review(req)['saveable'])
        saved = service.write_observed(req)
        self.assertEqual(saved['rc'], 0)
        self.assertEqual(saved['view']['effective']['dispatch'], 'listen')
        self.assertEqual(json.loads(self.record.read_bytes()), {'opaque':'synthetic_private'})

    def test_target_form_staged_reads_retire_tokens_and_adoption_does_not_write(self):
        self.full(); service = self.form(); loaded = service.load()
        first = service.readback(); second = service.readback()
        self.assertNotEqual(first['view']['revision'], second['view']['revision'])
        self.assertEqual(self.lib.rtv_test_live(), 1)
        for view in (loaded, first['view'], second['view']):
            with self.assertRaises(Invalid): service.review(self.request(view))
        for req in ({},dict(revision=True),dict(revision=first['view']['revision']),
                    dict(revision=second['view']['revision'], extra=True)):
            with self.assertRaises(Invalid): service.adopt_readback(req)
        service.adopt_readback(dict(revision=second['view']['revision']))
        self.assertFalse(self.record.exists())
        self.assertTrue(service.review(self.request(second['view']))['saveable'])
        with self.assertRaises(Invalid): service.adopt_readback(dict(revision=second['view']['revision']))

    def test_target_form_after_preview_source_record_peer_changes_never_write(self):
        for kind in ('source','record','peer'):
            with self.subTest(kind=kind):
                self.record.unlink(missing_ok=True); self.full()
                service = self.form(); loaded = service.load()
                req = self.request(loaded, {'local.mode':'off'})
                self.assertTrue(service.review(req)['saveable'])
                if kind == 'source': self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                if kind == 'record': self.policy(name='target.sh', opaque='newer')
                if kind == 'peer':
                    peer = self.peer(self.persistent)
                    audit = service._audit
                    def changed_after_audit(candidate):
                        accepted = audit(candidate)
                        peer.write_bytes(peer.read_bytes()+b'# changed after audit\n')
                        return accepted
                    service._audit = changed_after_audit
                before = self.record.read_bytes() if self.record.exists() else None
                out = service.write_observed(req)
                self.assertNotEqual(out['rc'], 0)
                self.assertNotIn('view', out)
                self.assertEqual(self.record.read_bytes() if self.record.exists() else None, before)
                with self.assertRaises(Invalid): service.write_observed(req)
                service.dispose()

    def test_target_form_nonconflicting_peer_before_save_is_freshly_audited(self):
        self.full(); service = self.form(); loaded = service.load()
        req = self.request(loaded, {'local.mode':'off'})
        self.assertTrue(service.review(req)['saveable'])
        self.peer(self.persistent)
        self.assertEqual(service.write_observed(req)['rc'], 0)
        report = json.loads(self.inspections[-1].report)
        self.assertEqual(len(report['sources']), 2)  # one target App + one channel-only peer

    def test_target_form_uncertain_commit_and_explicit_readback_do_not_replay(self):
        self.full(); service = self.form(); loaded = service.load()
        self.lib.wo_fault(2)
        out = service.write_observed(self.request(loaded, {'local.mode':'off'}))
        self.lib.wo_fault(0)
        self.assertEqual((out['rc'], out['outcome']), (1,'uncertain'))
        self.assertNotIn('view', out)
        before = self.record.read_bytes(), self.record.stat().st_ino
        current = self.adopt(service)
        self.assertEqual(current['effective']['dispatch'], 'direct')
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertEqual(self.lib.rtv_test_live(), 1)

    def test_target_form_response_loss_closes_editor_and_rejects_all_old_tokens(self):
        self.full(); service = self.form(); loaded = service.load()
        native = service._editor._native_edit
        def lost(*args):
            self.assertEqual(native(*args), 0)
            raise OSError('synthetic response loss')
        service._editor._native_edit = lost
        with self.assertRaises(OSError): service.write_observed(self.request(loaded, {'local.mode':'off'}))
        self.assertIsNone(service._editor)
        self.assertEqual(self.lib.rtv_test_live(), 0)
        with self.assertRaises(Invalid): service.review(self.request(loaded))
        self.assertEqual(self.adopt(service)['effective']['dispatch'], 'direct')

    def test_target_form_invalid_local_request_can_be_corrected_without_new_load(self):
        self.full(); service = self.form(); loaded = service.load()
        for req in (None, {}, self.request(loaded, extra=True), self.request(loaded, restore={}),
                    dict(revision=loaded['revision'], changes={'$restore':[]})):
            with self.assertRaises(Invalid): service.write_observed(req)
        self.assertTrue(service.review(self.request(loaded))['saveable'])
        self.assertFalse(self.record.exists())

    def test_target_form_failed_read_invalidates_editor_and_releases_staged_snapshot(self):
        self.full(); service = self.form(); loaded = service.load()
        service.readback(); self.record.write_bytes(b'{broken'); self.record.chmod(0o600)
        with self.assertRaises(Invalid): service.readback()
        self.assertEqual(self.lib.rtv_test_live(), 0)
        with self.assertRaises(Invalid): service.review(self.request(loaded))
        self.assertIsNone(service._candidate)

    def test_target_form_callback_cannot_reenter_and_disposal_releases_after_native(self):
        self.full(); service = self.form(); loaded = service.load()
        original = service._audit
        def audit(candidate):
            for fn in (service.readback, lambda:service.review(self.request(loaded)),
                       lambda:service.adopt_readback(dict(revision=loaded['revision']))):
                with self.assertRaises(Invalid): fn()
            result = original(candidate)
            service.dispose()
            self.assertTrue(service._session.busy)
            self.assertTrue(service._editor.snapshot.handle)
            return result
        service._audit = audit
        with self.assertRaises(Invalid): service.review(self.request(loaded, {'local.mode':'off'}))
        self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_target_form_gate_cancellation_and_adopt_reentry(self):
        self.full(); allowed = [True]; service = self.form(gate=lambda: allowed[0])
        loaded = service.load(); staged = service.readback(); allowed[0] = False
        with self.assertRaises(Invalid): service.adopt_readback(dict(revision=staged['view']['revision']))
        with self.assertRaises(Invalid): service.review(self.request(loaded))
        allowed[0] = True
        def gate():
            with self.assertRaises(Invalid): service.readback()
            return True
        service._gate = gate
        service.adopt_readback(dict(revision=staged['view']['revision']))
        self.assertFalse(self.record.exists())

    def test_target_form_repeated_read_review_save_release_no_fds_or_public_allocations_leak(self):
        self.full(); service = self.form(); loaded = service.load()
        before = len(os.listdir('/proc/self/fd'))
        for i in range(20):
            req = self.request(loaded, {'local.mode':'off' if i % 2 == 0 else 'regex'})
            self.assertTrue(service.review(req)['saveable'])
            self.assertEqual(service.write_observed(req)['rc'], 0)
            self.assertEqual(self.lib.rtv_test_live(), 0)
            loaded = self.adopt(service)
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)
        service.dispose()
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_target_form_guards_require_fixture_and_explicit_gate(self):
        with self.assertRaises(Invalid): TargetRecognitionFormService(self.session, self.audit, gate=lambda: True)
        with self.assertRaises(Invalid): TargetRecognitionFormService(self.session, self.audit, fixture_only=True)

    def test_target_form_complete_record_8192_refuses_growth_without_losing_old_values(self):
        self.full()
        raw = b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.record.write_bytes(raw); self.record.chmod(0o600)
        service = self.form(); loaded = service.load()
        self.assertEqual(service.write_observed(self.request(loaded))['rc'], 0)
        current = self.adopt(service); before = self.record.read_bytes(), self.record.stat().st_ino
        req = self.request(current, {'local.mode':'off'})
        self.assertFalse(service.review(req)['saveable'])
        self.assertNotEqual(service.write_observed(req)['rc'], 0)
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino), before)
        self.assertIsNone(service._editor)
        self.assertEqual(len(self.adopt(service)['ctl']['apps'][0]['rows']), 287)

    def test_target_form_missing_full_audit_never_publishes_or_saves_candidate(self):
        self.full(); service = self.form(audit=lambda _: True); loaded = service.load()
        req = self.request(loaded, {'local.mode':'off'})
        self.assertFalse(service.review(req)['saveable'])
        result = service.write_observed(req)
        self.assertNotEqual(result['rc'], 0); self.assertNotIn('view', result)
        self.assertFalse(self.record.exists()); self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_target_form_disposal_at_adoption_and_after_session_close_releases_snapshot(self):
        self.full(); service = self.form(); service.load(); staged = service.readback()
        def gate():
            service.dispose()
            return True
        service._gate = gate
        with self.assertRaises(Invalid): service.adopt_readback(dict(revision=staged['view']['revision']))
        self.assertEqual(self.lib.rtv_test_live(), 0)
        second = self.form(); second.load(); self.session.close(); second.dispose()
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_target_form_real_original_node_controller_over_native_full_target(self):
        self.full(); service = self.form()
        node = shutil.which('node') or shutil.which('node.exe'); self.assertIsNotNone(node)
        driver = Path(__file__).with_name('recognition_target_form_integration.cjs')
        name = subprocess.check_output(['wslpath','-w',str(driver)],text=True).strip() if node.endswith('.exe') else str(driver)
        process = subprocess.Popen([node,name], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding='utf-8')
        self.addCleanup(lambda:process.kill() if process.poll() is None else None)
        selector = selectors.DefaultSelector(); self.addCleanup(selector.close)
        selector.register(process.stdout, selectors.EVENT_READ)
        done = None; counts = {}; deadline = time.monotonic()+60
        while time.monotonic() < deadline:
            self.assertTrue(selector.select(max(0,deadline-time.monotonic())), 'Node RPC timed out')
            line = process.stdout.readline()
            if not line: break
            req = json.loads(line)
            if req.get('done'): done = req; break
            kind, payload = req['kind'], req.get('payload'); counts[kind] = counts.get(kind,0)+1
            try:
                fn = dict(load=service.load, review=service.review, write=service.write_observed,
                          readback=service.readback, adopt=service.adopt_readback)[kind]
                result = fn() if kind in ('load','readback') else fn(payload)
                response = dict(ok=True,result=result)
            except Invalid: response = dict(ok=False)
            process.stdin.write(json.dumps(response,ensure_ascii=False)+'\n'); process.stdin.flush()
        process.stdin.close(); process.wait(timeout=10)
        self.assertEqual(process.returncode,0,process.stderr.read())
        process.stdout.close(); process.stderr.close()
        self.assertEqual(done, dict(done=True, complete_target='passed', runtime_authorized=False))
        self.assertEqual((counts['write'],counts['readback'],counts['adopt']), (2,2,2))


if __name__ == '__main__':
    import unittest
    unittest.main()
