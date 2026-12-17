"""Extract original upload legacy/keeper admission; private host TMP only.

Keeper RPC remains an explicit synthetic boundary. No transport code, start,
stop, resident registration or script execution is extracted.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("admission_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
KEEPER_SHA = "5f16fdc52be3d7fd66364fb262dad6e525b939bcb7f2fe4051d4868f5510580c"


def extract(source, destination, backup, *, backup_guard=False):
    source, destination, backup = Path(source), Path(destination), Path(backup).resolve()
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before admission extraction")
    keeper = source.parents[1] / "robust/keeper_client.h"
    keeper_raw = keeper.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(keeper_raw).hexdigest() != KEEPER_SHA:
        raise ValueError("review keeper declaration drift before admission extraction")
    for path in (destination.resolve(), backup):
        if not str(path).startswith("/tmp/") or re.search(r'["\\\n\r]', str(path)):
            raise ValueError("private TMP paths required")
    if destination.exists():
        raise ValueError("private output must be new")
    text, pins = raw.decode(), {}

    def function(name):
        start = re.search(r"(?m)^static int " + name + r"\(", text)
        if start is None:
            raise ValueError("missing function: " + name)
        # app_running is intentionally a single original source line.
        end = re.search(r"}(?:\n|$)", text[start.start():])
        if end is None:
            raise ValueError("missing end: " + name)
        body = text[start.start():start.start() + end.end()].rstrip("\n")
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        return body

    # Multiline bodies end at column zero; inner braces are indented.
    def multiline(name):
        start = text.index("static int " + name + "(")
        end = re.search(r"(?m)^}$", text[start:])
        if end is None:
            raise ValueError("missing end: " + name)
        body = text[start:start + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        return body

    declarations = keeper_raw.decode().split("#define LK_MAGIC", 1)[1].split("static inline int64_t lk_now_ms", 1)[0]
    declarations = "#define LK_MAGIC" + declarations
    pins["keeper_declarations"] = hashlib.sha256(declarations.encode()).hexdigest()
    first = text.index("static struct lk_reply keeper_cached;")
    last = text.index("static int keeper_status_read(", first)
    cache = text[first:last]
    pins["keeper_cache_declarations"] = hashlib.sha256(cache.encode()).hexdigest()
    bodies = [multiline(n) for n in ("app_meta_dir", "app_read_number")]
    bodies += [cache, multiline("keeper_status_read"), multiline("app_status"), function("app_running"), multiline("app_legacy")]
    if backup_guard:
        # Only the original metadata preparation and legacy inspection are
        # interposed. Default extraction stays byte-for-byte compatible.
        substitutions = {
            0: (("app_trusted_dir(", "upload_backup_trusted_dir("),
                ("mkdirat(", "upload_backup_mkdirat("),
                ("openat(", "upload_backup_openat("),
                ("fsync(", "upload_backup_fsync("),
                ("fchmod(", "upload_backup_leaf_chmod(")),
            6: (("LX06_STATAT(", "upload_backup_statat("),),
        }
        for index, changes in substitutions.items():
            for before, after in changes:
                expected = 2 if before == "LX06_STATAT(" else 1
                if bodies[index].count(before) != expected:
                    raise ValueError("review backup substitution: " + before)
                bodies[index] = bodies[index].replace(before, after)
    first = text.index("  m = app_legacy(name);", text.index("static void h_apps_upload("))
    last = text.index("  /* 流程（用户定）", first)
    block = text[first:last]
    pins["upload_admission_block"] = hashlib.sha256(block.encode()).hexdigest()
    # In the original handler m first holds the boolean legacy result, then a
    # directory fd. This standalone stage must not close fd 0/1 on early exit.
    for before, after in (("m = app_legacy(name);\n  if (m < 0) goto fail;\n  if (m) {",
                          "int legacy = app_legacy(name);\n  if (legacy < 0) goto fail;\n"
                          "  if (web_writer_current()) goto fail;\n  if (legacy) {"),):
        if block.count(before) != 1:
            raise ValueError("review admission substitution: " + before)
        block = block.replace(before, after)
    body = ("static int upload_original_admission(const char *name, int *status_out,const char **error_out) {\n"
            "  int m = -1, status = 500;\n"
            '  const char *error = "写入失败，已保存的文件保留供排查";\n' + block +
            "  close(m); return 0;\nfail: { int saved=errno; if(m>=0) close(m);\n"
            "  *status_out=status; *error_out=error; errno=saved; return -1; }\n}\n")
    # Surround the ORIGINAL checks with the existing request/path/marker gate.
    # No new keeper policy or error mapping. In particular, retain the original
    # fstatat 'exists' semantics rather than quietly fixing them in this draft.
    output = ('/* Pinned original upload admission, private TMP only. */\n'
              '#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_ADMISSION_FIXTURE)\n'
              '#error "admission is fixture-only"\n#endif\n#include <stdint.h>\n#include <ctype.h>\n'
              f'#define BKDIR "{backup}"\n' +
              ('#include "ctl-web-upload-backup.inc"\n' if backup_guard else '') + declarations +
              'static int64_t lk_now_ms(void);\n'
              'static int lk_call(const struct lk_request *,struct lk_reply *,int);\n' +
              "\n\n".join(bodies) + "\n" + body)
    destination.write_text(output, encoding="utf-8")
    return pins
