"""HOST ONLY: original binding writer after the complete joint composition."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-target-settings-joint.py': '19fbf7aba12c7913b77ae0a015b46a1f3174e8bc41e1e1a23020577d74df9c32',
    'extract-recognition-unbind.py': 'fcdf5942e2c56da897b42c9557979b0cabc049d51e53c16ce4462986c9994777',
    'target-settings-joint-api.inc': 'ee441c5d427c3a3290031208243e330a7fe1d291d8063889420d2f5c17838cf7',
}


def prepare(wrapper, destination, official):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file() or wrapper.is_symlink()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('official binding dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('official_binding_extract', DRAFT/'extract-recognition-unbind.py')
    extract = importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    raw = Path(official).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != extract.readers.OFFICIAL_PIN:
        raise ValueError('official binding original writer drift')
    writer = extract.block(raw.decode(), 'lx06_official_bind_write_at')
    # SAME exclusive temp/fsync/owned-inode adaptation as conditional unbind.
    # O_RDWR permits comparing the held inode's exact generated line. No parser.
    changes = {
        'lx06_official_bind_write_at': 'tob_original_write_at',
        'O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC | O_NOFOLLOW, 0644':
            'O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600',
        'if (fd < 0) return -1;':
            'if (fd < 0) return -1;\n    if (tob_temp_opened(fd,tmp)) { close(fd); return -1; }',
        'if (close(fd) != 0) ok = 0;':
            'if (ok && fsync(fd) != 0) ok = 0;\n    if (close(fd) != 0) ok = 0;',
        'rename(tmp, path)': 'tob_rename(tmp, path)',
        'unlink(tmp)': 'tob_temp_unlink(tmp)',
    }
    for old, new in changes.items():
        if writer.count(old) != 1:
            raise ValueError('official binding writer seam drift')
        writer = writer.replace(old, new, 1)
    text = wrapper.read_text()
    if text.count('#include "target-settings-joint-api.inc"') != 1:
        raise ValueError('complete original joint composition required')
    outputs = {
        'official-binding-writer.generated.h':
            'static int tob_temp_opened(int,const char *);\n'
            'static int tob_temp_unlink(const char *);\n'
            'static int tob_rename(const char *,const char *);\n'+writer+'\n',
        'official-binding-wrapper.generated.c': text+
            '\n#include "official-binding-writer.generated.h"\n#include "target-official-binding.inc"\n',
    }
    if any((destination/name).exists() or (destination/name).is_symlink() for name in outputs):
        raise ValueError('refuse existing official binding output')
    for name, content in outputs.items():
        with (destination/name).open('x', encoding='utf-8', newline='\n') as output:
            output.write(content)
    return dict(fixture_only=True, integrated=False, dependencies=PINS,
        original_writer_sha256=hashlib.sha256(extract.block(raw.decode(), 'lx06_official_bind_write_at').encode()).hexdigest(),
        generated_sha256={name:hashlib.sha256((destination/name).read_bytes()).hexdigest() for name in outputs},
        wrapper=str(destination/'official-binding-wrapper.generated.c'),
        flags=['-DLX06_TARGET_OFFICIAL_BINDING_FIXTURE'])
