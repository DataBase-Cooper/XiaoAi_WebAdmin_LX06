"""Original CTL codec/controller over complete target + original native HTTP."""
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time

import test_recognition_target_http_draft as prior
from recognition_target_ctl_form_draft import TargetCtlHttpService
from settings_draft import Invalid


class TargetCtlFormTest(prior.RecognitionTargetHttpTest):
    test_http_transport_with_full_budget_plain_and_sanitizer = (
        prior.RecognitionTargetHttpTest.test_http_transport_with_full_budget_plain_and_sanitizer)

    def setUp(self):
        super().setUp()
        # Same original HTTP harness, owner session, gate and native transaction.
        self.service.dispose()
        self.service = TargetCtlHttpService(self.session, self.audit,
            lambda: self.h.jh_gate() == 0, fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie, self.service.callback), 0)

    def ctl_load(self):
        self.full()
        status, view, _ = self.attempt(0)
        self.assertEqual(status, 200)
        return view

    def ctl_request(self, values=None):
        return dict(action='ctl-save', body=dict(version=1,
            values=values if values is not None else {'LX06-QISHUI-CTL-TIMEOUT': 'end'}))

    def ctl_adopt(self):
        status, result, _ = self.attempt(3)
        self.assertEqual(status, 200)
        self.assertEqual(self.attempt(4, dict(revision=result['revision']))[0], 200)
        return result['view']

    def test_ctl_page_complete_codec_projection_preserves_order_and_privacy(self):
        self.policy(name='target.sh', opaque='synthetic_private', policy=dict(channels=dict(local=dict(mode='off'))))
        view = self.ctl_load()
        app = view['apps'][0]
        self.assertEqual(len(app['rows']), 287)
        self.assertEqual([r['raw'] for r in app['decoded']], app['rows'])
        self.assertGreater(len(json.dumps(view, ensure_ascii=False).encode()), 32768)
        self.assertNotIn('synthetic_private', json.dumps(view))
        self.assertNotIn('revision', view)
        self.assertEqual((view['caps']['source'], app['ops']), ('none', []))
        self.assertFalse(view['runtime_authorized'])
        handle = self.service.form.target._editor.snapshot.handle.value
        for _ in range(2):
            self.assertTrue(self.attempt(1, self.ctl_request())[1]['saveable'])
            self.assertEqual(self.service.form.target._editor.snapshot.handle.value, handle)
        status, receipt, _ = self.attempt(2, self.ctl_request())
        self.assertEqual((status, receipt['rc']), (200, 0))
        self.assertEqual(receipt['view']['apps'][0]['rows'], app['rows'])
        record = json.loads(self.record.read_bytes())
        self.assertEqual(json.loads(record['fixture_rec'])['channels']['local']['mode'], 'off')
        self.assertEqual(record['opaque'], 'synthetic_private')
        self.assertEqual(self.lib.rtv_test_live(), 0)
        self.assertEqual(self.attempt(2, self.ctl_request())[0], 503)
        self.assertEqual(self.ctl_adopt()['apps'][0]['timeout'], 'end')

    def test_ctl_page_selected_restore_preserves_recognition_and_other_overrides(self):
        self.policy(name='target.sh', opaque='kept', policy=dict(channels=dict(local=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-QISHUI-CTL-TIMEOUT': 'end', 'LX06-LOCAL-CHANNEL': ''}))
        self.ctl_load()
        req = dict(action='ctl-restore', body=dict(version=1, keys=['LX06-QISHUI-CTL-TIMEOUT']))
        self.assertTrue(self.attempt(1, req)[1]['saveable'])
        self.assertEqual(self.attempt(2, req)[1]['rc'], 0)
        stored = json.loads(self.record.read_bytes())
        self.assertEqual(json.loads(stored['lx06_ctl_v1']), {'LX06-LOCAL-CHANNEL': ''})
        self.assertEqual(json.loads(stored['fixture_rec'])['channels']['local']['mode'], 'off')
        self.assertEqual(self.ctl_adopt()['apps'][0]['timeout'], 'resume')

    def test_ctl_page_bad_envelopes_and_missing_revision_do_not_write(self):
        self.ctl_load()
        for request in ({}, dict(action='ctl-save', body={}, extra=True),
                        dict(action='other', body={}), dict(action='ctl-save', body=[])):
            self.assertEqual(self.attempt(2, request)[0], 503)
            self.assertFalse(self.record.exists())
        self.assertEqual(self.attempt(2, self.ctl_request())[1]['rc'], 0)
        self.assertEqual(self.attempt(1, self.ctl_request())[0], 503)

    def test_ctl_page_uncertain_fsync_and_readback_do_not_replay(self):
        self.ctl_load()
        self.lib.wo_fault(2)
        try:
            status, receipt, _ = self.attempt(2, self.ctl_request())
        finally:
            self.lib.wo_fault(0)
        self.assertEqual((status, receipt['rc']), (200, 1))
        self.assertNotIn('view', receipt)
        before = self.record.read_bytes(), self.record.stat().st_ino
        self.assertEqual(self.attempt(2, self.ctl_request())[0], 503)
        self.assertEqual(self.ctl_adopt()['apps'][0]['timeout'], 'end')
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_ctl_page_response_loss_and_staged_token_replacement(self):
        self.ctl_load()
        self.h.jh_config(32, 0, 0)  # EPIPE after commit
        self.assertIsNone(self.attempt(2, self.ctl_request())[0])
        self.h.jh_config(0, 0, 0)
        before = self.record.read_bytes()
        self.assertEqual(self.attempt(2, self.ctl_request())[0], 503)
        first = self.attempt(3)[1]; second = self.attempt(3)[1]
        self.assertNotEqual(first['revision'], second['revision'])
        self.assertEqual(self.attempt(4, dict(revision=first['revision']))[0], 503)
        self.assertEqual(self.attempt(4, dict(revision=second['revision']))[0], 200)
        self.assertEqual(self.record.read_bytes(), before)

    def test_ctl_page_twenty_cycles_release_snapshots_and_fds(self):
        self.ctl_load(); before = len(os.listdir('/proc/self/fd'))
        for i in range(20):
            req = self.ctl_request({'LX06-QISHUI-CTL-TIMEOUT': 'end' if i % 2 == 0 else 'resume'})
            self.assertTrue(self.attempt(1, req)[1]['saveable'])
            self.assertEqual(self.attempt(2, req)[1]['rc'], 0)
            self.assertEqual(self.lib.rtv_test_live(), 0)
            self.ctl_adopt()
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)

    def test_ctl_page_projection_failure_after_commit_is_not_retryable(self):
        self.ctl_load()
        project = self.service.form._project
        def unavailable(_):
            raise MemoryError('synthetic projection failure')
        self.service.form._project = unavailable
        self.assertEqual(self.attempt(2, self.ctl_request())[0], 503)
        self.assertEqual(self.lib.rtv_test_live(), 0)
        before = self.record.read_bytes()
        self.service.form._project = project
        self.assertEqual(self.attempt(2, self.ctl_request())[0], 503)
        self.assertEqual(self.ctl_adopt()['apps'][0]['timeout'], 'end')
        self.assertEqual(self.record.read_bytes(), before)

    def test_ctl_page_full_record_limit_preserves_original_bytes_on_growth(self):
        self.ctl_load()
        # Read the newly installed exact 8192-byte synthetic old record first.
        raw = b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.record.write_bytes(raw); self.record.chmod(0o600)
        self.ctl_adopt()
        before = self.record.read_bytes(), self.record.stat().st_ino
        self.assertFalse(self.attempt(1, self.ctl_request())[1]['saveable'])
        self.assertNotEqual(self.attempt(2, self.ctl_request())[1]['rc'], 0)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertEqual(len(self.ctl_adopt()['apps'][0]['rows']), 287)

    def test_ctl_page_stale_source_and_auth_refuse_without_replacing_old_record(self):
        self.ctl_load()
        for cookie in (None, b'webd=missing', b'webd=fixture-editor-two'):
            self.assertEqual(self.attempt(2, self.ctl_request(), cookie=cookie)[0], 401)
        self.assertTrue(self.attempt(1, self.ctl_request())[1]['saveable'])
        self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
        result = self.attempt(2, self.ctl_request())
        self.assertEqual(result[0], 200); self.assertNotEqual(result[1]['rc'], 0)
        self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_ctl_page_original_node_controller_over_actual_http(self):
        self.full()
        node = shutil.which('node') or shutil.which('node.exe'); self.assertIsNotNone(node)
        driver = Path(__file__).with_name('recognition_target_ctl_form_integration.cjs')
        name = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip() if node.endswith('.exe') else str(driver)
        process = subprocess.Popen([node, name], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding='utf-8')
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        selector = selectors.DefaultSelector(); self.addCleanup(selector.close)
        selector.register(process.stdout, selectors.EVENT_READ)
        counts = {}; done = None; deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            self.assertTrue(selector.select(max(0, deadline-time.monotonic())), 'Node RPC timed out')
            line = process.stdout.readline()
            if not line: break
            request = json.loads(line)
            if request.get('done'): done = request; break
            kind = request['kind']; counts[kind] = counts.get(kind, 0)+1
            if kind == 'encode':
                from form_codec_draft import encode_row
                try: response = dict(ok=True, result=encode_row(request['payload']))
                except Invalid: response = dict(ok=False)
            else:
                op = dict(load=0, review=1, write=2, readback=3, adopt=4)[kind]
                status, result, _ = self.attempt(op, request.get('payload'))
                response = dict(ok=status == 200, result=result)
            process.stdin.write(json.dumps(response, ensure_ascii=False)+'\n'); process.stdin.flush()
        process.stdin.close(); process.wait(timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr.read())
        process.stdout.close(); process.stderr.close()
        self.assertEqual(done, dict(done=True, target_ctl='passed', runtime_authorized=False))
        self.assertEqual((counts['write'], counts['readback'], counts['adopt']), (2, 2, 2))
        self.assertEqual(len(self.ctl_adopt()['apps'][0]['rows']), 287)


# Reuse inherited setup/build owners, but do not rerun unrelated inherited
# behavioral methods against a deliberately different public form shape.
for _name in dir(prior.RecognitionTargetHttpTest):
    if _name.startswith('test_') and _name not in TargetCtlFormTest.__dict__:
        setattr(TargetCtlFormTest, _name, None)
