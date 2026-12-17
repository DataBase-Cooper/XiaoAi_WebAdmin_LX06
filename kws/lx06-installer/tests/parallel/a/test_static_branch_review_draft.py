"""All static branches use the original native condition walker, not arbitration."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_protected_expression_review_draft as prior
import static_branch_review_draft as review
from settings_draft import Invalid


class StaticBranchReview(prior.ProtectedExpressionReview):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        cls.inherited_commands += cls.commands
        cls.flags += ['-DLX06_STATIC_BRANCH_REVIEW_FIXTURE']
        for name in ('test-static-branch-review.c', 'static-branch-review.inc'):
            (cls.work/name).write_bytes((prior.prior.DRAFT/name).read_bytes())
        cls.sources[1] = str(cls.work/'test-static-branch-review.c')
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        for name, extra in [('static-review.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('static-review-normal', ['-DSTATIC_BRANCH_REVIEW_RUNNER']),
                ('static-review-sanitized', ['-DSTATIC_BRANCH_REVIEW_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            command = [*cls.flags, *extra, *cls.sources, '-o', str(cls.work/name)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode:
                raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command)
            if name.endswith('.so'):
                cls.lib = C.CDLL(str(cls.work/name))
            else:
                cls.runners.append(cls.work/name)
        for name in ('gs_test_config', 'gs_test_stat', 'decl_test_fault', 'rr_stat', 'rec_test_calls',
                     'gsv_test_open', 'gsv_test_close', 'gsv_test_render', 'gsv_test_json_close',
                     'gsv_test_fault', 'gsv_test_match', 'gsr_test_fault', 'ger_test_fault', 'gpr_test_fault'):
            a, b = getattr(old, name), getattr(cls.lib, name)
            b.argtypes, b.restype = a.argtypes, a.restype
        cls.owner = review.StaticBranchReviewOwner(cls.work/'static-review.so')
        cls.selected = prior.review.ProtectedExpressionReviewOwner(cls.work/'static-review.so')
        cls.lib.gpb_test_fault.argtypes = [C.c_int]

    @classmethod
    def tearDownClass(cls):
        # The original exporter records all materialized native sources.
        prior.prior.ExpressionReview.tearDownClass.__func__(cls)
        report = os.environ.get('LX06_EXPRESSION_REVIEW_REPORT')
        if report:
            path = Path(report)
            data = json.loads(path.read_text())
            data['artifacts'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [cls.work/'static-review.so', *cls.runners]}
            path.write_text(json.dumps(data, indent=2)+'\n')

    def setUp(self):
        super().setUp()
        self.lib.gpb_test_fault(0)

    def test_selected_dynamic_branch_tie_is_not_invented_static_name_proof(self):
        phrase = '(小{a}同学 AND 小爱{b}) OR 小爱同学'
        self.assertEqual(self.owner.protected_hit(phrase, '小爱同学'), (2, 0, 2))
        _, report = self.inspect(phrase)
        self.assertEqual(self.issues(report, 'protected_wake_overlap')[0]['branch'], 0)
        found = self.issues(report, 'protected_name')
        self.assertEqual([(i['branch'], i['basis']) for i in found], [(1, 'native_static_branch')])
        self.assertFalse(report['saveable'])
        self.assertFalse(report['complete'])
        self.assertFalse(report['protected_expression_checks']['negative_proof'])

    def test_all_duplicate_static_branches_are_reported_once(self):
        _, report = self.inspect('"小爱同学" OR 小爱同学 OR (小爱同学 AND 小爱同学)')
        found = self.issues(report, 'protected_name')
        self.assertEqual([i['branch'] for i in found], [0, 1, 2])
        self.assertEqual([i['basis'] for i in found],
            ['native_selected_branch', 'native_static_branch', 'native_static_branch'])
        self.assertFalse(report['saveable'])

    def test_static_and_requires_every_full_condition_and_no_concatenation(self):
        for phrase, expected in [
                ('"小爱" AND "同学"', ()),
                ('(小爱同学 OR 测试甲) AND 小爱同学', (0,)),
                ('(测试甲 OR 小爱同学) AND (小爱同学 OR 测试乙)', (2,)),
                ('小{a} AND 小爱同学', ()),
                ('小{a} OR (小爱同学 AND 测试甲)', ())]:
            self.assertEqual(self.owner.static_names(phrase, '小爱同学'), expected, phrase)

    def test_static_scan_preserves_native_normalization_and_input_bounds(self):
        self.assertEqual(self.owner.static_names('"小 明 小 明！" OR 测试甲', '小明小明'), (0,))
        phrase = '"'+'晴'*128+'"'
        self.assertEqual(self.owner.static_names(phrase, '晴'*128), (0,))
        self.assertEqual(self.owner.static_names(phrase, '晴'*129), ())
        for word in ('', ' ！', '测试甲晴'):
            self.assertEqual(self.owner.static_names('"测试甲"', word), ())

    def test_sixty_four_branches_use_unsigned_mask_and_keep_late_hits(self):
        phrase = ' OR '.join(['小爱同学']*64)
        self.assertEqual(self.owner.static_names(phrase, '小爱同学'), tuple(range(64)))
        phrase = ' OR '.join(['测试甲']*63+['小爱同学'])
        self.assertEqual(self.owner.static_names(phrase, '小爱同学'), (63,))

    def test_native_failures_are_atomic_and_do_not_publish_partial_masks(self):
        out = review._StaticHits()
        C.memset(C.byref(out), 0x5a, C.sizeof(out))
        before = bytes(out)
        for phrase, word, budget in [(None, b'x', 1000000), (b'x', None, 1000000),
                (b'bad{', b'x', 1000000), (b'x', b'\xff', 1000000), (b'x', b'x', 0),
                (b'x', b'x', 1000001), (b'x OR y', b'x', 2),
                ('小爱同学 OR 订{names*}'.encode(), '小爱同学'.encode(), 1000000)]:
            self.assertLess(self.lib.gpb_static(phrase, word, budget, C.byref(out)), 0)
            self.assertEqual(bytes(out), before)
        self.lib.gpb_test_fault(1)
        self.assertEqual(self.lib.gpb_static(b'x', b'x', 1000000, C.byref(out)), -2)
        self.assertEqual(bytes(out), before)
        self.lib.gpb_test_fault(0)
        with self.assertRaises(Invalid):
            self.owner.static_names('bad{', 'x')
        self.assertIsNone(self.owner.static_names(' OR '.join(['x']*65), 'x'))
        self.assertIsNone(self.owner.static_names('小爱同学 OR 订{names*}', '小爱同学'))
        for budget in (0, 1000001, True, 1.0):
            with self.assertRaises(Invalid):
                self.owner.static_names('x', 'x', budget)

    def test_static_allocation_failure_keeps_selected_positive_and_pending(self):
        self.lib.gpb_test_fault(1)
        _, report = self.inspect('"小爱同学"')
        self.assertTrue(self.issues(report, 'protected_name'))
        self.assertTrue(self.issues(report, 'expression_protected_match_unchecked'))
        self.assertFalse(report['complete'])
        self.assertFalse(report['saveable'])
        self.lib.gpb_test_fault(0)
        self.assertEqual(self.owner.static_names('"小爱同学"', '小爱同学'), (0,))

    def test_selected_allocation_failure_does_not_drop_static_positive(self):
        self.lib.gpr_test_fault(1)
        _, report = self.inspect('"小爱同学"')
        found = self.issues(report, 'protected_name')
        self.assertEqual([(i['branch'], i['basis']) for i in found], [(0, 'native_static_branch')])
        self.assertTrue(self.issues(report, 'expression_protected_match_unchecked'))
        self.assertFalse(report['saveable'])

    def test_nonshadowed_reports_views_and_operation_counts_are_preserved(self):
        for phrase in ('测试甲', '"小爱同学"', '小{a} AND 小爱{b}', '"测试甲" OR "测试乙"'):
            obj = self.small(phrase)
            self.assertEqual(self.owner.inspect([('p', obj)]), self.selected.inspect([('p', obj)]))

    def test_static_scan_differential_against_original_full_runtime(self):
        branches = ['"测试甲"', '"测试乙"', '"测试甲" AND "测试甲"',
                    '"测试甲" AND "测试乙"', '"小明小明"']
        phrase = ' OR '.join('('+b+')' for b in branches)
        for word in ('测试甲', '测试乙', '小明小明', '测 试甲！', '测试丙', ''):
            expected = tuple(i for i, branch in enumerate(branches)
                if self.selected.protected_hit(branch, word)[0] in (1, 2))
            self.assertEqual(self.owner.static_names(phrase, word), expected)

    def test_all_static_branch_output_capacity_privacy_and_macro_guard(self):
        obj = self.small(' OR '.join(['小爱同学']*64))
        result = self.owner.inspect([('private', obj)])
        report = json.loads(result.report)
        self.assertEqual(len(self.issues(report, 'protected_name')), 64)
        total = len(result.report)+sum(map(len, result.views))
        self.assertEqual(self.owner.inspect([('private', obj)], output_budget=total), result)
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.owner.inspect([('private', obj)], output_budget=total-1)
        for text in ('private', '小爱同学', ' OR '):
            self.assertNotIn(text.encode(), result.report)
        flags = [f for f in self.flags if f != '-DLX06_STATIC_BRANCH_REVIEW_FIXTURE']
        run = subprocess.run([*flags, '-fsyntax-only', self.sources[1]], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'static branch review is fixture-only', run.stderr)


if __name__ == '__main__':
    unittest.main()
