"""Borrow original forget-options under the existing helper responsibility gate."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-save.py': 'e0789785c27ae8f5b8fc69d5f2c6e60a243ae1d45dca8acfc3de1ee243a2f569',
    'extension-helper-save.inc': '6140f6cfe55a9000102abdc39bbaf2149cee6006b53648142384007cf8fa8d5d',
    'test-extension-helper-save.c': '6fa539b5b61eaa2499d52c91bad9925af06de659b14d8a015004d2e86b74e381',
    'extract-helper-cache-forget.py': '979b5209c1498258e9ab585ad0c470d15106ab06aa2f536429a30d5b7d85c15b',
}


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review original cache-forget seam: '+old)
    return source.replace(old, new, 1)


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('cache-forget dependency drift: '+name)
    # All helper/path/seam validation remains with the original materializers.
    # Prevalidate the new original CLI seam before any output is created.
    source = helper.read_text()
    old = '''    if(forgetoptions) {
        if(cachedir<0)return errno==ENOENT?0:2;
        int rc=ext_cache_forget(cachedir);close(cachedir);return rc?2:0;
    }'''
    replace(source, old, '    if(forgetoptions)return rhc_forget(name,cachedir,errno);')
    driver = replace((DRAFT/'test-extension-helper-save.c').read_text(),
        'int main(int argc,char **argv) {',
        'static int rhc_inherited_driver(int argc,char **argv) {')
    result = load('cache_forget_save', 'prepare-extension-helper-save.py').prepare(helper, destination)
    generated = Path(result['helper'])
    source = generated.read_text()
    source = replace(source, '#include "extension-helper-save.inc"',
        '#include "extension-helper-save.inc"\n#include "extension-helper-cache-forget.inc"')
    source = replace(source, '    if(saving&&!rhf_owner)return 2;',
        '    if((saving||forgetoptions)&&!rhf_owner)return 2;')
    source = replace(source, old, '    if(forgetoptions)return rhc_forget(name,cachedir,errno);')
    gate = destination/'save-mutation-gate.generated.h'
    text = replace(gate.read_text(), 'RKM_UNINSTALL,RKM_SAVE };',
        'RKM_UNINSTALL,RKM_SAVE,RKM_CACHE_FORGET };')
    text = replace(text, 'operation>RKM_SAVE', 'operation>RKM_CACHE_FORGET')
    # Extract the unchanged ORIGINAL algorithm, including reset/EEXIST policy.
    extracted = destination/'helper-cache-forget.generated.h'
    extractor = load('cache_forget_extract', 'extract-helper-cache-forget.py')
    root = DRAFT.parents[4]/'kws/lx06-installer'
    result['cache_extraction'] = extractor.extract(root/'hooks/webd/app-extension-options.h',
        root/'runtime/model-adapter/script-settings.c', extracted)
    extracted.write_text(extracted.read_text().replace('rhcf_', 'rhc_'))
    inherited = destination/'cache-forget-inherited-driver.generated.h'
    inherited.write_text(driver)
    gate.write_text(text)
    generated.write_text(source)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_CACHE_FORGET_FIXTURE']
    result.update(cache_forget_dependencies=PINS, scope=['forget', 'ordinary save', 'forget-options'])
    result['generated_sha256'].update({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [generated, gate, extracted, inherited]})
    return result
