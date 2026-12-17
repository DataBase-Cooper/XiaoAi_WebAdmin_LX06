"""Keep original catalog semantics, validate its unused view with original sink.

Private TMP composition only. The original catalog's public buffer is unused;
its same serializer must validate ALL rows without an obsolete 8192B output.
Settings records retain their original 8192B bound. No parser/lock/matcher.
"""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-catalog.inc': '4a9352b6511e47647f6d0678ef305cd3e823020fefc741e82b7b11dc0f80d254',
    'generated-settings-view.inc': '70510ba73730e02353518f9b45ae4205ca3efd80c47315c6e17bcd63df99563c',
    'prepare-generated-settings-view.py': 'f226ffc9151dae7965a0dbdddd55b94997d1825db9a356e052ae1e87c3baa3d5',
}


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file()):
        raise ValueError('existing direct private TMP wrapper required')
    for name,pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('uninstall projection dependency drift: '+name)
    catalog = (DRAFT/'recognition-catalog.inc').read_text()
    seam = 'ctl_public(&w->effective,&w->map,w->public)'
    if catalog.count(seam) != 1 or catalog.count('w->public') != 1:
        raise ValueError('unused original catalog projection seam')
    catalog = catalog.replace(seam,'udn_catalog_validate(&w->effective,&w->map)',1)
    projection = (DRAFT/'generated-settings-view.inc').read_text()
    # EXACT original two-pass sink prelude and generated ctl_public projection.
    projection = projection[:projection.index('struct gsv_snapshot {')]
    projection += ('static int udn_catalog_validate(const struct cfg *cfg,const struct ctl_map *map) {\n'
                   '    struct gsv_buf count={.capacity=GSV_BYTES};\n'
                   '    return gsv_public(cfg,map,&count);\n}\n')
    text = wrapper.read_text()
    old = '#include "recognition-catalog.inc"'
    if text.count(old) != 1:
        raise ValueError('original catalog include seam')
    text = text.replace(old,'#include "uninstall-catalog-projection.generated.h"\n'
                            '#include "uninstall-catalog-policy.generated.h"',1)
    outputs = {'uninstall-catalog-projection.generated.h':projection,
               'uninstall-catalog-policy.generated.h':catalog,
               'uninstall-declaration-wrapper.generated.c':text}
    if any((destination/name).exists() for name in outputs):
        raise ValueError('refuse existing uninstall projection output')
    spec = importlib.util.spec_from_file_location('uninstall_public_sink',DRAFT/'prepare-generated-settings-view.py')
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    serializer = module.prepare(destination)
    for name,content in outputs.items(): (destination/name).write_text(content)
    return dict(dependencies=PINS,serializer=serializer,
                generated_sha256={n:hashlib.sha256((destination/n).read_bytes()).hexdigest() for n in outputs},
                flags=serializer['flags'],wrapper=str(destination/'uninstall-declaration-wrapper.generated.c'))
