"""Host-only condition pronunciation warnings from the SAME native snapshot.

Native compiler lowering and the existing pinyin scorer own all text semantics.
Comparisons are condition-level hints, never whole-expression/acoustic proofs.
Legacy controls remain fixed text. No source parser, matcher or runtime grant.
"""
from functools import lru_cache
from itertools import combinations
import json

from static_branch_review_draft import StaticBranchReviewOwner
from generated_review_draft import Inspection, OUTPUT_BYTES
from preflight_draft import Pattern
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class _Limit(Exception):
    pass


class ExpressionPronunciationReviewOwner(StaticBranchReviewOwner):
    def inspect(self, entries, local_wakes=(), *, output_budget=OUTPUT_BYTES,
                pair_budget=250000, state_budget=100000, witness_budget=4096,
                protected_budget=4096, protected_match_budget=1000000,
                pronunciation_budget=4096):
        if type(pronunciation_budget) is not int or not 1 <= pronunciation_budget <= 100000:
            raise Invalid('analysis_pronunciation_budget')
        inputs = []
        for entry in entries:
            if len(inputs) == 128:
                raise Invalid('view_capacity')
            inputs.append(entry)
        base = super().inspect(inputs, local_wakes, output_budget=output_budget,
            pair_budget=pair_budget, state_budget=state_budget, witness_budget=witness_budget,
            protected_budget=protected_budget, protected_match_budget=protected_match_budget)
        projections = [self.capture_snapshot(obj, script)[0] for script, obj in inputs]
        remaining = output_budget - len(base.report) - sum(map(len, base.views))
        issues, counters = self._pronunciation_pairs(projections, pair_budget,
                                                     pronunciation_budget, remaining)
        report = json.loads(base.report)
        report['issues'].extend(issues)
        report['complete'] = report['complete'] and not any(i['severity'] == 'pending' for i in issues)
        # These are warnings/pending only. Preserve saveable and every old issue.
        report['expression_pronunciation_checks'] = dict(**counters, negative_proof=False)
        encoded = json.dumps(report, ensure_ascii=False, separators=(',', ':'),
                             allow_nan=False).encode('utf-8')
        if len(encoded) + sum(map(len, base.views)) > output_budget:
            raise Invalid('analysis_output_capacity')
        return Inspection(base.views, encoded)

    @staticmethod
    def _groups(projections):
        # Mirror the existing analyzer's ordinal scopes; no declaration parsing.
        scripts, apps, channels, controls, groups = {}, {}, {}, {}, []
        for p in projections:
            script = scripts.setdefault(p.script, str(len(scripts)))
            app = str(sum(s == p.script for s, _ in apps))
            apps[p.script, p.app] = app

            def declaration(field, row, alias, phrase, legacy=False):
                return (dict(script=script, app=app, field=field, row=row, alias=alias), phrase, legacy)

            for scope, field in ((0, 'official'), (1, 'local')):
                key = script, field
                if key not in channels:
                    channels[key] = [declaration(field, *item) for item in p.scopes[scope]]
            groups.append([declaration('play', *item) for item in p.scopes[2]])
            group = controls.setdefault(script, [])
            group.extend(declaration('ctl_rows', *item) for item in p.scopes[3])
            for field, phrases in zip(('exit', 'hangup', 'bargein'), p.controls):
                group.extend(declaration(field, 0, alias, phrase, True)
                             for alias, phrase in enumerate(phrases))
        groups += list(controls.values())
        groups += [[d for (_, f), items in channels.items() if f == field for d in items]
                   for field in ('local', 'official')]
        return groups

    def _pronunciation_pairs(self, projections, pair_budget, budget, output_bytes):
        issues, issue_bytes, operations, pairs, comparisons = [], 0, 0, 0, 0

        def spend():
            nonlocal operations
            if operations == budget:
                raise _Limit()
            operations += 1

        @lru_cache(maxsize=4096)
        def shapes(phrase, legacy):
            spend()
            if legacy:
                # EXIT/HANGUP/BARGEIN are fixed aliases, not expression source.
                text = self.normalize(phrase)
                return False, ((Pattern(((text, len(text), len(text)),), len(text), 0),),)
            return self.condition_branches(phrase)

        @lru_cache(maxsize=8192)
        def pronunciation(left, right):
            return self.pronunciation(left, right)

        def issue(kind, severity, locations=(), **extra):
            nonlocal issue_bytes
            item = dict(kind=kind, severity=severity, locations=list(locations), **extra)
            issue_bytes += len(json.dumps(item, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
            if issue_bytes > output_bytes:
                raise Invalid('analysis_output_capacity')
            issues.append(item)

        def conditions(branches, location):
            for branch, patterns in enumerate(branches):
                for condition, pattern in enumerate(patterns):
                    yield (dict(location, branch=branch, condition=condition),
                           ''.join(s for s, _, _ in pattern.segments if s is not None),
                           bool(pattern.variables))

        try:
            for group in self._groups(projections):
                for (ll, left, legacy_left), (rl, right, legacy_right) in combinations(group, 2):
                    if pairs == pair_budget:
                        issue('expression_pronunciation_pairs_unchecked', 'pending', examined_pairs=pairs)
                        raise _Limit()
                    pairs += 1
                    ls, lb = shapes(left, legacy_left)
                    rs, rb = shapes(right, legacy_right)
                    if not ls and not rs:
                        continue  # Existing simple warnings remain byte-for-byte.
                    if any(b is None for b in lb + rb):
                        issue('expression_pronunciation_unsupported', 'pending', (ll, rl))
                        continue
                    # OR alternatives and AND conditions stay separate anchored
                    # patterns. Neither side is joined into an invented phrase.
                    for al, a, dynamic_a in conditions(lb, ll):
                        for bl, b, dynamic_b in conditions(rb, rl):
                            spend()  # Even cached/identical comparisons consume budget.
                            comparisons += 1
                            score = pronunciation(a, b)
                            if score is None:
                                issue('expression_pronunciation_unchecked', 'pending', (al, bl))
                            elif score >= self.threshold:
                                issue('expression_pronunciation_near', 'warning', (al, bl),
                                      basis='fixed_text' if dynamic_a or dynamic_b else 'complete_conditions')
                            if dynamic_a or dynamic_b:
                                issue('expression_dynamic_pronunciation_unchecked', 'pending', (al, bl))
        except _Limit:
            if operations == budget:
                issue('expression_pronunciation_budget_unchecked', 'pending', examined_operations=operations)
        return issues, dict(operations=operations, examined_pairs=pairs, comparisons=comparisons)
