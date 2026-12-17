"""Compose pinned host fixtures with the original private keeper exchange.

No product output. START/STATUS use the same peer table; all process creation,
identity and persistence seams remain the explicitly inert START fixture.
"""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def prepare(keeper, wrapper, destination):
    keeper, wrapper, destination = map(Path, (keeper, wrapper, destination))
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP directory required')
    destination.mkdir(mode=0o700)
    start = load('session_start', 'extract-keeper-start.py')
    metadata = start.extract(keeper, destination/'keeper-start.generated.h')
    source = keeper.read_bytes().replace(b'\r\n', b'\n').decode()
    request = start.audit.function(source, 'request')
    old = request[:request.index('    case LK_STOP:')]
    old = old.replace('    int e,i,found=0; unsigned count;',
        '    int e,i,found=0; unsigned count;\n    (void)i;(void)found;(void)count;', 1)
    old += '    default: abort(); /* fixture has START only */\n    }\n}'
    status = request[request.index('    case LK_STATUS:'):request.index('    case LK_RECOVER:')]
    tail = '    }\n    answer(c,e,NULL);\n}'
    if not request.endswith(tail):
        raise ValueError('review original request tail')
    new = old[:old.index('    default:')]+status+'    default: abort();\n'+tail
    header = (destination/'keeper-start.generated.h').read_text()
    if header.count(old) != 1:
        raise ValueError('review START-only extraction')
    (destination/'keeper-start.generated.h').write_text(header.replace(old, new))
    driver = (DRAFT/'test-keeper-start.c').read_text()
    boundary = 'q->flags==LK_LOG_OFF&&j==&jobs[0]'
    if driver.count(boundary) != 1:
        raise ValueError('review inert loglink seam')
    driver = driver.replace(boundary,
        '(q->flags==LK_LOG_OFF||q->flags==(LK_LOG_OFF|LK_ROOT))&&j==&jobs[0]')
    (destination/'start-source.generated.c').write_text(driver)
    seam = (DRAFT/'test-recognition-extension-admission.c').read_text()
    begin = seam.index('static int64_t lk_now_ms(')
    end = seam.index('void rex_config(')
    bridge = ('extern int rxx_exchange(const struct lk_request *,struct lk_reply *,int);\n'
              'extern int64_t rxx_now(void);\n'
              'static int64_t lk_now_ms(void) {return rxx_now();}\n'
              'static int lk_call(const struct lk_request *q,struct lk_reply *r,int timeout) {\n'
              '    rex_calls++;return rxx_exchange(q,r,timeout);\n}\n')
    adapted = seam[:begin]+bridge+seam[end:]
    (destination/'admission-exchange.generated.c').write_text(adapted)
    text = wrapper.read_text()
    marker = '#include "test-recognition-extension-admission.c"'
    if text.count(marker) != 1:
        raise ValueError('review admission wrapper')
    text = text.replace(marker, '#include "admission-exchange.generated.c"')
    text += '\n#include "test-recognition-extension-exchange.c"\n'
    (destination/'exchange-wrapper.generated.c').write_text(text)
    client = load('session_client', 'prepare-keeper-exchange.py')
    client_metadata = client.prepare(keeper.with_name('keeper_client.h'), destination/'client')
    return dict(start=metadata, client=client_metadata,
                original_status_lf_sha256=hashlib.sha256(status.encode()).hexdigest(),
                composed_request_lf_sha256=hashlib.sha256(new.encode()).hexdigest(),
                host_only=True, production_changed=False)
