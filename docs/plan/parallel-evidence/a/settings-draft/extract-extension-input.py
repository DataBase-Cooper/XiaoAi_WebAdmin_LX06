"""Borrow the original private-input atomic writer, never the action executor."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('input_writer_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['hooks/webd/webd.c']:
        raise ValueError('review original input writer drift')
    original = {n: audit.function(raw.decode(), n) for n in ('app_atomic', 'write_all')}
    text = ('/* HOST ONLY. Original writer with scoped syscall ownership guards. */\n'
            '#ifndef LX06_RECOGNITION_EXTENSION_INPUT_FIXTURE\n#error "input is fixture-only"\n#endif\n'+
            original['write_all'].replace('write_all(', 'rxi_original_write_all(', 1)+'\n'+
            '#define openat rxi_open\n#define close rxi_close\n#define unlinkat rxi_unlink\n'
            '#define renameat rxi_rename\n#define fsync rxi_fsync\n#define fchmod rxi_chmod\n'
            '#define write_all rxi_write\n#define LX06_STATBUF struct stat\n#define LX06_STATAT fstatat\n'+
            original['app_atomic'].replace('app_atomic(', 'rxi_original_atomic(', 1)+'\n'+
            '#undef openat\n#undef close\n#undef unlinkat\n#undef renameat\n#undef fsync\n'
            '#undef fchmod\n#undef write_all\n#undef LX06_STATBUF\n#undef LX06_STATAT\n')
    destination.write_text(text, encoding='utf-8')
    return dict(webd_lf_sha256=hashlib.sha256(raw).hexdigest(),
                **{n: hashlib.sha256(s.encode()).hexdigest() for n, s in original.items()},
                adapted_sha256=hashlib.sha256(text.encode()).hexdigest())
