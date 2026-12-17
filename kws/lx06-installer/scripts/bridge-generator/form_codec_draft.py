"""LX06_TEST_FIXTURE_ONLY: T24 form codec, no HTTP or runtime registration.

Use the existing single-step parser and injected K4/K3/matcher owners. This
module never opens settings, executes a script, dials, or persists a snapshot.
"""
from copy import deepcopy

from settings_draft import Invalid, Ref, bounded, parse_row, check_rows
from preflight_draft import preflight

LX06_TEST_FIXTURE_ONLY = True


def decode_row(raw):
    row = parse_row(raw)
    return {"raw": raw, "phrases": list(row.phrases), "op": row.op,
            "params": [{"key": key, "value": "{" + v.name + "}" if isinstance(v, Ref) else v}
                       for key, v in row.args]}


def encode_row(row):
    """Form data is text; owner check_rows later converts/checks caps types.

    Untouched rows are retained by the UI as raw bytes, never round-tripped.
    No shell quoting convention is invented for unrepresentable literals.
    """
    if not isinstance(row, dict) or row.keys() - {"phrases", "op", "params", "raw"}:
        raise Invalid("form_row")
    phrases, op, params = row.get("phrases"), row.get("op"), row.get("params")
    if (not isinstance(phrases, list) or not phrases or not isinstance(params, list)
            or not isinstance(op, str) or not op or any(c.isspace() for c in op)):
        raise Invalid("form_row")
    if any(not isinstance(p, str) or not p.strip() or "|" in p for p in phrases):
        raise Invalid("form_phrase")
    pieces = ["|".join(phrases) + " => " + op]
    for param in params:
        if not isinstance(param, dict) or set(param) != {"key", "value"}:
            raise Invalid("form_param")
        key, value = param["key"], param["value"]
        if (not isinstance(key, str) or not isinstance(value, str) or not value
                or any(c.isspace() for c in key + value)):
            raise Invalid("form_param")
        pieces.append(key + "=" + value)
    raw = " ".join(pieces)
    parse_row(raw)  # sole approved grammar and variable-bijection authority
    return raw


def prepare(public, caps=None, *, source="none", captured_at=None, k3=None):
    """Select only public helper fields and owner-validated form declarations.

    Snapshots are supplied by the caller; this function cannot fetch one. The
    timestamp is display metadata, never proof of online/runtime readiness.
    """
    if source not in ("none", "snapshot", "online"):
        raise Invalid("caps_source")
    if public.get("version") != 1 or public.get("status") != "offline_unverified":
        raise Invalid("helper_view")
    if source == "none":
        if caps is not None or captured_at is not None:
            raise Invalid("caps_source")
    else:
        if caps is None or k3 is None:
            raise Invalid("caps_owner_missing")
        k3.caps(caps)
        if not isinstance(captured_at, str) or not captured_at:
            raise Invalid("snapshot_time")
        bounded(captured_at, "snapshot_time")
    apps = []
    for app in public["apps"]:
        out = {k: deepcopy(app[k]) for k in ("app", "rows", "start_ms", "max_ms", "timeout", "bargein", "exit", "hangup")}
        out["decoded"] = [decode_row(r) for r in app["rows"]]
        declared = next((a for a in caps["apps"] if a["app"] == app["app"]), None) if caps else None
        # No complete caps, description, transport credentials or arbitrary
        # unknown fields travel to the form. This is a renderer projection.
        out["ops"] = [{"name": o["name"], "session": o.get("session", "keep"),
                       "params": {key: {k: deepcopy(v) for k, v in d.items()
                                        if k in ("type", "values", "max", "min", "optional")}
                                  for key, d in o["params"].items()}}
                      for o in declared["ops"]] if declared else []
        apps.append(out)
    return {"version": 1, "status": "offline_unverified", "runtime_authorized": False,
            "channel": deepcopy(public["channel"]), "overridden": list(public["overridden"]),
            "apps": apps, "caps": {"source": source, "captured_at": captured_at}}


def review(views, local_wakes, owner, *, caps=None, k3=None, source="none"):
    """Caller supplies complete candidate K4 effective views for all scripts.

    The save owner must obtain these in its transaction; this is a host-only
    callback boundary, not a new production API/lock/revision protocol.
    """
    views = tuple(views)
    for _, app, view in views:
        check_rows(view["control"]["rows"], app, caps, k3, source)
    report = preflight(views, local_wakes, owner)
    report["caps_status"] = {"none": "unverified", "snapshot": "snapshot-unverified-online",
                             "online": "online-validated"}[source]
    return report
