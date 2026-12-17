"""Original C uninstall/socket observations -> isolated read-only JS view."""
import ctypes as C
import errno
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_web_uninstall_report_draft as native


class UninstallReportView(unittest.TestCase):
    guard_paths = True

    @classmethod
    def setUpClass(cls):
        native.WebUninstallReport.setUpClass.__func__(cls)
        wrapper = cls.work / 'delete-report-wrapper.c'
        wrapper.write_text(wrapper.read_text().replace('#include "test-web-uninstall-report.c"',
            '#define main delete_view_previous_report_main\n#include "test-web-uninstall-report.c"\n#undef main') +
            '\n#include "test-web-uninstall-view.c"\n')
        target = cls.work / 'delete-view.so'
        cls.view_runner, cls.view_sanitized = [cls.work / n for n in ('delete-view-runner', 'delete-view-sanitized')]
        for output, extra in ((target, ['-shared', '-fPIC', '-DWEB_UNINSTALL_REPORT_NO_MAIN', '-DWEB_UNINSTALL_VIEW_NO_MAIN']),
                              (cls.view_runner, []), (cls.view_sanitized,
                              ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.report_command, *extra, '-o', str(output)], text=True, capture_output=True)
            if result.returncode: raise AssertionError(result.stderr)
        prior = cls.lib
        cls.lib = C.CDLL(str(target))
        for name, fn in prior.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes, getattr(cls.lib, name).restype = fn.argtypes, fn.restype
        cls.lib.delete_view_report_json.argtypes = []
        cls.lib.delete_view_report_json.restype = C.c_char_p
        cls.lib.uc_first_init()
        cls.addClassCleanup(cls.lib.response_init)

    setUp = native.WebUninstallReport.setUp
    seed = native.WebUninstallReport.seed
    state = native.WebUninstallReport.state
    value = native.WebUninstallReport.value
    wire = native.WebUninstallReport.wire
    decode = native.WebUninstallReport.decode
    attempt = native.WebUninstallReport.attempt
    attach = native.WebUninstallReport.attach
    event = native.WebUninstallReport.event
    assert_released = native.WebUninstallReport.assert_released
    fresh = native.WebUninstallReport.fresh
    report = native.WebUninstallReport.report

    def sample(self):
        raw = self.lib.delete_view_report_json()
        self.assertIsNotNone(raw)
        obj = json.loads(raw)
        self.assertEqual([obj[k] for k in ('complete', 'changed', 'sync_uncertain', 'cleanup_warning', 'needs_reread')],
                         [bool(self.report(field=k)) for k in range(5)])
        self.assertEqual(obj['cleanup_attempted'], bool(self.report(field=8)))
        self.assertEqual(obj['cleanup_result'], self.report(field=9))
        self.assertEqual(self.report(field=10), 0)
        return dict(report=obj)

    def consume(self, samples):
        node = shutil.which('node') or shutil.which('node.exe')
        self.assertIsNotNone(node)
        driver = Path(__file__).with_name('uninstall_report_native.cjs')
        if node.endswith('.exe'):
            driver = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip()
        result = subprocess.run([node, str(driver)], input=json.dumps(samples, ensure_ascii=False),
                                encoding='utf-8', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        views = json.loads(result.stdout)
        self.assertEqual(len(views), len(samples))
        for sample, view in zip(samples, views):
            expected = 'unknown' if sample.get('lost') or sample.get('invalid') or sample.get('response', {}).get('format') == 'legacy' else 'reported'
            self.assertEqual(view['phase'], expected)
            if expected == 'reported':
                for k, v in sample['report'].items(): self.assertEqual(view['observation']['report'][k], v)
            else: self.assertIsNone(view['observation'])
            self.assertEqual(view['current']['text'], '合成当前状态')
        return views

    def test_real_half_closed_uninstall_and_unrelated_record_preservation_reach_view(self):
        other = self.hcls.store / 'keep-view.sh.json'
        other.write_bytes(b'{"opaque":"other synthetic value"}'); other.chmod(0o600)
        self.addCleanup(other.unlink, missing_ok=True); inode = other.stat().st_ino
        self.assertTrue(self.decode(self.attempt(half_close=True), 200)['ok'])
        sample = self.sample(); view, = self.consume([sample])
        self.assertTrue(view['observation']['report']['complete'])
        self.assertTrue(view['observation']['report']['sync_uncertain'])  # recursive tree has no parent receipt
        self.assertEqual(other.read_bytes(), b'{"opaque":"other synthetic value"}')
        self.assertEqual(other.stat().st_ino, inode)
        self.assertEqual(self.state(), (False,) * 4)

    def test_all_original_fsync_failures_keep_actual_partial_results(self):
        self.attempt(); maximum = self.lib.uninst_syncs(); samples=[]
        for at in range(1, maximum + 1):
            self.fresh(at); self.attempt(); samples.append(self.sample())
        views = self.consume(samples)
        for sample, view in zip(samples, views):
            self.assertEqual(view['observation']['report']['complete'], sample['report']['complete'])
            self.assertTrue(view['observation']['report']['needs_reread'])

    def test_real_cleanup_outcomes_keep_original_success_separate(self):
        samples=[]
        for cleanup in (0, 1, -1):
            self.fresh(); self.lib.uninst_config(0, 0, 1, 0, cleanup, 0)
            self.decode(self.attempt(), 200); samples.append(self.sample())
        views=self.consume(samples)
        self.assertTrue(all(v['observation']['report']['complete'] for v in views))
        self.assertEqual([v['observation']['report']['cleanup_warning'] for v in views], [False, False, True])
        self.assertIn('未声明清理', dict(views[0]['observation']['rows'])['声明清理'])

    def test_original_pending_and_keeper_failure_do_not_become_complete(self):
        samples=[]
        for ext, keeper in ((errno.EBUSY, 0), (0, errno.EBUSY), (0, errno.EIO)):
            self.fresh(); self.lib.uninst_config(ext, keeper, 1, 0, 0, 0)
            self.attempt(); samples.append(self.sample())
        views=self.consume(samples)
        self.assertTrue(all(not v['observation']['report']['complete'] for v in views))
        self.assertTrue(all(not v['observation']['report']['cleanup_attempted'] for v in views))

    def test_marker_replacement_warning_survives_current_read(self):
        self.lib.guarded_config(2); self.decode(self.attempt(), 200)
        sample=self.sample(); view, = self.consume([sample])
        self.assertTrue(view['observation']['report']['complete'])
        self.assertTrue(view['observation']['report']['cleanup_warning'])
        self.assertTrue((self.metadata / '.deploy.lock').exists())
        self.assertEqual(self.lib.response_value(0), 1)

    def test_original_cancel_boundaries_keep_before_and_after_commit_distinct(self):
        samples=[]
        for stage in (8, 10):
            for action in (1, 2, 5, 6, 9, 10):
                self.fresh(); self.lib.uc_config(stage, action, 0)
                self.attempt(); sample=self.sample()
                self.assertEqual(sample['report']['complete'], stage == 10)
                samples.append(sample)
        views=self.consume(samples)
        self.assertEqual([v['observation']['report']['complete'] for v in views], [False]*6+[True]*6)

    def test_no_recursive_deletion_has_no_invented_sync_warning_or_absence_proof(self):
        for root in (self.logs, self.oldlogs, self.backup): shutil.rmtree(root)
        self.decode(self.attempt(), 200); view, = self.consume([self.sample()])
        self.assertFalse(view['observation']['report']['sync_uncertain'])
        self.assertFalse(view['observation']['report']['needs_reread'])
        self.assertIn('未验证掉电持久性', dict(view['observation']['rows'])['同步'])

    def test_real_log_unlink_error_exposes_partial_change_without_private_error(self):
        path = self.logs / (self.name + '.log'); path.unlink(); path.mkdir()
        (path / 'keep').write_text('unknown node')
        self.decode(self.attempt(), 503); view, = self.consume([self.sample()])
        self.assertFalse(view['observation']['report']['complete'])
        self.assertTrue(view['observation']['report']['changed'])
        self.assertNotIn(str(self.logs), json.dumps(view))
        self.assertEqual((path / 'keep').read_text(), 'unknown node')

    def test_real_send_failures_never_publish_inaccessible_private_report(self):
        samples=[]
        for error, at in ((errno.EPIPE, 1), (errno.EAGAIN, 2)):
            self.fresh(); self.lib.response_config(error, at, 0, 0)
            raw=self.attempt()
            self.assertNotIn(b'\r\n\r\n{', raw)
            self.assertTrue(self.sample()['report']['complete'])
            samples.append(dict(lost=True))
        views=self.consume(samples)
        self.assertTrue(all(v['observation'] is None for v in views))
        self.assertEqual(self.lib.response_value(0), 1)

    def test_real_auth_and_bad_json_cannot_serialize_previous_trace(self):
        self.attempt(); self.assertIsNotNone(self.lib.delete_view_report_json())
        samples=[]
        for kwargs, status in ((dict(cookie=b'webd=wrong'), 401), (dict(body=b'{}'), 400)):
            raw=self.attempt(**kwargs); body=self.decode(raw, status)
            self.assertIsNone(self.lib.delete_view_report_json())
            samples.append(dict(response=dict(status=status, body=json.dumps(body), format='legacy')))
        views=self.consume(samples)
        self.assertTrue(all(v['http']['kind'] == 'error' for v in views))

    def test_real_legacy_pending_success_and_error_are_static_unknown_observations(self):
        samples=[]
        for ext, fault in ((0, 0), (errno.EBUSY, 0), (0, 6)):
            self.fresh(); self.lib.uninst_config(ext, 0, 1, 0, 0, fault)
            raw=self.attempt(); status=int(raw.split(b' ')[1]); body=self.decode(raw, status)
            samples.append(dict(response=dict(status=status, body=json.dumps(body), format='legacy')))
        views=self.consume(samples)
        self.assertEqual([v['http']['kind'] for v in views], ['legacy', 'pending', 'error'])

    def test_private_report_http_envelope_and_cross_operation_rejection(self):
        self.attempt(); sample=self.sample(); report=sample['report']
        okay=dict(report=report, response=dict(status=200,body=json.dumps(report),format='report'))
        bad=dict(invalid=True, response=dict(status=200,body=json.dumps(dict(report,operation='upload')),format='report'))
        self.consume([okay, bad])

    def test_native_serialization_socket_matrix_and_sanitizers(self):
        for runner in (self.view_runner, self.view_sanitized):
            self.seed()
            result = subprocess.run([str(runner)], text=True, capture_output=True, timeout=90,
                env={**os.environ, 'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1', 'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('uninstall view rounds=20', result.stdout)
            self.assertIn('fd_stable=1', result.stdout); self.assertEqual(result.stderr, '')

    def test_serializer_requires_fixture_macro(self):
        source = native.original.writers.DRAFT / 'test-web-uninstall-view.c'
        result = subprocess.run(['cc', '-x', 'c', '-fsyntax-only', '-'],
            input='#include "' + str(source) + '"\n', capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn('fixture-only', result.stderr)


if __name__ == '__main__': unittest.main()
