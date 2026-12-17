"""Extract the original upload preflight into a new private TMP header.

No new multipart or marker parser, production edit, filesystem preparation,
keeper invocation or script execution. Later upload owner stages are excluded.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("upload_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination, *, shared_header=False):
    if type(shared_header) is not bool:
        raise ValueError("shared_header opt-in must be bool")
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before upload extraction")
    target = str(destination.resolve())
    if not target.startswith("/tmp/") or re.search(r'["\\\n\r]', target):
        raise ValueError("private TMP output required")
    if destination.exists() or destination.resolve() == source.resolve():
        raise ValueError("private output must be new")
    text, pins = raw.decode(), {}

    def function(name):
        start = re.search(r"(?m)^static (?:int|void|unsigned|const char \*)\s*" + name + r"\(", text)
        if start is None:
            raise ValueError("missing function: " + name)
        end = re.search(r"(?m)^}\s*$", text[start.start():])
        if end is None:
            raise ValueError("missing end: " + name)
        body = text[start.start():start.start() + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        return body

    marker, header = function("app_marker_flags"), function("hdr_get")
    original = function("h_apps_upload")
    boundary = "  d = app_trusted_dir(APPDIR, 0700, 1);"
    if original.count(boundary) != 1:
        raise ValueError("review upload preparation boundary")
    prefix = original[:original.index(boundary)]
    pins["upload_preflight_prefix"] = hashlib.sha256(prefix.encode()).hexdigest()
    replacements = {
        "static void h_apps_upload": "static int upload_original_prepare",
        "const char *query) {": "const char *query,struct web_upload_candidate *out) {",
        "name[65], resp[640], marker[240], holder[128]": "name[65], marker[240]",
        'int runnow = query && strstr(query, "run=1"), d = -1, m = -1, locked = 0;':
            'int runnow = query && strstr(query, "run=1");',
        '  int status = 500;\n  const char *error = "写入失败，已保存的文件保留供排查";\n': "",
        "long dfree, pid = 0;": "long dfree;",
        # Original constant is 1024L. Make only this diagnostic type-correct
        # for -Werror on host, preserving its value and original comparisons.
        "min_keep=%d\\n": "min_keep=%ld\\n",
    }
    for before, after in replacements.items():
        if prefix.count(before) != 1:
            raise ValueError("review upload prefix substitution: " + before)
        prefix = prefix.replace(before, after)
    prefix = prefix.replace("return;", "return -1;")
    prefix += ("  strcpy(out->name,name);\n"
               "  out->data=(const unsigned char *)fdata; out->length=flen;\n"
               "  out->run_requested=runnow; out->run_flags=runflags;\n"
               "  out->marker_flags=mflags; out->data_free_kb=dfree;\n"
               "  return 0;\n}\n")
    # Constants also come from the original source; no independently maintained
    # marker bit table, header bound or free-space threshold in this fixture.
    constants = []
    for name in ("MAXHDR", "MIN_DATA_FREE_KB", "APP_RESIDENT", "APP_RUN_ROOT",
                 "APP_INSTALL_ROOT", "APP_LOCAL_WAKEWORD", "APP_DECLARED_RESIDENT",
                 "APP_SESSION_MANAGED", "APP_COPY_CODES", "APP_OFFICIAL_WAKEUP"):
        match = re.search(r"(?m)^#define " + name + r"\s+[^\n]+", text)
        if match is None:
            raise ValueError("missing constant: " + name)
        constants.append(match.group())
    output = ('/* Mechanically extracted original upload preflight; private TMP. */\n'
              '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "upload is fixture-only"\n#endif\n'
              '#include <ctype.h>\n' + "\n".join(constants) + "\n" +
              ("" if shared_header else header + "\n") + marker + "\n" + prefix)
    destination.write_text(output, encoding="utf-8")
    return pins
