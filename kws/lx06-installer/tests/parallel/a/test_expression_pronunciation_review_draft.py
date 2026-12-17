"""Condition hints reuse original lowering/scoring and preserve snapshot policy."""
import json
import os
import unittest

import test_static_branch_review_draft as prior
import expression_pronunciation_review_draft as review
from settings_draft import Invalid


class ExpressionPronunciationReview(prior.StaticBranchReview):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.static = cls.owner
        cls.pair_owner = review.ExpressionPronunciationReviewOwner(cls.work/'static-review.so')

    def setUp(self):
        super().setUp()
        # Inherited regressions exercise the unchanged original static owner;
        # tests defined here exercise the new composition explicitly.
        self.owner = (self.pair_owner if self._testMethodName in type(self).__dict__ else self.static)

    def pair_issues(self, report, kind='expression_pronunciation_near', field='official'):
        return [i for i in self.issues(report, kind)
                if all(l['field'] == field for l in i['locations'])]

    def test_or_pronunciation_has_native_branch_and_condition_ordinals(self):
        _, report = self.inspect('"测试甲" OR "小明小明",小智小智')
        found = self.pair_issues(report)
        self.assertEqual(len(found), 1)
        self.assertEqual([(l['row'], l['branch'], l['condition']) for l in found[0]['locations']],
                         [(0, 1, 0), (1, 0, 0)])
        self.assertEqual(found[0]['basis'], 'complete_conditions')
        self.assertGreaterEqual(self.owner.pronunciation('小明小明', '小智小智'), self.owner.threshold)
        self.assertEqual(report['saveable'], True)
        self.assertFalse(report['complete'])
        self.assertFalse(report['runtime_authorized'])
        self.assertFalse(report['expression_pronunciation_checks']['negative_proof'])

    def test_and_conditions_are_scored_separately_in_native_order(self):
        _, report = self.inspect('"小明" AND "小明",小智小智')
        expected = self.owner.pronunciation('小明', '小智小智')
        found = self.pair_issues(report)
        self.assertEqual(len(found), 2 if expected is not None and expected >= self.owner.threshold else 0)
        if found:
            self.assertEqual([i['locations'][0]['condition'] for i in found], [0, 1])
        _, report = self.inspect('("测试甲" OR "小明小明") AND "小明小明",小智小智')
        self.assertEqual([(i['locations'][0]['branch'], i['locations'][0]['condition'])
            for i in self.pair_issues(report)], [(0, 1), (1, 0), (1, 1)])

    def test_dynamic_fixed_hints_are_pending_even_when_scores_are_low(self):
        _, report = self.inspect('("小明小明" OR "测试甲"){a},小智小智')
        found = self.pair_issues(report)
        self.assertTrue(found)
        self.assertTrue(all(i['basis'] == 'fixed_text' for i in found))
        dynamic = self.pair_issues(report, 'expression_dynamic_pronunciation_unchecked')
        self.assertEqual([i['locations'][0]['branch'] for i in dynamic], [0, 1])
        self.assertFalse(report['complete'])

    def test_two_expressions_unknown_and_over_eight_syllables_do_not_prove_disjoint(self):
        for phrase in ('"😀" OR "测试甲","晴"',
                       '"小明小明小明小明小明","小智小智"'):
            _, report = self.inspect(phrase)
            self.assertTrue(self.pair_issues(report, 'expression_pronunciation_unchecked'))
            self.assertFalse(report['complete'])

    def test_normalization_comes_from_native_lowering_and_no_source_is_scored(self):
        obj = self.small('"小 明 小 明！" OR "测试甲",小智小智')
        seen = []
        scorer = self.owner.pronunciation
        self.owner.pronunciation = lambda a, b: (seen.append((a, b)), scorer(a, b))[1]
        try:
            report = json.loads(self.owner.inspect([('private', obj)]).report)
        finally:
            self.owner.pronunciation = scorer
        self.assertTrue(self.pair_issues(report))
        self.assertIn(('小明小明', '小智小智'), seen)
        self.assertFalse(any(' OR ' in a or '"' in a or '{' in a for a, _ in seen))

    def test_cross_script_channels_compare_but_local_and_official_do_not_mix(self):
        a, b = self.small('"小明小明"'), self.small('小智小智')
        report = json.loads(self.owner.inspect([('a', a), ('b', b)]).report)
        found = self.pair_issues(report)
        self.assertEqual([l['script'] for l in found[0]['locations']], ['0', '1'])
        obj = self.small('"小明小明"', **{'LX06-LOCAL-CHANNEL': '小智小智'})
        report = json.loads(self.owner.inspect([('a', obj)]).report)
        self.assertFalse(self.pair_issues(report))
        self.assertFalse(self.pair_issues(report, field='local'))

    def test_grouping_matches_existing_script_app_and_control_scopes(self):
        from declaration_preflight_draft import Projection
        channels = (((7, 2, '"小明小明"'),), ((8, 3, '小智小智'),))
        a = Projection('private', 'a', (*channels, ((9, 4, '"小明小明"'),),
                       ((10, 5, '"小明小明"'),)), (('小智小智',), (), ()))
        b = Projection('private', 'b', (*channels, ((11, 6, '小智小智'),),
                       ((12, 7, '小智小智'),)), ((), (), ('小智小智',)))
        groups = self.owner._groups([a, b])
        self.assertEqual([len(g) for g in groups], [1, 1, 4, 1, 1])
        self.assertEqual([g[0][0]['field'] for g in groups],
                         ['play', 'play', 'ctl_rows', 'local', 'official'])
        self.assertEqual([d[0]['app'] for d in groups[2]], ['0', '0', '1', '1'])
        self.assertEqual([d[0]['alias'] for d in groups[2]], [5, 0, 7, 0])
        issues, _ = self.owner._pronunciation_pairs([a, b], 100, 100, 20000)
        self.assertTrue(any(i['kind'] == 'expression_pronunciation_near' and
            [l['field'] for l in i['locations']] == ['ctl_rows', 'ctl_rows'] for i in issues))
        self.assertFalse(any(l['field'] == 'play' for i in issues for l in i['locations']))

    def test_condition_product_agrees_with_existing_scorer_without_ast_claim(self):
        from declaration_preflight_draft import Projection
        left = '("小明小明" OR "豆包豆包") AND "小智小智"'
        right = '"小知小知" OR "小明小明"'
        fake = Projection('p', 'a', (((0, 0, left), (1, 0, right)), (), (), ()), ((), (), ()))
        issues, counts = self.owner._pronunciation_pairs([fake], 100, 100, 20000)
        a, b = self.owner.condition_branches(left)[1], self.owner.condition_branches(right)[1]
        expected = []
        for i, patterns in enumerate(a):
            for j, p in enumerate(patterns):
                for k, others in enumerate(b):
                    for n, q in enumerate(others):
                        x = ''.join(t for t, _, _ in p.segments if t is not None)
                        y = ''.join(t for t, _, _ in q.segments if t is not None)
                        score = self.static.pronunciation(x, y)
                        if score is not None and score >= self.static.threshold:
                            expected.append((i, j, k, n))
        actual = [tuple(v for l in issue['locations'] for v in (l['branch'], l['condition']))
                  for issue in issues if issue['kind'] == 'expression_pronunciation_near']
        self.assertEqual(actual, expected)
        self.assertEqual(counts['comparisons'], 8)

    def test_legacy_fixed_controls_are_in_same_ctl_scope_and_keep_aliases(self):
        obj = self.small('测试甲', **{'LX06-QISHUI-CTL': '"小明小明" => play query=测试甲',
            'LX06-QISHUI-BARGEIN': '测试乙|小智小智', 'LX06-EXIT-QISHUI': '小智小智'})
        report = json.loads(self.owner.inspect([('private', obj)]).report)
        found = self.issues(report, 'expression_pronunciation_near')
        self.assertEqual([(i['locations'][1]['field'], i['locations'][1]['alias']) for i in found],
                         [('exit', 0), ('bargein', 1)])
        self.assertTrue(all(i['locations'][0]['field'] == 'ctl_rows' for i in found))
        self.assertTrue(all(i['basis'] == 'complete_conditions' for i in found))
        # Literal controls go only through the original text normalizer.
        from declaration_preflight_draft import Projection
        fake = Projection('p', 'a', ((), (), (), ((0, 0, '"小明小明"'),)),
                          (('小明 OR 小明',), (), ()))
        calls = []
        compiler = self.owner.condition_branches
        self.owner.condition_branches = lambda s: (calls.append(s), compiler(s))[1]
        try:
            self.owner._pronunciation_pairs([fake], 100, 100, 10000)
        finally:
            self.owner.condition_branches = compiler
        self.assertEqual(calls, ['"小明小明"'])
        fake = Projection('p', 'a', ((), (), (), ((0, 0, '"小明小明"'),)),
                          ((), ('小智小智',), ()))
        issues, _ = self.owner._pronunciation_pairs([fake], 100, 100, 10000)
        self.assertTrue(any(i['kind'] == 'expression_pronunciation_near' and
            i['locations'][1]['field'] == 'hangup' for i in issues))
        self.load(self.outer(overrides={'LX06-QISHUI-EXIT': '小智小智'}), rc=-1)

    def test_original_simple_reports_and_all_base_issues_and_views_are_preserved(self):
        for phrase in ('小明小明,小智小智', '"测试甲" OR "测试乙",测试丙',
                       '(小{a}同学 AND 小爱{b}) OR 小爱同学'):
            obj = self.small(phrase)
            old = self.static.inspect([('private', obj)])
            result = self.owner.inspect([('private', obj)])
            a, b = json.loads(old.report), json.loads(result.report)
            self.assertEqual(result.views, old.views)
            self.assertEqual(b['issues'][:len(a['issues'])], a['issues'])
            self.assertEqual(a['saveable'], b['saveable'])
            for key in a.keys() - {'issues', 'complete'}:
                self.assertEqual(a[key], b[key])
            if phrase == '小明小明,小智小智':
                b.pop('expression_pronunciation_checks')
                self.assertEqual(a, b)

    def test_operations_count_cached_comparisons_and_exhaustion_is_pending(self):
        _, report = self.inspect('"小明小明",小智小智', pronunciation_budget=1)
        self.assertEqual(report['expression_pronunciation_checks']['operations'], 1)
        self.assertTrue(self.issues(report, 'expression_pronunciation_budget_unchecked'))
        _, report = self.inspect('"小明小明" OR "小明小明","小智小智" OR "小智小智"')
        found = self.pair_issues(report)
        self.assertEqual(len(found), 4)
        self.assertGreaterEqual(report['expression_pronunciation_checks']['comparisons'], 4)
        for budget in (0, -1, True, 1., 100001):
            with self.assertRaisesRegex(Invalid, 'analysis_pronunciation_budget'):
                self.inspect('测试甲', pronunciation_budget=budget)

    def test_pair_budget_exact_boundary_and_pending_no_partial_proof(self):
        obj = self.small('"小明小明",小智小智')
        result = self.owner.inspect([('private', obj)])
        report = json.loads(result.report)
        n = report['expression_pronunciation_checks']['examined_pairs']
        self.assertEqual(self.owner.inspect([('private', obj)], pair_budget=n), result)
        report = json.loads(self.owner.inspect([('private', obj)], pair_budget=n-1).report)
        self.assertTrue(self.issues(report, 'expression_pronunciation_pairs_unchecked'))
        self.assertFalse(report['complete'])

    def test_exact_combined_output_limit_atomic_refusal_and_privacy_lifetime(self):
        obj = self.small('"小明小明",小智小智')
        result = self.owner.inspect([('private_script', obj)])
        total = len(result.report)+sum(map(len, result.views))
        self.assertEqual(self.owner.inspect([('private_script', obj)], output_budget=total), result)
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.owner.inspect([('private_script', obj)], output_budget=total-1)
        for text in ('private_script', '小明小明', '小智小智', 'query', ' OR '):
            self.assertNotIn(text.encode(), result.report)
        self.doCleanups()
        self.assertTrue(json.loads(result.report)['issues'])
        self.assertIn('小明小明', json.loads(result.views[0])['channel']['official'])

    def test_full_capacity_and_all_inputs_validate_before_early_budget_exit(self):
        obj = self.load()
        before = [self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)]
        fds = len(os.listdir('/proc/self/fd'))
        result = self.owner.inspect([('p', obj)], pair_budget=1, pronunciation_budget=1)
        self.assertEqual(json.loads(result.report)['sources'][0]['declared_counts'], [280, 280, 224, 292])
        self.assertEqual([self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)], before)
        self.assertEqual(len(os.listdir('/proc/self/fd')), fds)
        self.assertFalse(self.record.exists())
        with self.assertRaisesRegex(Invalid, 'view_capacity'):
            self.owner.inspect(iter([('p', obj)]*129), pronunciation_budget=1)
        with self.assertRaisesRegex(Invalid, 'wake_capacity'):
            self.owner.inspect([('p', obj)], iter(['测试甲']*129), pronunciation_budget=1)
        with self.assertRaisesRegex(Invalid, 'duplicate_app_view'):
            self.owner.inspect([('p', obj), ('p', obj)], pronunciation_budget=1)

    def test_list_program_is_unsupported_not_silently_lowered_or_saved(self):
        from declaration_preflight_draft import Projection
        fake = Projection('p', 'a', (((0, 0, '小爱同学 OR 订{names*}'), (1, 0, '测试甲')),
                                     (), (), ()), ((), (), ()))
        issues, counts = self.owner._pronunciation_pairs([fake], 100, 100, 10000)
        self.assertEqual([i['kind'] for i in issues], ['expression_pronunciation_unsupported'])
        self.assertEqual(counts['comparisons'], 0)
        self.load(self.outer(overrides={'小爱通道唤醒词': '小爱同学 OR 订{names*}'}), rc=-1)

    def test_high_branch_product_is_bounded_without_losing_late_branch_ordinals(self):
        # Use an original typed projection to exercise the host analyzer's
        # branch product, independently of snapshot/record text byte limits.
        from declaration_preflight_draft import Projection
        left = ' OR '.join(['"豆包豆包"']*63+['"小明小明"'])
        right = ' OR '.join(['"小智小智"']*64)
        fake = Projection('p', 'a', (((0, 0, left), (1, 0, right)), (), (), ()), ((), (), ()))
        issues, counts = self.owner._pronunciation_pairs([fake], 100, 4098, 524288)
        self.assertEqual(counts['comparisons'], 4096)
        self.assertEqual(counts['operations'], 4098)
        near = [i for i in issues if i['kind'] == 'expression_pronunciation_near']
        self.assertTrue(any([l['branch'] for l in i['locations']] == [63, 63] for i in near))
        self.assertFalse(any(i['severity'] == 'pending' for i in issues))
        issues, counts = self.owner._pronunciation_pairs([fake], 100, 4097, 524288)
        self.assertEqual(counts['comparisons'], 4095)
        self.assertEqual(issues[-1]['kind'], 'expression_pronunciation_budget_unchecked')
        crowded = ' OR '.join(['"小明小明"']*64)
        fake = Projection('p', 'a', (((0, 0, crowded), (1, 0, right)), (), (), ()), ((), (), ()))
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.owner._pronunciation_pairs([fake], 100, 4098, 524288)


if __name__ == '__main__':
    unittest.main()
