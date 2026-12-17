"""Actual same-lock C/HTTP upload + original analyzer -> read-only JS result."""
import errno
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import test_web_review_bundle_draft as bundle


class ReviewBundleView(bundle.ReviewBundle):
    def sample(self, status=200, **kwargs):
        self.decode(self.send(**kwargs), status)
        return {'result': {'fixture_only': True, 'runtime_authorized': False,
                'receipt': {'audit_accepted': self.receipt.accepted,
                            'managed_result': self.receipt.managed,
                            'release_failed': self.receipt.release_failed},
                'analysis': self.reports[-1] if self.reports else None}}

    def consume(self, samples):
        node = shutil.which('node') or shutil.which('node.exe')
        self.assertIsNotNone(node, 'Node required for real C/JS handoff')
        driver = Path(__file__).with_name('review_bundle_native.cjs')
        if node.endswith('.exe'):
            driver = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip()
        result = subprocess.run([node, str(driver)], input=json.dumps(samples, ensure_ascii=False),
                                encoding='utf-8', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        views = json.loads(result.stdout)
        self.assertEqual(len(views), len(samples))
        for sample, view in zip(samples, views):
            self.assertEqual(view['current']['text'], '合成当前状态')
            if sample.get('lost') or sample.get('unknown'):
                self.assertEqual(view['phase'], 'unknown')
                self.assertIsNone(view['observation'])
                continue
            self.assertEqual(view['phase'], 'reported')
            report = view['observation']['report']
            self.assertEqual(report['receipt'], sample['result']['receipt'])
            self.assertFalse(report['runtime_authorized'])
            raw = sample['result']['analysis']
            if raw is None:
                self.assertIsNone(report['analysis'])
            else:
                analysis = report['analysis']
                self.assertEqual((analysis['saveable'], analysis['complete']), (raw['saveable'], raw['complete']))
                self.assertEqual(analysis['total'], len(raw['issues']))
                self.assertEqual(analysis['shown'] + analysis['omitted'], analysis['total'])
                self.assertEqual(sum(analysis['counts'].values()), analysis['total'])
        return views

    def test_saved_pending_full_report_is_not_analysis_complete_or_runtime_grant(self):
        self.peer('peer.sh')
        record = self.record_for('peer.sh', {'LX06-LOCAL-CHANNEL': ''})
        prior = record.read_bytes(), record.stat().st_ino
        sample = self.sample()
        self.done(accepted=1, managed=0)
        before = self.values(1, 6, 8)
        view, = self.consume([sample])
        rows = dict(view['observation']['rows'])
        self.assertEqual(rows['实际保存'], '保存已完成')
        self.assertEqual(rows['完整分析'], '原分析尚有待验项')
        self.assertGreater(view['observation']['report']['analysis']['counts']['pending'], 0)
        self.assertEqual(self.values(1, 6, 8), before)
        self.assertEqual((record.read_bytes(), record.stat().st_ino), prior)
        self.assertEqual([len(s) for s in self.projections[-1].scopes], [280, 280, 224, 292])

    def test_real_protected_wake_error_and_original_policy_refusal_are_distinct(self):
        self.local_wakes = ('点播{query}',)
        analyzed = self.sample(503); self.done(); self.unchanged()
        self.setUp()
        refused = self.sample(503, policy=lambda *args: -1); self.done(); self.unchanged()
        views = self.consume([analyzed, refused])
        self.assertFalse(views[0]['observation']['report']['analysis']['saveable'])
        self.assertIsNone(views[1]['observation']['report']['analysis'])
        self.assertIn('未取得完整分析报告', dict(views[1]['observation']['rows'])['完整分析'])

    def test_analysis_survives_late_lease_or_catalog_refusal_without_claiming_acceptance(self):
        samples = []
        for mode in ('lease', 'catalog'):
            self.setUp(); self.peer('peer.sh')
            def finish(*args):
                if mode == 'lease': self.valid = False
                else: self.peer('peer.sh', temporary=True)
                return 0
            self.actions['finish'] = finish
            samples.append(self.sample(503)); self.done(); self.unchanged()
        for view in self.consume(samples):
            self.assertIsNotNone(view['observation']['report']['analysis'])
            self.assertEqual(dict(view['observation']['rows'])['组合审核'], '审核未接受')

    def test_fsync_failure_after_acceptance_preserves_analysis_and_failed_save(self):
        self.peer('peer.sh'); self.lib.wc_fault(1)
        sample = self.sample(503); self.done(accepted=1)
        self.assertEqual((self.target.read_bytes(), self.target.stat().st_ino), self.target_prior)
        view, = self.consume([sample])
        rows = dict(view['observation']['rows'])
        self.assertIn('审核已接受', rows['组合审核'])
        self.assertIn('保存未完成', rows['实际保存'])

    def test_release_failure_preserves_saved_result_without_cleaning_or_retrying(self):
        self.actions['release'] = lambda *args: -1
        sample = self.sample(); self.done(accepted=1, managed=0, cleanup=1)
        before = self.values(1, 6, 8)
        view, = self.consume([sample])
        self.assertIn('保存已完成；依赖清理结果待核对', view['message'])
        self.assertIn('清理失败', dict(view['observation']['rows'])['依赖清理'])
        self.assertEqual(self.values(1, 6, 8), before)
        self.assertEqual(self.released, 1)

    def test_no_report_after_marker_mismatch_capacity_or_null_acquire_is_unknown_analysis(self):
        samples = []
        self.content = self.header + b'# LX06-RUN: root\nexit 2\n'
        samples.append(self.sample(503)); self.done(); self.unchanged()
        self.setUp()
        for i in range(3): self.peer('peer' + str(i) + '.sh')
        samples.append(self.sample(503)); self.done(); self.unchanged()
        self.assertEqual(self.analysis_refused, ['candidate_capacity'])
        self.setUp(); self.actions['acquire'] = lambda *args: -1
        samples.append(self.sample(503)); self.assertEqual(self.released, 0)
        for view in self.consume(samples):
            self.assertIsNone(view['observation']['report']['analysis'])
            self.assertIn('保存未完成', view['message'])

    def test_auth_or_preflight_failure_cannot_turn_untouched_receipt_into_report(self):
        sample = self.sample(401, cookie=b'webd=wrong')
        sample['unknown'] = True
        self.assertEqual((self.acquired, self.released), (0, 0))
        view, = self.consume([sample])
        self.assertEqual(view['phase'], 'unknown')

    def test_response_loss_and_explicit_read_do_not_reconstruct_local_receipt(self):
        for fault in (errno.EPIPE, errno.EAGAIN):
            self.setUp(); self.lib.uh_send_config(fault, 1, 0, 0)
            self.assertEqual(self.send(), b''); self.done(accepted=1, managed=0)
            before = self.values(1, 6, 8)
            view, = self.consume([{'lost': True}])
            self.assertEqual(view['phase'], 'unknown')
            self.assertEqual(self.values(1, 6, 8), before)

    def test_cross_script_runtime_rejection_warning_is_displayed_without_private_values(self):
        channel = '# LX06-LOCAL-CHANNEL: 晚安\n'.encode()
        self.content = '# LX06-PHONE-APPS: qishui\n# LX06-EXIT-QISHUI: 退出\n'.encode() + channel + b'exit 2\n'
        self.peer('private-peer.sh', channel + b'exit 2\n')
        sample = self.sample(); self.done(accepted=1, managed=0)
        sample['result']['analysis']['private_blob'] = 'synthetic_private'
        for issue in sample['result']['analysis']['issues']:
            issue['phrase'] = 'synthetic_private'
        view, = self.consume([sample])
        self.assertGreater(view['observation']['report']['analysis']['counts']['warning'], 0)
        text = json.dumps(view, ensure_ascii=False)
        self.assertIn('跨脚本存在重复通道说法', text)
        for value in ('synthetic_private', 'private-peer.sh', '晚安', self.name):
            self.assertNotIn(value, text)


def load_tests(loader, tests, pattern):
    # Reuse the real fixture methods without rerunning its 21 committed tests.
    return unittest.TestSuite(ReviewBundleView(name) for name in sorted(ReviewBundleView.__dict__)
                              if name.startswith('test_'))


if __name__ == '__main__':
    unittest.main()
