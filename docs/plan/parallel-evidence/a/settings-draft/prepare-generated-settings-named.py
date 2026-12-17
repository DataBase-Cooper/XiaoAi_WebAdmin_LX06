"""Reuse the existing named-source/web88 reader materializer, never a parser."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-webcatalog.py': '06d83fa042972fdb995b664d04a2001780b5f2629db781bf03f8dc44ec3fc72b',
}


def prepare(helper, destination):
    destination = Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or destination.exists()
            or destination.is_symlink()):
        raise ValueError('new direct private TMP directory required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('named settings dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('named_webcatalog',
        DRAFT/'prepare-extension-helper-webcatalog.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.prepare(helper, destination)
    result['named_dependencies'] = PINS
    result['flags'] += ['-DLX06_GENERATED_SETTINGS_NAMED_FIXTURE']
    return result
