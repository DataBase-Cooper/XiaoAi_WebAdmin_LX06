"""Materialize the original parser with exact internal-key admission checks.

Only caller-owned TMP output changes. No production registration or new parser.
"""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
ROOT = DRAFT.parents[4]
HEADER = ROOT/'kws/lx06-installer/hooks/webd/app-extension.h'
HEADER_SHA = 'ff7b18f2d7e6716b24a9796914f6da4c8701f8f6d4ddd022eeeac52ecd1b59f0'


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review reserved schema seam: '+old)
    return source.replace(old, new, 1)


def prepare(destination, helper):
    raw = HEADER.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HEADER_SHA:
        raise ValueError('review original extension schema source drift')
    destination = Path(destination)
    header = destination/'reserved-app-extension.generated.h'
    source = raw.decode().replace('\r\n', '\n')
    source = replace(source, '#include "../../runtime/doubao/src/json.c"',
        '#include "'+(ROOT/'kws/lx06-installer/runtime/doubao/src/json.c').as_posix()+'"')
    source = replace(source, 'static int ext_ident(const char *s) {',
        '#include "'+(DRAFT/'extension-reserved-schema.inc').as_posix()+'"\n'
        'static int ext_ident(const char *s) {')
    source = replace(source, '!ext_ident(f->name)||ext_field_index(s,f->name)>=0||',
        '!ext_ident(f->name)||ext_settings_reserved(f->name)||ext_field_index(s,f->name)>=0||')
    # Validate all seams before creating either generated output.
    helper_source = replace(Path(helper).read_text(), '#include "../../hooks/webd/app-extension.h"',
        '#include "'+header.as_posix()+'"')
    header.write_text(source)
    result = destination/'reserved-script-settings.generated.c'
    result.write_text(helper_source)
    return result
