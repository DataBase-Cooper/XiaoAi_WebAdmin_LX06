"""Compose input name/UID transition over the original synchronous cache swap."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
INPUT_PIN = '1e2df7abcb1f50f56e008d9cea2d58b183e462874c32528824ebbf7991ed80c9'


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review input publication seam: '+old)
    return text.replace(old, new)


def prepare(keeper, wrapper, destination):
    source = (DRAFT/'recognition-extension-input.inc').read_text()
    if hashlib.sha256(source.encode()).hexdigest() != INPUT_PIN:
        raise ValueError('review original input owner drift')
    spec = importlib.util.spec_from_file_location('publish_swap', DRAFT/'prepare-extension-swap.py')
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    metadata = prior.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    # A private generated input owner keeps a readable CREATION fd. No fresh
    # pathname is used to adopt ownership; the production source stays frozen.
    candidate = replace(source, '    int held,tracked,closed,removed,checking,failed;',
        '    int held,tracked,closed,removed,checking,failed;\n'
        '    int (*transition_current)(struct rxi_work *);')
    candidate = replace(candidate, '    return rxi_held_bytes(w->view.dir,w->name,w->held,&w->stat,',
        '    if(w->transition_current) return w->transition_current(w);\n'
        '    return rxi_held_bytes(w->view.dir,w->name,w->held,&w->stat,')
    candidate = replace(candidate, 'int fd=openat(dir,name,flags,mode);',
        'int fd=openat(dir,name,(flags&~O_WRONLY)|O_RDWR,mode);')
    (destination/'publish-input.generated.inc').write_text(candidate)
    # The original wrapper includes the owner; this is the sole private seam.
    path = destination/'exchange-wrapper.generated.c'
    path.write_text(replace(path.read_text(), '#include "recognition-extension-input.inc"',
        '#include "publish-input.generated.inc"'))
    path = destination/'swap-scope.generated.h'
    path.write_text(replace(path.read_text(),
        '    int oldfd,old_present,new_present,old_location,new_location,checking,failed;',
        '    int oldfd,old_present,new_present,old_location,new_location,checking,failed;\n'
        '    int publish_attempted;'))
    source = (DRAFT/'recognition-extension-publish.inc').read_text()
    scope = replace(source, 'fchown(w->input->held,uid,gid)', 'rxpt_chown(w->input->held,uid,gid)')
    scope = replace(scope, 'renameat(w->dir,from,w->dir,to)',
        'rxpt_rename(w->dir,from,w->dir,to)')
    (destination/'publish-scope.generated.h').write_text(scope)
    driver = (DRAFT/'test-extension-swap.c').read_text()
    driver = replace(driver, '#include "swap-scope.generated.h"',
        '#include "swap-scope.generated.h"\n#include "test-extension-publish.c"')
    driver = replace(driver, '    (void)ctx;\n    assert(!v->current(v)&&!v->cache->current(v->cache));',
        '    (void)ctx;\n    rxpt_native_stage(v);\n'
        '    assert(!v->current(v)&&!v->cache->current(v->cache));')
    (destination/'publish-swap-driver.generated.c').write_text(driver)
    path = destination/'swap-cache-driver.generated.c'
    path.write_text(replace(path.read_text(), '#include "test-extension-swap.c"',
        '#include "publish-swap-driver.generated.c"'))
    metadata['input_publication'] = dict(
        input_owner_source_lf_sha256=hashlib.sha256((DRAFT/'recognition-extension-input.inc').read_text().encode()).hexdigest(),
        input_owner_candidate_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        publication_candidate_lf_sha256=hashlib.sha256(scope.encode()).hexdigest(),
        synchronous=True, actual_input_uid_and_rename=True, directory_uid_changed=False,
        actual_job_read=False, product_changed=False)
    return metadata
