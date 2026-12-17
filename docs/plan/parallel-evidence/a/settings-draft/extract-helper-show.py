"""Borrow the pinned helper's public projection, excluding stdout and exec."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('show_audit', DRAFT / 'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['runtime/model-adapter/script-settings.c']:
        raise ValueError('review helper drift before show extraction')
    text = raw.decode()
    start = text.index('    used=0;\n    if(append("{\\"message\\":")')
    end = text.index('    puts(output);return 0;\n', start)
    block = text[start:end]
    prepared = block
    # Original failure messages write stdout. The borrowing call reports a
    # private refusal instead and leaves every caller-owned output untouched.
    for message, count in [('配置输出超过限制', 2), ('模型目录格式错误', 1)]:
        old = 'return message("' + message + '",2);'
        if prepared.count(old) != count:
            raise ValueError('review original public projection boundary')
        prepared = prepared.replace(old, 'return -1;')
    prepared = 'static int rh_original_public(int saving) {\n' + prepared + '    return 0;\n}\n'
    destination.write_text('/* HOST ONLY: original public projection, no stdout/exec. */\n' + prepared)
    return dict(original_helper_sha256=hashlib.sha256(raw).hexdigest(),
                original_public_projection_sha256=hashlib.sha256(block.encode()).hexdigest(),
                adapted_projection_sha256=hashlib.sha256(prepared.encode()).hexdigest())
