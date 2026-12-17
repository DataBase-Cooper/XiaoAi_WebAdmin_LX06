"""LX06_TEST_FIXTURE_ONLY: T21 host draft; never imported by firmware.

A owns declaration parsing. K4 supplies effective-value policy; B K3 supplies
caps validation. No persistence, dialer, matcher, ASR, or flow implementation.
Inputs and failures are private; errors contain field names, never values.
"""
from copy import deepcopy
from dataclasses import dataclass
import json
import re

LX06_TEST_FIXTURE_ONLY = True
CAP = 8192  # Existing settings/header budget, not a new runtime limit.
FIELDS = frozenset(("local_channel", "official_channel", "channel_start_ms",
                    "channel_max_ms", "channel_legacy_ms", "ctl_rows",
                    "ctl_start_ms", "ctl_max_ms", "ctl_legacy_ms", "timeout",
                    "bargein", "exit", "hangup"))
VAR = re.compile(r"\{([a-z_]{1,16})\}")
PARAM_KEY = re.compile(r"[^\s={}]+\Z")


class Invalid(ValueError):
    def __init__(self, field):
        super().__init__(field)


def bounded(text, field):
    if not isinstance(text, str):
        raise Invalid(field)
    try:
        size = len(text.encode("utf-8"))
    except UnicodeError:
        raise Invalid(field) from None
    if size > CAP or "\0" in text:
        raise Invalid(field)
    return text


def variables(phrase):
    bounded(phrase, "phrase")
    names = frozenset(VAR.findall(phrase))
    residue = VAR.sub("", phrase)
    if not phrase or any(c in residue for c in "{}") or len(names) > 4:
        raise Invalid("variables")
    return names


@dataclass(frozen=True)
class Ref:
    name: str


@dataclass(frozen=True)
class Row:
    raw: str
    phrases: tuple
    op: str
    args: tuple  # (key, literal-string | Ref), in declaration order.


def parse_row(raw):
    """Parse the approved single-step grammar only; never interpret a shell."""
    bounded(raw, "ctl_row")
    if any(c in raw for c in "\r\n") or raw.count(" => ") != 1:
        raise Invalid("ctl_arrow")
    left, right = raw.split(" => ")
    phrases = tuple(p.strip() for p in left.split("|"))
    if len(set(phrases)) != len(phrases):
        raise Invalid("duplicate_phrase")
    tokens = right.split()
    if not tokens:
        raise Invalid("op")
    if tokens[0].startswith("flow:"):
        raise Invalid("pending_flow_contract")
    # Operation/parameter names belong to caps. Only reject syntax reserved
    # for variable references here; don't invent an App naming whitelist.
    if any(c in tokens[0] for c in "{}"):
        raise Invalid("op")
    args, keys, refs = [], set(), set()
    for token in tokens[1:]:
        key, sep, value = token.partition("=")
        if not sep or not PARAM_KEY.fullmatch(key) or not value or key in keys:
            raise Invalid("param_assignment")
        keys.add(key)
        found = VAR.fullmatch(value)
        if found:
            value = Ref(found[1])
            refs.add(value.name)
        elif any(c in value for c in "{}\"'\\"):
            # Quoting/escaping a literal containing whitespace has no approved
            # grammar yet. Do not silently invent shell/shlex semantics.
            raise Invalid("param_literal")
        args.append((key, value))
    for phrase in phrases:
        if variables(phrase) != refs:
            raise Invalid("variable_bijection")
    return Row(raw, phrases, tokens[0], tuple(args))


def directives(header):
    """Private iterator; never expose arbitrary directive values in a UI/log."""
    bounded(header, "header")
    for line in header.splitlines():
        if not line.strip():
            continue
        if not line.startswith("#"):
            break
        # Existing official-router metadata uses '=' for this one key.
        # Consume it before ':' so colons in an alias remain value bytes.
        legacy = re.fullmatch(r"#[ \t]*小爱通道唤醒词[ \t]*=[ \t]*(.*)", line)
        if legacy:
            yield "小爱通道唤醒词", legacy[1]
            continue
        match = re.fullmatch(r"#\s*([^:]+):[ \t]*(.*)", line)
        if match:
            yield match[1].strip(), match[2]


