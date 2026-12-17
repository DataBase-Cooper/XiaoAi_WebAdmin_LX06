"""LX06_TEST_FIXTURE_ONLY: T21 native declarations -> existing owner checks.

No header/SET/workflow grammar, caps validator, resource opener or executor.
Callers retain the parsed native config and provide resolved typed steps and
settings from their owners. Nothing returned here grants runtime permission.
"""
from copy import deepcopy
import ctypes as C
from dataclasses import dataclass
import json

from settings_draft import Invalid, bounded

LX06_TEST_FIXTURE_ONLY = True


class _Control(C.Structure):
    _fields_ = [("start_ms", C.c_uint), ("max_ms", C.c_uint),
                ("enabled", C.c_int), ("end_on_timeout", C.c_int),
                *[(k, C.c_char_p) for k in ("bargein", "exit", "hangup")]]


class _App(C.Structure):
    _fields_ = [("app", C.c_char_p), ("control", _Control),
                ("audio_present", C.c_uint), ("audio_open", C.c_uint),
                ("connect_timeout_ms", C.c_uint32), ("connect_timeout_present", C.c_int),
                *[(k, C.c_char_p) for k in
                  ("ring_tone", "workflow", "set", "conn", "play_tpl", "mute", "unmute", "muteout")]]


@dataclass(frozen=True)
class Declaration:
    app: str
    audio: tuple
    connect_timeout_ms: int | None
    ring_tone: str
    workflow: str
    settings: str


def native_declaration(library, config, app, session):
    """Copy the existing cfg_bridge_app_view; no pointers escape the call.

    session is supplied by the session owner: silent/voice/command. The native
    owner enforces the corresponding EXIT/HANGUP, including explicit blanks.
    The caller must retain config unchanged until this function returns.
    """
    if session not in ("silent", "voice", "command"):
        raise Invalid("session_owner")
    bounded(app, "app")
    try:
        encoded = app.encode("ascii")
    except UnicodeError:
        raise Invalid("app") from None
    fn = library.cfg_bridge_app_view
    fn.argtypes = [C.c_void_p, C.c_char_p, C.c_int, C.POINTER(_App)]
    fn.restype = C.c_int
    value = _App()
    pointer = config if isinstance(config, C.c_void_p) else C.byref(config)
    if fn(pointer, encoded, ("silent", "voice", "command").index(session), C.byref(value)) != 0:
        raise Invalid("bridge_declaration")
    # Borrowed strings are copied before config can be reused or released.
    return Declaration(value.app.decode("utf-8"),
                       tuple((key, "open" if value.audio_open & (1 << i) else "close")
                             for i, key in enumerate(("mic", "speaker", "ring"))
                             if value.audio_present & (1 << i)),
                       value.connect_timeout_ms if value.connect_timeout_present else None,
                       value.ring_tone.decode("utf-8"), value.workflow.decode("utf-8"),
                       value.set.decode("utf-8"))


def _private_json(value, field):
    """Copy bounded owner data before consumption; never return it in reports."""
    try:
        raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        bounded(raw, field)
        # Preserve types for the owner: a JSON round-trip would silently turn
        # integer object keys into strings or tuples into lists before K3.
        return deepcopy(value)
    except (TypeError, ValueError, RecursionError):
        raise Invalid(field) from None


def _resolved(callback, declaration, field):
    if not callable(callback):
        raise Invalid(field + "_owner_missing")
    try:
        return callback(declaration.app, declaration.settings if field == "set" else declaration.workflow)
    except BaseException:
        # Owner errors may contain private metadata or local filesystem paths.
        raise Invalid(field + "_owner_refused") from None


