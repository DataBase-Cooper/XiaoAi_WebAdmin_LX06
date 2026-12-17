"""LX06_TEST_FIXTURE_ONLY: T23 private host analysis, never a runtime matcher.

The native owner supplies parsed segments, normalization, actual resolution,
and pinyin scoring. The product walk only finds a shared template witness;
every witness must be accepted by the existing C matcher on both sides.
Reports contain locations, never source phrases, captures, or witnesses.
"""
from collections import deque
import ctypes as C
from dataclasses import dataclass
from itertools import combinations
from functools import lru_cache

from settings_draft import Invalid, bounded, parse_row, variables

LX06_TEST_FIXTURE_ONLY = True


class _Segment(C.Structure):
    _fields_ = [("variable", C.c_int), ("minimum", C.c_int),
                ("maximum", C.c_int), ("literal", C.c_char * 513)]


class _Pattern(C.Structure):
    _fields_ = [("count", C.c_int), ("fixed", C.c_int), ("variables", C.c_int),
                ("segments", _Segment * 8)]


class _Candidate(C.Structure):
    _fields_ = [("script", C.c_char_p), ("line", C.c_int), ("phrase", C.c_char_p)]


@dataclass(frozen=True)
class Pattern:
    # (literal text, minimum, maximum); literal None denotes a variable.
    segments: tuple
    fixed: int
    variables: int


class NativeOwner:
    """Load an explicitly built private fixture, no compiler/build service."""
    candidate_capacity = 128
    def __init__(self, library):
        self.lib = C.CDLL(str(library))
        self.lib.a_describe.argtypes = [C.c_char_p, C.POINTER(_Pattern)]
        self.lib.lx06_phrase_normalize.argtypes = [C.c_char_p, C.c_char_p, C.c_size_t]
        self.lib.a_resolve.argtypes = [C.c_char_p, C.POINTER(_Candidate), C.c_int, C.POINTER(C.c_int)]
        self.lib.a_pronunciation.argtypes = [C.c_char_p, C.c_char_p, C.POINTER(C.c_float)]
        self.lib.a_pronunciation_threshold.restype = C.c_float
        self.threshold = self.lib.a_pronunciation_threshold()

    def normalize(self, phrase):
        raw = bounded(phrase, "phrase").encode()
        out = C.create_string_buffer(513)
        return out.value.decode() if self.lib.lx06_phrase_normalize(raw, out, len(out)) else ""

    def describe(self, phrase):
        variables(phrase)  # approved declaration grammar, not a second parser
        out = _Pattern()
        if not self.lib.a_describe(phrase.encode(), C.byref(out)):
            raise Invalid("matcher_pattern")
        return Pattern(tuple((None if s.variable else s.literal.decode(), s.minimum, s.maximum)
                             for s in out.segments[:out.count]), out.fixed, out.variables)

    def resolve(self, text, candidates):
        if len(candidates) > self.candidate_capacity:
            raise Invalid("candidate_capacity")
        data = (_Candidate * len(candidates))(*(_Candidate(s.encode(), line, p.encode())
                                               for s, line, p in candidates))
        index = C.c_int(-1)
        kind = self.lib.a_resolve(text.encode(), data, len(data), C.byref(index))
        if kind < 0:
            raise Invalid("matcher_input")
        return kind, index.value

    def accepts(self, phrase, text):
        return self.resolve(text, [("fixture.sh", 1, phrase)])[0] in (1, 2)

    def pronunciation(self, left, right):
        score = C.c_float()
        if not self.lib.a_pronunciation(left.encode(), right.encode(), C.byref(score)):
            return None
        return score.value


def _edges(pattern, state):
    """One symbol/epsilon from OWNER-parsed segments; no text is recognized."""
    seg, taken = state
    if seg == len(pattern.segments):
        return ()
    literal, minimum, maximum = pattern.segments[seg]
    if literal is not None:
        return ((literal[taken], (seg + 1, 0) if taken + 1 == len(literal) else (seg, taken + 1)),)
    edges = []
    if taken >= minimum:
        edges.append(("", (seg + 1, 0)))
    if taken < maximum:
        edges.append((None, (seg, taken + 1)))
    return tuple(edges)


