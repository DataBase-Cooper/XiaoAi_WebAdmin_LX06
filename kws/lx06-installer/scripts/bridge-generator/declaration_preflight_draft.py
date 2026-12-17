"""Host only: copy the SAME native projection into the existing analyzer.

No header/CTL parser, caps validator, persistence or runtime authorization.
Capture is a synchronous immutable loan; only copied phrase bytes survive it.
Reports expose ordinal locations, never script/App/phrase/capture values.
"""
import ctypes as C
from dataclasses import dataclass

from settings_draft import Invalid
from preflight_draft import NativeOwner, _Declaration, analyze_groups

LX06_TEST_FIXTURE_ONLY = True


class _Candidate(C.Structure):
    _fields_ = [('script', C.c_char_p), ('line', C.c_int), ('phrase', C.c_char_p)]


@dataclass(frozen=True)
class Projection:
    script: str
    app: str
    scopes: tuple
    controls: tuple


class NativeProjectionOwner(NativeOwner):
    def __init__(self, library):
        super().__init__(library)
        self.lib.da_capacity.restype = C.c_size_t
        self.candidate_capacity = self.lib.da_capacity()
        if self.candidate_capacity != 1024:
            raise Invalid('analysis_owner_capacity')
        self.lib.da_app.argtypes, self.lib.da_app.restype = [C.c_void_p], C.c_char_p
        self.lib.da_count.argtypes = [C.c_void_p, C.c_int]
        self.lib.da_count.restype = C.c_size_t
        self.lib.da_owned.argtypes = [C.c_void_p, C.c_void_p]
        self.lib.da_control.argtypes, self.lib.da_control.restype = [C.c_void_p, C.c_int], C.c_char_p
        self.lib.decl_candidate.argtypes = [C.c_void_p, C.c_int, C.c_size_t,
                                           C.c_char_p, C.POINTER(_Candidate)]

    def capture(self, table, effective, script):
        # Caller retains both native objects immutable during this call.
        if not isinstance(script, str) or not script or '\0' in script or len(script.encode()) > 256:
            raise Invalid('analysis_script')
        if not self.lib.da_owned(table, effective):
            raise Invalid('analysis_source')
        app = self.lib.da_app(table)
        if app is None:
            raise Invalid('analysis_app')
        scopes = []
        for scope in range(4):
            count = self.lib.da_count(table, scope)
            if count > self.candidate_capacity:
                raise Invalid('candidate_capacity')
            items = []
            aliases = {}
            for index in range(count):
                out = _Candidate()
                if self.lib.decl_candidate(table, scope, index, b'projection', C.byref(out)) or not out.phrase:
                    raise Invalid('analysis_projection')
                row = out.line
                alias = aliases.get(row, 0)
                aliases[row] = alias + 1
                items.append((row, alias, out.phrase.decode('utf-8')))
            scopes.append(tuple(items))
        controls = []
        for field in range(3):
            raw = self.lib.da_control(table, field)
            if raw is None:
                raise Invalid('analysis_control')
            # These are original typed control lists, not header/CTL grammar.
            value = raw.decode('utf-8')
            parts = tuple(s.strip() for s in value.split('|')) if value.strip() else ()
            if any(not p for p in parts):
                raise Invalid('empty_alias')
            controls.append(parts)
        return Projection(script, app.decode('utf-8'), tuple(scopes), tuple(controls))


def preflight(projections, local_wakes, owner, *, state_budget=100000, pair_budget=250000):
    """All four complete scopes; no concatenation/chunk matching or defaults.

    Cross-script channels warn; CTL remains script-scoped; PLAY is App-scoped.
    Repeated per-App channel projections must agree byte/order-wise and are
    analyzed once. Exceeding an aggregate scope capacity refuses explicitly.
    """
    scripts, apps, channels, controls, plays = {}, {}, {}, {}, []
    for p in projections:
        if not isinstance(p, Projection):
            raise Invalid('analysis_projection')
        key = (p.script, p.app)
        if key in apps or len(apps) >= 128:
            raise Invalid('duplicate_app_view' if key in apps else 'view_capacity')
        script = scripts.setdefault(p.script, str(len(scripts)))
        app = str(sum(s == p.script for s, _ in apps))
        apps[key] = app
        def declarations(field, items):
            return [_Declaration(script, app, field, row, alias, phrase, owner.describe(phrase))
                    for row, alias, phrase in items]
        for scope, field in ((0, 'official'), (1, 'local')):
            ch = (script, field)
            if ch in channels and channels[ch][0] != p.scopes[scope]:
                raise Invalid('inconsistent_channel_view')
            if ch not in channels:
                channels[ch] = (p.scopes[scope], declarations(field, p.scopes[scope]))
        plays.append(declarations('play', p.scopes[2]))
        group = controls.setdefault(script, [])
        group.extend(declarations('ctl_rows', p.scopes[3]))
        for field, phrases in zip(('exit', 'hangup', 'bargein'), p.controls):
            group.extend(declarations(field, [(0, i, phrase) for i, phrase in enumerate(phrases)]))
    groups = list(controls.values()) + plays
    groups += [[d for (s, f), (_, ds) in channels.items() if f == field for d in ds]
               for field in ('local', 'official')]
    return analyze_groups(groups, tuple(local_wakes) + ('小爱同学',), owner,
                          state_budget=state_budget, pair_budget=pair_budget,
                          candidate_capacity=owner.candidate_capacity)
