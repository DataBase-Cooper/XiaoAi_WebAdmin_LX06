"""Compose a reversible leaf-directory UID grant over the original input owner."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'ctl-store-root.inc': 'c234dfdc1deaf42490c6edf318ae253d9daefa7858dca9618039d216c30421c6',
    'recognition-extension-publish.inc': 'da618b4089eed58307b475d974f9c9e261e353764b868394fce7196a1fd93ef3',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review directory handoff seam: '+old)
    return text.replace(old, new)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review original directory dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('directory_publish', DRAFT/'prepare-extension-publish.py')
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    metadata = prior.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    root = ('/* HOST ONLY: original chain checker; private scoped leaf expectation. */\n'
            '#ifndef LX06_RECOGNITION_EXTENSION_DIRECTORY_FIXTURE\n'
            '#error "directory root seam is fixture-only"\n#endif\n'
            'static int (*rxd_root_hook)(const struct ctl_store_root *,int);\n'
            'static int rxd_root_current(const struct ctl_store_root *r,int fd) {\n'
            '    return rxd_root_hook?rxd_root_hook(r,fd):ctl_store_root_current(r,fd);\n}\n')
    (destination/'directory-root.generated.h').write_text(root)
    path = destination/'exchange-wrapper.generated.c'
    path.write_text(replace(path.read_text(), '#include "swap-helper-save.generated.inc"',
        '#include "directory-root.generated.h"\n#include "swap-helper-save.generated.inc"'))
    for name, old in (('swap-catalog.generated.inc','ctl_store_root_current(c->root,c->dir)'),
                      ('publish-input.generated.inc','ctl_store_root_current(w->root,w->view.dir)')):
        path = destination/name
        path.write_text(replace(path.read_text(), old, old.replace('ctl_store_root_current','rxd_root_current')))
    path = destination/'publish-scope.generated.h'
    path.write_text(replace(path.read_text(), '    int dir,location,owned,checking,failed;',
        '    int dir,location,owned,checking,failed;\n    int directory_attempted;'))
    candidate = replace((DRAFT/'recognition-extension-directory.inc').read_text(),
                        'fchown(w->dir,uid,gid)', 'rxdt_chown(w->dir,uid,gid)')
    (destination/'directory-scope.generated.h').write_text(candidate)
    driver = replace((DRAFT/'test-extension-publish.c').read_text(),
        '#include "publish-scope.generated.h"',
        '#include "publish-scope.generated.h"\n#include "test-extension-directory.c"')
    driver = replace(driver, '    puts("input_publish_native=1 held_inode=1 directory_handoff=0");return 0;',
        '    rxdt_native_stage(v);\n'
        '    puts("input_publish_native=1 held_inode=1 directory_handoff=restored");return 0;')
    (destination/'directory-publish-driver.generated.c').write_text(driver)
    path = destination/'publish-swap-driver.generated.c'
    path.write_text(replace(path.read_text(), '#include "test-extension-publish.c"',
        '#include "directory-publish-driver.generated.c"'))
    metadata['directory_handoff'] = dict(
        original_source_lf_sha256=PINS,
        root_seam_lf_sha256=hashlib.sha256(root.encode()).hexdigest(),
        directory_scope_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        synchronous=True, directory_fchown=True, directory_mode='0700 unchanged',
        ancestor_and_shared_snapshots_unchanged=True, actual_job_read=False,
        actual_executor=False, product_changed=False)
    return metadata
