"""Reuse pinned uninstall marker and directory-anchor bodies in private TMP.

Only context/symbol names change. No second maintained marker implementation.
Original deployment take/release still come from pinned production webd.
"""
import hashlib
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
PINS = {
    "ctl-web-uninstall-paths.inc": "61d95a5cfc452ac9343d03da62e570d4ce0f081deeedbcfa03e24efbbe481d90",
    "ctl-web-upload-directories.inc": "fa874c685e64df3ea2df840491b983c5f35df84862349b3019b43f8b89e30acd",
}
FUNCTIONS = ("same", "marker_current", "marker_text", "marker_create", "marker_remove", "deploy_release")


def extract(destination, *, sources=None, upload_report=False):
    destination = Path(destination)
    if destination.exists() or not str(destination.resolve()).startswith("/tmp/"):
        raise ValueError("new private TMP output required")
    sources = DRAFT if sources is None else Path(sources)
    bodies, pins = [], {}
    for filename, expected in PINS.items():
        raw = (sources / filename).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("review shared marker/anchor drift: " + filename)
        source = raw.decode()
        names = ["uninstall_paths_" + name for name in FUNCTIONS] if filename.startswith("ctl-web-uninstall") else ["upload_directory_anchor"]
        for name in names:
            match = re.search(r"(?m)^static (?:int|void) " + name + r"\(", source)
            if match is None:
                raise ValueError("missing shared function: " + name)
            end = re.search(r"(?m)^}\s*$", source[match.start():])
            if end is None:
                raise ValueError("missing shared function end: " + name)
            body = source[match.start():match.start() + end.end()]
            pins[name] = hashlib.sha256(body.encode()).hexdigest()
            if name == "uninstall_paths_marker_remove":
                # Only the unchanged marker ownership body is shared. The
                # uninstall-specific observer must not leak into uploads,
                # which already have their own opt-in observation below.
                observer = ('#ifdef LX06_UNINSTALL_REPORT_FIXTURE\n'
                            '    rc=uninstall_report_unlinked(rc,0);\n#endif\n')
                if body.count(observer) != 1:
                    raise ValueError("review shared marker observation boundary")
                body = body.replace(observer, "")
            for old, new in (("uninstall_paths_", "upload_marker_"),
                             ("web_uninstall_call", "upload_marker_call"),
                             ("uninstall_path_scope", "upload_marker_state"),
                             ("uninstall_active", "upload_marker_active"),
                             ("uninstall_checkpoint", "upload_marker_checkpoint"),
                             ("upload_directory_scope", "upload_marker_call"),
                             ("upload_directory_anchor", "upload_marker_anchor"),
                             ("s->fds", "s->dirs"),
                             ("c->paths", "c->paths_state"),
                             ("upload_marker_active->paths", "upload_marker_active->paths_state"),
                             ("upload_marker_marker_create(", "upload_marker_original_create(")):
                body = body.replace(old, new)
            if upload_report and name == "uninstall_paths_marker_remove":
                if body.count("unlinkat(dir,name,flags)") != 1:
                    raise ValueError("review shared marker unlink boundary")
                body = body.replace("unlinkat(dir,name,flags)", "upload_report_unlink(dir,name,flags,0,0)")
            bodies.append(body)
    destination.write_text('/* Generated from the single maintained marker/anchor bodies. */\n'
        '#ifndef LX06_UPLOAD_MARKER_FIXTURE\n#error "upload marker fixture required"\n#endif\n' +
        "\n\n".join(bodies) + "\n", encoding="utf-8")
    return pins
