"""Pinned original legacy upload success serializer; fixture-only, private TMP."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("upload_response_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before response extraction")
    if not str(destination.resolve()).startswith("/tmp/") or destination.exists():
        raise ValueError("new private TMP output required")
    text = raw.decode()
    first = text.index("  snprintf(resp, sizeof(resp),", text.index("static void h_apps_upload("))
    last = text.index("  send_json(fd, resp); return;", first) + len("  send_json(fd, resp); return;")
    block = text[first:last]
    destination.write_text('/* Original legacy upload response, no executor. */\n'
        '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "upload response is fixture-only"\n#endif\n'
        'static void upload_original_success(int fd,const char *name,size_t flen,long pid,long dfree,unsigned mflags) {\n'
        '  char resp[640];\n' + block + '\n}\n', encoding="utf-8")
    return {"upload_success_response_block": hashlib.sha256(block.encode()).hexdigest()}
