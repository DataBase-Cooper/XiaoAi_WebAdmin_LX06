"""Original locked audit -> bounded CTL diagnostics -> original HTTP owner."""
import json
import unittest

import test_recognition_target_ctl_form_draft as prior
from generated_review_draft import Inspection, OUTPUT_BYTES
from recognition_target_ctl_form_draft import TargetCtlHttpService
from recognition_target_ctl_review_draft import TargetCtlReviewAudit
from settings_draft import Invalid


def inspection(*, saveable=True, complete=True, issues=None, **extra):
    return Inspection((), json.dumps(dict(status='offline_unverified',
        runtime_authorized=False, saveable=saveable, complete=complete,
        issues=issues or [], **extra)).encode())


def issue(**extra):
    return dict(kind='pronunciation_near', severity='warning', locations=[dict(
        script='0', app='0', field='ctl_rows', row=2, alias=0, branch=1, condition=0)], **extra)


class ReviewObserverTest(unittest.TestCase):
    def test_projection_is_detached_allowlist_without_raw_owner_fields(self):
        item = issue(phrase='synthetic_private', witness='synthetic_private')
        item['locations'][0]['name'] = 'synthetic_private'
        observer = TargetCtlReviewAudit(lambda _: inspection(issues=[item], sources=['synthetic_private']))
        observer.begin()
        self.assertIs(observer({}), True)
        view = observer.projection()
        self.assertNotIn('synthetic_private', json.dumps(view))
        self.assertEqual(view['issues'][0]['locations'][0]['branch'], 1)
        view['issues'].clear()
        self.assertEqual(len(observer.projection()['issues']), 1)
        observer.end()
        self.assertEqual(observer.projection(), dict(review_status='unavailable', complete=False, issues=[]))

    def test_attempt_scope_never_reuses_an_old_report_or_inspects_twice(self):
        calls = []
        observer = TargetCtlReviewAudit(lambda candidate: (calls.append(candidate), inspection())[1])
        with self.assertRaises(Invalid): observer({})
        observer.begin(); self.assertTrue(observer({'ordinal': 1}))
        with self.assertRaises(Invalid): observer.begin()
        with self.assertRaises(Invalid): observer({})
        self.assertEqual(len(calls), 1)
        observer.end(); observer.begin()
        self.assertEqual(observer.projection()['review_status'], 'unavailable')
        observer.end()

    def test_unknown_kind_is_generic_and_pending_is_not_complete(self):
        item = issue(); item.update(kind='synthetic_private', severity='pending')
        observer = TargetCtlReviewAudit(lambda _: inspection(complete=False, issues=[item]))
        observer.begin(); self.assertTrue(observer({}))
        view = observer.projection()
        self.assertEqual(view['issues'][0]['kind'], 'review_notice')
        self.assertFalse(view['complete'])
        self.assertNotIn('synthetic_private', json.dumps(view))
        observer.end()

    def test_malformed_reports_refuse_whole_attempt_without_partial_issues(self):
        bad = []
        for key, value in (('script', 'private-name.sh'), ('app', '01'), ('field', 'private-field'),
                           ('row', True), ('alias', -1), ('branch', 2147483647)):
            item = issue(); item['locations'][0][key] = value
            bad.append(inspection(issues=[issue(), item]))
        item = issue(); item['severity'] = 'private-error'; bad.append(inspection(issues=[item]))
        item = issue(); item['severity'] = 'error'; bad.append(inspection(issues=[item]))
        item = issue(); item['severity'] = 'pending'; bad.append(inspection(issues=[item]))
        bad.extend([inspection(saveable=1), Inspection((), b'{}'),
                    Inspection((), b'x'*(OUTPUT_BYTES+1)), object()])
        for result in bad:
            observer = TargetCtlReviewAudit(lambda _, result=result: result)
            observer.begin()
            with self.assertRaises((Invalid, ValueError)): observer({})
            self.assertEqual(observer.projection()['review_status'], 'unavailable')
            observer.end()


