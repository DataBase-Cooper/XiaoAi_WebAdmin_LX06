"""Pinned helper forget operation for borrowed-lock host fixtures only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('forget_audit', DRAFT / 'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def forget_body(source, *, name, unlink='unlinkat', sync='fsync'):
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['runtime/model-adapter/script-settings.c']:
        raise ValueError('review helper drift before forget extraction')
    text = raw.decode()
    start = text.index('    if(forgetting) {\n')
    block = text[start:text.index('    if(dir>=0&&read_stored', start)]
    pin = hashlib.sha256(block.encode()).hexdigest()
    block = block.removeprefix('    if(forgetting) {\n').removesuffix('    }\n')
    for marker, replacement in (('goto bad', 'return -1'),
            ('        if(lock>=0)close(lock);\n', ''),
            ('        if(dir>=0)close(dir);\n', ''),
            ('unlinkat(dir,file,0)', f'{unlink}(dir,file,0)'),
            ('fsync(dir)', f'{sync}(dir)')):
        if block.count(marker) != 1:
            raise ValueError('review helper forget boundary: ' + marker)
        block = block.replace(marker, replacement)
    return f'static int {name}(int dir,const char *name) {{\n' + block + '}\n', pin


def extract(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    body, pin = forget_body(source, name='rec_forget_original',
        unlink='rec_forget_unlink', sync='rec_forget_sync')
    destination.write_text('/* Generated from pinned helper, borrowed lock only. */\n' + body)
    return {'helper_forget_block': pin}
