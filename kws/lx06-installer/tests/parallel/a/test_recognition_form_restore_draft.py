"""Form restore requests consume the real retained selector/native transaction."""
from copy import deepcopy
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time
import unittest

import test_recognition_selection_draft as prior
from recognition_form_service_draft import RecognitionFormService
from settings_draft import Invalid


class RecognitionFormRestore(unittest.TestCase):
    build = prior.RecognitionSelection.__dict__['build']
    run_patch = prior.RecognitionSelection.__dict__['run_patch']
    new_session = prior.RecognitionSelection.new_session
    peer = prior.RecognitionSelection.peer
    policy = prior.RecognitionSelection.policy
    audit = prior.RecognitionSelection.audit
    meta_write = prior.RecognitionSelection.meta_write

    @classmethod
    def setUpClass(cls):
        prior.RecognitionSelection.setUpClass.__func__(cls)

    def setUp(self):
        prior.RecognitionSelection.setUp(self)
        self.script.write_bytes(('# LX06-PHONE-APPS: demo\n'
            '# LX06-LOCAL-CHANNEL: 播放{query}\n# 小爱通道唤醒词: 播放{query}\n'
            '# LX06-DEMO-CTL: 播放{query} => play value={query}\nexit 2\n').encode())
        self.initial = dict(model_understanding=dict(connections=[dict(fixture='hidden')],
            intent_connections=[], extract_connections=[]), channels=dict(
                local=dict(mode='off', connection_id='archived', prompt_override='Archived local'),
                official=dict(mode='regex', prompt_override='Archived official')))
        self.policy(self.initial, name='target.sh', opaque='fixture_private')
        self.service = self.make_service(self.session)
        self.loaded = self.service.load()

    def make_service(self, session, audit=None, gate=None):
        service = RecognitionFormService(session, audit or self.audit, gate=gate, fixture_only=True)
        self.addCleanup(service.dispose)
        return service

    def request(self, changes=None, restore=None, view=None):
        result = dict(revision=(view or self.loaded)['revision'], changes=changes or {})
        if restore is not None:
            result['restore'] = restore
        return result

    def stored(self):
        return json.loads(self.record.read_bytes())

    def test_fixture_guard_and_borrowed_session_disposal(self):
        for options in ({}, dict(fixture_only=1), dict(fixture_only=True, gate=True)):
            with self.assertRaises(Invalid): RecognitionFormService(self.session, self.audit, **options)
        self.service.dispose()
        for call in (self.service.load, lambda: self.service.review(self.request()),
                     lambda: self.service.write_observed(self.request())):
            with self.assertRaises(Invalid): call()
        self.assertEqual(self.session.load()['effective']['dispatch'], 'direct')

    def test_load_is_readonly_detached_and_projects_no_private_record(self):
        before = self.record.read_bytes(), self.record.stat().st_ino
        first = deepcopy(self.loaded); second = self.service.load()
        self.assertRegex(second['revision'], r'^[0-9a-f]{64}$')
        self.assertNotEqual(first['revision'], second['revision'])
        self.assertNotIn('fixture_private', json.dumps(second)); self.assertNotIn('hidden', json.dumps(second))
        second['settings']['local']['mode'] = 'model'
        self.assertEqual(self.session.load()['settings']['local']['mode'], 'off')
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertEqual(self.audits, 0)

    def test_restore_preview_and_save_share_native_lock_preserve_peer_and_arrays(self):
        self.peer(self.persistent); peer_record = self.policy(dict(channels=dict(local=dict(mode='off'))))
        peer_before = peer_record.read_bytes()
        request = self.request(restore=['local']); before = self.record.read_bytes(), self.record.stat().st_ino
        report = self.service.review(request)
        self.assertTrue(report['saveable']); self.assertEqual(report['effective']['dispatch'], 'listen')
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        result = self.service.write_observed(request)
        self.assertEqual(result['rc'], 0); self.assertEqual(result['view']['effective']['dispatch'], 'listen')
        self.assertNotEqual(result['view']['revision'], request['revision'])
        stored = self.stored(); policy = json.loads(stored['fixture_rec'])
        self.assertNotIn('local', policy['channels'])
        self.assertEqual(policy['channels']['official'], self.initial['channels']['official'])
        self.assertEqual(policy['model_understanding'], self.initial['model_understanding'])
        self.assertEqual(stored['opaque'], 'fixture_private'); self.assertEqual(peer_record.read_bytes(), peer_before)
        self.assertEqual(self.audits, 2); self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_missing_restore_no_materialization_or_rename(self):
        self.record.unlink(); self.loaded = self.service.load()
        result = self.service.write_observed(self.request(restore=['local']))
        self.assertEqual(result['rc'], 0); self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.wo_count(0), 0)

    def test_other_unit_edit_and_restore_one_native_candidate(self):
        request = self.request({'official.prompt_override': 'New input'}, ['local'])
        original = deepcopy(request)
        result = self.service.write_observed(request)
        self.assertEqual(result['rc'], 0); self.assertEqual(request, original)
        policy = json.loads(self.stored()['fixture_rec'])
        self.assertNotIn('local', policy['channels'])
        self.assertEqual(policy['channels']['official']['prompt_override'], 'New input')

    def test_invalid_restore_shapes_and_conflicts_are_rejected_by_native_owner(self):
        before = self.record.read_bytes()
        for units in ([], ['all'], ['local', 'local'], [True], ['local.mode']):
            report = self.service.review(self.request(restore=units))
            self.assertFalse(report['saveable']); self.assertNotIn('effective', report)
        self.assertFalse(self.service.review(self.request({'local.mode': 'regex'}, ['local']))['saveable'])
        self.assertEqual(self.record.read_bytes(), before); self.assertEqual(self.audits, 0)

    def test_envelope_refusal_does_not_touch_native_owner_or_poison_valid_request(self):
        request = self.request(restore=['local']); before = self.record.read_bytes()
        for body in (None, dict(request, restore=None), dict(request, extra=True),
                     dict(request, changes={'$restore':['local']}), dict(request, revision=True),
                     dict(request, changes=[]), dict(request, restore=('local',))):
            with self.assertRaises(Invalid): self.service.write_observed(body)
        self.assertEqual(self.audits, 0); self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual(self.service.write_observed(request)['rc'], 0)

    def test_opaque_handles_cannot_cross_services_or_old_generations(self):
        other = self.make_service(self.new_session()); other_view = other.load()
        self.assertNotEqual(other_view['revision'], self.loaded['revision'])
        with self.assertRaises(Invalid): other.review(self.request(restore=['local']))
        self.service.load()
        with self.assertRaises(Invalid): self.service.write_observed(self.request(restore=['local']))
        self.assertEqual(self.audits, 0)

    def test_two_loaded_pages_reject_stale_native_record_then_explicit_load(self):
        other = self.make_service(self.new_session()); loaded = other.load()
        self.assertEqual(other.write_observed(self.request({'local.prompt_override':'Updated'}, view=loaded))['rc'], 0)
        before = self.record.read_bytes(); self.audits = 0
        self.assertFalse(self.service.review(self.request(restore=['local']))['saveable'])
        result = self.service.write_observed(self.request(restore=['local']))
        self.assertEqual(result['rc'], -2); self.assertEqual(self.audits, 0)
        self.assertEqual(self.record.read_bytes(), before)
        with self.assertRaises(Invalid): self.service.write_observed(self.request(restore=['local']))
        self.loaded = self.service.load()
        self.assertEqual(self.service.write_observed(self.request(restore=['local']))['rc'], 0)

    def test_target_source_changed_after_preview_refuses_without_restoration(self):
        request = self.request(restore=['local']); self.assertTrue(self.service.review(request)['saveable'])
        self.script.write_bytes(self.script.read_bytes() + b'# changed\n'); before = self.record.read_bytes()
        self.assertEqual(self.service.write_observed(request)['rc'], -2)
        self.assertEqual(self.record.read_bytes(), before)

    def test_higher_priority_target_appears_after_preview_and_is_not_silently_selected(self):
        request = self.request(restore=['local']); self.assertTrue(self.service.review(request)['saveable'])
        before = self.record.read_bytes()
        self.peer(self.persistent, 'target.sh', raw=self.script.read_bytes())
        self.assertNotEqual(self.service.write_observed(request)['rc'], 0)
        self.assertEqual(self.record.read_bytes(), before)

    def test_full_record_restore_keeps_unselected_encoded_tokens(self):
        raw = self.record.read_bytes().replace(b'"fixture_private"', b'"keep\\u0056alue"')
        raw = b'{"padding":"' + b'x' * (8192-len(raw)-13) + b'",' + raw[1:]
        self.assertEqual(len(raw), 8192)
        self.record.write_bytes(raw); self.loaded = self.service.load()
        result = self.service.write_observed(self.request(restore=['local']))
        self.assertEqual(result['rc'], 0)
        self.assertIn(b'"opaque":"keep\\u0056alue"', self.record.read_bytes())
        self.assertLessEqual(len(self.record.read_bytes()), 8192)

    def test_writer_rechecks_peer_instead_of_trusting_preview(self):
        self.peer(self.persistent); request = self.request(restore=['local'])
        self.assertTrue(self.service.review(request)['saveable']); before = self.record.read_bytes()
        peer_record = self.policy(dict(recognition=dict(regex_enabled=False)))
        peer_before = peer_record.read_bytes()
        self.assertNotEqual(self.service.write_observed(request)['rc'], 0)
        self.assertEqual(self.record.read_bytes(), before); self.assertEqual(peer_record.read_bytes(), peer_before)

    def test_metadata_revoked_during_audit_and_after_temp_fsync_preserves_record(self):
        before = self.record.read_bytes()
        def mutate(candidate):
            self.audit(candidate); self.meta_write(b'target.sh|7\n'); return True
        service = self.make_service(self.session, audit=mutate); loaded = service.load()
        self.assertNotEqual(service.write_observed(self.request(restore=['local'], view=loaded))['rc'], 0)
        self.assertEqual(self.record.read_bytes(), before)
        self.peer(self.persistent); self.loaded = self.service.load()
        peer = self.persistent / 'peer.sh'; self.lib.rc_io_fault(os.fsencode(peer), 1)
        self.assertNotEqual(self.service.write_observed(self.request(restore=['local']))['rc'], 0)
        self.assertEqual(self.record.read_bytes(), before)

    def test_sync_uncertainty_forces_explicit_load_and_never_replays(self):
        request = self.request(restore=['local']); self.lib.wo_fault(2)
        result = self.service.write_observed(request)
        self.assertEqual(result, dict(fixture_only=True, rc=1))
        self.assertNotIn('local', json.loads(self.stored()['fixture_rec'])['channels'])
        before = self.record.read_bytes(), self.record.stat().st_ino
        with self.assertRaises(Invalid): self.service.write_observed(request)
        self.lib.wo_fault(0); self.loaded = self.service.load()
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertEqual(self.service.write_observed(self.request(restore=['local']))['rc'], 0)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_failed_load_keeps_service_blocked_and_successful_read_does_not_replay(self):
        request = self.request(restore=['local']); before = self.record.read_bytes()
        self.record.write_bytes(b'{bad')
        with self.assertRaises(Invalid): self.service.load()
        with self.assertRaises(Invalid): self.service.write_observed(request)
        self.record.write_bytes(before); self.loaded = self.service.load()
        self.assertEqual(self.record.read_bytes(), before)

    def test_dispose_from_audit_cancels_at_native_guard_before_commit(self):
        before = self.record.read_bytes()
        def cancel(candidate):
            self.audit(candidate); self.service.dispose(); return True
        self.service = self.make_service(self.session, audit=cancel); self.loaded = self.service.load()
        with self.assertRaises(Invalid): self.service.write_observed(self.request(restore=['local']))
        self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))

    def test_reentrant_form_operations_refuse_without_changing_outer_transaction(self):
        def reenter(candidate):
            for call in (self.service.load, lambda: self.service.review(self.request()),
                         lambda: self.service.write_observed(self.request())):
                with self.assertRaisesRegex(Invalid, 'recognition_form_unavailable'): call()
            return self.audit(candidate)
        self.service = self.make_service(self.session, audit=reenter); self.loaded = self.service.load()
        self.assertEqual(self.service.write_observed(self.request(restore=['local']))['rc'], 0)

    def test_gate_refusal_and_observed_allocation_failure_leave_record_unchanged(self):
        before = self.record.read_bytes(); allowed = True
        service = self.make_service(self.session, gate=lambda: allowed); loaded = service.load(); allowed = False
        self.assertEqual(service.write_observed(self.request(restore=['local'], view=loaded))['rc'], -4)
        self.assertEqual(self.record.read_bytes(), before)
        self.loaded = self.service.load(); self.lib.ro_fault(1)
        self.assertNotEqual(self.service.write_observed(self.request(restore=['local']))['rc'], 0)
        self.assertEqual(self.record.read_bytes(), before); self.assertEqual(self.lib.ro_memory(1), 0)
        self.lib.ro_fault(0)

    def test_real_node_forms_restore_through_selected_owner(self):
        services = [self.service, self.make_service(self.new_session())]
        driver = Path(__file__).with_name('recognition_restore_integration.cjs')
        node = shutil.which('node') or shutil.which('node.exe'); self.assertIsNotNone(node)
        filename = str(driver)
        if node.endswith('.exe'):
            filename = subprocess.check_output(['wslpath', '-w', filename], text=True).strip()
        process = subprocess.Popen([node, filename], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding='utf-8')
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        self.addCleanup(process.stdout.close); self.addCleanup(process.stderr.close)
        selector = selectors.DefaultSelector(); self.addCleanup(selector.close)
        selector.register(process.stdout, selectors.EVENT_READ)
        deadline = time.monotonic()+30; done = None; writes = 0; drop_next = False; dropped = []
        while time.monotonic()<deadline:
            self.assertTrue(selector.select(max(0, deadline-time.monotonic())), 'Node RPC timed out')
            line = process.stdout.readline()
            if not line: break
            request = json.loads(line)
            if request.get('done'):
                done = request; break
            try:
                service = services[request['page']]
                if request['kind'] == 'load': result = service.load()
                elif request['kind'] == 'review': result = service.review(request['payload'])
                elif request['kind'] == 'write':
                    writes += 1; result = service.write_observed(request['payload'])
                    if drop_next:
                        drop_next = False
                        dropped.append(result['rc'])
                        raise Invalid('fixture_response_lost_after_commit')
                elif request['kind'] == 'sync-fault': self.lib.wo_fault(2); result = True
                elif request['kind'] == 'clear-fault': self.lib.wo_fault(0); result = True
                elif request['kind'] == 'drop-next': drop_next = True; result = True
                else: raise Invalid('fixture_method')
                reply = dict(ok=True, result=result)
            except Exception:
                reply = dict(ok=False)
            process.stdin.write(json.dumps(reply, ensure_ascii=False)+'\n'); process.stdin.flush()
        process.stdin.close(); process.wait(timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr.read())
        self.assertEqual(done, dict(done=True, selected_restore='passed', runtime_authorized=False))
        self.assertEqual(writes, 3)
        self.assertEqual(dropped, [0])
        self.assertNotIn('channels', json.loads(self.stored()['fixture_rec']))
        self.assertEqual(self.stored()['opaque'], 'fixture_private'); self.assertEqual(self.lib.rec_test_calls(), 0)


if __name__ == '__main__':
    unittest.main()
