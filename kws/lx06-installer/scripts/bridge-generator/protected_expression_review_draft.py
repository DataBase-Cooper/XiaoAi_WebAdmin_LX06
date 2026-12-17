"""Host-only protected-name positives from the SAME expression snapshot.

The existing full native matcher supplies branch/capture COUNT, never captures.
The existing pronunciation owner scores native-lowered condition fixed text.
Original pending warnings survive. This is not an exhaustive expression proof,
new matcher/parser, acoustic acceptance, save transaction, or runtime grant.
"""
import ctypes as C
from functools import lru_cache
import json

from expression_review_draft import ExpressionReviewOwner, Inspection, OUTPUT_BYTES
from settings_draft import Invalid, bounded

LX06_TEST_FIXTURE_ONLY = True


class _Hit(C.Structure):
    _fields_ = [(name, C.c_int) for name in ('kind', 'branch', 'variables')]


class _Budget(Exception):
    pass


class ProtectedExpressionReviewOwner(ExpressionReviewOwner):
    def __init__(self, library):
        super().__init__(library)
        self.lib.gpr_resolve.argtypes = [C.c_char_p, C.c_char_p, C.c_uint, C.POINTER(_Hit)]
        self.lib.gpr_hit_size.restype = C.c_size_t
        if self.lib.gpr_hit_size() != C.sizeof(_Hit):
            raise Invalid('analysis_protected_owner')

    def protected_hit(self, phrase, word, budget=1000000):
        if type(budget) is not int or not 1 <= budget <= 1000000:
            raise Invalid('analysis_protected_match_budget')
        bounded(phrase, 'phrase')
        bounded(word, 'wake_phrase')
        out = _Hit()
        rc = self.lib.gpr_resolve(phrase.encode('utf-8'), word.encode('utf-8'), budget, C.byref(out))
        if rc:
            if rc in (-2, -3):
                return None  # allocation/steps/list pending; never a negative
            raise Invalid('analysis_protected_expression')
        if (out.kind not in (0, 1, 2, 4) or not -1 <= out.branch < 64
                or not 0 <= out.variables <= 4
                or (out.kind == 2 and out.branch < 0)):
            raise Invalid('analysis_protected_owner')
        return out.kind, out.branch, out.variables

    def protected_names(self, phrase, word, budget):
        """Positive classifications and uncertainty; no negative proof."""
        resolved = self.protected_hit(phrase, word, budget)
        if resolved is None:
            return (), True
        kind, branch, variables = resolved
        return (((branch, variables, 'native_selected_branch'),)
                if kind in (1, 2) else ()), False

    def inspect(self, entries, local_wakes=(), *, output_budget=OUTPUT_BYTES,
                pair_budget=250000, state_budget=100000, witness_budget=4096,
                protected_budget=4096, protected_match_budget=1000000):
        if type(protected_budget) is not int or not 1 <= protected_budget <= 100000:
            raise Invalid('analysis_protected_budget')
        if type(protected_match_budget) is not int or not 1 <= protected_match_budget <= 1000000:
            raise Invalid('analysis_protected_match_budget')
        # Bound both caller iterables before native work, including generators.
        inputs, wakes = [], []
        for entry in entries:
            if len(inputs) == 128:
                raise Invalid('view_capacity')
            inputs.append(entry)
        for word in local_wakes:
            if len(wakes) == 128:
                raise Invalid('wake_capacity')
            wakes.append(word)
        base = super().inspect(inputs, tuple(wakes), output_budget=output_budget,
                               pair_budget=pair_budget, state_budget=state_budget,
                               witness_budget=witness_budget)
        report = json.loads(base.report)
        remaining = output_budget - len(base.report) - sum(map(len, base.views))
        issues, operations = self._protected(inputs, tuple(wakes) + ('小爱同学',),
            protected_budget, protected_match_budget, remaining)
        report['issues'].extend(issues)
        report['saveable'] = report['saveable'] and not any(i['severity'] == 'error' for i in issues)
        report['complete'] = report['complete'] and not any(i['severity'] == 'pending' for i in issues)
        report['protected_expression_checks'] = dict(operations=operations, negative_proof=False)
        encoded = json.dumps(report, ensure_ascii=False, separators=(',', ':'),
                             allow_nan=False).encode('utf-8')
        if len(encoded) + sum(map(len, base.views)) > output_budget:
            raise Invalid('analysis_output_capacity')
        return Inspection(base.views, encoded)

    def _protected(self, entries, protected, budget, match_budget, output_bytes):
        scripts, apps, channels, issues = {}, {}, set(), []
        operations, issue_bytes = 0, 0
        normalized = tuple(self.normalize(word) for word in protected)

        def spend():
            nonlocal operations
            if operations == budget:
                raise _Budget()
            operations += 1

        @lru_cache(maxsize=4096)
        def shapes(phrase):
            spend()
            return self.condition_branches(phrase)

        @lru_cache(maxsize=8192)
        def hit(phrase, word):
            spend()
            return self.protected_names(phrase, word, match_budget)

        @lru_cache(maxsize=8192)
        def pronunciation(text, word):
            spend()
            return self.pronunciation(text, word)

        def issue(kind, severity, location=None, **extra):
            nonlocal issue_bytes
            item = dict(kind=kind, severity=severity,
                        locations=[] if location is None else [location], **extra)
            # Refuse while accumulating, as well as at final aggregate encode.
            # Final metadata/commas are included by the final exact byte check.
            issue_bytes += len(json.dumps(item, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
            if issue_bytes > output_bytes:
                raise Invalid('analysis_output_capacity')
            issues.append(item)

        def declarations():
            for script_id, snapshot in entries:
                p, _ = self.capture_snapshot(snapshot, script_id)
                script = scripts.setdefault(p.script, str(len(scripts)))
                app = str(sum(s == p.script for s, _ in apps))
                apps[p.script, p.app] = app
                for scope, field in enumerate(('official', 'local', 'play', 'ctl_rows')):
                    if scope < 2:
                        key = p.script, field
                        if key in channels:
                            continue
                        channels.add(key)
                    for row, alias, phrase in p.scopes[scope]:
                        yield dict(script=script, app=app, field=field, row=row, alias=alias), phrase
                # Original legacy controls remain governed by the original
                # policy, including analysis_control_pending. No reinterpretation.

        try:
            for location, phrase in declarations():
                syntax, branches = shapes(phrase)
                if not syntax:
                    continue  # old simple warnings are not duplicated
                if any(branch is None for branch in branches):
                    issue('expression_protected_unsupported', 'pending', location)
                    continue
                for index, word in enumerate(protected):
                    positives, unchecked = hit(phrase, word)
                    if unchecked:
                        issue('expression_protected_match_unchecked', 'pending', location, wake_index=index)
                    for branch, variables, basis in positives:
                        issue('protected_name' if not variables else 'protected_wake_overlap',
                              'error' if not variables else 'warning', location,
                              wake_index=index, branch=branch, basis=basis)
                # AND conditions are separate complete anchored patterns.
                # Never concatenate conditions/branches into an invented word.
                for branch, conditions in enumerate(branches):
                    for condition, pattern in enumerate(conditions):
                        loc = dict(location, branch=branch, condition=condition)
                        fixed = ''.join(s for s, _, _ in pattern.segments if s is not None)
                        for index, word in enumerate(normalized):
                            score = pronunciation(fixed, word)
                            if score is None:
                                issue('pronunciation_unchecked', 'pending', loc, wake_index=index)
                            elif score >= self.threshold:
                                issue('pronunciation_near', 'warning', loc, wake_index=index,
                                      basis='fixed_text' if pattern.variables else 'complete_phrase')
                        if pattern.variables:
                            issue('dynamic_pronunciation_unchecked', 'pending', loc)
        except _Budget:
            issue('expression_protected_budget_unchecked', 'pending', examined_operations=operations)
        return issues, operations
