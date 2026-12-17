"""Borrow only the original initial-state call and state writer; no executor."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('state_writer_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(api, runner, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    sources = {}
    for path, name in ((api, 'app-extension-api.h'), (runner, 'app-extension-runner.h')):
        raw = Path(path).read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != audit.PINS['hooks/webd/'+name]:
            raise ValueError('review original initial-state source drift: '+name)
        sources[name] = raw
    writer = audit.function(sources['app-extension-runner.h'].decode(), 'ext_save_state')
    action = audit.function(sources['app-extension-api.h'].decode(), 'h_extension_action')
    calls = re.findall(r'ext_save_state\(d,1,0,"(?:[^"\\]|\\.)*"\)', action)
    if len(calls) != 1:
        raise ValueError('review initial-state call')
    call = calls[0].replace('(d,', '(dir,', 1)
    aliases = dict(ext_values_updated='rxs_values_updated', ext_save_state='rxs_original_save',
                   openat='rxs_open', close='rxs_close', unlinkat='rxs_unlink',
                   renameat='rxs_rename', write_all='rxs_write')
    text = ('/* HOST ONLY. Original state writer with scoped ownership guards. */\n'
            '#ifndef LX06_RECOGNITION_EXTENSION_STATE_FIXTURE\n#error "state is fixture-only"\n#endif\n'
            'static int rxs_values_updated;\n'+
            ''.join('#define '+k+' '+v+'\n' for k,v in aliases.items())+writer+'\n'+
            'static int rxs_original_initial(int dir) {\n'
            '    rxs_values_updated=0;return '+call+';\n}\n'+
            ''.join('#undef '+k+'\n' for k in aliases))
    destination.write_text(text, encoding='utf-8')
    return dict(source_lf_sha256={k:hashlib.sha256(v).hexdigest() for k,v in sources.items()},
                writer_lf_sha256=hashlib.sha256(writer.encode()).hexdigest(),
                call_lf_sha256=hashlib.sha256(calls[0].encode()).hexdigest(),
                adapted_sha256=hashlib.sha256(text.encode()).hexdigest())
