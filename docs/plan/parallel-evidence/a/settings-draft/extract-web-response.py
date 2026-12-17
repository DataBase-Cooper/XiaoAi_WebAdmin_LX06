"""Pinned original response serializer/write loop; private TMP, fixture only."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("response_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
FUNCTIONS = ("write_all", "send_simple", "send_json", "send_err", "app_http_error")


def extract(source, destination):
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before response extraction")
    if not str(destination.resolve()).startswith("/tmp/"):
        raise ValueError("private TMP output required")
    if destination.exists() or destination.resolve() == source.resolve():
        raise ValueError("private output must be new")
    text, bodies, pins = raw.decode(), [], {}
    for name in FUNCTIONS:
        start = re.search(r"(?m)^static (?:int|void) " + name + r"\(", text)
        if start is None:
            raise ValueError("missing response function: " + name)
        end = re.search(r"(?m)^}\s*$", text[start.start():])
        if end is None:
            raise ValueError("missing response function end: " + name)
        body = text[start.start():start.start() + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        bodies.append(body)
    macros = [f"#define {name} response_original_{name}" for name in FUNCTIONS]
    macros += ["#define write response_test_write", "#define reqlog response_test_log"]
    header = ('/* Original sender. No product listener or logger. */\n'
              '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "response is fixture-only"\n#endif\n')
    destination.write_text(header + "\n".join(macros) + "\n" + "\n\n".join(bodies) +
                           "\n" + "\n".join("#undef " + name for name in
                                                (*FUNCTIONS, "write", "reqlog")) + "\n",
                           encoding="utf-8")
    return pins
