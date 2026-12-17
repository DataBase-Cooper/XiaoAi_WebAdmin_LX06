"""Native-confirmed AND witnesses in the original immutable review snapshot."""
import ctypes as C
import json
import os
from itertools import product
import unittest

import test_expression_review_draft as prior
from conjunction_witness_draft import intersection_conditions
from settings_draft import Invalid


class ConjunctionReview(unittest.TestCase):
    build = prior.ExpressionReview.__dict__['build']
    run_patch = prior.ExpressionReview.__dict__['run_patch']
    arguments = staticmethod(prior.ExpressionReview.arguments)
    encoded = staticmethod(prior.ExpressionReview.encoded)
    outer = prior.ExpressionReview.outer
    load = prior.ExpressionReview.load
    small = prior.ExpressionReview.small
    inspect = prior.ExpressionReview.inspect
    issues = prior.ExpressionReview.issues
    setUpClass = classmethod(prior.ExpressionReview.setUpClass.__func__)
    tearDownClass = classmethod(prior.ExpressionReview.tearDownClass.__func__)
    setUp = prior.ExpressionReview.setUp
    tearDown = prior.ExpressionReview.tearDown

    def witness(self, left, right, **kwargs):
        _, a = self.owner.condition_branches(left)
        _, b = self.owner.condition_branches(right)
        return intersection_conditions(a[0] + b[0], self.owner, left, right, **kwargs)

    def test_native_branch_conditions_preserve_order_bounds_and_old_accessor(self):
        syntax, branches = self.owner.condition_branches('(甲 OR 乙){query} AND (甲 OR 乙){song}')
        self.assertTrue(syntax)
        self.assertEqual(len(branches), 4)
        self.assertEqual([len(b) for b in branches], [2]*4)
        self.assertEqual([[c.segments[0][0] for c in b] for b in branches],
                         [['甲', '甲'], ['甲', '乙'], ['乙', '甲'], ['乙', '乙']])
        self.assertEqual([c.segments[1][2] for c in branches[0]], [64, 32])
        self.assertEqual(self.owner.branches('甲{a} AND 甲{b}')[1], (None,))

    def test_same_script_and_overlap_and_original_pending(self):
        _, report = self.inspect('甲{a} AND 甲{b},甲{c}')
        found = self.issues(report, 'expression_overlap')
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['runtime'], 'earlier_row')
        self.assertEqual([l['row'] for l in found[0]['locations']], [0, 1])
        self.assertTrue(self.issues(report, 'expression_analysis_unchecked'))
        self.assertFalse(report['complete'])
        self.assertFalse(report['expression_witnesses']['negative_proof'])

    def test_cross_script_and_tie_is_original_rejection(self):
        a, b = self.small('甲{a} AND 甲{b}'), self.small('甲{c}')
        report = json.loads(self.owner.inspect([('private_a', a), ('private_b', b)]).report)
        found = self.issues(report, 'cross_script_expression_overlap')
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['runtime'], 'reject')
        self.assertEqual([l['script'] for l in found[0]['locations']], ['0', '1'])
        self.assertFalse(report['runtime_authorized'])

    def test_or_cross_product_reaches_last_and_branch(self):
        _, report = self.inspect('(甲 OR 乙){a} AND (甲 OR 乙){b},乙{c}')
        self.assertEqual(len(self.issues(report, 'expression_overlap')), 1)
        _, report = self.inspect('(甲 OR 乙){a} AND (甲 OR 乙){b},乙{c}', witness_budget=3)
        self.assertFalse(self.issues(report, 'expression_overlap'))
        self.assertTrue(self.issues(report, 'expression_witness_budget_unchecked'))

    def test_and_both_sides_same_expression_and_overlap_union_score(self):
        for text in ('甲{a}乙 AND 甲{b}乙,甲{c}乙 AND 甲{d}乙',
                     '甲{a}乙 AND 甲{b}乙,甲{c}乙',
                     '甲{a}乙 AND 甲{b}乙,甲{a}乙 AND 甲{b}乙'):
            _, report = self.inspect(text)
            self.assertEqual(len(self.issues(report, 'expression_overlap')), 1, text)
        _, report = self.inspect('甲{a}乙 AND 甲丙{b},甲{c}乙')
        self.assertFalse(self.issues(report, 'expression_overlap'))  # union 3 versus 2

    def test_and_conditions_anchor_same_input_never_concatenated_or_partial(self):
        for left, right in (('甲{a} AND 乙{b}', '甲{c}乙{d}'),
                            ('甲{a} AND 甲{b}乙', '甲丙')):
            self.assertIsNone(self.witness(left, right))
            _, report = self.inspect(left+','+right)
            self.assertFalse(self.issues(report, 'expression_overlap'))
            self.assertFalse(report['complete'])

    def test_exact_and_quoted_literals_use_original_precedence(self):
        _, report = self.inspect('"测试甲" AND "测试甲",测试甲')
        self.assertEqual(len(self.issues(report, 'expression_exact_precedence')), 1)
        _, report = self.inspect('"测试甲" AND "测试甲","测试甲"')
        self.assertEqual(len(self.issues(report, 'expression_overlap')), 1)

    def test_eight_conditions_and_sixteen_pattern_product(self):
        phrase = ' AND '.join(['甲']*8)
        _, branches = self.owner.condition_branches(phrase)
        self.assertEqual(len(branches[0]), 8)
        self.assertEqual(self.witness(phrase, phrase), '甲')
        _, report = self.inspect(phrase+','+phrase)
        self.assertEqual(len(self.issues(report, 'expression_overlap')), 1)

    def test_nonempty_slots_native_song_max_and_unicode_end_punctuation(self):
        self.assertIsNone(self.witness('甲{a} AND 甲{b}', '甲'))
        left = '甲{query} AND 甲{song}'
        self.assertIsNotNone(self.witness(left, '甲'+'晴'*32))
        self.assertIsNone(self.witness(left, '甲'+'晴'*33))
        self.assertIsNotNone(self.witness('甲{a}乙 AND 甲{b}乙', '甲{c}乙'))
        # The existing normalizer removes terminal punctuation; the search
        # must not offer an invalid terminal representative to the owner.
        self.assertIsNotNone(self.witness('"甲。"{a} AND "甲。"{b}', '"甲。"{c}'))

    def test_nine_segments_and_128_unicode_input_boundary(self):
        phrase = '甲{a}乙{b}丙{c}丁{d}戊 AND "甲x乙x丙x丁x戊"'
        _, branches = self.owner.condition_branches(phrase)
        self.assertEqual(len(branches[0][0].segments), 9)
        self.assertEqual(self.witness(phrase, phrase), '甲x乙x丙x丁x戊')
        text = '甲'+'晴'*64+'乙'+'天'*62
        self.assertEqual(len(text), 128)
        left = '甲{a}乙{b} AND "'+text+'"'
        self.assertEqual(self.witness(left, '"'+text+'"'), text)
        too_long = text+'天'
        with self.assertRaisesRegex(Invalid, 'analysis_expression'):
            self.witness('甲{a}乙{b} AND "'+too_long+'"', '"'+too_long+'"')
        # Each individual literal is legal; their anchored conjunction has
        # a minimum length of 129. It must not be truncated to 128 to match.
        bound = '甲'*65+'{a} AND {b}甲'+'乙'*64
        self.assertIsNone(self.witness(bound, bound))
        within = '甲'*65+'{a} AND {b}甲'+'乙'*63
        self.assertEqual(len(self.witness(within, within)), 128)

    def test_lists_anywhere_keep_entire_program_pending(self):
        phrase = '(订{names*}的票 AND 订{query}) OR 放弃'
        self.assertEqual(self.owner.condition_branches(phrase)[1], (None, None))
        # The retained scalar settings owner already rejects this list-valued
        # channel. Do not bypass that gate to fabricate a review snapshot.
        self.load(self.outer(overrides={'小爱通道唤醒词': phrase+',"放弃"'}), rc=-1)

    def test_small_language_differential_uses_native_full_expressions(self):
        expressions = ('甲{a} AND 甲{b}', '甲{a} AND {b}乙',
                       '(甲 OR 乙){a} AND 甲{b}', '甲{a}乙 AND 甲{b}乙',
                       '甲 AND 乙', '甲{c}')
        inputs = [''.join(chars) for n in range(1, 5) for chars in product('甲乙x', repeat=n)]
        accepted = {e: {s for s in inputs if self.owner.accepts(e, s)} for e in expressions}
        comparisons = 0
        for left in expressions:
            for right in expressions:
                text = self.witness(left, right)
                if accepted[left] & accepted[right]:
                    self.assertIsNotNone(text, (left, right))
                if text is not None:
                    self.assertTrue(self.owner.accepts(left, text))
                    self.assertTrue(self.owner.accepts(right, text))
                comparisons += 1
        self.assertEqual(comparisons, 36)

    def test_product_budget_failure_is_pending_and_input_validation_atomic(self):
        with self.assertRaisesRegex(Invalid, 'analysis_budget_exhausted'):
            self.witness('甲{a} AND 甲{b}', '甲{c}', state_budget=1)
        _, report = self.inspect('甲{a} AND 甲{b},甲{c}', state_budget=1)
        self.assertFalse(self.issues(report, 'expression_overlap'))
        self.assertFalse(report['complete'])
        for budget in (True, 0, 100001):
            with self.assertRaisesRegex(Invalid, 'analysis_budget'):
                self.witness('甲{a} AND 甲{b}', '甲{c}', state_budget=budget)
        for patterns in ((), (None,)*17):
            with self.assertRaisesRegex(Invalid, 'analysis_condition_capacity'):
                intersection_conditions(patterns, self.owner, '甲', '甲')

    def test_native_condition_failures_keep_both_outputs_and_snapshot_reusable(self):
        out, count = prior.review._Shape(), C.c_uint(99)
        C.memset(C.byref(out), 0x5a, C.sizeof(out))
        before = bytes(out)
        for phrase, branch, condition in ((None, 0, 0), (b'bad{', 0, 0),
                                          ('甲 AND 甲'.encode(), 1, 0),
                                          ('甲 AND 甲'.encode(), 0, 2)):
            self.assertLess(self.lib.ger_describe_condition(phrase, branch, condition,
                           C.byref(count), C.byref(out)), 0)
            self.assertEqual((bytes(out), count.value), (before, 99))
        for fault in range(1, 5):
            self.lib.ger_test_fault(fault)
            self.assertEqual(self.lib.ger_describe_condition('甲 AND 甲'.encode(), 0, 1,
                             C.byref(count), C.byref(out)), -2)
            self.assertEqual((bytes(out), count.value), (before, 99))
        self.lib.ger_test_fault(0)
        self.assertEqual(self.witness('甲{a} AND 甲{b}', '甲{c}'), '甲x')

    def test_combined_output_boundary_privacy_and_owned_lifetime(self):
        obj = self.small('甲{a} AND 甲{b},甲{c}')
        before = [self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)]
        fds = len(os.listdir('/proc/self/fd'))
        result = self.owner.inspect([('private_name', obj)])
        total = sum(map(len, result.views)) + len(result.report)
        self.assertEqual(self.owner.inspect([('private_name', obj)], output_budget=total), result)
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.owner.inspect([('private_name', obj)], output_budget=total-1)
        self.assertEqual([self.lib.gs_test_stat(0), self.lib.rr_stat(0), self.lib.rr_stat(1)], before)
        self.assertEqual(len(os.listdir('/proc/self/fd')), fds)
        for text in ('private_name', '甲', '{a}', '{b}', '{c}', '甲x'):
            self.assertNotIn(text.encode(), result.report)
        self.doCleanups()
        self.assertEqual(json.loads(result.views[0])['channel']['official'], '甲{a} AND 甲{b},甲{c}')

    def test_native_normal_sanitized_unique_matcher_and_fixture_guard(self):
        prior.ExpressionReview.test_native_sanitized_and_fixture_guard(self)


if __name__ == '__main__':
    unittest.main()
