"""Retain original switch/deploy guards; no idle busy check in running phase."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('running_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(webd, destination):
    webd, destination = Path(webd), Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    texts, pins = {}, {}
    for name in ('webd.c', 'app-extension-api.h'):
        raw = webd.with_name(name).read_bytes().replace(b'\r\n', b'\n')
        pins[name] = hashlib.sha256(raw).hexdigest()
        if pins[name] != audit.PINS['hooks/webd/'+name]:
            raise ValueError('review running admission source drift: '+name)
        texts[name] = raw.decode()
    action = audit.function(texts['app-extension-api.h'], 'h_extension_action')
    switch = action[action.index('    if(!lx06_scripts_allowed())'):action.index('    char name[65]')]
    busy = action[action.index('    if(deploy_lock_active'):action.index('    s=calloc')]
    if busy.count('||ext_running(name)!=0') != 1:
        raise ValueError('review original idle admission boundary')
    scopes = busy.replace('||ext_running(name)!=0', '')
    bodies = []
    for original in (switch, scopes):
        body, count = re.subn(r'\{app_http_error\([^\n]+?\);return;\}', '{return -1;}', original)
        if count != 1:
            raise ValueError('review original scope guard')
        bodies.append(body)
    code = ('/* HOST ONLY. Running identity replaces ONLY the idle busy check. */\n'
            '#ifndef LX06_RECOGNITION_EXTENSION_RUNNING_FIXTURE\n'
            '#error "running phase is fixture-only"\n#endif\n'
            'static int rxr_original_scopes(void) {\n    char holder[128];\n'+
            ''.join(bodies)+'    return 0;\n}\n')
    destination.write_text(code, encoding='utf-8')
    return dict(source_lf_sha256=pins, original_switch_sha256=hashlib.sha256(switch.encode()).hexdigest(),
                original_busy_sha256=hashlib.sha256(busy.encode()).hexdigest(),
                adapted_sha256=hashlib.sha256(code.encode()).hexdigest())
