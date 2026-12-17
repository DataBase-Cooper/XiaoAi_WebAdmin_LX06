"""Borrow existing catalog and wake mutation owners around the original helper."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-source.py': '5808b85e1718b1ed459fa7c9b3a60e60d4c430bb28d99f73b5a44b5ec95fb514',
    'extension-helper-source.inc': 'f9cfdb93a603d9f94f63b57f4d3dacdf58c2bef0e71dc0c0a1fba77a1c291553',
    'test-extension-helper-source.c': '5d37221e5c68ff3674acfccf1910e4767d90fab5bff9758c475805f64f83e5d1',
    'ctl-owner.inc': '3a0ea40fae76a070daaa67d4baf53d0007ecc531f51b59edebaff64760871162',
    'ctl-catalog.inc': 'd604e0656d9ea28083de63e10948ddec14558c421f9c00a975a113d31c6f20ee',
    'ctl-wake-mutation.inc': '99e377e66e5618e586a908b593a5957fa27d2ec5ac1e10a144f28f7f776839e2',
}
WEB_SHA = 'be37851e14a786aad9fec28bf68b33b421c751a49f8cd0d269bd468a5b5b8a0c'


def block(text, name):
    start = re.search(r'(?m)^static int '+name+r'\(', text)
    end = re.search(r'(?m)^}\s*$', text[start.start():]) if start else None
    if not start or not end:
        raise ValueError('original file reader seam: '+name)
    return text[start.start():start.start()+end.end()]


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('helper directory dependency drift: '+name)
    web = DRAFT.parents[4]/'kws/lx06-installer/hooks/webd/webd.c'
    raw = web.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != WEB_SHA:
        raise ValueError('original web reader drift')
    spec = importlib.util.spec_from_file_location('directory_source', DRAFT/'prepare-extension-helper-source.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    owner = (DRAFT/'ctl-owner.inc').read_text()
    # Extend the SAME original reader with the original catalog borrow scope;
    # do not include a second root reader or any extra writer/record parser.
    reader = '#include "ctl-store-root.inc"\n#define CTL_FIXTURE_SCRIPT_CAP (1024u*1024u)\n'
    reader += module.between(owner, 'typedef int (*ctl_candidate_audit)', 'static int ctl_owner_defaults(')
    web_reader = '#define LX06_STATBUF struct stat\n#define LX06_FSTAT fstat\n'
    web_reader += '\n'.join(block(raw.decode(), n) for n in ('app_regular', 'app_open_file'))
    web_reader += '\n#undef LX06_STATBUF\n#undef LX06_FSTAT\n'
    driver = (DRAFT/'test-extension-helper-source.c').read_text()
    seam = 'int main(int argc,char **argv) {'
    if driver.count(seam) != 1:
        raise ValueError('source driver seam')
    driver = driver.replace(seam, 'static int rhl_inherited_driver(int argc,char **argv) {', 1)
    result = module.prepare(helper, destination)
    paths = [destination/'source-reader.generated.h', destination/'directory-web-reader.generated.h',
             destination/'directory-inherited-driver.generated.h']
    for path, body in zip(paths, (reader, web_reader, driver)):
        path.write_text(body)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_DIRECTORY_FIXTURE', '-DLX06_WAKE_REVIEW_FIXTURE']
    result.update(directory_dependencies=PINS, original_web_reader_sha256=WEB_SHA)
    result['generated_sha256'].update({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return result
