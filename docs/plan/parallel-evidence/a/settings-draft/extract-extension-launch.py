"""Extract the original START request construction, WITHOUT its RPC or executor."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('launch_writer_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(webd, destination):
    webd, destination = Path(webd), Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    texts, pins = {}, {}
    for path in (webd, webd.with_name('app-extension-api.h')):
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        digest = hashlib.sha256(raw).hexdigest()
        if digest != audit.PINS['hooks/webd/'+path.name]:
            raise ValueError('review launch source drift: '+path.name)
        texts[path.name] = raw.decode()
        pins[path.name] = digest
    action = audit.function(texts['app-extension-api.h'], 'h_extension_action')
    start = action.index('    memset(&q,0,sizeof(q));q.magic=LK_MAGIC;q.action=LK_START;')
    end = action.index('    if(lk_call(&q,&r,500))goto fail;', start)
    block = action[start:end]
    markers = texts['webd.c'][texts['webd.c'].index('#define APP_RESIDENT '):
                              texts['webd.c'].index('#include "../xiaoai/script-audio-mode.h"')]
    # The inventory helper accepts int/void/long only; keep this unsigned
    # function byte-for-byte, bounded by its column-zero closing brace.
    scanner_start = texts['webd.c'].index('static unsigned app_marker_flags(')
    scanner_end = texts['webd.c'].index('\n}', scanner_start)+2
    scanner = texts['webd.c'][scanner_start:scanner_end]
    # q stays a local struct so the exact original construction remains intact.
    text = ('/* HOST ONLY. Construction only: no lk_call, START, STOP or exec. */\n'
            '#ifndef LX06_RECOGNITION_EXTENSION_LAUNCH_FIXTURE\n#error "launch is fixture-only"\n#endif\n'+
            markers+'\n'+scanner.replace('app_marker_flags(', 'rxl_original_markers(', 1)+'\n'
            '#define app_file_marker_flags(name) markers\n'
            'static void rxl_original_request(const char *name,const char *job,\n'
            '        const char *runner,const char *path,const char *script,const char *action,\n'
            '        unsigned markers,struct lk_request *out) {\n'
            '    (void)name;struct lk_request q;\n'+block+
            '    memcpy(out,&q,sizeof(q));rec_owner_wipe(&q,sizeof(q));\n}\n#undef app_file_marker_flags\n')
    destination.write_text(text, encoding='utf-8')
    return dict(source_lf_sha256=pins,
                construction_lf_sha256=hashlib.sha256(block.encode()).hexdigest(),
                scanner_lf_sha256=hashlib.sha256(scanner.encode()).hexdigest(),
                adapted_sha256=hashlib.sha256(text.encode()).hexdigest())
