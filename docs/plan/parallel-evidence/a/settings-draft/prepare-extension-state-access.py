"""Rehearse state UID access inside the original same-job directory grant."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-extension-state.inc': '4dec012750d20a95154662ee55822d447f9063f59ce901aebfd09bfa8c3f5441',
    'recognition-extension-directory.inc': '933c5eb222f776f5d4a39fdb0452fa462294459827bc9b2c9b38d1f7057c48f3',
    'test-extension-directory.c': 'a680548da4f5443095d693d185c905f1d8915870ea443f3f1c598e43171978a8',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review state access seam: '+old)
    return text.replace(old, new)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review original state access dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('state_access_directory', DRAFT/'prepare-extension-directory.py')
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    metadata = prior.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    source = (DRAFT/'recognition-extension-state.inc').read_text()
    source = replace(source, '    int held,tracked,removed,closed,checking,failed;',
        '    int held,tracked,removed,closed,checking,failed;\n'
        '    int (*transition_current)(struct rxs_work *);')
    source = replace(source, '    return rxi_held_bytes(w->view.input->dir,w->name,w->held,&w->stat,w->bytes,w->length);',
        '    if(w->transition_current) return w->transition_current(w);\n'
        '    return rxi_held_bytes(w->view.input->dir,w->name,w->held,&w->stat,w->bytes,w->length);')
    source = replace(source, 'int fd=openat(dir,name,flags,mode);',
        'int fd=openat(dir,name,(flags&~O_WRONLY)|O_RDWR,mode);')
    (destination/'access-state.generated.inc').write_text(source)
    path = destination/'exchange-wrapper.generated.c'
    path.write_text(replace(path.read_text(), '#include "recognition-extension-state.inc"',
        '#include "access-state.generated.inc"'))
    path = destination/'directory-scope.generated.h'
    path.write_text(replace(path.read_text(), '    int dir,owned,checking,failed;',
        '    int dir,owned,checking,failed;\n    int state_access_attempted;'))
    candidate = replace((DRAFT/'recognition-extension-state-access.inc').read_text(),
        'fchown(w->held,uid,gid)', 'rxsat_chown(w->held,uid,gid)')
    (destination/'state-access-scope.generated.h').write_text(candidate)
    driver = replace((DRAFT/'test-extension-directory.c').read_text(),
        '#include "directory-scope.generated.h"',
        '#include "directory-scope.generated.h"\n#include "test-extension-state-access.c"')
    driver = replace(driver, '    puts("directory_handoff_native=1 same_uid=1 mode=0700 executor=0");return 0;',
        '    rxsat_native_stage(v);\n'
        '    puts("directory_handoff_native=1 same_uid=1 mode=0700 executor=0");return 0;')
    (destination/'access-directory-driver.generated.c').write_text(driver)
    path = destination/'directory-publish-driver.generated.c'
    path.write_text(replace(path.read_text(), '#include "test-extension-directory.c"',
        '#include "access-directory-driver.generated.c"'))
    metadata['state_access'] = dict(original_source_lf_sha256=PINS,
        state_owner_candidate_lf_sha256=hashlib.sha256(source.encode()).hexdigest(),
        scope_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        synchronous=True, state_fchown=True, same_creation_fd=True,
        original_formatter=True, actual_job_read=False, product_changed=False)
    return metadata