class TargetCtlReviewHttpTest(prior.TargetCtlFormTest):
    def setUp(self):
        super().setUp()
        self.service.dispose()
        self.audit_observer = TargetCtlReviewAudit(self.inspect_candidate)
        self.service = TargetCtlHttpService(self.session, self.audit_observer,
            lambda: self.h.jh_gate() == 0, fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie, self.service.callback), 0)

    def inspect_candidate(self, candidate):
        before = len(self.inspections)
        accepted = self.audit(candidate)  # existing selection + declaration reviewer
        if len(self.inspections) != before+1:
            raise Invalid('fixture_inspection_missing')
        observed = self.inspections[-1]
        self.assertEqual(accepted, json.loads(observed.report)['saveable'])
        return observed

    def test_actual_duplicate_refusal_has_positions_and_no_write(self):
        self.ctl_load()
        req = self.ctl_request({'LX06-QISHUI-CTL':
            '示例重复 => control op=pause\n示例重复 => control op=resume'})
        status, report, raw = self.attempt(1, req)
        self.assertEqual((status, report['saveable'], report['audit_saveable']), (200, False, False))
        duplicate = next(i for i in report['issues'] if i['kind'] == 'duplicate_phrase')
        self.assertEqual([l['row'] for l in duplicate['locations']], [0, 1])
        self.assertFalse(self.record.exists())
        self.assertNotIn('示例重复'.encode(), raw)
        status, receipt, _ = self.attempt(2, req)
        self.assertEqual(status, 200); self.assertNotEqual(receipt['rc'], 0)
        self.assertEqual(receipt['review']['issues'], report['issues'])
        self.assertFalse(self.record.exists())
        self.assertEqual(self.audit_observer.projection()['review_status'], 'unavailable')

    def test_full_target_pending_is_explicit_and_does_not_replace_rows(self):
        loaded = self.ctl_load()
        status, report, _ = self.attempt(1, self.ctl_request())
        self.assertEqual((status, report['saveable'], report['review_status']), (200, True, 'observed'))
        self.assertFalse(report['complete'])
        self.assertTrue(any(i['severity'] == 'pending' for i in report['issues']))
        self.assertNotIn('apps', report)
        self.assertEqual(len(loaded['apps'][0]['rows']), 287)
        self.assertFalse(self.record.exists())

    def test_legacy_boolean_audit_reports_details_unavailable_without_fabrication(self):
        self.service.dispose()
        self.service = TargetCtlHttpService(self.session, self.audit,
            lambda: self.h.jh_gate() == 0, fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie, self.service.callback), 0)
        self.ctl_load()
        status, report, _ = self.attempt(1, self.ctl_request())
        self.assertEqual((status, report['saveable']), (200, True))
        self.assertEqual((report['review_status'], report['complete'], report['issues']), ('unavailable', False, []))
        self.assertNotIn('audit_saveable', report)
        self.assertEqual(self.attempt(2, self.ctl_request())[1]['rc'], 0)

    def test_pre_native_failure_never_replays_previous_preview_details(self):
        self.ctl_load()
        self.assertEqual(self.attempt(1, self.ctl_request())[1]['review_status'], 'observed')
        self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
        status, receipt, _ = self.attempt(2, self.ctl_request())
        self.assertEqual(status, 200); self.assertNotEqual(receipt['rc'], 0)
        self.assertEqual(receipt['review']['review_status'], 'unavailable')
        self.assertEqual(receipt['review']['issues'], [])
        self.assertFalse(self.record.exists())

    def test_native_failure_after_audit_never_inherits_audit_save_permission(self):
        self.ctl_load()
        peer = self.peer(self.persistent)
        self.ctl_adopt()  # explicitly observe new source directory
        self.after = lambda: peer.write_bytes(peer.read_bytes()+b'# changed\n')
        status, report, _ = self.attempt(1, self.ctl_request())
        self.assertEqual(status, 200)
        self.assertEqual((report['saveable'], report['audit_saveable']), (False, True))
        self.assertEqual(report['review_status'], 'observed')
        self.assertFalse(self.record.exists())

    def test_malformed_audit_cannot_save_or_disclose_private_error(self):
        self.ctl_load()
        original = self.audit_observer.inspect
        def invalid(candidate):
            original(candidate)
            return Inspection((), b'{"private":"synthetic_private"}')
        self.audit_observer.inspect = invalid
        for operation in (1, 2):
            status, result, raw = self.attempt(operation, self.ctl_request())
            self.assertEqual(status, 200)
            report = result if operation == 1 else result['review']
            self.assertFalse(report['saveable'])
            self.assertEqual(report['review_status'], 'unavailable')
            self.assertNotIn(b'synthetic_private', raw)
            self.assertFalse(self.record.exists())

    def test_write_runs_fresh_audit_and_receipt_uses_its_report(self):
        self.ctl_load()
        req = self.ctl_request()
        self.assertTrue(self.attempt(1, req)[1]['saveable'])
        before = len(self.inspections)
        status, receipt, _ = self.attempt(2, req)
        self.assertEqual((status, receipt['rc']), (200, 0))
        self.assertEqual(len(self.inspections), before+1)
        self.assertEqual(receipt['review']['review_status'], 'observed')
        self.assertFalse(receipt['review']['complete'])
        self.assertEqual(self.lib.rtv_test_live(), 0)
        self.assertEqual(self.attempt(2, req)[0], 503)
        self.assertEqual(self.ctl_adopt()['apps'][0]['timeout'], 'end')

    def test_original_pronunciation_and_cross_script_hints_are_not_runtime_grants(self):
        self.peer(self.persistent, 'synthetic-peer.sh', raw=(
            '# LX06-LOCAL-CHANNEL: 示例通道\nexit 2\n').encode())
        # A lean declaration reaches the channel pair within this test's
        # bounded analysis. The full generated PLAY table has many thousands
        # of earlier pairs and correctly reports pending before that point.
        self.script.write_bytes(('# LX06-PHONE-APPS: qishui\n'
            '# LX06-QISHUI-CTL: 小智小智 => control op=pause\n'
            '# LX06-EXIT-QISHUI: 小志小志\n'
            '# LX06-LOCAL-CHANNEL: 示例通道\nexit 2\n').encode())
        self.assertEqual(self.attempt(0)[0], 200)
        self.options = dict(pair_budget=1000, pronunciation_budget=4096)
        req = self.ctl_request()
        status, report, raw = self.attempt(1, req)
        self.assertEqual(status, 200)
        self.assertTrue(report['saveable'])
        self.assertFalse(report['runtime_authorized'])
        cross = next((i for i in report['issues'] if i['kind'] == 'cross_script_duplicate'), None)
        self.assertIsNotNone(cross, report)
        self.assertNotEqual(cross['locations'][0]['script'], cross['locations'][1]['script'])
        self.assertTrue(any(i['kind'] == 'pronunciation_near' for i in report['issues']))
        self.assertNotIn(b'synthetic-peer.sh', raw)
        self.assertFalse(self.record.exists())
# Inherited CTL/transport regressions run over the reported audit too. Native
# build owners are reused once; unrelated earlier form shapes stay excluded by
# the original TargetCtlFormTest rather than being counted as this slice.
