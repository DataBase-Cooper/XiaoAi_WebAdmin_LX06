"""Borrow original read-only extension admission. No keeper transport/executor."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('extension_admission_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
KEEPER_SHA = '5f16fdc52be3d7fd66364fb262dad6e525b939bcb7f2fe4051d4868f5510580c'
POLICY_SHA = '27fd4559848a4182005d6d1563bce952442155d6a917dc3bac4ab5a2c55c3fe3'


def extract(webd, destination):
    webd, destination = Path(webd), Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    paths = dict(webd=webd, api=webd.with_name('app-extension-api.h'),
                 keeper=webd.parent.parent/'robust/keeper_client.h',
                 policy=webd.parent.parent/'robust/script-policy.h')
    expected = dict(webd=audit.PINS['hooks/webd/webd.c'],
                    api=audit.PINS['hooks/webd/app-extension-api.h'],
                    keeper=KEEPER_SHA, policy=POLICY_SHA)
    texts, pins = {}, {}
    for key, path in paths.items():
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        pins[key+'_lf_sha256'] = hashlib.sha256(raw).hexdigest()
        if pins[key+'_lf_sha256'] != expected[key]:
            raise ValueError('review admission input drift: '+key)
        texts[key] = raw.decode()
    text, api = texts['webd'], texts['api']
    md5 = text[text.index('typedef struct {\n  unsigned a, b, c, d;'):
               text.index('/* ================= MD5-crypt')]
    cache = text[text.index('static struct lk_reply keeper_cached;'):
                 text.index('\n/* 1=keeper')]
    declarations = '#define LK_MAGIC'+texts['keeper'].split('#define LK_MAGIC', 1)[1].split(
        'static inline int64_t lk_now_ms', 1)[0]
    trusted = audit.function(text, 'app_trusted_dir')
    trusted = trusted.replace('app_trusted_dir(', 'rex_original_trusted_dir(')
    deploy = audit.function(text, 'deploy_lock_active')
    if deploy.count('app_trusted_dir("/data/lx06", 0755, 0)') != 1:
        raise ValueError('review deploy read-only directory boundary')
    deploy = deploy.replace('app_trusted_dir("/data/lx06", 0755, 0)',
                            'rex_original_trusted_dir(REX_POLICY_DIR, 0755, 0)')
    action = audit.function(api, 'h_extension_action')
    first = action[action.index('    if(!lx06_scripts_allowed())'):action.index('    char name[65]')]
    busy = action[action.index('    if(deploy_lock_active'):action.index('    s=calloc')]
    guards = []
    for original in (first, busy):
        body, count = re.subn(r'\{app_http_error\([^\n]+?\);return;\}', '{return -1;}', original)
        if count != 1:
            raise ValueError('review original admission guard boundary')
        guards.append(body)
    helper = ('static int rex_original_admission(const char *name) {\n'
              '    char holder[128];\n'+''.join(guards)+'    return 0;\n}\n')
    blocks = dict(md5=md5, keeper_declarations=declarations, keeper_cache=cache,
                  trusted_directory=trusted, deploy_reader=deploy,
                  extension_job=audit.function(api, 'ext_job'),
                  extension_running=audit.function(api, 'ext_running'),
                  original_switch_guard=first, original_busy_guard=busy, adapted_guard=helper)
    pins.update({key:hashlib.sha256(value.encode()).hexdigest() for key,value in blocks.items()})
    destination.write_text('/* HOST ONLY; exact readers, private paths, synthetic LK_STATUS boundary. */\n'
        '#ifndef LX06_RECOGNITION_EXTENSION_ADMISSION_FIXTURE\n#error "admission is fixture-only"\n#endif\n'
        '#define LX06_STATBUF struct stat\n#define LX06_FSTAT fstat\n'
        '#define LX06_SCRIPT_POLICY_DIR REX_POLICY_DIR\n'
        '#include "script-policy.h"\n'+declarations+
        'static int64_t lk_now_ms(void);\n'
        'static int lk_call(const struct lk_request *,struct lk_reply *,int);\n'+
        '\n'.join(blocks[key] for key in ('md5','keeper_cache','trusted_directory',
            'deploy_reader','extension_job','extension_running'))+'\n'+helper+
        '#undef LX06_FSTAT\n#undef LX06_STATBUF\n', encoding='utf-8')
    return pins