def intersection(left, right, owner, *, state_budget=100000):
    """Return a PRIVATE witness or None. Budget exhaustion is never 'disjoint'.

    The pinned WT1 matcher accepts <=128 Unicode characters, vars <=64 chars
    and <=256 bytes. One Unicode character is <=4 bytes, so its owner-parsed
    char maxima also guarantee capture byte bounds. No repeated-var equality
    is invented. Wildcard/wildcard uses one arbitrary safe representative.
    0/1 BFS gives the shortest char path to each product state. Last-character
    canonicality is part of that state, avoiding a false terminal-punctuation
    witness that could hide a longer valid one. Epsilon moves cost zero.
    """
    if type(state_budget) is not int or not 1 <= state_budget <= 100000:
        raise Invalid("analysis_budget")
    a, b = owner.describe(left), owner.describe(right)
    first = ((0, 0), (0, 0), False)
    distances, previous = {first: 0}, {first: None}
    queue = deque([(first, 0)])
    safe = {}
    while queue:
        state, distance = queue.popleft()
        if distances[state] != distance:
            continue
        sa, sb, final_safe = state
        if sa[0] == len(a.segments) and sb[0] == len(b.segments) and final_safe:
            pieces, at = [], state
            while previous[at] is not None:
                at, symbol = previous[at]
                pieces.append(symbol)
            text = "".join(reversed(pieces))
            if not owner.accepts(left, text) or not owner.accepts(right, text):
                raise Invalid("analysis_owner_disagreement")
            return text
        ae, be = _edges(a, sa), _edges(b, sb)
        moves = [(na, sb, "") for char, na in ae if char == ""]
        moves += [(sa, nb, "") for char, nb in be if char == ""]
        for ac, na in ae:
            if ac == "":
                continue
            for bc, nb in be:
                if bc == "" or (ac is not None and bc is not None and ac != bc):
                    continue
                moves.append((na, nb, ac if ac is not None else bc if bc is not None else "x"))
        for na, nb, char in moves:
            new_distance = distance + bool(char)
            if new_distance > 128:
                continue
            if char and char not in safe:
                safe[char] = owner.normalize(char) == char
            target = (na, nb, safe[char] if char else final_safe)
            if new_distance >= distances.get(target, 129):
                continue
            if target not in distances and len(distances) >= state_budget:
                raise Invalid("analysis_budget_exhausted")
            distances[target] = new_distance
            previous[target] = (state, char)
            (queue.append if char else queue.appendleft)((target, new_distance))
    return None


@dataclass(frozen=True)
class _Declaration:
    script: str
    app: str
    field: str
    row: int
    alias: int
    phrase: str
    pattern: Pattern

    def location(self):
        # script/app identities are caller-owned; report only ordinal handles.
        return {"script": self.script, "app": self.app, "field": self.field,
                "row": self.row, "alias": self.alias}


def preflight(views, local_wakes, owner, *, state_budget=100000):
    """Consume (script_id, app_id, K4 effective view) tuples, read-only.

    CTL/exit/hangup/bargein share the script scope. Official and local channel
    scopes are independent, as are channels and control. Repeating canonical
    templates across those scopes is intended. Cross-script channel conflicts
    are warnings describing the existing runtime rejection, never authorization.
    """
    controls, channels, scripts, apps = {}, {}, {}, set()
    protected = tuple(local_wakes) + ("小爱同学",)
    if len(protected) > 129:
        raise Invalid("wake_capacity")
    protected_norm = tuple(owner.normalize(p) for p in protected)
    if any(not p for p in protected_norm):
        raise Invalid("wake_phrase")

    def declaration(script, app, field, row, alias, phrase):
        return _Declaration(script, app, field, row, alias, phrase, owner.describe(phrase))

    def aliases(value, separator):
        bounded(value, "phrase_list")
        if not value.strip():
            return ()
        values = tuple(p.strip() for p in value.split(separator))
        if any(not p for p in values):
            raise Invalid("empty_alias")
        return values

    for script_id, app_id, view in views:
        if (script_id, app_id) in apps:
            raise Invalid("duplicate_app_view")
        apps.add((script_id, app_id))
        if len(apps) > 128:
            raise Invalid("view_capacity")
        script = scripts.setdefault(script_id, str(len(scripts)))
        app = str(sum(1 for s, _ in apps if s == script_id) - 1)
        ctrl = view["control"]
        group = controls.setdefault(script, [])
        for row, raw in enumerate(ctrl["rows"]):
            for alias, phrase in enumerate(parse_row(raw).phrases):
                group.append(declaration(script, app, "ctl_rows", row, alias, phrase))
        for field in ("exit", "hangup", "bargein"):
            for alias, phrase in enumerate(aliases(ctrl[field], "|")):
                group.append(declaration(script, app, field, 0, alias, phrase))
        for field, separator in (("local", "|"), ("official", ",")):
            value = view["channel"][field]
            key = (script, field)
            if key in channels:
                if channels[key][0] != value:
                    raise Invalid("inconsistent_channel_view")
                continue
            decls = [declaration(script, "channel", field, 0, alias, phrase)
                     for alias, phrase in enumerate(aliases(value, separator))]
            channels[key] = (value, decls)

    groups = list(controls.values())
    groups += [[d for (s, f), (_, ds) in channels.items() if f == field for d in ds]
               for field in ("local", "official")]
    return analyze_groups(groups, protected, owner, state_budget=state_budget)


