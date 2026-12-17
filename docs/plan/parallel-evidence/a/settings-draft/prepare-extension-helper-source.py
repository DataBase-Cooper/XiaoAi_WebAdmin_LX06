"""Retain original helper source dependencies, with no production entry point."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-ctl.py': '1953ca39c8084a9fa510e4343bc95133edbd200543d79c86445cc5c73e3a931e',
    'extension-helper-ctl.inc': 'f2a6185876b55ff1fd493fa7d1e0262af8e9c8aff65b658ce1de696c53229312',
    'test-extension-helper-ctl.c': 'b16f43964f53d270959ee3e56131a611af35cc6f5c66283e3e71b23d1f81e23a',
    'ctl-owner.inc': '3a0ea40fae76a070daaa67d4baf53d0007ecc531f51b59edebaff64760871162',
    'ctl-store-root.inc': 'c234dfdc1deaf42490c6edf318ae253d9daefa7858dca9618039d216c30421c6',
}


def between(text, start, end):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('review original source snapshot seam')
    return text[text.index(start):text.index(end)]


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('helper source dependency drift: '+name)
    owner = (DRAFT/'ctl-owner.inc').read_text()
    # Exact existing readers, not a second script/declaration/record parser.
    reader = '#include "ctl-store-root.inc"\n#define CTL_FIXTURE_SCRIPT_CAP (1024u*1024u)\n'
    reader += between(owner, 'struct ctl_revision {', 'struct ctl_owner_edit {')
    reader += between(owner, 'static int ctl_script_dir(', '/* An open directory alone')
    reader += between(owner, 'static int ctl_same_stat(', 'static int ctl_owner_defaults(')
    driver = (DRAFT/'test-extension-helper-ctl.c').read_text()
    if driver.count('int main(int argc,char **argv) {') != 1:
        raise ValueError('review original CTL driver seam')
    driver = driver.replace('int main(int argc,char **argv) {',
                            'static int rhd_inherited_driver(int argc,char **argv) {', 1)
    spec = importlib.util.spec_from_file_location('source_ctl', DRAFT/'prepare-extension-helper-ctl.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.prepare(helper, destination)
    paths = [destination/'source-reader.generated.h', destination/'source-inherited-driver.generated.h']
    paths[0].write_text(reader)
    paths[1].write_text(driver)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_SOURCE_FIXTURE']
    result['source_dependencies'] = PINS
    result['generated_sha256'].update({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return result
