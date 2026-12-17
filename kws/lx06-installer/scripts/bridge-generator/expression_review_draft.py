"""Host-only positive expression witnesses from the SAME generated snapshot.

Original warning output (including pending) is retained. OR/AND/quotes are lowered
by the existing native compiler/runtime. Private product walks find witnesses;
the one native matcher confirms actual precedence/arbitration.
No negative proof, runtime grant, new parser, or product entry is introduced.
"""
import ctypes as C
from itertools import combinations
import json

from generated_review_draft import GeneratedReviewOwner, Inspection, OUTPUT_BYTES
from preflight_draft import Pattern, _Segment, intersection
from settings_draft import Invalid
from conjunction_witness_draft import intersection_conditions

LX06_TEST_FIXTURE_ONLY = True


class _Shape(C.Structure):
    _fields_ = [(n, C.c_int) for n in
                ('branches', 'syntax', 'supported', 'count', 'fixed', 'variables')]
    _fields_ += [('segments', _Segment * 9)]


class _BranchOwner:
    """Feed OWNER-lowered shapes to the unchanged witness walk."""
    def __init__(self, owner, left, a, right, b):
        self.owner, self.shapes = owner, {left: a, right: b}

    def describe(self, phrase):
        return self.shapes[phrase]

    def normalize(self, text):
        return self.owner.normalize(text)

    def accepts(self, phrase, text):
        return self.owner.accepts(phrase, text)


