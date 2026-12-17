"""Host only: SAME complete snapshot -> original warning policy + public view.

No declaration/CTL parser, matcher, caps validator, persistence or device IO.
Inputs are trusted in-process loans, not a serialized configuration API.
"""
import ctypes as C
from dataclasses import dataclass, replace
import json

import declaration_preflight_draft as original
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
OUTPUT_BYTES = 512 * 1024  # host combined payload ceiling, not a product limit


class _Effective(C.Structure):
    _fields_ = [('paths', C.c_uint * 4), ('official', C.c_int),
                ('local', C.c_int), ('dispatch', C.c_int)]


class _Source(C.Structure):
    _fields_ = [('cfg', C.c_void_p), ('table', C.c_void_p), ('effective', _Effective)]


class _Json(C.Structure):
    _fields_ = [('data', C.c_void_p), ('bytes', C.c_size_t)]


@dataclass(frozen=True)
class Inspection:
    # Owned public bytes; no pointers/identity strings from native loans.
    views: tuple
    report: bytes


class GeneratedReviewOwner(original.NativeProjectionOwner):
    def __init__(self, library):
        super().__init__(library)
        self.lib.gsr_source.argtypes = [C.c_void_p, C.POINTER(_Source)]
        self.lib.gsr_compatible.argtypes = [C.c_char_p]
        self.lib.gsr_render.argtypes = [C.c_void_p, C.c_size_t, C.POINTER(_Json)]
        self.lib.gsr_json_close.argtypes = [C.POINTER(_Json)]

    def capture_snapshot(self, snapshot, script):
        source = _Source()
        if self.lib.gsr_source(snapshot, C.byref(source)):
            raise Invalid('analysis_source')
        # Original accessor verifies cfg/table ownership and copies ALL rows.
        projection = self.capture(source.table, source.cfg, script)
        state = dict(paths=list(source.effective.paths), official_mode=source.effective.official,
                     local_mode=source.effective.local, wake_dispatch=source.effective.dispatch)
        return projection, state

    def render_snapshot(self, snapshot, budget):
        output = _Json()
        try:
            rc = self.lib.gsr_render(snapshot, budget, C.byref(output))
            if rc:
                raise Invalid('analysis_output_capacity' if rc == -2 else 'analysis_output')
            return C.string_at(output.data, output.bytes)
        finally:
            self.lib.gsr_json_close(C.byref(output))

    def inspect(self, entries, local_wakes=(), *, output_budget=OUTPUT_BYTES,
                pair_budget=250000, state_budget=100000):
        """Synchronous immutable (script identity, live snapshot) loans.

        Analysis validates editable declarations, even when an entry is off.
        Typed modes/paths are reported separately and never confer permission.
        Every witness is resolved by the current original native matcher.
        Unsupported expression shapes and exhausted budgets remain pending.
        No result is returned unless ALL views and the report fit the combined
        payload budget. This bounds final bytes, not Python/transient peak RSS.
        """
        if type(output_budget) is not int or not 0 <= output_budget <= OUTPUT_BYTES:
            raise Invalid('analysis_output_budget')
        if type(pair_budget) is not int or not 1 <= pair_budget <= 1000000:
            raise Invalid('analysis_pair_budget')
        if type(state_budget) is not int or not 1 <= state_budget <= 100000:
            raise Invalid('analysis_budget')
        # Bound iterable consumption; never materialize an unbounded generator.
        inputs = []
        for entry in entries:
            if len(inputs) == 128:
                raise Invalid('view_capacity')
            inputs.append(entry)
        projections, states = [], []
        for script, snapshot in inputs:
            p, state = self.capture_snapshot(snapshot, script)
            projections.append(p)
            states.append(state)
        self._capacity(projections)  # BEFORE filtering or pair budget exits
        scripts, apps, pending, filtered, cache = {}, {}, [], [], {}

        def compatible(phrase):
            if phrase not in cache:
                rc = self.lib.gsr_compatible(phrase.encode('utf-8'))
                if rc < 0:
                    raise Invalid('analysis_capacity' if rc == -2 else 'analysis_expression')
                cache[phrase] = bool(rc)
            return cache[phrase]

        for p, state in zip(projections, states):
            script = scripts.setdefault(p.script, str(len(scripts)))
            app = str(sum(s == p.script for s, _ in apps))
            apps[p.script, p.app] = app
            state.update(script=script, app=app, declared_counts=[len(s) for s in p.scopes])

            def items(field, candidates):
                kept = []
                for row, alias, phrase in candidates:
                    if compatible(phrase):
                        kept.append((row, alias, phrase))
                    else:
                        pending.append(dict(kind='expression_analysis_unchecked', severity='pending',
                            locations=[dict(script=script, app=app, field=field, row=row, alias=alias)]))
                return tuple(kept)

            scopes = tuple(items(field, p.scopes[i]) for i, field in
                           enumerate(('official', 'local', 'play', 'ctl_rows')))
            # Original control alias positions must survive removing a pending
            # alias. The current compiler normally restricts these to fixed
            # words; refuse unsupported controls instead of renumbering them.
            for aliases in p.controls:
                for phrase in aliases:
                    try:
                        supported = compatible(phrase)
                    except Invalid as error:
                        if str(error) != 'analysis_expression':
                            raise
                        # Legacy control words need not be valid expressions.
                        # This is an analysis gap, not a malformed saved cfg.
                        supported = False
                    if not supported:
                        raise Invalid('analysis_control_pending')
            filtered.append(replace(p, scopes=scopes))
        report = original.preflight(filtered, tuple(local_wakes), self,
                                    pair_budget=pair_budget, state_budget=state_budget)
        report['issues'].extend(pending)
        report['complete'] = report['complete'] and not pending
        report['sources'] = states
        report['scope'] = 'editable_declarations'
        encoded = json.dumps(report, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
        if len(encoded) > output_budget:
            raise Invalid('analysis_output_capacity')
        remaining, views = output_budget - len(encoded), []
        for _, snapshot in inputs:
            view = self.render_snapshot(snapshot, remaining)
            remaining -= len(view)
            views.append(view)
        return Inspection(tuple(views), encoded)

    def _capacity(self, projections):
        # Structural bookkeeping only. The existing analyzer owns warnings and
        # matching. Check ORIGINAL aggregate sizes, including pending shapes.
        apps, channels, controls = set(), {}, {}
        for p in projections:
            key = (p.script, p.app)
            if key in apps:
                raise Invalid('duplicate_app_view')
            apps.add(key)
            if len(p.scopes[2]) > self.candidate_capacity:
                raise Invalid('candidate_capacity')
            controls[p.script] = controls.get(p.script, 0) + len(p.scopes[3]) + sum(map(len, p.controls))
            for scope in (0, 1):
                key = (p.script, scope)
                if key in channels and channels[key] != p.scopes[scope]:
                    raise Invalid('inconsistent_channel_view')
                channels[key] = p.scopes[scope]
        if (any(n > self.candidate_capacity for n in controls.values()) or
                any(sum(len(rows) for (_, s), rows in channels.items() if s == scope)
                    > self.candidate_capacity for scope in (0, 1))):
            raise Invalid('candidate_capacity')
