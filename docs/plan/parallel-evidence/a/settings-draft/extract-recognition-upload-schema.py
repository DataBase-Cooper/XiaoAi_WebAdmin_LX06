"""Use the unchanged original ext_read on an immutable byte loan in host TMP.

Only rename the function and its pread call; ext_parse remains the original
helper singleton. No second schema/parser or product entry.
"""
import hashlib
from pathlib import Path

SOURCE_SHA = 'ff7b18f2d7e6716b24a9796914f6da4c8701f8f6d4ddd022eeeac52ecd1b59f0'


def extract(source, destination):
    source, destination = Path(source), Path(destination)
    raw = source.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('review original extension parser before repinning')
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    text = raw.decode()
    start = text.index('static int ext_read(')
    end = text.index('\n}', start) + 2
    body = text[start:end]
    if body.count('pread(fd,head,sizeof(head)-1,0)') != 1:
        raise ValueError('original extension reader drift')
    pin = hashlib.sha256(body.encode()).hexdigest()
    body = body.replace('ext_read(', 'rec_upload_ext_read(').replace(
        'pread(fd,head,sizeof(head)-1,0)', 'rec_upload_pread(fd,head,sizeof(head)-1,0)')
    destination.write_text('#ifndef LX06_RECOGNITION_UPLOAD_FIXTURE\n'
        '#error "upload schema reader is fixture-only"\n#endif\n' + body + '\n')
    return dict(source=SOURCE_SHA, ext_read=pin)
