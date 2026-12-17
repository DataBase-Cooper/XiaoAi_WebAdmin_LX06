"""Reuse the original trusted-dir function and existing anchor in private TMP."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("backup_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
ANCHOR_SHA = "fa874c685e64df3ea2df840491b983c5f35df84862349b3019b43f8b89e30acd"


def extract(source, destination, *, anchor_source=None):
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    anchor_source = DRAFT / "ctl-web-upload-directories.inc" if anchor_source is None else Path(anchor_source)
    anchor = anchor_source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review backup webd drift")
    if hashlib.sha256(anchor).hexdigest() != ANCHOR_SHA:
        raise ValueError("review backup anchor drift")
    if destination.exists() or not str(destination.resolve()).startswith("/tmp/"):
        raise ValueError("new private TMP output required")
    bodies, pins = [], {}
    for text, name in ((raw.decode(), "app_trusted_dir"), (anchor.decode(), "upload_directory_anchor")):
        start = text.index("static int " + name + "(")
        end = re.search(r"(?m)^}$", text[start:])
        if end is None: raise ValueError("missing backup source function")
        body = text[start:start + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        for before, after in (("app_trusted_dir(", "upload_backup_original_trusted_dir("),
                              ("mkdirat(", "upload_backup_root_mkdirat("),
                              ("fchmod(", "upload_backup_root_chmod("),
                              ("upload_directory_anchor(", "upload_backup_anchor("),
                              ("struct upload_directory_scope", "struct upload_backup_scope")):
            body = body.replace(before, after)
        bodies.append(body)
    destination.write_text('/* Pinned original directory and single maintained anchor. */\n'
        '#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_BACKUP_FIXTURE)\n'
        '#error "backup is fixture-only"\n#endif\n' + "\n\n".join(bodies) + "\n", encoding="utf-8")
    return pins
