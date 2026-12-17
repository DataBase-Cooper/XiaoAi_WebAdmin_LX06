"""Compose the existing reserved-schema materializer into private owner builds.

Returns one helper copy and an include alias to the SAME original parser.
No product source, owner algorithm, upload reader or schema rule is rewritten.
"""
import hashlib
import importlib.util
from pathlib import Path
import stat

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-reserved-schema.py': '2ccb4c6188c5df18a3c7ee8241a35465d6e5bd3141501e37e19e43dc521800a3',
    'extension-reserved-schema.inc': '2648cd579c9dcb9808d77b3b63556dbdd8e2a67b70afbf6904a73f81c731cd59',
}


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    # This is a host fixture materializer, never an installer/source updater.
    for path in (helper, destination.parent):
        if not path.is_absolute() or path.resolve() != path or not path.is_relative_to('/tmp'):
            raise ValueError('direct private TMP paths required')
    info = helper.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('private regular helper required')
    if destination.parent != helper.parent or destination.exists() or destination.is_symlink():
        raise ValueError('new sibling TMP output directory required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('reserved owner dependency drift: '+name)
    # Validate the helper seam before creating any output. The delegated
    # materializer pins the complete original app-extension.h independently.
    seam = '#include "../../hooks/webd/app-extension.h"'
    if helper.read_text().count(seam) != 1:
        raise ValueError('review original owner helper include seam')
    spec = importlib.util.spec_from_file_location('reserved_owner_schema',
        DRAFT/'prepare-extension-reserved-schema.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if hashlib.sha256(module.HEADER.read_bytes()).hexdigest() != module.HEADER_SHA:
        raise ValueError('review original extension schema source drift')
    destination.mkdir(mode=0o700)
    generated = module.prepare(destination, helper)
    alias = destination/'app-extension.h'
    alias.write_text('/* HOST ONLY: same reserved original parser, no second schema. */\n'
        '#include "reserved-app-extension.generated.h"\n')
    artifacts = [generated, alias, destination/'reserved-app-extension.generated.h']
    return dict(helper=str(generated), include=str(destination),
        flags=['-I'+str(destination), '-DLX06_EXTENSION_RESERVED_SCHEMA_FIXTURE'],
        original_header_sha256=module.HEADER_SHA, dependencies=PINS,
        generated_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts},
        fixture_only=True, production_integrated=False)