def parse_header(header, app):
    """Decode bounded comment metadata for ONE app; retain CTL order and bytes.

    Caller passes the header, not an arbitrary full script. Stop at the first
    executable line. Unrelated/provider keys (including secrets) are ignored.
    The strict draft rejects conflicting scalars and malformed new keys.
    """
    bounded(header, "header")
    if not re.fullmatch(r"[a-z][a-z0-9_]*", app):
        raise Invalid("app")
    prefix = "LX06-" + app.upper()
    keys = {
        "LX06-LOCAL-CHANNEL": "local_channel", "小爱通道唤醒词": "official_channel",
        "LX06-CHANNEL-WINDOW-START-MS": "channel_start_ms",
        "LX06-CHANNEL-WINDOW-MAX-MS": "channel_max_ms",
        "LX06-CHANNEL-WINDOW-MS": "channel_legacy_ms",
        prefix + "-CTL-WINDOW-START-MS": "ctl_start_ms",
        prefix + "-CTL-WINDOW-MAX-MS": "ctl_max_ms",
        prefix + "-CTL-WINDOW-MS": "ctl_legacy_ms",
        prefix + "-CTL-TIMEOUT": "timeout", prefix + "-BARGEIN": "bargein",
        "LX06-EXIT-" + app.upper(): "exit",
        "LX06-HANGUP-" + app.upper(): "hangup",
    }
    defaults, rows = {}, []
    for key, value in directives(header):
        if key == prefix + "-CTL":
            if value.strip():
                parse_row(value)
                rows.append(value)
            continue
        field = keys.get(key)
        if field is None:
            continue
        value = value.strip()
        if field.endswith("_ms"):
            if not value:
                value = None
            elif not re.fullmatch(r"[0-9]+", value) or len(value) > 10 or int(value) > 0xFFFFFFFF:
                raise Invalid(field)
            else:
                value = int(value)
        if field in defaults and defaults[field] != value:
            raise Invalid("duplicate_" + field)
        defaults[field] = value
    defaults["ctl_rows"] = rows
    return defaults


