"""Original matcher/scorer positives for protected expression declarations."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_expression_review_draft as prior
import protected_expression_review_draft as review
from settings_draft import Invalid


class ProtectedExpressionReview(unittest.TestCase):
    build = prior.ExpressionReview.__dict__['build']
    run_patch = prior.ExpressionReview.__dict__['run_patch']
    arguments = staticmethod(prior.ExpressionReview.arguments)
    encoded = staticmethod(prior.ExpressionReview.encoded)
    outer = prior.ExpressionReview.outer
    load = prior.ExpressionReview.load
    small = prior.ExpressionReview.small
    inspect = prior.ExpressionReview.inspect
    issues = prior.ExpressionReview.issues
    tearDown = prior.ExpressionReview.tearDown

    @classmethod
    def setUpClass(cls):
        prior.ExpressionReview.setUpClass.__func__(cls)
        old = cls.lib
        cls.inherited_commands += cls.commands
        cls.flags += ['-DLX06_PROTECTED_EXPRESSION_REVIEW_FIXTURE']
        name = 'test-protected-expression-review.c'
        (cls.work/name).write_bytes((prior.DRAFT/name).read_bytes())
        cls.sources[1] = str(cls.work/name)
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        for name, extra in [('protected-review.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('protected-review-normal', ['-DPROTECTED_EXPRESSION_REVIEW_RUNNER']),
                ('protected-review-sanitized', ['-DPROTECTED_EXPRESSION_REVIEW_RUNNER', '-O1', '-g',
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
                     'gsv_test_fault', 'gsv_test_match', 'gsr_test_fault', 'ger_test_fault'):
            a, b = getattr(old, name), getattr(cls.lib, name)
            b.argtypes, b.restype = a.argtypes, a.restype
        cls.owner = review.ProtectedExpressionReviewOwner(cls.work/'protected-review.so')
        cls.original = prior.review.ExpressionReviewOwner(cls.work/'protected-review.so')
        cls.lib.gpr_test_fault.argtypes = [C.c_int]

    @classmethod
    def tearDownClass(cls):
        prior.ExpressionReview.tearDownClass.__func__(cls)
        report = os.environ.get('LX06_EXPRESSION_REVIEW_REPORT')
        if report:
            path = Path(report)
            data = json.loads(path.read_text())
            data['artifacts'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [cls.work/'protected-review.so', *cls.runners]}
            path.write_text(json.dumps(data, indent=2)+'\n')

    def setUp(self):
        prior.ExpressionReview.setUp(self)
        self.lib.gpr_test_fault(0)

    def test_static_or_late_branch_name_is_error_from_native_selected_branch(self):
        _, report = self.inspect('测试甲 OR 小爱同学')
        found = self.issues(report, 'protected_name')
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]['branch'], found[0]['wake_index']), (1, 0))
        self.assertEqual(found[0]['basis'], 'native_selected_branch')
        self.assertFalse(report['saveable'])
        self.assertFalse(report['complete'])
        self.assertTrue(self.issues(report, 'expression_analysis_unchecked'))

    def test_quoted_and_static_and_names_use_full_native_matching(self):
        for text in ('"小爱同学"', '小爱同学 AND 小爱同学',
                     '(测试甲 OR 小爱同学) AND 小爱同学'):
            _, report = self.inspect(text)
            self.assertTrue(self.issues(report, 'protected_name'), text)
            self.assertFalse(report['saveable'])

    def test_dynamic_or_and_absorption_warns_without_fixed_name_error(self):
        for text in ('(小 OR 大){query}', '小{a} AND 小爱{b}'):
            _, report = self.inspect(text)
            self.assertTrue(self.issues(report, 'protected_wake_overlap'), text)
            self.assertFalse(self.issues(report, 'protected_name'))
            self.assertTrue(report['saveable'])
            self.assertTrue(self.issues(report, 'dynamic_pronunciation_unchecked'))

    def test_full_and_anchor_nonempty_and_song_max_prevent_false_name(self):
        for text in ('小{a} AND 大{b}', '小爱同学{a} AND 小{b}',
                     '"小爱" AND "同学"'):
            _, report = self.inspect(text)
            self.assertFalse(self.issues(report, 'protected_name'))
            self.assertFalse(self.issues(report, 'protected_wake_overlap'))
            self.assertFalse(report['complete'])
        obj = self.small('("甲" OR "乙"){song}')
        result = self.owner.inspect([('p', obj)], ['甲'+'晴'*33])
        found = self.issues(json.loads(result.report), 'protected_wake_overlap')
        self.assertFalse(any(i['wake_index'] == 0 for i in found))

    def test_selected_dynamic_branch_tie_is_not_invented_static_name_proof(self):
        # Fixed-position union equals the entire word. The existing runtime
        # keeps its earlier dynamic branch over the later equal-score literal.
        _, report = self.inspect('(小{a}同学 AND 小爱{b}) OR 小爱同学')
        found = self.issues(report, 'protected_wake_overlap')
        self.assertTrue(found)
        self.assertEqual(found[0]['branch'], 0)
        self.assertFalse(self.issues(report, 'protected_name'))
        self.assertFalse(report['complete'])  # no exhaustive branch claim

    def test_native_unicode_input_boundary_and_bounded_wake_generator(self):
        word = '甲'+'晴'*64+'乙'+'天'*62
        phrase = '甲{a}乙{b} AND "'+word+'"'
        self.assertEqual(len(word), 128)
        self.assertEqual(self.owner.protected_hit(phrase, word), (2, 0, 2))
        self.assertNotIn(self.owner.protected_hit(phrase, word+'天')[0], (1, 2))
        obj = self.small('"测试甲"')
        # 128 names pass the iterable bound, but their warnings against the
        # complete default PLAY table exceed the independent output ceiling.
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.owner.inspect([('p', obj)], iter(['测试乙']*128))
        for bad in ('test\0tail', '\ud800'):
            with self.assertRaises(Invalid):
                self.owner.protected_hit('"测试甲"', bad)

    def test_local_wake_order_and_native_normalization_are_preserved(self):
        obj = self.small('"小 明 小 明！" OR "测试甲"')
        report = json.loads(self.owner.inspect([('p', obj)], ['测试乙', '小明小明']).report)
        found = self.issues(report, 'protected_name')
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]['wake_index'], found[0]['branch']), (1, 0))
        self.assertFalse(report['saveable'])

    def test_existing_pinyin_scorer_warns_on_condition_literal(self):
        obj = self.small('"小明小明" OR "测试甲"')
        report = json.loads(self.owner.inspect([('p', obj)], ['小智小智']).report)
        found = self.issues(report, 'pronunciation_near')
        self.assertTrue(any(i.get('wake_index') == 0 and
            i['locations'][0].get('branch') == 0 and i['basis'] == 'complete_phrase' for i in found))
        self.assertAlmostEqual(self.owner.threshold, .6)

    def test_fixed_text_only_and_unknown_pronunciation_never_certify_dynamic(self):
        obj = self.small('("小明小明" OR "😀"){query}')
        report = json.loads(self.owner.inspect([('p', obj)], ['小智小智']).report)
        self.assertTrue(any(i.get('wake_index') == 0 and i['basis'] == 'fixed_text'
            for i in self.issues(report, 'pronunciation_near')))
        self.assertTrue(any(i['locations'][0].get('branch') == 1
            for i in self.issues(report, 'pronunciation_unchecked')))
        self.assertFalse(report['complete'])
        self.assertFalse(report['protected_expression_checks']['negative_proof'])

    def test_and_condition_pronunciation_never_concatenates_conditions(self):
        obj = self.small('"小明" AND "小明"')
        report = json.loads(self.owner.inspect([('p', obj)], ['小明小明']).report)
        near = [i for i in self.issues(report, 'pronunciation_near') if i.get('wake_index') == 0]
        score = self.owner.pronunciation('小明', '小明小明')
        if score is not None and score >= self.owner.threshold:
            self.assertEqual({i['locations'][0]['condition'] for i in near}, {0, 1})
        else:
            self.assertFalse(near)
        self.assertFalse(self.issues(report, 'protected_name'))

    def test_simple_reports_views_and_original_errors_remain(self):
        obj = self.small('小爱同学,测试甲,测试甲')
        original = self.original.inspect([('p', obj)])
        result = self.owner.inspect([('p', obj)])
        report = json.loads(result.report)
        meta = report.pop('protected_expression_checks')
        self.assertFalse(meta['negative_proof'])
        self.assertEqual(report, json.loads(original.report))
        self.assertEqual(result.views, original.views)

    def test_independent_official_local_play_ctl_scopes_and_ordinals(self):
        obj = self.small('"小爱同学"', **{'LX06-LOCAL-CHANNEL': '"小爱同学"',
            'LX06-QISHUI-CTL': '测试甲 => play query=测试甲\n"小爱同学" => play query=测试乙'})
        report = json.loads(self.owner.inspect([('p', obj)]).report)
        found = self.issues(report, 'protected_name')
        locs = [i['locations'][0] for i in found]
        self.assertEqual({i['field'] for i in locs}, {'official', 'local', 'ctl_rows'})
        self.assertEqual(next(i['row'] for i in locs if i['field'] == 'ctl_rows'), 1)
        self.assertFalse(report['runtime_authorized'])

    def test_budget_exhaustion_is_pending_and_all_limits_validate(self):
        _, report = self.inspect('"小爱同学"', protected_budget=1)
        self.assertTrue(self.issues(report, 'expression_protected_budget_unchecked'))
        self.assertEqual(report['protected_expression_checks']['operations'], 1)
        self.assertFalse(report['complete'])
        for key, values in (('protected_budget', (0, True, 100001)),
                            ('protected_match_budget', (0, True, 1000001))):
            for value in values:
                with self.assertRaises(Invalid):
                    self.inspect('测试甲', **{key: value})
        obj = self.small('测试甲')
        for key, values in (('local_wakes', ['测试甲']*129),):
            with self.assertRaisesRegex(Invalid, 'wake_capacity'):
                self.owner.inspect([('p', obj)], **{key: iter(values)})
        with self.assertRaisesRegex(Invalid, 'view_capacity'):
            self.owner.inspect(iter([('p', obj)]*129))

    def test_match_steps_and_allocation_failure_are_pending_not_miss(self):
        _, report = self.inspect('小{a} AND 小爱{b}', protected_match_budget=1)
        self.assertTrue(self.issues(report, 'expression_protected_match_unchecked'))
        self.assertFalse(self.issues(report, 'protected_name'))
        self.lib.gpr_test_fault(1)
        _, report = self.inspect('"小爱同学"')
        self.assertTrue(self.issues(report, 'expression_protected_match_unchecked'))
        self.assertFalse(report['complete'])
        self.lib.gpr_test_fault(0)
        self.assertTrue(self.issues(self.inspect('"小爱同学"')[1], 'protected_name'))

    def test_native_atomic_failures_list_program_and_original_save_gate(self):
        out = review._Hit()
        C.memset(C.byref(out), 0x5a, C.sizeof(out))
        before = bytes(out)
        for phrase, word, budget in ((None, b'x', 1000000), (b'x', None, 1000000),
                (b'bad{', b'x', 1000000), (b'x', b'x', 0),
                ('小爱同学 OR 订{names*}'.encode(), '小爱同学'.encode(), 1000000)):
            self.assertLess(self.lib.gpr_resolve(phrase, word, budget, C.byref(out)), 0)
            self.assertEqual(bytes(out), before)
        self.lib.gpr_test_fault(1)
        self.assertEqual(self.lib.gpr_resolve(b'x', b'x', 1000000, C.byref(out)), -2)
        self.assertEqual(bytes(out), before)
        self.lib.gpr_test_fault(0)
        self.assertIsNone(self.owner.protected_hit('小爱同学 OR 订{names*}', '小爱同学'))
        self.load(self.outer(overrides={'小爱通道唤醒词': '小爱同学 OR 订{names*}'}), rc=-1)

    def test_full_capacity_no_reparse_or_model_no_record_or_fd_leak(self):
        obj = self.load()
        before = [self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)]
        fds = len(os.listdir('/proc/self/fd'))
        result = self.owner.inspect([('p', obj)], pair_budget=1)
        report = json.loads(result.report)
        self.assertEqual(report['sources'][0]['declared_counts'], [280, 280, 224, 292])
        self.assertFalse(self.record.exists())
        self.assertEqual(len(os.listdir('/proc/self/fd')), fds)
        self.assertEqual([self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)], before)

    def test_combined_exact_bytes_minus_one_privacy_and_owned_lifetime(self):
        obj = self.small('小{a} AND 小爱{b}')
        entries = [('private_name', obj)]
        result = self.owner.inspect(entries)
        total = len(result.report) + sum(map(len, result.views))
        self.assertEqual(self.owner.inspect(entries, output_budget=total), result)
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.owner.inspect(entries, output_budget=total-1)
        for text in ('private_name', '小爱同学', '小爱', '{a}', '{b}', '同学'):
            self.assertNotIn(text.encode(), result.report)
        for _ in range(3):
            self.assertEqual(self.owner.inspect(entries), result)
        self.doCleanups()
        self.assertTrue(json.loads(result.report)['issues'])
        self.assertEqual(json.loads(result.views[0])['channel']['official'], '小{a} AND 小爱{b}')

    def test_native_normal_sanitized_unique_matcher_and_fixture_guard(self):
        symbols = subprocess.run(['nm', '-D', '--defined-only', str(self.work/'protected-review.so')],
                                 capture_output=True, check=True).stdout
        for name in ('lx06_template_match', 'lx06_expr_compile', 'lx06_expr_template_match'):
            self.assertEqual(symbols.count((' '+name+'\n').encode()), 1)
        for binary in self.runners:
            run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=60,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual(run.stderr, '')
            self.outputs.append(dict(binary=binary.name, stdout=run.stdout))
        flags = [f for f in self.flags if f != '-DLX06_PROTECTED_EXPRESSION_REVIEW_FIXTURE']
        run = subprocess.run([*flags, '-fsyntax-only', self.sources[1]], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'protected expression review is fixture-only', run.stderr)


if __name__ == '__main__':
    unittest.main()
