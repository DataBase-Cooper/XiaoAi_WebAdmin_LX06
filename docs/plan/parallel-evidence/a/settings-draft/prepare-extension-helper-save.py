"""Compose ordinary save into the original isolated helper's responsibility gate."""
import hashlib
import importlib.util
from pathlib import Path
import stat

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-forget.py': 'e677def340003662f29dcf81511bb78af08bcafcdd245563aeb2827f77821729',
    'extension-helper-forget.inc': 'd0588352ab4d3567a05d08fabb614a48fb379c9e2e6aac996de6df19cda275f9',
    'extension-mutation-gate.inc': 'e3394e03327eab9b0f29bf6fa13ed815568805c28f5627186b8f02ba5295897a',
    'ctl-store.c': '2eeb4aa2aea143b51d370337f1aecc49cbe2167f3f9e08798e4f19c2371484f4',
    'test-extension-helper-forget.c': '078086f80a3a7fd368b97a717912fa09d4e617472a4a1ea69c6232539556bd92',
}


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review original save seam: '+old)
    return source.replace(old, new, 1)


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('helper save dependency drift: '+name)
    if (not helper.is_absolute() or helper.resolve() != helper or
            not helper.is_relative_to('/tmp')):
        raise ValueError('direct private TMP helper required')
    info = helper.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('private regular helper required')
    # Validate all new seams before the existing materializer creates output.
    source = helper.read_text()
    source = replace(source,
        'return cfg_store_transaction_locked(dir,lock,name,ctl_legacy_edit,output);',
        'return rhs_save(dir,lock,name,output);')
    replace(source, '    int cachedir=ext_cache_environment(),catalogue=0;',
        '    if(saving&&!rhf_owner)return 2;\n    int cachedir=ext_cache_environment(),catalogue=0;')
    gate = (DRAFT/'extension-mutation-gate.inc').read_text()
    gate = replace(gate, 'enum { RKM_FORGET=1,RKM_UPLOAD,RKM_UNINSTALL };',
        'enum { RKM_FORGET=1,RKM_UPLOAD,RKM_UNINSTALL,RKM_SAVE };')
    gate = replace(gate, 'operation>RKM_UNINSTALL', 'operation>RKM_SAVE')
    # Reuse the already-tested synthetic driver, including forget cycle checks.
    driver = replace((DRAFT/'test-extension-helper-forget.c').read_text(),
        'int main(int argc,char **argv) {', 'static int rhs_inherited_driver(int argc,char **argv) {')
    spec = importlib.util.spec_from_file_location('save_helper_forget',
        DRAFT/'prepare-extension-helper-forget.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # This pins and validates the direct private TMP helper/output paths too.
    result = module.prepare(helper, destination)
    generated = Path(result['helper'])
    source = generated.read_text()
    source = replace(source, '#include "extension-mutation-gate.inc"',
        '#include "save-mutation-gate.generated.h"')
    source = replace(source, '#include "extension-helper-forget.inc"',
        '#include "extension-helper-forget.inc"\n#include "extension-helper-save.inc"')
    source = replace(source,
        'return cfg_store_transaction_locked(dir,lock,name,ctl_legacy_edit,output);',
        'return rhs_save(dir,lock,name,output);')
    source = replace(source, '    int cachedir=ext_cache_environment(),catalogue=0;',
        '    if(saving&&!rhf_owner)return 2;\n    int cachedir=ext_cache_environment(),catalogue=0;')
    gate_path = destination/'save-mutation-gate.generated.h'
    driver_path = destination/'save-inherited-driver.generated.h'
    gate_path.write_text(gate)
    driver_path.write_text(driver)
    generated.write_text(source)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_SAVE_FIXTURE']
    result.update(save_dependencies=PINS, scope=['forget', 'ordinary save'])
    result['generated_sha256'].update({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [generated, gate_path, driver_path]})
    return result
