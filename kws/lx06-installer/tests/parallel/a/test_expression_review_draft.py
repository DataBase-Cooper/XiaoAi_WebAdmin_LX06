"""Supplement current snapshot warnings with native-confirmed OR witnesses."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_generated_settings_review_draft as prior
import expression_review_draft as review
from settings_draft import Invalid

DRAFT = prior.DRAFT


class ExpressionReview(unittest.TestCase):
    build = prior.GeneratedSettingsReview.__dict__['build']
    run_patch = prior.GeneratedSettingsReview.__dict__['run_patch']
    arguments = staticmethod(prior.GeneratedSettingsReview.arguments)
    encoded = staticmethod(prior.GeneratedSettingsReview.encoded)
    outer = prior.GeneratedSettingsReview.outer
    load = prior.GeneratedSettingsReview.load
    small = prior.GeneratedSettingsReview.small

    @classmethod
    def setUpClass(cls):
        prior.GeneratedSettingsReview.setUpClass.__func__(cls)
        old = cls.lib
        cls.inherited_commands = [*cls.inherited_commands, *cls.commands]
        cls.flags += ['-DLX06_EXPRESSION_REVIEW_FIXTURE']
        (cls.work/'test-expression-review.c').write_bytes((DRAFT/'test-expression-review.c').read_bytes())
        cls.sources[1] = str(cls.work/'test-expression-review.c')
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        for name, extra in [('expression-review.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('expression-review-normal', ['-DEXPRESSION_REVIEW_RUNNER']),
                ('expression-review-sanitized', ['-DEXPRESSION_REVIEW_RUNNER', '-O1', '-g',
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
                     'gsv_test_fault', 'gsv_test_match', 'gsr_test_fault'):
            a, b = getattr(old, name), getattr(cls.lib, name)
            b.argtypes, b.restype = a.argtypes, a.restype
        cls.lib.ger_test_fault.argtypes = [C.c_int]
        cls.owner = review.ExpressionReviewOwner(cls.work/'expression-review.so')
        cls.original = prior.review.GeneratedReviewOwner(cls.work/'expression-review.so')

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXPRESSION_REVIEW_REPORT')
        if report:
            generated = Path(report).parent/'generated'
            generated.mkdir(exist_ok=True)
            sources = {}
            for p in cls.work.rglob('*'):
                if p.is_file() and p.suffix in ('.c', '.h', '.inc', '.patch'):
                    relative = p.relative_to(cls.work)
                    dest = generated/relative
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(p.read_bytes())
                    sources[str(relative)] = hashlib.sha256(p.read_bytes()).hexdigest()
            Path(report).write_text(json.dumps(dict(methods=cls.methods, native=cls.outputs,
                commands=cls.commands, inherited_commands=cls.inherited_commands,
                generated_sources_sha256=sources,
                fixture_only=True, integrated=False,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in [cls.work/'expression-review.so', *cls.runners]}), indent=2)+'\n')

    def setUp(self):
        prior.GeneratedSettingsReview.setUp(self)
        self.lib.ger_test_fault(0)

    def tearDown(self):
        self.methods.append(self.id())

    def inspect(self, text, **kwargs):
        obj = self.small(text)
        result = self.owner.inspect([('private_left', obj)], **kwargs)
        return result, json.loads(result.report)

    def issues(self, report, kind):
        return [i for i in report['issues'] if i['kind'] == kind]

    def test_or_same_script_tie_and_original_pending_retained(self):
        _, report = self.inspect('(播放 OR 点播){query},点播{song}')
        found = self.issues(report, 'expression_overlap')
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['runtime'], 'earlier_row')
        self.assertEqual([l['row'] for l in found[0]['locations']], [0, 1])
        self.assertFalse(report['complete'])
        self.assertTrue(self.issues(report, 'expression_analysis_unchecked'))

    def test_cross_script_or_tie_is_actual_reject(self):
        a, b = self.small('(播放 OR 点播){query}'), self.small('点播{song}')
        result = self.owner.inspect([('private_left', a), ('private_right', b)])
        report = json.loads(result.report)
        found = self.issues(report, 'cross_script_expression_overlap')
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['runtime'], 'reject')
        self.assertEqual([l['script'] for l in found[0]['locations']], ['0', '1'])
        self.assertFalse(report['runtime_authorized'])

    def test_quotes_are_template_layer_not_exact_or_normalized_duplicate(self):
        _, report = self.inspect('"测试甲",测试甲')
        self.assertTrue(self.issues(report, 'expression_exact_precedence'))
        self.assertFalse(self.issues(report, 'duplicate_phrase'))
        _, report = self.inspect('"测试甲",(测试甲 OR 测试乙)')
        self.assertTrue(self.issues(report, 'expression_overlap'))

    def test_same_expression_compares_matching_branch_without_shape_alias(self):
        _, report = self.inspect('(播放 OR 点播){query},(播放 OR 点播){query}')
        self.assertEqual(len(self.issues(report, 'expression_overlap')), 1)

    def test_both_or_alternatives_and_escaped_literal(self):
        _, report = self.inspect('(播放 OR 点播){query},(听 OR 点播){song}')
        self.assertTrue(self.issues(report, 'expression_overlap'))
        _, shapes = self.owner.branches('"甲\\\"乙"{query}')
        self.assertEqual(shapes[0].segments[0][0], '甲"乙')

    def test_native_maximums_and_nine_segments_are_not_truncated(self):
        _, branches = self.owner.branches('甲{a}乙{b}丙{c}丁{query}戊')
        self.assertEqual(len(branches[0].segments), 9)
        self.assertEqual([m for v, _, m in branches[0].segments if v is None], [64]*4)
        _, branches = self.owner.branches('(甲 OR 乙){song}丙{artist}')
        self.assertEqual([m for v, _, m in branches[0].segments if v is None], [32, 32])

    def test_unequal_actual_scores_not_mislabeled_as_tie(self):
        _, report = self.inspect('(播放 OR 点播){query},点播晴{song}')
        self.assertFalse(self.issues(report, 'expression_overlap'))
        self.assertFalse(report['complete'])
        self.assertFalse(report['expression_witnesses']['negative_proof'])

    def test_disjoint_and_and_remain_pending_never_safe(self):
        for text in ('(播放 OR 点播){query},听{song}', '甲{query} AND 乙{song},"测试甲"'):
            _, report = self.inspect(text)
            self.assertFalse(self.issues(report, 'expression_overlap'))
            self.assertFalse(report['complete'])
            self.assertTrue(self.issues(report, 'expression_analysis_unchecked'))
        # The runtime refuses lists in ANY branch, including a scalar OR arm.
        _, shapes = self.owner.branches('订{names*}的票 OR 放弃')
        self.assertEqual(shapes, (None, None))

    def test_original_simple_report_and_views_unchanged_except_witness_metadata(self):
        obj = self.small('播放{query},播{song}天,测试甲,测试甲')
        before = self.original.inspect([('p', obj)])
        after = self.owner.inspect([('p', obj)])
        report = json.loads(after.report)
        self.assertEqual(report.pop('expression_witnesses'), dict(examined=0, negative_proof=False))
        self.assertEqual(report, json.loads(before.report))
        self.assertEqual(before.views, after.views)

    def test_full_defaults_capacity_and_no_reparse_or_model_callbacks(self):
        obj = self.load()
        before = [self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)]
        result = self.owner.inspect([('p', obj)], pair_budget=1)
        report = json.loads(result.report)
        self.assertEqual(report['sources'][0]['declared_counts'], [280, 280, 224, 292])
        self.assertEqual(report['expression_witnesses']['examined'], 0)
        self.assertEqual([self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)], before)
        with self.assertRaisesRegex(Invalid, 'candidate_capacity'):
            self.owner.inspect([(str(i), obj) for i in range(4)], pair_budget=1, witness_budget=1)

    def test_witness_and_state_budget_pending(self):
        _, report = self.inspect('(甲 OR 乙){query},(丙 OR 乙){song}', witness_budget=1)
        self.assertTrue(self.issues(report, 'expression_witness_budget_unchecked'))
        self.assertEqual(report['expression_witnesses']['examined'], 1)
        _, report = self.inspect('(播放 OR 点播){query},点播{song}', state_budget=1)
        self.assertFalse(self.issues(report, 'expression_overlap'))
        self.assertFalse(report['complete'])
        for budget in (0, True, 100001):
            with self.assertRaisesRegex(Invalid, 'analysis_witness_budget'):
                self.inspect('测试甲', witness_budget=budget)

    def test_pair_budget_and_owned_results_after_source_close(self):
        obj = self.small('(播放 OR 点播){query},点播{song}')
        fds = len(os.listdir('/proc/self/fd'))
        before = self.lib.gs_test_stat(0)
        result = self.owner.inspect([('p', obj)], pair_budget=1)
        report = json.loads(result.report)
        self.assertTrue(self.issues(report, 'expression_pair_budget_unchecked'))
        self.assertFalse(report['complete'])
        for _ in range(4):
            self.assertEqual(self.owner.inspect([('p', obj)], pair_budget=1), result)
            self.assertEqual(len(os.listdir('/proc/self/fd')), fds)
            self.assertEqual(self.lib.gs_test_stat(0), before)
        # All report/view bytes are owned by Python, with no native loans.
        self.doCleanups()
        self.assertEqual(json.loads(result.report), report)
        self.assertEqual(json.loads(result.views[0])['channel']['official'],
                         '(播放 OR 点播){query},点播{song}')

    def test_augmented_combined_output_exact_and_minus_one(self):
        result, _ = self.inspect('(播放 OR 点播){query},点播{song}')
        total = len(result.report)+sum(map(len, result.views))
        self.assertEqual(self.inspect('(播放 OR 点播){query},点播{song}', output_budget=total)[0], result)
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.inspect('(播放 OR 点播){query},点播{song}', output_budget=total-1)

    def test_report_never_contains_witness_phrase_or_private_identifier(self):
        result, _ = self.inspect('(播放 OR 点播){query},点播{song}')
        for text in ('播放', '点播', 'query', 'song', 'private_left', 'fixture'):
            self.assertNotIn(text.encode(), result.report)
        self.assertFalse(self.record.exists())

    def test_native_failures_leave_output_and_snapshot_reusable(self):
        out = review._Shape()
        C.memset(C.byref(out), 0x5a, C.sizeof(out))
        before = bytes(out)
        for phrase, index in ((None, 0), (b'bad{', 0), ('"甲"'.encode(), 2)):
            self.assertLess(self.lib.ger_describe(phrase, index, C.byref(out)), 0)
            self.assertEqual(bytes(out), before)
        for fault in range(1, 5):
            self.lib.ger_test_fault(fault)
            self.assertEqual(self.lib.ger_describe(b'test', 0, C.byref(out)), -2)
            self.assertEqual(bytes(out), before)
        self.lib.ger_test_fault(1)
        obj = self.small('(播放 OR 点播){query},点播{song}')
        with self.assertRaisesRegex(Invalid, 'analysis_capacity'):
            self.owner.inspect([('p', obj)])
        self.lib.ger_test_fault(0)
        self.assertTrue(self.issues(json.loads(self.owner.inspect([('p', obj)]).report), 'expression_overlap'))

    def test_controls_and_apps_keep_original_scope_and_ordinals(self):
        a = self.small('(播放 OR 点播){query}', **{'LX06-QISHUI-CTL': '点播{song} => play song={song}'})
        report = json.loads(self.owner.inspect([('p', a)]).report)
        self.assertFalse(self.issues(report, 'expression_overlap'))  # independent scopes
        a = self.small('测试甲', **{'LX06-QISHUI-CTL': '(播放 OR 点播){query} => play query={query}\n点播{song} => play song={song}'})
        report = json.loads(self.owner.inspect([('p', a)]).report)
        found = self.issues(report, 'expression_overlap')
        self.assertEqual([l['row'] for l in found[0]['locations']], [0, 1])
        self.assertTrue(all(l['field'] == 'ctl_rows' for l in found[0]['locations']))

    def test_native_sanitized_and_fixture_guard(self):
        symbols = subprocess.run(['nm', '-D', '--defined-only', str(self.work/'expression-review.so')],
                                 capture_output=True, check=True).stdout
        for name in ('lx06_template_match', 'lx06_expr_compile', 'lx06_expr_template_match'):
            self.assertEqual(symbols.count((' '+name+'\n').encode()), 1)
        for binary in self.runners:
            run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=60,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual(run.stderr, '')
            self.outputs.append(dict(binary=binary.name, stdout=run.stdout))
        flags = [f for f in self.flags if f != '-DLX06_EXPRESSION_REVIEW_FIXTURE']
        run = subprocess.run([*flags, '-fsyntax-only', self.sources[1]], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'expression review is fixture-only', run.stderr)


if __name__ == '__main__':
    unittest.main()
