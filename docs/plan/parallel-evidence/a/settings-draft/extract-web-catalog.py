"""Private TMP extraction of the original metadata name/order readers."""
import hashlib
from pathlib import Path
import re

def extract(source, destination):
    # The established writer inventory owns the production-source pin.
    import importlib.util
    spec = importlib.util.spec_from_file_location('catalog_writer_audit', Path(__file__).with_name('audit-writers.py'))
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['hooks/webd/webd.c']:
        raise ValueError('review webd source drift before extraction')
    destination = Path(destination)
    if destination.exists() or not str(destination.resolve()).startswith('/tmp/'):
        raise ValueError('new private TMP output required')
    text, bodies, pins = raw.decode(), [], {}
    for name in ('appmeta_count', 'appmeta_get'):
        start = re.search(r'(?m)^static int ' + name + r'\(', text)
        end = re.search(r'(?m)^}\s*$', text[start.start():]) if start else None
        if end is None:
            raise ValueError('missing original catalog function')
        body = text[start.start():start.start()+end.end()]
        pins[name] = hashlib.sha256(body.encode()).hexdigest()
        bodies.append(body)
    destination.write_text('#ifndef LX06_WEB_DECLARATION_CATALOG_FIXTURE\n#error "catalog is fixture-only"\n#endif\n'
                           + '\n'.join(bodies) + '\n')
    return pins
