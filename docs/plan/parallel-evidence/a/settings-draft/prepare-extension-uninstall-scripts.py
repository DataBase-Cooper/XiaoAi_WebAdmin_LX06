"""Layer exact request-long script sources over the pinned uninstall fixture."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-uninstall-binding.inc': '7ea2c71f2671195f576d5166139afc4a2224a6485e8638762dfadc07fa842432',
    'extension-uninstall.inc': '48d423579ee712cce3164268a3f1aa338e6a894d3170de76c393b34073897589',
    'prepare-extension-uninstall.py': '6f0d6462f14594ec1b66eb0a7a9ad3c8457c936df0cc06a2b2c001e05c936c1c',
}


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('uninstall scripts dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('uninstall_scripts_prior',
        DRAFT/'prepare-extension-uninstall.py')
    prior = importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    once = prior.once
    owner = (DRAFT/'extension-uninstall.inc').read_text()
    owner = once(owner, 'struct rkn_work {',
        'struct rks_work;\nstruct rkn_work {\n    struct rks_work *scripts;')
    owner = once(owner, 'static struct rkn_work *rkn_active;',
        'static struct rkn_work *rkn_active;\nstatic int rks_begin(struct rkn_work *);\n'
        'static int rks_current(struct rkn_work *);\nstatic void rks_release(struct rkn_work *);')
    owner = once(owner, 'return wc_blob_current(ctl_writer_store(w->scope),file,&w->target);',
        'return wc_blob_current(ctl_writer_store(w->scope),file,&w->target)||rks_current(w)?-1:0;')
    owner = once(owner, 'w->scope=scope;rhn_active=&w->records;',
        'w->scope=scope;\n    if(rks_begin(w)) {w->scope=NULL;w->failed=1;return -1;}\n'
        '    rhn_active=&w->records;')
    owner = once(owner, '    rkn_active=NULL;rki_wipe(w,sizeof(*w));free(w);',
        '    rks_release(w);\n    rkn_active=NULL;rki_wipe(w,sizeof(*w));free(w);')
    owner += '\n#include "extension-uninstall-scripts.inc"\n'
    web_path = destination/'extension-uninstall-web.generated.h'
    web = web_path.read_text()
    web = once(web, '    return unlinkat(dir,name,flags);',
        '    return rks_unlink(dir,name,flags);')
    web = once(web, '    int rc=renameat(a,from,b,to);',
        '    if(rks_commit_current()) return -1;\n    int rc=renameat(a,from,b,to);')
    web = 'static int rks_commit_current(void);\nstatic int rks_unlink(int,const char *,int);\n'+web
    binding = (DRAFT/'recognition-uninstall-binding.inc').read_text()
    binding = once(binding,'    int rc=rename(from,to);',
        '    if(rks_commit_current()) return -1;\n    int rc=rename(from,to);')
    recognition = (destination/'extension-uninstall-recognition.generated.h').read_text()
    recognition = once(recognition,'#include "recognition-uninstall-binding.inc"',
        '#include "extension-uninstall-scripts-binding.generated.h"')
    text = wrapper.read_text()
    text = once(text, '#include "extension-uninstall.inc"',
        '#include "extension-uninstall-scripts-owner.generated.h"')
    text = once(text, '#include "extension-uninstall-web.generated.h"',
        '#include "extension-uninstall-scripts-web.generated.h"')
    text = once(text,'#include "extension-uninstall-recognition.generated.h"',
        '#include "extension-uninstall-scripts-recognition.generated.h"')
    outputs = {'extension-uninstall-scripts-owner.generated.h':owner,
        'extension-uninstall-scripts-web.generated.h':web,
        'extension-uninstall-scripts-binding.generated.h':binding,
        'extension-uninstall-scripts-recognition.generated.h':recognition,
        'extension-uninstall-scripts-wrapper.generated.c':text}
    if any((destination/n).exists() for n in outputs):
        raise ValueError('refuse existing scripts generated output')
    for name, content in outputs.items():
        (destination/name).write_text(content)
    return dict(dependencies=PINS,
        generated_sha256={n:hashlib.sha256((destination/n).read_bytes()).hexdigest() for n in outputs},
        flags=['-DLX06_EXTENSION_UNINSTALL_SCRIPTS_FIXTURE'],
        wrapper=str(destination/'extension-uninstall-scripts-wrapper.generated.c'))