def effective(script_id, defaults, overrides, mode, k4_view):
    """Consume K4's policy with private, already-loaded overrides, no new store.

    Membership (including empty rows/channels) is a user override. Restore
    defaults by removing the key in the caller's next transaction. Session
    kind is an explicit owner fact, including silent; it is never inferred
    from audio, App/op names, or keep/end. Native public projections must omit
    absent exits instead of supplying synthetic explicit-empty declarations.
    """
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}", script_id):
        raise Invalid("script_id")
    if mode not in ("command", "voice", "silent"):
        raise Invalid("mode")
    for source in (defaults, overrides):
        if not isinstance(source, dict) or source.keys() - FIELDS:
            raise Invalid("settings_fields")
        for key, value in source.items():
            if key.endswith("_ms"):
                if value is not None and (type(value) is not int or not 0 <= value <= 0xFFFFFFFF):
                    raise Invalid(key)
            elif key == "ctl_rows":
                if not isinstance(value, list):
                    raise Invalid(key)
                for row in value:
                    parse_row(row)
            else:
                bounded(value, key)
    try:
        stored = json.dumps(overrides, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (ValueError, TypeError):
        raise Invalid("settings_record") from None
    bounded(stored, "settings_record")
    merged = dict(defaults, **overrides)
    bounded(json.dumps(merged, ensure_ascii=False, separators=(",", ":")), "effective_record")
    # Match cfg_bridge_app_view: an absent irrelevant exit is allowed, while
    # any explicitly declared exit must have a meaningful alias in EVERY
    # component. An override replaces the default before this check.
    for key in ("exit", "hangup"):
        if key in merged and any(not alias.strip(" \t") for alias in merged[key].split("|")):
            raise Invalid("required_exit")
    out = k4_view(script_id, deepcopy(defaults), deepcopy(overrides))
    ctrl = out["control"]
    if ctrl["timeout"] not in ("resume", "end"):
        raise Invalid("timeout")
    if mode != "silent" and not ctrl["hangup" if mode == "voice" else "exit"].strip():
        raise Invalid("required_exit")
    # Same candidate budget as K1, including the exit/hangup candidates.
    count = sum(len(parse_row(r).phrases) for r in ctrl["rows"])
    count += len([s for s in ctrl["exit"].split("|") if s])
    count += len([s for s in ctrl["hangup"].split("|") if s])
    if count > 128:
        raise Invalid("candidate_capacity")
    return out


def variable_limit(name):
    return 32 if name in ("artist", "song") else 64


def literal(text, decl):
    """Decode declaration text into JSON types; B alone checks validity/ranges."""
    kind = decl.get("type")
    if kind == "string":
        return text
    if kind == "int" and re.fullmatch(r"-?(0|[1-9][0-9]*)", text):
        try:
            return int(text)
        except ValueError:
            raise Invalid("literal_type") from None
    if kind == "bool" and text in ("true", "false"):
        return text == "true"
    if kind == "enum":
        choices = [v for v in decl.get("values", ())
                   if type(v) in (str, int) and str(v) == text]
        if len(choices) == 1:
            return choices[0]
    raise Invalid("literal_type")


def bind_params(row, matched_vars, declarations):
    """Use structured K1 vars, never extract anything from recognized text."""
    required = {v.name for _, v in row.args if isinstance(v, Ref)}
    if not isinstance(matched_vars, dict) or matched_vars.keys() != required:
        raise Invalid("matched_variables")
    for name, value in matched_vars.items():
        bounded(value, "matched_variable")
        if not 1 <= len(value) <= variable_limit(name):
            raise Invalid("matched_variable_length")
    out = {}
    for key, value in row.args:
        if key not in declarations:
            raise Invalid("param_key")
        out[key] = matched_vars[value.name] if isinstance(value, Ref) else literal(value, declarations[key])
    return out


def check_conflicts(view, local_wakes, normalize, near=None):
    """Consume the existing matcher's normalization, never implement a matcher.

    Pronunciation checks require the existing wake-word owner's callback; no
    new pinyin approximation or threshold is hidden in this draft.
    """
    local_wakes = tuple(local_wakes)
    ctrl = view["control"]
    declared = [p for raw in ctrl["rows"] for p in parse_row(raw).phrases]
    for key in ("exit", "hangup", "bargein"):
        declared.extend(p.strip() for p in ctrl[key].split("|") if p.strip())
    protected = {normalize(p) for p in (*local_wakes, "小爱同学")}
    seen = set()
    for phrase in declared:
        key = normalize(phrase)
        if not key or key in seen or key in protected:
            raise Invalid("phrase_conflict")
        seen.add(key)
    if near is None:
        return ["pronunciation_unchecked"]
    warnings = []
    for index, phrase in enumerate(declared):
        if any(near(phrase, other) for other in (*local_wakes, "小爱同学", *declared[:index])):
            warnings.append({"kind": "pronunciation_near", "phrase_index": index})
    return warnings


def check_rows(rows, app, caps, k3, source="none"):
    """SAVE-TIME ONLY. B's owner interface validates caps, ops and typed params.

    Neither online nor snapshot status authorizes runtime. A fresh connection
    must fetch its own caps. Probe both ends of every variable's legal length.
    """
    if source not in ("none", "snapshot", "online"):
        raise Invalid("caps_source")
    if not isinstance(rows, (list, tuple)) or any(not isinstance(r, str) for r in rows):
        raise Invalid("ctl_rows")
    bounded("\n".join(rows), "ctl_rows")
    compiled = tuple(parse_row(raw) for raw in rows)
    if sum(len(row.phrases) for row in compiled) > 128:
        raise Invalid("candidate_capacity")
    if source == "none":
        if caps is not None:
            raise Invalid("caps_source")
        return {"status": "unverified", "rows": compiled, "runtime_authorized": False}
    if caps is None or k3 is None:
        raise Invalid("caps_owner_missing")
    k3.caps(caps)
    # Shape is already checked by owner. Lookup is declaration consumption,
    # never a second validator or an assumption about op session semantics.
    app_decl = next((a for a in caps["apps"] if a["app"] == app), None)
    for row in compiled:
        op = next((o for o in app_decl["ops"] if o["name"] == row.op), None) if app_decl else None
        if op is None:
            k3.operation(caps, app, row.op)  # Owner supplies the exact error.
            raise Invalid("caps_owner_contract")
        refs = {v.name for _, v in row.args if isinstance(v, Ref)}
        for maximum in (False, True):
            witnesses = {n: "x" * (variable_limit(n) if maximum else 1) for n in refs}
            params = bind_params(row, witnesses, op["params"])
            k3.operation(caps, app, row.op, params)
    return {"status": "online-validated" if source == "online" else "snapshot-unverified-online",
            "rows": compiled, "runtime_authorized": False}
