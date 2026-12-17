"""Borrow the original helper's has-options status expression, not its parser."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('options_audit', DRAFT / 'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['runtime/model-adapter/script-settings.c']:
        raise ValueError('review helper drift before has-options extraction')
    line = '    if(hasoptions)return catalogue<0?2:(catalogue?0:1);\n'
    if raw.decode().count(line) != 1:
        raise ValueError('review original has-options boundary')
    body = ('static int rh_original_has_options(int catalogue) {\n' +
            line.replace('if(hasoptions)', '') + '}\n')
    destination.write_text('/* HOST ONLY: original helper status expression. */\n' + body)
    return dict(original_helper_sha256=hashlib.sha256(raw).hexdigest(),
                original_has_options_sha256=hashlib.sha256(line.encode()).hexdigest(),
                adapted_has_options_sha256=hashlib.sha256(body.encode()).hexdigest())