def audit_declaration(declaration, caps, k3, *, source="none", resolve_settings=None,
                      resolve_steps=None, ring_owner=None):
    """Save-time check of ONE native effective App declaration.

    resolve_settings(app, raw) -> JSON object; resolve_steps(app, raw) -> ordered
    [{op, params}] for this App, including the default entry when raw is empty.
    Owners define all expression/flow semantics; this adapter never splits them.
    ring_owner(app, raw) must explicitly return True for a local resource.
    These are synchronous fixture callbacks, not new product/IPC interfaces.

    With no caps, references remain unverified and can be saved (§6.10). With
    caps, unresolved owners refuse instead of claiming successful validation.
    The caller combines this result with CTL/matcher review and the SAME native
    transaction/lease; an old report must never serve as a commit credential.
    """
    if not isinstance(declaration, Declaration):
        raise Invalid("bridge_declaration")
    if source not in ("none", "snapshot", "online"):
        raise Invalid("caps_source")
    if (source == "none") != (caps is None):
        raise Invalid("caps_source")
    result = {"status": "unverified", "runtime_authorized": False,
              "ring_checked": not bool(declaration.ring_tone), "operations": [],
              "pending": (["connection_timeout_policy"] if declaration.connect_timeout_ms is not None else [])}
    if declaration.ring_tone:
        if not callable(ring_owner):
            raise Invalid("ring_owner_missing")
        try:
            accepted = ring_owner(declaration.app, declaration.ring_tone)
        except BaseException:
            raise Invalid("ring_owner_refused") from None
        if accepted is not True:
            raise Invalid("ring_owner_refused")
        result["ring_checked"] = True
    if source == "none":
        return result
    if k3 is None:
        raise Invalid("caps_owner_missing")
    try:
        current = deepcopy(caps)
        k3.caps(current)
        settings = (_private_json(_resolved(resolve_settings, declaration, "set"), "resolved_set")
                    if declaration.settings else {})
        if not isinstance(settings, dict):
            raise Invalid("resolved_set")
        steps = _private_json(_resolved(resolve_steps, declaration, "workflow"), "resolved_workflow")
        # This is the existing draft entry budget, not a product flow limit.
        if not isinstance(steps, list) or not 1 <= len(steps) <= 128:
            raise Invalid("resolved_workflow")
        for step in steps:
            if (not isinstance(step, dict) or set(step) != {"op", "params"}
                    or not isinstance(step["op"], str) or not step["op"]
                    or not isinstance(step["params"], dict)):
                raise Invalid("resolved_workflow")
            # Owner returns the session decision, timeout and optional end_op.
            # No assumptions about play/stop/call or App names live here.
            checked = k3.operation(current, declaration.app, step["op"], step["params"],
                                   settings=settings, audio=dict(declaration.audio))
            result["operations"].append({key: checked[key] for key in
                                         ("op", "timeout_ms", "session", "end_op")})
        app = next(a for a in current["apps"] if a["app"] == declaration.app)
        # A declared end op is also an actual empty-params operation, checked by
        # the same owner. It must never be replaced by a guessed "stop" name.
        end = app.get("session", {}).get("end_op")
        if end is not None:
            k3.operation(current, declaration.app, end)
        result["cancel"] = app.get("session", {}).get("cancel")
        result["connect_timeout_ms"] = (declaration.connect_timeout_ms
                                         if declaration.connect_timeout_ms is not None else
                                         app.get("connection", {}).get("timeout_ms"))
    except Invalid:
        raise
    except BaseException:
        # B owns exact runtime errors. Save-time UI gets a fixed private-data-
        # free refusal; do not copy exception text into an audit/log response.
        raise Invalid("declaration_owner_refused") from None
    result["status"] = "online-validated" if source == "online" else "snapshot-unverified-online"
    return result


def audit_native_declarations(library, config, modes, caps, k3, **owners):
    """Audit EVERY current App in native order; no first-App fallback.

    modes comes from the same dependency lease, never inferred from audio,
    names, or keep/end. A missing session kind refuses the whole candidate.
    A later App failure returns no partial report to the caller.
    """
    if not isinstance(modes, dict):
        raise Invalid("session_owner")
    pointer = config if isinstance(config, C.c_void_p) else C.byref(config)
    name_at = library.cfg_bridge_app_name
    name_at.argtypes, name_at.restype = [C.c_void_p, C.c_size_t], C.c_char_p
    reports, index = [], 0
    while (raw := name_at(pointer, index)) is not None:
        app = raw.decode("utf-8")
        declaration = native_declaration(library, config, app, modes.get(app))
        reports.append(dict(app=app, **audit_declaration(declaration, caps, k3, **owners)))
        index += 1
    return reports
