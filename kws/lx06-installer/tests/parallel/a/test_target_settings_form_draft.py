"""Both real editors' patches -> original socket/auth -> one native write."""
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time

import test_recognition_target_ctl_review_draft as prior
from recognition_target_settings_form_draft import TargetSettingsHttpService


class TargetSettingsHttpTest(prior.TargetCtlReviewHttpTest):
    def setUp(self):
        super().setUp()
        self.service.dispose()
        self.service = TargetSettingsHttpService(self.session, self.audit_observer,
            lambda: self.h.jh_gate() == 0, fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie, self.service.callback), 0)

    def load_both(self):
        self.full()
        status, result, _ = self.attempt(0)
        self.assertEqual(status, 200)
        return result

    def patch(self, view, *, changes=None, values=None, **extra):
        return self.request(view, changes, ctl=dict(action='ctl-save',
            body=dict(version=1, values=values if values is not None else
                {'LX06-QISHUI-CTL-TIMEOUT': 'end'})), **extra)

    def adopt_both(self):
        status, result, _ = self.attempt(3)
        self.assertEqual(status, 200)
        self.assertEqual(self.attempt(4, dict(revision=result['view']['revision']))[0], 200)
        return result['view']

    def test_both_projected_from_same_snapshot_and_written_once(self):
        self.policy(name='target.sh', opaque='synthetic_private')
        view = self.load_both()
        app = view['ctl']['apps'][0]
        self.assertEqual(len(app['decoded']), 287)
        self.assertEqual([row['raw'] for row in app['decoded']], app['rows'])
        handle = self.service.form._editor.snapshot.handle.value
        request = self.patch(view, changes={'local.mode': 'off'})
        before = self.record.read_bytes()
        status, review, _ = self.attempt(1, request)
        self.assertEqual((status, review['saveable'], review['effective']['dispatch']), (200, True, 'direct'))
        self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual(self.service.form._editor.snapshot.handle.value, handle)
        count = len(self.inspections)
        status, saved, raw = self.attempt(2, request)
        self.assertEqual((status, saved['rc'], saved['needs_readback']), (200, 0, True))
        self.assertEqual(len(self.inspections), count+1)
        self.assertEqual(saved['view']['ctl'], review['ctl'])
        self.assertEqual(saved['review']['review_status'], 'observed')
        self.assertNotIn(b'synthetic_private', raw)
        stored = json.loads(self.record.read_bytes())
        self.assertEqual(json.loads(stored['fixture_rec'])['channels']['local']['mode'], 'off')
        self.assertEqual(json.loads(stored['lx06_ctl_v1'])['LX06-QISHUI-CTL-TIMEOUT'], 'end')
        self.assertEqual(stored['opaque'], 'synthetic_private')
        self.assertEqual(self.lib.rtv_test_live(), 0)
        self.assertEqual(self.attempt(2, request)[0], 503)
        self.assertEqual(self.adopt_both()['ctl']['apps'][0]['timeout'], 'end')

    def test_invalid_half_refuses_entire_combined_patch(self):
        view = self.load_both()
        for changes, values in [({'local.mode': 'off'}, {'LX06-QISHUI-CTL':
                '示例重复 => control op=pause\n示例重复 => control op=resume'}),
                ({'fixed_enabled': False, 'regex_enabled': False, 'model_enabled': False},
                 {'LX06-QISHUI-CTL-TIMEOUT': 'end'})]:
            request = self.patch(view, changes=changes, values=values)
            self.assertFalse(self.attempt(1, request)[1]['saveable'])
            self.assertNotEqual(self.attempt(2, request)[1]['rc'], 0)
            self.assertFalse(self.record.exists())
            view = self.adopt_both()

    def test_same_attempt_selected_restore_both_sections(self):
        self.policy(name='target.sh', opaque='kept', policy=dict(channels=dict(local=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-QISHUI-CTL-TIMEOUT': 'end', 'LX06-LOCAL-CHANNEL': ''}))
        view = self.load_both()
        request = self.request(view, restore=['local'], ctl=dict(action='ctl-restore',
            body=dict(version=1, keys=['LX06-LOCAL-CHANNEL'])))
        self.assertTrue(self.attempt(1, request)[1]['saveable'])
        saved = self.attempt(2, request)[1]
        self.assertEqual(saved['rc'], 0)
        self.assertEqual(saved['view']['effective']['dispatch'], 'listen')
        self.assertEqual(saved['view']['ctl']['apps'][0]['timeout'], 'end')
        stored = json.loads(self.record.read_bytes())
        self.assertNotIn('fixture_rec', stored)
        self.assertEqual(json.loads(stored['lx06_ctl_v1']), {'LX06-QISHUI-CTL-TIMEOUT': 'end'})

    def test_combined_growth_at_exact_record_limit_is_all_or_nothing(self):
        view = self.load_both()
        raw = b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.record.write_bytes(raw); self.record.chmod(0o600)
        view = self.adopt_both(); before = self.record.stat().st_ino
        request = self.patch(view, changes={'local.mode': 'off'})
        self.assertFalse(self.attempt(1, request)[1]['saveable'])
        self.assertNotEqual(self.attempt(2, request)[1]['rc'], 0)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, before))

    def test_uncertain_write_or_lost_response_requires_readback_of_both(self):
        for fault in ('fsync', 'epipe'):
            with self.subTest(fault=fault):
                view = self.load_both() if fault == 'fsync' else self.adopt_both()
                request = self.patch(view, changes={'local.mode': 'off' if fault == 'fsync' else 'regex'})
                self.lib.wo_fault(2 if fault == 'fsync' else 0)
                self.h.jh_config(32 if fault == 'epipe' else 0, 0, 0)
                try:
                    status, saved, _ = self.attempt(2, request)
                finally:
                    self.lib.wo_fault(0); self.h.jh_config(0, 0, 0)
                if fault == 'fsync': self.assertEqual((status, saved['rc']), (200, 1))
                else: self.assertIsNone(status)
                before = self.record.read_bytes(), self.record.stat().st_ino
                self.assertEqual(self.attempt(2, request)[0], 503)
                reread = self.adopt_both()
                self.assertEqual(reread['settings']['local']['mode'], request['changes']['local.mode'])
                self.assertEqual(reread['ctl']['apps'][0]['timeout'], 'end')
                self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_other_login_stale_source_and_projection_failure_cannot_replay(self):
        view = self.load_both(); request = self.patch(view, changes={'local.mode': 'off'})
        self.assertEqual(self.attempt(2, request, cookie=b'webd=fixture-editor-two')[0], 401)
        self.assertTrue(self.attempt(1, request)[1]['saveable'])
        self.script.write_bytes(self.script.read_bytes()+b'# newer\n')
        self.assertNotEqual(self.attempt(2, request)[1]['rc'], 0)
        self.assertFalse(self.record.exists())
        view = self.adopt_both(); request = self.patch(view, changes={'local.mode': 'off'})
        original = self.service.form._view
        def fail(*_): raise MemoryError('synthetic projection')
        self.service.form._view = fail
        self.assertEqual(self.attempt(2, request)[0], 503)
        self.service.form._view = original
        before = self.record.read_bytes()
        self.assertEqual(self.attempt(2, request)[0], 503)
        self.assertEqual(self.adopt_both()['settings']['local']['mode'], 'off')
        self.assertEqual(self.record.read_bytes(), before)

    def test_twenty_combined_save_read_adopt_cycles_release_snapshots_and_fds(self):
        view = self.load_both(); before = len(os.listdir('/proc/self/fd'))
        for i in range(20):
            request = self.patch(view, changes={'local.mode': 'off' if i % 2 == 0 else 'regex'})
            self.assertEqual(self.attempt(2, request)[1]['rc'], 0)
            self.assertEqual(self.lib.rtv_test_live(), 0)
            view = self.adopt_both()
            self.assertEqual(len(os.listdir('/proc/self/fd')), before)
            self.assertEqual(self.lib.rtv_test_live(), 1)

    def test_original_two_node_controllers_over_actual_http(self):
        self.full()
        node = shutil.which('node') or shutil.which('node.exe'); self.assertIsNotNone(node)
        driver = Path(__file__).with_name('target_settings_form_integration.cjs')
        name = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip() if node.endswith('.exe') else str(driver)
        process = subprocess.Popen([node, name], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding='utf-8')
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        selector = selectors.DefaultSelector(); self.addCleanup(selector.close)
        selector.register(process.stdout, selectors.EVENT_READ)
        counts = {}; done = None; deadline = time.monotonic()+90
        while time.monotonic() < deadline:
            self.assertTrue(selector.select(max(0, deadline-time.monotonic())), 'Node RPC timed out')
            line = process.stdout.readline()
            if not line: break
            request = json.loads(line)
            if request.get('done'): done = request; break
            kind = request['kind']; counts[kind] = counts.get(kind, 0)+1
            op = dict(load=0, review=1, write=2, readback=3, adopt=4)[kind]
            status, result, _ = self.attempt(op, request.get('payload'))
            process.stdin.write(json.dumps(dict(ok=status == 200, result=result), ensure_ascii=False)+'\n')
            process.stdin.flush()
        process.stdin.close(); process.wait(timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr.read())
        process.stdout.close(); process.stderr.close()
        self.assertEqual(done, dict(done=True, target_settings='passed', runtime_authorized=False))
        self.assertEqual(counts, dict(load=1, review=4, write=3, readback=3, adopt=3))
        view = self.adopt_both()
        self.assertEqual(view['settings']['local']['mode'], 'regex')
        self.assertEqual(view['ctl']['apps'][0]['timeout'], 'resume')
        self.assertNotIn('LX06-QISHUI-CTL-TIMEOUT', view['ctl']['overridden'])


# Inherit build owners and transport sanitizer regression, not tests for a
# different public shape. Their full standalone suites run separately.
for _name in dir(prior.TargetCtlReviewHttpTest):
    if _name.startswith('test_') and _name not in TargetSettingsHttpTest.__dict__ and _name != 'test_http_transport_with_full_budget_plain_and_sanitizer':
        setattr(TargetSettingsHttpTest, _name, None)
