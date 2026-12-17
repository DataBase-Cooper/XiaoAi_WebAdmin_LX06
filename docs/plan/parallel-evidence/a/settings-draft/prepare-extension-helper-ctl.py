"""Materialize original CTL save/restore responsibility checks in private TMP."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-run.py': 'f57efc2a2fefce07cc44dac806961d607b36e111373a1358b3bbd16ac7c6522a',
    'extension-helper-run.inc': 'dc681da83752be6611db519f30fc1c3cf8019fc86dce0cea3e3cbe4c396a3110',
    'test-extension-helper-run.c': 'd2c91043a63e28e11c39c95c91089d8f9e2da39e84de74247789688253b61b9f',
    'ctl-helper.inc': '02baff6f1b9981bfaffd040765164dd432869af878ea04b3869a9832b391cda8',
}


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review original CTL seam: '+old)
    return source.replace(old, new, 1)


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('helper CTL dependency drift: '+name)
    replace(helper.read_text(), '#include "ctl-helper.inc"', '')
    ctl = (DRAFT/'ctl-helper.inc').read_text()
    ctl = replace(ctl, 'static int ctl_main(int argc,char **argv) {', '''/* Defined after the original store and same responsibility gate. */
static int rhctl_bound(void);
static int rhctl_mutate(int,const char *,struct ctl_edit *);
static int ctl_main(int argc,char **argv) {''')
    ctl = replace(ctl, '    const char *script=argv[2],*name=strrchr(script,\'/\');',
        '''    if(!showing&&!rhctl_bound()) return message("invalid_or_unavailable_ctl_configuration",2);
    const char *script=argv[2],*name=strrchr(script,'/');''')
    ctl = replace(ctl, '    dir=cfg_store_open(!showing);', '    dir=cfg_store_open(0);')
    ctl = replace(ctl, 'cfg_store_transaction(dir,name,ctl_edit_record,edit)',
        'rhctl_mutate(dir,name,edit)')
    ctl = '''#ifndef LX06_EXTENSION_HELPER_CTL_FIXTURE
#error "helper CTL integration is fixture-only"
#endif
'''+ctl
    driver = replace((DRAFT/'test-extension-helper-run.c').read_text(),
        'int main(int argc,char **argv) {', 'static int rhctl_inherited_driver(int argc,char **argv) {')
    spec = importlib.util.spec_from_file_location('ctl_helper_run', DRAFT/'prepare-extension-helper-run.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The inherited chain validates direct private TMP input and new output.
    result = module.prepare(helper, destination)
    generated = Path(result['helper'])
    source = replace(generated.read_text(), '#include "ctl-helper.inc"',
        '#include "helper-ctl.generated.h"')
    source = replace(source, '#include "helper-run.generated.h"',
        '#include "helper-run.generated.h"\n#include "extension-helper-ctl.inc"')
    gate = destination/'save-mutation-gate.generated.h'
    text = replace(gate.read_text(), 'RKM_CACHE_FORGET,RKM_RUN };',
        'RKM_CACHE_FORGET,RKM_RUN,RKM_CTL_SAVE,RKM_CTL_RESTORE };')
    text = replace(text, 'operation>RKM_RUN', 'operation>RKM_CTL_RESTORE')
    part = destination/'helper-ctl.generated.h'
    inherited = destination/'ctl-inherited-driver.generated.h'
    part.write_text(ctl)
    inherited.write_text(driver)
    gate.write_text(text)
    generated.write_text(source)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_CTL_FIXTURE']
    result.update(ctl_dependencies=PINS,
        scope=['forget', 'ordinary save', 'forget-options', 'run', 'ctl-save', 'ctl-restore'])
    result['generated_sha256'].update({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [generated, gate, part, inherited]})
    return result