def analyze_groups(groups, protected, owner, *, state_budget=100000,
                   candidate_capacity=128, pair_budget=None):
    """Shared private policy; the old K4 entry keeps its original capacity.

    A pair budget stops with pending, never calls remaining pairs disjoint.
    Caches live only during this synchronous call, not between requests.
    """
    if type(candidate_capacity) is not int or not 1 <= candidate_capacity <= owner.candidate_capacity:
        raise Invalid("candidate_capacity")
    if pair_budget is not None and (type(pair_budget) is not int or not 1 <= pair_budget <= 1000000):
        raise Invalid("analysis_pair_budget")
    if type(state_budget) is not int or not 1 <= state_budget <= 100000:
        raise Invalid("analysis_budget")
    if len(protected) > 129:
        raise Invalid("wake_capacity")
    # Validate ALL scopes before any budget may return a partial report.
    if any(len(group) > candidate_capacity for group in groups):
        raise Invalid("candidate_capacity")
    normalize = lru_cache(maxsize=4096)(owner.normalize)
    pronunciation = lru_cache(maxsize=8192)(owner.pronunciation)
    protected_norm = tuple(normalize(p) for p in protected)
    if any(not p for p in protected_norm):
        raise Invalid("wake_phrase")
    issues = []
    def issue(kind, severity, *decls, **extra):
        issues.append({"kind": kind, "severity": severity,
                       "locations": [d.location() for d in decls], **extra})
    pairs = 0
    def report():
        return {"status": "offline_unverified", "runtime_authorized": False,
                "saveable": not any(i["severity"] == "error" for i in issues),
                "complete": not any(i["severity"] == "pending" for i in issues), "issues": issues}
    for group in groups:
        for d in group:
            normalized = normalize(d.phrase)
            if not normalized:
                raise Invalid("matcher_pattern")
            for index, word in enumerate(protected):
                if normalized == protected_norm[index]:
                    issue("protected_name", "error", d, wake_index=index)
                elif d.pattern.variables and owner.accepts(d.phrase, word):
                    issue("protected_wake_overlap", "warning", d, wake_index=index)
                # A dynamic value has no known pronunciation. The fixed text
                # may still warn, but cannot certify the complete template.
                text = "".join(s for s, _, _ in d.pattern.segments if s is not None)
                score = pronunciation(text, protected_norm[index])
                if score is None:
                    issue("pronunciation_unchecked", "pending", d, wake_index=index)
                elif score >= owner.threshold:
                    issue("pronunciation_near", "warning", d, wake_index=index,
                          basis="fixed_text" if d.pattern.variables else "complete_phrase")
            if d.pattern.variables:
                issue("dynamic_pronunciation_unchecked", "pending", d)
        for left, right in combinations(group, 2):
            pairs += 1
            if pair_budget is not None and pairs > pair_budget:
                issue("pair_analysis_unchecked", "pending", examined_pairs=pairs-1,
                      total_pairs=sum(len(g)*(len(g)-1)//2 for g in groups))
                return report()
            same_script = left.script == right.script
            if normalize(left.phrase) == normalize(right.phrase):
                issue("duplicate_phrase" if same_script else "cross_script_duplicate",
                      "error" if same_script else "warning", left, right)
                continue
            if not left.pattern.variables and not right.pattern.variables:
                # T24 save-time warnings also compare control/exit/bargein
                # declarations with each other, across Apps in one script.
                # Keep the existing owner's score and threshold; no ASR,
                # acoustic gate change or approximation lives in the UI.
                score = pronunciation(normalize(left.phrase), normalize(right.phrase))
                if score is None:
                    issue("pronunciation_unchecked", "pending", left, right)
                elif score >= owner.threshold:
                    issue("pronunciation_near", "warning", left, right, basis="complete_phrase")
                continue
            if bool(left.pattern.variables) != bool(right.pattern.variables):
                exact, template = (left, right) if not left.pattern.variables else (right, left)
                if owner.accepts(template.phrase, exact.phrase):
                    issue("exact_precedence", "info", exact, template)
                continue
            if left.pattern.fixed != right.pattern.fixed:
                continue
            try:
                witness = intersection(left.phrase, right.phrase, owner, state_budget=state_budget)
            except Invalid as error:
                if str(error) != "analysis_budget_exhausted":
                    raise
                issue("intersection_unchecked", "pending", left, right)
                continue
            if witness is None:
                continue
            kind, selected = owner.resolve(witness, [(left.script, 0, left.phrase),
                                                     (right.script, 1, right.phrase)])
            if (same_script and (kind, selected) != (2, 0)) or (not same_script and kind != 3):
                raise Invalid("analysis_owner_disagreement")
            issue("template_overlap" if same_script else "cross_script_template_overlap",
                  "warning", left, right, runtime="earlier_row" if same_script else "reject")
    return report()
