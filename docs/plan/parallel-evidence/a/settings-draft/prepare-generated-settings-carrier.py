"""Compose the SAME full-script parser with the existing fd/store readers."""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'declaration-reader.c': '12f46ad6af5eb4d1661eb1104c560130fdb860a822387b4f6aa0e42eb12982c8',
    'generated-settings.inc': 'de5eb5376b039a4a6a7f53b3ce24969fb0ecd69be4f4ce154b0736c62bf941fb',
    'test-generated-settings.c': '241d34f7e0a1daf2b14d034e05a939f8a226573b19d32d33fd99fdc0cb6cbdfe',
    'rev11-upload-parser.patch': '6239b71810e7e6863cc06bdfa06f2c162dc676cfca959efe8cc70966177a9c4a',
    'test-generated-settings-named.c': '6b6312d0ee5df89f2f8d5ca9d21748b20aec4a5670627d6efca15ad0a83a8227',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review full carrier seam')
    return text.replace(old, new, 1)


def prepare(destination):
    destination = Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or destination.exists()
            or destination.is_symlink()):
        raise ValueError('new direct private TMP directory required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('full carrier dependency drift: '+name)
    raw = (DRAFT/'declaration-reader.c').read_text()
    start, end = 'int decl_read_fd(', 'static int phrase('
    if raw.count(start) != 1 or raw.count(end) != 1:
        raise ValueError('review original fd reader boundaries')
    reader = raw[raw.index(start):raw.index(end)]
    reader = once(reader, start, 'static int gsc_read_fd(')
    reader = once(reader, '(uintmax_t)before.st_size>CFG_DECL_BYTES',
                  '(uintmax_t)before.st_size>GSC_SCRIPT_BYTES')
    reader = once(reader, '    rc=cfg_parse(raw,n,next);',
                  '    size_t extent=0;\n    rc=cfg_parse_script(raw,n,next,&extent);')
    reader = once(reader, '    free(next); free(raw); return rc;',
                  '    rki_wipe(next,sizeof(*next));rki_wipe(raw,n+1);\n'
                  '    free(next); free(raw); return rc;')
    guard = '#ifndef LX06_GENERATED_SETTINGS_CARRIER_FIXTURE\n#error "full carrier is fixture-only"\n#endif\n'
    reader = guard+'#define GSC_SCRIPT_BYTES (1024u*1024u)\n'+reader
    composition = (DRAFT/'generated-settings.inc').read_text()
    composition = once(composition, 'rc=decl_read_fd(fd,&o->defaults);',
                       'rc=gsc_read_fd(fd,&o->defaults);')
    composition = once(composition, 'Immutable header-only fd and complete record',
                       'Immutable complete-script fd and complete record')
    driver = (DRAFT/'test-generated-settings.c').read_text()
    driver = once(driver, '#include "generated-settings.inc"',
        '#define pread test_pread\n#define malloc test_malloc\n'
        '#include "generated-settings-carrier-reader.generated.h"\n'
        '#undef pread\n#undef malloc\n'
        '#include "generated-settings-carrier.generated.h"')
    named = (DRAFT/'test-generated-settings-named.c').read_text()
    named = once(named, '#include "test-generated-settings.c"',
                 '#include "generated-settings-carrier-driver.generated.h"')
    named = once(named, 'int main(int argc,char **argv) {',
                 'static int gsc_inherited_main(int argc,char **argv) {')
    # rev12 adds the current expression validation before this signature.
    # Adapt that context line only; keep the original full-script loop intact.
    parser_patch = once((DRAFT/'rev11-upload-parser.patch').read_text(),
        '     return CFG_OK;\n }\n-int cfg_parse(',
        '     return cfg_expr_channels(c);\n }\n-int cfg_parse(')
    files = {
        'generated-settings-carrier-reader.generated.h': reader,
        'generated-settings-carrier.generated.h': guard+composition,
        'generated-settings-carrier-driver.generated.h': guard+driver,
        'generated-settings-carrier-named.generated.h': guard+named,
        'generated-settings-carrier-parser.patch': parser_patch,
    }
    destination.mkdir(mode=0o700)
    for name, content in files.items():
        (destination/name).write_text(content)
    return dict(dependencies=PINS, parser_patch='generated-settings-carrier-parser.patch',
        generated_sha256={name: hashlib.sha256((destination/name).read_bytes()).hexdigest()
                          for name in files},
        flags=['-DLX06_GENERATED_SETTINGS_CARRIER_FIXTURE', '-DLX06_REV11_UPLOAD_FIXTURE'])
