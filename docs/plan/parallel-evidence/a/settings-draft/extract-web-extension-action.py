"""Pinned original extension validation, with ONE explicit HOST save diversion.

Keep the legacy keeper body for source review, but never execute it here. This
is a proposed integration seam, not an existing production settings endpoint.
"""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('extension_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, webd, destination, *, target_entry=False):
    if type(target_entry) is not bool:
        raise ValueError('boolean target entry opt-in required')
    source, webd, destination = map(Path, (source, webd, destination))
    bodies, pins = [], {}
    for path, key, names in (
            (webd, 'hooks/webd/webd.c', ('app_name_safe',)),
            (source, 'hooks/webd/app-extension-api.h', ('ext_same_origin', 'h_extension_action',
                *(('ext_query_name', 'h_extension_schema') if target_entry else ())))):
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != audit.PINS[key]:
            raise ValueError('review extension input drift: '+key)
        text = raw.decode('utf-8')
        for name in names:
            body = audit.function(text, name)
            pins[name] = hashlib.sha256(body.encode()).hexdigest()
            if name == 'h_extension_action':
                marker = '    ext_reap_idle();ext_job(name,job);'
                if body.count(marker) != 1:
                    raise ValueError('review extension validated dispatch boundary')
                if not target_entry:
                    body = body.replace(marker,
                        '    /* HOST ONLY: native owner replaces this declared save action. */\n'
                        '    ea_validated_save(fd,name,action,body);free(s);return;\n'+marker)
                body = body.replace('h_extension_action(', 'ea_original_action(', 1)
                pins['adapted_action'] = hashlib.sha256(body.encode()).hexdigest()
            if name == 'h_extension_schema':
                body = body.replace('h_extension_schema(', 'ea_original_schema(', 1)
            bodies.append(body)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    destination.write_text('#ifndef LX06_RECOGNITION_EXTENSION_HTTP_FIXTURE\n'
        '#error "extension diversion is HOST ONLY"\n#endif\n'+'\n\n'.join(bodies)+'\n', encoding='utf-8')
    return pins
