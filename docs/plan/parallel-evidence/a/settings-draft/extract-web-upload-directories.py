"""Extract original upload directory preparation into new private TMP only."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("directory_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination, logs):
    source, destination, logs = Path(source), Path(destination), Path(logs).resolve()
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before directory extraction")
    for path in (destination.resolve(), logs):
        if not str(path).startswith("/tmp/") or re.search(r'["\\\n\r]', str(path)):
            raise ValueError("private TMP paths required")
    if destination.exists():
        raise ValueError("private output must be new")
    text = raw.decode()
    start = text.index("static int app_trusted_dir(")
    end = re.search(r"(?m)^}$", text[start:])
    trusted = text[start:start + end.end()]
    first = text.index("  d = app_trusted_dir(APPDIR, 0700, 1);", text.index("static void h_apps_upload("))
    last = text.index("  if (deploy_lock_active(holder,", first)
    prepare = text[first:last]
    pins = {"app_trusted_dir": hashlib.sha256(trusted.encode()).hexdigest(),
            "upload_directory_prefix": hashlib.sha256(prepare.encode()).hexdigest()}
    for before, after in (
        ("app_trusted_dir(", "upload_original_trusted_dir("),
        ("mkdirat(fd, part, after ? 0755 : mode)", "upload_directory_mkdirat(fd, part, after ? 0755 : mode)"),
        ("fchmod(fd, mode)", "upload_directory_fchmod(fd, mode)"),
    ):
        if trusted.count(before) != 1:
            raise ValueError("review trusted directory substitution")
        trusted = trusted.replace(before, after)
    prepare = prepare.replace("app_trusted_dir(", "upload_directory_prepare_one(")
    # Keep the original three closes and fail cleanup; no deployment lock,
    # legacy/keeper checks, script writes or optional run are extracted here.
    output = ('/* Original upload directory stage, private TMP only. */\n'
              '#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_DIRECTORIES_FIXTURE)\n'
              '#error "directory stage is fixture-only"\n#endif\n'
              f'#define APPLOGDIR "{logs}"\n' + trusted + '\n'
              'static int upload_original_directories(void) {\n  int d = -1;\n' + prepare +
              '  return 0;\nfail: { int saved=errno; if(d>=0) close(d); errno=saved; return -1; }\n}\n')
    destination.write_text(output, encoding="utf-8")
    return pins
