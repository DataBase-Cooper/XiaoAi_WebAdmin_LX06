"""Host-only source extraction for the existing binding writer and snapshots."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('unbind_readers', DRAFT/'extract-wake-review.py')
readers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readers)


def block(text, name):
    start = re.search(r'(?m)^static (?:inline )?(?:int|void) '+name+r'\(', text)
    if start is None:
        raise ValueError('unbind source function missing')
    end = re.search(r'(?m)^}\s*$', text[start.start():])
    if end is None:
        raise ValueError('unbind source boundary missing')
    return text[start.start():start.start()+end.end()]


def extract(webd, official, destination, *, owned_temp=False):
    raw = Path(webd).read_bytes().replace(b'\r\n', b'\n')
    binding = Path(official).read_bytes().replace(b'\r\n', b'\n')
    if (hashlib.sha256(raw).hexdigest() != readers.audit.PINS['hooks/webd/webd.c'] or
            hashlib.sha256(binding).hexdigest() != readers.OFFICIAL_PIN):
        raise ValueError('unbind original source drift')
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    # These are the SAME A-owned snapshot helpers used by wake_review. Do not
    # write a second binding/configuration parser for the save coordinator.
    blobs = (DRAFT/'ctl-web-declaration-catalog.inc').read_text(encoding='utf-8')
    originals = {name: block(raw.decode(), name) for name in ('app_regular', 'app_open_file')}
    originals.update({name: block(blobs, name) for name in
                      ('wc_blob_release', 'wc_blob_capture', 'wc_blob_current')})
    originals['lx06_official_bind_write_at'] = block(binding.decode(), 'lx06_official_bind_write_at')
    writer = originals['lx06_official_bind_write_at']
    edits = {
        'lx06_official_bind_write_at': 'ru_original_write_at',
        'O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC | O_NOFOLLOW, 0644':
            'O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600',
        'if (close(fd) != 0) ok = 0;':
            'if (ok && fsync(fd) != 0) ok = 0;\n    if (close(fd) != 0) ok = 0;',
        'rename(tmp, path)': 'ru_guarded_rename(tmp, path)',
    }
    for old, new in edits.items():
        if writer.count(old) != 1:
            raise ValueError('unbind writer adaptation drift')
        writer = writer.replace(old, new)
    if owned_temp:
        marker = 'if (fd < 0) return -1;'
        if writer.count(marker) != 1 or writer.count('unlink(tmp)') != 1:
            raise ValueError('unbind temporary ownership adaptation drift')
        writer = writer.replace(marker, marker +
            '\n    if (ru_temp_opened(fd,tmp)) { close(fd); return -1; }')
        writer = writer.replace('unlink(tmp)', 'ru_temp_unlink(tmp)')
    output = ('/* HOST ONLY: original readers/snapshots and minimally adapted writer. */\n'
        '#ifndef LX06_RECOGNITION_UNBIND_FIXTURE\n#error "unbind is fixture-only"\n#endif\n'
        '#define LX06_STATBUF struct stat\n#define LX06_FSTAT fstat\n' +
        '\n'.join(originals[name] for name in ('app_regular', 'app_open_file')) +
        '\n#undef LX06_STATBUF\n#undef LX06_FSTAT\n'
        'struct wc_blob { struct stat stat; size_t size; unsigned char *bytes; int present; };\n' +
        '\n'.join(originals[name] for name in ('wc_blob_release', 'wc_blob_capture', 'wc_blob_current')) +
        '\nstatic int ru_guarded_rename(const char *,const char *);\n' +
        ('static int ru_temp_opened(int,const char *);\nstatic int ru_temp_unlink(const char *);\n'
         if owned_temp else '') + writer + '\n')
    destination.write_text(output, encoding='utf-8')
    return {name: hashlib.sha256(body.encode()).hexdigest() for name, body in originals.items()}
