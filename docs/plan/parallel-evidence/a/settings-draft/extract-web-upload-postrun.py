"""Extract only the original optional upload run decision, never its executor."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("postrun_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before postrun extraction")
    target = str(destination.resolve())
    if not target.startswith("/tmp/") or re.search(r'["\\\n\r]', target):
        raise ValueError("private TMP output required")
    if destination.exists():
        raise ValueError("private output must be new")
    text = raw.decode()
    first = text.index("  if (runnow && lx06_scripts_allowed()) {", text.index("static void h_apps_upload("))
    last = text.index("  deploy_lock_release(name);", first)
    block = text[first:last]
    pins = {"upload_optional_run_block": hashlib.sha256(block.encode()).hexdigest()}
    for before, after in (("lx06_scripts_allowed()", "upload_post_allowed(call)"),
                          ("run_app_profile(name, NULL, runflags)", "upload_post_run(call, name, runflags)"),
                          ("resident_sync(name, 1)", "upload_post_resident(call, name)")):
        if block.count(before) != 1:
            raise ValueError("review original optional run substitution: " + before)
        block = block.replace(before, after)
    output = ('/* Original optional run decision; synthetic executor required. */\n'
              '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "postrun is fixture-only"\n#endif\n'
              'static int upload_original_postrun(struct upload_post_call *call,\n'
              '        const char *name,int runnow,unsigned runflags,unsigned mflags,\n'
              '        struct upload_post_result *out) {\n'
              '  long pid=0; int status=0; const char *error=NULL;\n' + block +
              '  out->pid=pid; out->run_flags=runflags; return 0;\n'
              'fail:\n  out->pid=pid; out->run_flags=runflags;\n'
              '  out->status=status; out->error=error; return -1;\n}\n')
    destination.write_text(output, encoding="utf-8")
    return pins
