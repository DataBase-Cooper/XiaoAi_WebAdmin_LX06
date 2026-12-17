"""Pin and mechanically borrow the original cache-forget, not a new writer."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cache_forget_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
OPTIONS_PIN = '7055d786ecdc78656d868c46c986e75d8c69f8dd83452ca17b3501c4fbadc080'


def extract(source, helper, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    cli = Path(helper).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != OPTIONS_PIN or hashlib.sha256(cli).hexdigest() != audit.PINS['runtime/model-adapter/script-settings.c']:
        raise ValueError('review original cache/helper drift')
    body = audit.function(raw.decode(), 'ext_cache_forget')
    adapted = body.replace('ext_cache_forget(', 'rhcf_original(')
    for old, new, count in [('unlinkat(', 'rhcf_unlink(', 2),
                            ('openat(', 'rhcf_open(', 1), ('close(fd)', 'rhcf_close(fd)', 1)]:
        if adapted.count(old) != count:
            raise ValueError('review cache-forget syscall boundary')
        adapted = adapted.replace(old, new)
    destination.write_text('/* HOST ONLY: original cache-forget with guarded I/O. */\n'+adapted+'\n')
    return dict(original_options_sha256=hashlib.sha256(raw).hexdigest(),
                original_helper_sha256=hashlib.sha256(cli).hexdigest(),
                original_forget_sha256=hashlib.sha256(body.encode()).hexdigest(),
                adapted_forget_sha256=hashlib.sha256(adapted.encode()).hexdigest())
