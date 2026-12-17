"""Whole pinned native forward function for isolated host composition only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('native_forward_callers', DRAFT/'extract-wake-callers.py')
callers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(callers)


def extract(native, destination):
    raw = Path(native).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != callers.NATIVE_PIN:
        raise ValueError('original native forward drift')
    path = Path(destination).resolve()
    if not str(path).startswith('/tmp/') or path.exists():
        raise ValueError('new private TMP output required')
    body = callers.readers.audit.function(raw.decode(), 'forward_wake')
    path.write_text('/* Whole original function; no registration or device IO. */\n'
        '#ifndef LX06_RECOGNITION_NATIVE_FIXTURE\n'
        '#error "recognition native is fixture-only"\n#endif\n'+body+'\n', encoding='utf-8')
    return hashlib.sha256(body.encode()).hexdigest()
