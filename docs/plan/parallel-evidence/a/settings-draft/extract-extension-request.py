"""Borrow the original extension request and legacy-mode validation only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('action_request_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['hooks/webd/app-extension-api.h']:
        raise ValueError('review original extension request drift')
    text = audit.function(raw.decode(), 'h_extension_action')
    start = text.index('    if(strlen(body)>EXT_CAP||')
    end = text.index('    if(deploy_lock_active', start)
    envelope = text[start:end]
    failure = '        app_http_error(fd,400,"扩展请求或名称不合法");return;'
    if envelope.count(failure) != 1:
        raise ValueError('review original envelope boundary')
    start = text.index('    int values=xz_json_object_get(&request,0,"values");')
    end = text.index('    ext_reap_idle();ext_job(name,job);', start)
    legacy = text[start:end]
    failures = ('            free(s);app_http_error(fd,400,"扩展声明无效");return;',
                '            free(s);app_http_error(fd,403,"打断方式尚未验证，不能通过扩展操作修改");return;')
    for old in failures:
        if legacy.count(old) != 1:
            raise ValueError('review original legacy-mode boundary')
        legacy = legacy.replace(old, '            return -1;')
    body = ('static int ra_original_request(const struct ext_schema *s,const char *body,\n'
            '        const char *target,char action[33]) {\n'
            '    xz_json_doc request;char name[65];\n' +
            envelope.replace(failure, '        return -1;') +
            '    if(strcmp(name,target)||!ext_request(s,body,action)) return -1;\n' +
            legacy + '    return 0;\n}\n')
    # The same pinned basename predicate is already in ctl-selection's retained
    # original appmeta extraction. Verify its source; do not define it twice.
    webd = Path(source).with_name('webd.c')
    webraw = webd.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(webraw).hexdigest() != audit.PINS['hooks/webd/webd.c']:
        raise ValueError('review original script-name predicate drift')
    predicate = audit.function(webraw.decode(), 'app_name_safe')
    destination.write_text('/* HOST ONLY: original request validation, no dispatch. */\n' +
                           body, encoding='utf-8')
    return dict(original_api_sha256=hashlib.sha256(raw).hexdigest(),
                original_name_predicate_sha256=hashlib.sha256(predicate.encode()).hexdigest(),
                original_envelope_sha256=hashlib.sha256(envelope.encode()).hexdigest(),
                original_legacy_guard_sha256=hashlib.sha256(text[start:end].encode()).hexdigest(),
                adapted_request_sha256=hashlib.sha256(body.encode()).hexdigest())
