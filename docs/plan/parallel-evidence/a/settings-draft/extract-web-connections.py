"""Pinned original HTTP lifecycle in private TMP; never rewrite production.

Only two retirement hooks are inserted, before original close/reset resources.
The original receive/parser/select/accept/idle scheduling bodies are retained.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("connection_audit", DRAFT / "audit-writers.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
FUNCTIONS = ["http_budget_from_kb", "http_budget_init", "conn_grow", "http_content_length",
             "conn_reset", "conn_close", "conn_expire_idle", "conn_receive_ready", "webd_loop_step"]


def extract(source, destination):
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != audit.PINS["hooks/webd/webd.c"]:
        raise ValueError("review webd drift before connection extraction")
    if destination.exists() or destination.resolve() == source.resolve():
        raise ValueError("private output must be new")
    if not str(destination.resolve()).startswith("/tmp/"):
        raise ValueError("private TMP output required")
    text = raw.decode("utf-8")
    types = []
    for end in ("conn_t", "webd_loop_callbacks"):
        matches = list(re.finditer(r"(?ms)^typedef struct \{.*?^} " + end + r";", text))
        if len(matches) != 1:
            raise ValueError("review type boundary: " + end)
        # Start at the LAST typedef before this unique end, not an earlier type.
        block = matches[0].group()
        types.append(block[block.rfind("typedef struct {"):])
    pins, bodies = {}, []
    for name in FUNCTIONS:
        start = re.search(r"(?m)^static (?:int|void|size_t) " + name + r"\(", text)
        if start is None:
            raise ValueError("missing function: " + name)
        end = re.search(r"(?m)^}\s*$", text[start.start():])
        if end is None:
            raise ValueError("missing function end: " + name)
        body = text[start.start():start.start() + end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        if name in ("conn_reset", "conn_close"):
            marker = "static void " + name + "(conn_t *c) {"
            if body.count(marker) != 1:
                raise ValueError("review retirement boundary")
            body = body.replace(marker, marker + "\n  if (web_conn_retire(c, " +
                                ("1" if name == "conn_close" else "0") + ")) return;")
        bodies.append(body)
    for key, value in (("MAXCONN", "4"), ("MAXHDR", "16384"), ("CONN_IDLE_TIMEOUT", "60")):
        if not re.search(r"(?m)^#define " + key + r"\s+" + value + r"\b", text):
            raise ValueError("review production limit: " + key)
    header = '''/* Private TMP original lifecycle. No production/OTA implementation. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "web connections are fixture-only"
#endif
#include <sys/select.h>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <netinet/tcp.h>
#include <time.h>
#define MAXCONN 4
#define MAXHDR 16384
#define CONN_IDLE_TIMEOUT 60
typedef struct connection_ota_stub ota_stream;
'''
    declarations = '''
static conn_t conns[MAXCONN];
static conn_t *ota_active;
static size_t http_buffer_budget;
static const char *req_ctx_ip,*req_ctx_method,*req_ctx_path;
static int web_conn_retire(conn_t *,int);
static void ota_stream_free(ota_stream *);
static void ota_http_data(conn_t *,const char *,size_t);
static int ota_http_begin(conn_t *);
static void send_err(int,int,const char *,const char *);
static void route(conn_t *);
static int64_t lk_now_ms(void);
'''
    destination.write_text(header + "\n".join(types) + declarations + "\n\n".join(bodies) + "\n",
                           encoding="utf-8")
    pins.update({"type:" + name: hashlib.sha256(body.encode()).hexdigest()
                 for name, body in zip(("conn_t", "webd_loop_callbacks"), types)})
    return pins
