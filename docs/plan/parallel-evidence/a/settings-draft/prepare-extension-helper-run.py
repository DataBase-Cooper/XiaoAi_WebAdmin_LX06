"""Borrow original run under the original lock and responsibility gate, TMP only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-cache-forget.py': '50ccf41ba136c53ad229701996b6a7d8265aac4fb4fcd7b4127c86570ef63b62',
    'extension-helper-cache-forget.inc': '5429cc77b03f8c870c3dfdae7392eb980ee232ce12e3f9578d9060884c57a34c',
    'test-extension-helper-cache-forget.c': '12ef54163b46f6d4763c5116d0deca6b0e326363e2ce275662aabd17de36fd38',
}
ORIGINAL_RUN = '''    if(running) {
        for(int i=0;i<schema.nf;i++)if(present[i]) {
            char env[65];if(!ext_text(&schema.doc,schema.fields[i].token,"env",env,sizeof(env),0))return 2;
            if(*env&&setenv(env,values[i],1))return 2;
        }
        execvp(argv[3],argv+3);return 127;
    }'''


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review original run seam: '+old)
    return source.replace(old, new, 1)


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('helper run dependency drift: '+name)
    # Prevalidate new seams before delegating original private-TMP validation.
    source = helper.read_text()
    replace(source, ORIGINAL_RUN, '')
    replace(source, '    if(saving||(forgetting&&dir>=0)) {', '')
    replace(source, '    if(dir>=0&&read_stored(dir,name)<0)goto bad;', '')
    participant = (DRAFT/'extension-helper-run.inc').read_text()
    body = ORIGINAL_RUN[len('    if(running) {\n'):-len('\n    }')]
    body = replace(body, 'execvp(argv[3],argv+3);',
        'if(view->current(view))return 2;\n        execvp(w->argv[0],w->argv);')
    participant = replace(participant, '    /* ORIGINAL_RUN_BODY */', body)
    driver = replace((DRAFT/'test-extension-helper-cache-forget.c').read_text(),
        'int main(int argc,char **argv) {', 'static int rhr_inherited_driver(int argc,char **argv) {')
    spec = importlib.util.spec_from_file_location('run_cache_forget',
        DRAFT/'prepare-extension-helper-cache-forget.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.prepare(helper, destination)
    generated = Path(result['helper'])
    source = generated.read_text()
    source = replace(source, '#include "extension-helper-cache-forget.inc"',
        '#include "extension-helper-cache-forget.inc"\n#include "helper-run.generated.h"')
    source = replace(source, '    if((saving||forgetoptions)&&!rhf_owner)return 2;',
        '    if((saving||forgetoptions||running)&&!rhf_owner)return 2;')
    source = replace(source, '    if(saving||(forgetting&&dir>=0)) {',
        '    if(saving||((forgetting||running)&&dir>=0)) {')
    source = replace(source, '    if(dir>=0&&read_stored(dir,name)<0)goto bad;', '''    if(running) {
        int result=rhr_run(dir,lock,name,argv+3);
        if(lock>=0)close(lock);
        if(dir>=0)close(dir);
        return result;
    }
    if(dir>=0&&read_stored(dir,name)<0)goto bad;''')
    source = replace(source, ORIGINAL_RUN, '')
    gate = destination/'save-mutation-gate.generated.h'
    text = replace(gate.read_text(), 'RKM_SAVE,RKM_CACHE_FORGET };',
        'RKM_SAVE,RKM_CACHE_FORGET,RKM_RUN };')
    text = replace(text, 'operation>RKM_CACHE_FORGET', 'operation>RKM_RUN')
    part = destination/'helper-run.generated.h'
    inherited = destination/'run-inherited-driver.generated.h'
    part.write_text(participant)
    inherited.write_text(driver)
    gate.write_text(text)
    generated.write_text(source)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_RUN_FIXTURE']
    result.update(run_dependencies=PINS, scope=['forget', 'ordinary save', 'forget-options', 'run'])
    result['generated_sha256'].update({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [generated, gate, part, inherited]})
    return result
