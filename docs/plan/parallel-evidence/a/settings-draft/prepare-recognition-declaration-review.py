"""Private audit seam over the original recognition save/restore catalog.

Reuse the pinned original count-sink preparer from the uninstall slice. No
product patch, new parser or replacement public/settings representation.
"""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-uninstall-declaration-review.py': 'f52e5d28bf910c521c0ac9fb9697856603c095d63066930c920b9c72a7b7356f',
}


def prepare(wrapper, destination):
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('recognition declaration dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('recognition_original_sink',
                                                 DRAFT/'prepare-uninstall-declaration-review.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    composition = module.prepare(wrapper, destination)
    path = Path(composition['wrapper'])
    policy = Path(destination)/'uninstall-catalog-policy.generated.h'
    text = policy.read_text()
    seam = 's->audit(public,scope,s->audit_ctx)'
    if text.count(seam) != 1:
        raise ValueError('original recognition catalog audit seam')
    policy.write_text(text.replace(seam, 'rdn_catalog_audit(public,scope,s)', 1))
    path.write_text('struct rec_catalog_scope;\n'
        'static int rdn_catalog_audit(const char *,void *,struct rec_catalog_scope *);\n'+
        path.read_text()+'\n#include "recognition-declaration-review.inc"\n')
    composition['flags'] += ['-DLX06_RECOGNITION_DECLARATION_REVIEW_FIXTURE']
    composition['audit_seam_dependencies'] = PINS
    composition['generated_sha256'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                                            for p in (policy,path)})
    return composition
