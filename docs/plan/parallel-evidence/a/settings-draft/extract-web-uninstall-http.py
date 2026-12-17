"""Pinned original route, cookie/session verification and JSON parser in TMP.

Every route other than the selected uninstall/upload/extension operation is an
explicitly unavailable fixture hook. New selections are opt-in; default unchanged.
No login, device commands, upgrade implementation or product listener.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("http_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
FUNCTIONS = ("sess_token_from_cookie", "sess_ok", "hdr_get", "app_json_hex",
             "app_json_value", "app_json_strx", "app_json_str", "route")


def extract(source, destination, sessions, *, upload=False, extension=False, target_entry=False):
    if type(target_entry) is not bool or (target_entry and not extension):
        raise ValueError('target entry requires extension opt-in')
    if type(upload) is not bool or type(extension) is not bool or (upload and extension):
        raise ValueError("one boolean route opt-in required")
    source, destination, sessions = map(Path, (source, destination, sessions))
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before HTTP extraction")
    for path in (destination, sessions):
        if not str(path.resolve()).startswith("/tmp/") or re.search(r'["\\\n\r]', str(path.resolve())):
            raise ValueError("private TMP paths required")
    if destination.exists() or destination.resolve() in (source.resolve(), sessions.resolve()):
        raise ValueError("private output must be new and distinct")
    text, bodies, pins = raw.decode(), [], {}
    for name in FUNCTIONS:
        match = re.search(r"(?m)^static (?:int|void|const char \*)\s*" + name + r"\(", text)
        if match is None:
            raise ValueError("missing function: " + name)
        end = re.search(r"(?m)^}\s*$", text[match.start():])
        if end is None:
            raise ValueError("missing function end: " + name)
        body = text[match.start():match.start() + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        bodies.append(body)
    # Route is retained in full, including original method/path/query/auth
    # ordering. Macros redirect only handler calls in this private translation
    # unit. No other production handler body is extracted or executed.
    route = bodies.pop()
    selected = "h_extension_action" if extension else "h_apps_upload" if upload else "h_apps_uninstall"
    handlers = sorted(set(re.findall(r"\b(h_[a-z_]+)\b", route)) -
                      {selected} - ({'h_extension_schema'} if target_entry else set()))
    other = ["send_index", "send_favicon", "send_simple", "ww_modify", "wake_collection_get"]
    macros = [f"#define {name}(...) http_unavailable()" for name in handlers + other]
    macros += ["#define sess_remove(...) http_unavailable()",
               "#define wake_p05_try(...) 0",
               ("#define h_extension_action(fd,head,body) ea_original_action(fd,head,body)" if extension else
                "#define h_apps_upload(fd,head,body,len,query) http_upload_dispatch(fd,head,body,len,query)"
                if upload else "#define h_apps_uninstall(fd,body) http_uninstall_dispatch(fd,body)"),
               "#define route http_original_route"]
    if target_entry:
        macros += ['#define h_extension_schema(fd,query) ea_original_schema(fd,query)']
    header = ('/* Original JSON/session functions; private TMP only. */\n'
              '#ifndef LX06_SETTINGS_DRAFT_FIXTURE\n#error "HTTP is fixture-only"\n#endif\n'
              '#include <ctype.h>\n' + f'#define SESSFILE "{sessions.resolve()}"\n')
    # Helpers precede external host hooks. Route is separately included after
    # the selected consumer and capture hooks have been declared.
    route_macro = "WEB_EXTENSION_HTTP_ROUTE" if extension else "WEB_UPLOAD_HTTP_ROUTE" if upload else "WEB_UNINSTALL_HTTP_ROUTE"
    split = "\n#ifdef " + route_macro + "\n" + "\n".join(macros) + "\n" + route + "\n"
    split += "\n".join("#undef " + name for name in handlers + other +
                         ["sess_remove", "wake_p05_try", selected, "route"]+
                         (['h_extension_schema'] if target_entry else [])) + "\n#endif\n"
    destination.write_text(header + "#ifndef " + route_macro + "\n" +
                           "\n\n".join(bodies) + "\n#endif\n" + split, encoding="utf-8")
    return pins
