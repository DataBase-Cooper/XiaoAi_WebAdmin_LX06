"""Extract reviewed original keeper/session readers, never a second client.

Linux fixture output must be a new file in private TMP. Production is unchanged.
"""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("keeper_read_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    raw = Path(source).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before keeper read extraction")
    destination = Path(destination)
    if not str(destination.resolve()).startswith("/tmp/") or destination.exists():
        raise ValueError("new private TMP output required")
    text = raw.decode("utf-8")
    blocks = {name: audit.function(text, name) for name in
              ("sess_token_from_cookie", "sess_ok", "app_name_safe")}
    start = text.index("static struct lk_reply keeper_cached;")
    end = text.index("\n/* 1=keeper", start)
    blocks["keeper_status_reader"] = text[start:end]
    destination.write_text('/* Exact original readers. */\n'
        '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "keeper reader is fixture-only"\n#endif\n'
        + "\n".join(blocks.values()) + "\n", encoding="utf-8")
    return {key: hashlib.sha256(value.encode()).hexdigest() for key, value in blocks.items()}
