"""Observe original settings records, including orphans, in private host TMP."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-webcatalog.py': '06d83fa042972fdb995b664d04a2001780b5f2629db781bf03f8dc44ec3fc72b',
    'extension-helper-webcatalog.inc': '6c4b3e87279a9a0b9298a2ee360f63df8a36711677f6c4597bdec8f188ade057',
    'test-extension-helper-webcatalog.c': '82edb103a8b82f5ae48d1eb536aba1271906136ad968ccb51afd36dcd9b8ac1f',
}


def prepare(helper, destination):
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('helper records dependency drift: '+name)
    driver = (DRAFT/'test-extension-helper-webcatalog.c').read_text()
    seam = 'int main(int argc,char **argv) {'
    if driver.count(seam) != 1:
        raise ValueError('records driver seam')
    driver = driver.replace(seam, 'static int rhn_inherited_driver(int argc,char **argv) {', 1)
    seam = 'int __wrap_fsync(int fd) {'
    if driver.count(seam) != 1:
        raise ValueError('records fsync seam')
    driver = driver.replace(seam, 'static int rhn_previous_fsync(int fd) {', 1)
    spec = importlib.util.spec_from_file_location('records_webcatalog', DRAFT/'prepare-extension-helper-webcatalog.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.prepare(helper, destination)
    path = Path(destination)/'records-inherited-driver.generated.h'
    path.write_text(driver)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_RECORDS_FIXTURE']
    result['records_dependencies'] = PINS
    result['generated_sha256'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result