class ExpressionReviewOwner(GeneratedReviewOwner):
    def __init__(self, library):
        super().__init__(library)
        self.lib.ger_describe.argtypes = [C.c_char_p, C.c_uint, C.POINTER(_Shape)]
        self.lib.ger_describe_condition.argtypes = [C.c_char_p, C.c_uint, C.c_uint,
                                                  C.POINTER(C.c_uint), C.POINTER(_Shape)]
        self.lib.ger_shape_size.restype = C.c_size_t
        if self.lib.ger_shape_size() != C.sizeof(_Shape):
            raise Invalid('analysis_expression_owner')

    def branches(self, phrase):
        shapes, index, count, syntax = [], 0, 1, False
        while index < count:
            out = _Shape()
            rc = self.lib.ger_describe(phrase.encode('utf-8'), index, C.byref(out))
            if rc:
                raise Invalid('analysis_capacity' if rc == -2 else 'analysis_expression')
            count, syntax = out.branches, bool(out.syntax)
            if not 1 <= count <= 64 or not 0 <= out.count <= 9:
                raise Invalid('analysis_expression_owner')
            shapes.append(Pattern(tuple((None if s.variable else s.literal.decode(),
                                         s.minimum, s.maximum)
                                        for s in out.segments[:out.count]),
                                  out.fixed, out.variables) if out.supported else None)
            index += 1
        return syntax, tuple(shapes)

    def condition_branches(self, phrase):
        """Copy each native branch's complete anchored condition set."""
        branches, index, count, syntax = [], 0, 1, False
        while index < count:
            shapes, condition, total = [], 0, 1
            while condition < total:
                out, conditions = _Shape(), C.c_uint()
                rc = self.lib.ger_describe_condition(phrase.encode('utf-8'), index, condition,
                                                    C.byref(conditions), C.byref(out))
                if rc:
                    raise Invalid('analysis_capacity' if rc == -2 else 'analysis_expression')
                if (not 1 <= out.branches <= 64 or not 1 <= conditions.value <= 8
                        or not 0 <= out.count <= 9
                        or (condition and (conditions.value != total or out.branches != count
                                          or bool(out.syntax) != syntax))):
                    raise Invalid('analysis_expression_owner')
                count, total, syntax = out.branches, conditions.value, bool(out.syntax)
                if not out.supported:
                    shapes = None  # lists anywhere reject the entire original program
                    break
                shapes.append(Pattern(tuple((None if s.variable else s.literal.decode(),
                                             s.minimum, s.maximum)
                                            for s in out.segments[:out.count]),
                                      out.fixed, out.variables))
                condition += 1
            branches.append(tuple(shapes) if shapes is not None else None)
            index += 1
        return syntax, tuple(branches)

    def inspect(self, entries, local_wakes=(), *, output_budget=OUTPUT_BYTES,
                pair_budget=250000, state_budget=100000, witness_budget=4096):
        if type(witness_budget) is not int or not 1 <= witness_budget <= 100000:
            raise Invalid('analysis_witness_budget')
        # Bound before materializing and retain the existing complete-capacity
        # validation before any early witness-budget exit.
        inputs = []
        for entry in entries:
            if len(inputs) == 128:
                raise Invalid('view_capacity')
            inputs.append(entry)
        base = super().inspect(inputs, local_wakes, output_budget=output_budget,
                               pair_budget=pair_budget, state_budget=state_budget)
        projections = [self.capture_snapshot(obj, script)[0] for script, obj in inputs]
        issues, examined = self._witnesses(projections, state_budget, witness_budget, pair_budget)
        report = json.loads(base.report)
        report['issues'].extend(issues)
        report['complete'] = report['complete'] and not any(i['severity'] == 'pending' for i in issues)
        report['expression_witnesses'] = dict(examined=examined, negative_proof=False)
        # A witness is warning/info only. Original saveable is unchanged;
        # unresolved expressions/pronunciation never become complete/proven.
        encoded = json.dumps(report, ensure_ascii=False, separators=(',', ':'),
                             allow_nan=False).encode('utf-8')
        if len(encoded) + sum(map(len, base.views)) > output_budget:
            raise Invalid('analysis_output_capacity')
        return Inspection(base.views, encoded)

    def _witnesses(self, projections, state_budget, witness_budget, pair_budget):
        scripts, apps, channels, controls, groups = {}, {}, {}, {}, []
        def decl(script, app, field, row, alias, phrase):
            return (dict(script=script, app=app, field=field, row=row, alias=alias), phrase)
        for p in projections:
            script = scripts.setdefault(p.script, str(len(scripts)))
            app = str(sum(s == p.script for s, _ in apps))
            apps[p.script, p.app] = app
            for scope, field in ((0, 'official'), (1, 'local')):
                key = script, field
                if key not in channels:
                    channels[key] = [decl(script, app, field, *item) for item in p.scopes[scope]]
            groups.append([decl(script, app, 'play', *item) for item in p.scopes[2]])
            group = controls.setdefault(script, [])
            group.extend(decl(script, app, 'ctl_rows', *item) for item in p.scopes[3])
            for field, aliases in zip(('exit', 'hangup', 'bargein'), p.controls):
                group.extend(decl(script, app, field, 0, i, phrase)
                             for i, phrase in enumerate(aliases))
        groups += list(controls.values())
        groups += [[d for (_, f), items in channels.items() if f == field for d in items]
                   for field in ('local', 'official')]
        cache, issues, examined, pairs = {}, [], 0, 0
        def shapes(phrase):
            if phrase not in cache:
                cache[phrase] = self.condition_branches(phrase)
            return cache[phrase]
        for group in groups:
            # Only new-expression pairs; legacy/simple comparisons remain the
            # original policy's responsibility and are not counted twice.
            for (ll, left), (rl, right) in combinations(group, 2):
                pairs += 1
                if pairs > pair_budget or len(cache) + len({left, right} - cache.keys()) > 4096:
                    issues.append(dict(kind='expression_pair_budget_unchecked', severity='pending',
                                       locations=[], examined_pairs=pairs-1))
                    return issues, examined
                ls, lb = shapes(left)
                rs, rb = shapes(right)
                if not ls and not rs:
                    continue
                if left == right:
                    # Distinct shapes cannot share one dictionary key. The
                    # same expression uses the same shape on both sides.
                    alternatives = ((a, a) for a in lb)
                else:
                    alternatives = ((a, b) for a in lb for b in rb)
                confirmed = False
                for a, b in alternatives:
                    if a is None or b is None:
                        continue  # original pending is retained
                    if examined == witness_budget:
                        issues.append(dict(kind='expression_witness_budget_unchecked', severity='pending',
                                           locations=[], examined=examined))
                        return issues, examined
                    examined += 1
                    try:
                        if len(a) == len(b) == 1:
                            text = intersection(left, right, _BranchOwner(self, left, a[0], right, b[0]),
                                                state_budget=state_budget)
                        else:
                            text = intersection_conditions(a + b, self, left, right,
                                                           state_budget=state_budget)
                    except Invalid as error:
                        if str(error) != 'analysis_budget_exhausted':
                            raise
                        continue  # original expression pending remains
                    if text is None:
                        continue
                    candidates = [(ll['script'], 0, left), (rl['script'], 1, right)]
                    forward = self.resolve(text, candidates)
                    # Native tie breaking uses candidate.line, not array
                    # position. Reverse BOTH the pair and its ordinal lines
                    # to distinguish an equal-score tie from real dominance.
                    reverse = self.resolve(text, [(rl['script'], 0, right), (ll['script'], 1, left)])
                    kind, runtime = None, None
                    if forward[0] == 1 or reverse[0] == 1:
                        kind, runtime = 'expression_exact_precedence', 'exact'
                    elif ll['script'] != rl['script'] and forward[0] == reverse[0] == 3:
                        kind, runtime = 'cross_script_expression_overlap', 'reject'
                    elif ll['script'] == rl['script'] and forward == reverse == (2, 0):
                        kind, runtime = 'expression_overlap', 'earlier_row'
                    if kind:
                        issues.append(dict(kind=kind, severity='info' if runtime == 'exact' else 'warning',
                                           locations=[ll, rl], runtime=runtime))
                        confirmed = True
                    if confirmed:
                        break
        return issues, examined
