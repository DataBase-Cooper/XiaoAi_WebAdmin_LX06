"""Original HTTP/native aggregate results consumed by the generator CLI."""
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import test_web_review_bundle_draft as bundle

GEN = Path(__file__).resolve().parents[5] / 'kws/lx06-installer/scripts/bridge-generator'


class GeneratorReviewReport(bundle.ReviewBundle):
    def sample(self, status=200, **options):
        self.decode(self.send(**options), status)
        return {'fixture_only': True, 'runtime_authorized': False,
                'receipt': {'audit_accepted': self.receipt.accepted,
                            'managed_result': self.receipt.managed,
                            'release_failed': self.receipt.release_failed},
                'analysis': self.reports[-1] if self.reports else None}

    def cli(self, raw, *options, file=False, env=None):
        data = raw if isinstance(raw, bytes) else json.dumps(raw, ensure_ascii=False).encode()
        source = '-'
        if file:
            path = self.work / 'private report with spaces.json'
            path.write_bytes(data); source = str(path)
        return subprocess.run([sys.executable, str(GEN / 'generate_draft.py'), '--fixture-only',
            '--profile', 'qishui', '--template-revision', '11', '--review-bundle-report', source,
            *options], input=None if file else data, capture_output=True, timeout=40, env=env)

    def imported(self, raw, **options):
        before = self.values(1, 6, 8)
        p = self.cli(raw, **options)
        self.assertEqual((p.returncode, p.stderr), (0, b''))
        result = json.loads(p.stdout)
        self.assertEqual(result['status'], 'imported-local-review-observation')
        self.assertIs(result['fixture_only'], True)
        for key in ('runtime_authorized', 'source_verified', 'generated_candidate_checked'):
            self.assertIs(result[key], False)
        observed = result['observation']['report']
        self.assertEqual(observed['receipt'], raw['receipt'])
        if raw['analysis'] is None:
            self.assertIsNone(observed['analysis'])
        else:
            self.assertEqual(observed['analysis']['saveable'], raw['analysis']['saveable'])
            self.assertEqual(observed['analysis']['complete'], raw['analysis']['complete'])
            self.assertEqual(observed['analysis']['total'], len(raw['analysis']['issues']))
        self.assertEqual(self.values(1, 6, 8), before)
        self.assertNotIn(b'#!/bin/sh', p.stdout)
        return result

    def refused(self, raw, *options, **kwargs):
        p = self.cli(raw, *options, **kwargs)
        self.assertEqual((p.returncode, p.stdout), (2, b''))
        self.assertIn(b'review report import', p.stderr)
        for private in (b'Traceback', b'synthetic_private', str(self.work).encode()):
            self.assertNotIn(private, p.stderr)

    def test_full_catalog_pending_import_preserves_records_and_does_not_recheck_generation(self):
        self.peer('peer.sh')
        record = self.record_for('peer.sh', {'LX06-LOCAL-CHANNEL': ''})
        prior = record.read_bytes(), record.stat().st_ino
        raw = self.sample(); self.done(accepted=1, managed=0)
        self.assertEqual([len(s) for s in self.projections[-1].scopes], [280, 280, 224, 292])
        result = self.imported(raw)
        self.assertFalse(result['observation']['report']['analysis']['complete'])
        self.assertGreater(result['observation']['report']['analysis']['counts']['pending'], 0)
        self.assertEqual((record.read_bytes(), record.stat().st_ino), prior)
        # Reimport after the fixture changes is still only a historical display,
        # not a freshness check or a credential for the next candidate.
        self.target.write_bytes(b'later candidate')
        self.assertEqual(self.imported(raw), result)
        self.assertEqual(self.target.read_bytes(), b'later candidate')

    def test_native_protected_error_is_distinct_from_missing_analysis(self):
        self.local_wakes = ('点播{query}',)
        raw = self.sample(503); self.done(); self.unchanged()
        error = self.imported(raw)['observation']['report']['analysis']
        self.assertFalse(error['saveable']); self.assertGreater(error['counts']['error'], 0)
        self.setUp()
        raw = self.sample(503, policy=lambda *args: -1); self.done(); self.unchanged()
        self.assertIsNone(self.imported(raw)['observation']['report']['analysis'])

    def test_native_fsync_boundary_revocation_preserves_accepted_audit_and_failed_save(self):
        self.peer('peer.sh')
        self.lib.wc_fault(1)
        raw = self.sample(503); self.done(accepted=1)
        result = self.imported(raw)
        self.assertEqual(result['observation']['report']['receipt'],
                         {'audit_accepted': 1, 'managed_result': -1, 'release_failed': 0})
        self.assertIn('可能已有部分变更', dict(result['observation']['rows'])['实际保存'])

    def test_native_release_failure_keeps_save_success_and_does_not_retry(self):
        self.actions['release'] = lambda *args: -1
        raw = self.sample(); self.done(accepted=1, managed=0, cleanup=1)
        result = self.imported(raw)
        self.assertIn('清理失败', dict(result['observation']['rows'])['依赖清理'])
        self.assertEqual((self.acquired, self.released), (1, 1))
        self.assertEqual(self.target.read_bytes(), self.raw)

    def test_real_lease_revocation_cannot_be_reported_as_audit_acceptance(self):
        self.actions['finish'] = lambda *args: setattr(self, 'valid', False) or 0
        raw = self.sample(503); self.done(); self.unchanged()
        result = self.imported(raw)
        self.assertIsNotNone(result['observation']['report']['analysis'])
        self.assertEqual(dict(result['observation']['rows'])['组合审核'], '审核未接受')

    def test_untouched_auth_receipt_and_lost_response_do_not_become_success(self):
        raw = self.sample(401, cookie=b'webd=wrong')
        self.assertEqual((self.acquired, self.released), (0, 0))
        self.refused(raw)
        self.setUp(); self.lib.uh_send_config(errno.EPIPE, 1, 0, 0)
        self.assertEqual(self.send(), b''); self.done(accepted=1, managed=0)
        self.refused({'status': 200, 'synthetic_private': 'synthetic_private'})

    def test_file_and_stdin_import_use_same_redacted_projection(self):
        raw = self.sample(); self.done(accepted=1, managed=0)
        raw['synthetic_private'] = 'synthetic_private'
        raw['analysis']['private_name'] = self.name
        for issue in raw['analysis']['issues']: issue['phrase'] = 'synthetic_private'
        a = self.imported(raw); b = self.imported(raw, file=True)
        self.assertEqual(a, b)
        for value in ('synthetic_private', self.name, '@@TOKEN@@', str(self.work)):
            self.assertNotIn(value, json.dumps(a, ensure_ascii=False))

    def test_report_mode_cannot_mix_with_any_generation_or_old_preflight_mode(self):
        raw = self.sample(); self.done(accepted=1, managed=0)
        for options in (('--declaration-library', '/missing/synthetic_private.so'),
                        ('--declaration-report',), ('--declare-ctl',),
                        ('--preflight-library', '/missing/synthetic_private.so'),
                        ('--template-revision', '9'), ('--profile', 'navigation')):
            with self.subTest(options=options): self.refused(raw, *options)

    def test_invalid_io_encoding_json_size_and_missing_host_node_are_private_refusals(self):
        for raw in (b'', b'{synthetic_private', b'\xff', b'null', b'[]',
                    b'{"receipt":{"managed_result":0},"synthetic_private":1}',
                    b' ' * (16 * 1024 * 1024 + 1)):
            with self.subTest(size=len(raw)): self.refused(raw)
        self.refused(b'{}', '--review-bundle-report', str(self.work / 'synthetic_private-missing.json'))
        self.refused(b'{}', '--review-bundle-report', str(self.work))
        raw = self.sample(); self.done(accepted=1, managed=0)
        self.refused(raw, env={**os.environ, 'PATH': '/missing-host-node'})


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(GeneratorReviewReport(name) for name in sorted(GeneratorReviewReport.__dict__)
                              if name.startswith('test_'))


if __name__ == '__main__': unittest.main()
