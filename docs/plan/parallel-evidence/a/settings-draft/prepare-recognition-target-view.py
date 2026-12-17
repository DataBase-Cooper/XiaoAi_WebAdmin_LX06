"""Opt-in complete target PUBLIC read, using the original owner transaction.

The original APIs/record limits stay unchanged. Only a new private read entry
selects the measured serializer instead of the legacy 8192B public buffer.
No product source is overwritten. Run after the complete target preparer.
"""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'ctl-owner.inc': '3a0ea40fae76a070daaa67d4baf53d0007ecc531f51b59edebaff64760871162',
    'prepare-recognition-target-source.py': '7c08efded2a62df2a4162896df2fa7aed4cf5a59328ef8695273f0ba579c0320',
    'prepare-uninstall-declaration-review.py': 'f52e5d28bf910c521c0ac9fb9697856603c095d63066930c920b9c72a7b7356f',
}
GENERATED_PINS = {
    'target-source-owner.generated.h': 'db9b46db1d58c88a8b4aaa03c04c04aea6a7e9209a98399562f95489e0f66cee',
    'target-source-recognition.generated.h': '02f327db0df64e2b75f044b6e2461e069acf0a5929161352534c16d972c95a6e',
    'target-source-extension.generated.h': '1c6b626558f5d060a81d8d972de6a12237f79269f84401612a82a958d1b522f5',
    'uninstall-catalog-projection.generated.h': '80fa11e38a88ec0ce54abf4dc1fa4891c497aa01afd5a70fd32e63c5871da68f',
    'generated-settings-view.generated.h': 'd18ca9cbe6217b951e2e5a4457c06143f2fdf94e4fad16fcda51804ae01276d1',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('original complete target view seam drift')
    return text.replace(old, new, 1)


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file() or wrapper.is_symlink()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('recognition target view dependency drift: '+name)
    for name, pin in GENERATED_PINS.items():
        path = destination/name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError('recognition target view materialized dependency drift: '+name)
    owner = (destination/'target-source-owner.generated.h').read_text()
    # The input MUST be the prior full-source owner, not the old prefix reader.
    if owner.count('#include "recognition-target-source.inc"') != 1:
        raise ValueError('complete target source owner required')
    owner = once(owner, '    struct ctl_edit edit;\n',
                 '    struct ctl_edit edit;\n    struct rtv_snapshot *full_view;\n')
    owner = once(owner, 'ctl_public(&effective,&map,o->edit.public_json)) return -1;',
                 '(o->full_view?rtv_render(&effective,&map,o->full_view):\n'
                 '                     ctl_public(&effective,&map,o->edit.public_json))) return -1;')
    # Reuse the EXACT original load transaction and callbacks. Only new entry
    # arguments, optional sink selection and output ownership differ.
    start, end = 'static int ctl_owner_load_impl(', '\nint ctl_owner_load_at('
    if owner.count(start) != 1 or owner.count(end) != 1:
        raise ValueError('original load implementation boundary drift')
    load = owner[owner.index(start):owner.index(end)]
    load = once(load, start, 'int recognition_target_view_load(')
    load = once(load, 'ctl_owner_gate gate,void *gate_ctx,char out[CFG_BYTES+1]) {',
                'ctl_owner_gate gate,void *gate_ctx,size_t budget,struct rtv_snapshot **out) {')
    load = once(load, 'if(!revision||!out||!name||!settings_name(name)||!ctl_script_dir(scripts)) return -1;',
                'if(!revision||*revision||!out||*out||!name||!settings_name(name)||\n'
                '       parent<0||!root||!gate||budget>GSV_BYTES||!ctl_script_dir(scripts)) return -1;')
    # revision is a private local slot at the public boundary below, never a
    # second caller-owned alias to the snapshot's private revision.
    load = once(load, '    o->scripts=scripts;',
                '    struct rtv_snapshot *view=calloc(1,sizeof(*view));\n'
                '    if(!view) {free(o);return -1;}\n'
                '    view->budget=budget;o->full_view=view;\n    o->scripts=scripts;')
    load = once(load, 'if(!rc) { memcpy(out,o->edit.public_json,strlen(o->edit.public_json)+1);\n'
                     '        *revision=(struct ctl_revision *)o->revision; }\n'
                     '    else ctl_owner_release((struct ctl_revision *)o->revision);',
                'if(!rc) {view->revision=(struct ctl_revision *)o->revision;*out=view;}\n'
                '    else {ctl_owner_release((struct ctl_revision *)o->revision);\n'
                '        recognition_target_view_close(view);}')
    # Keep the original internal call shape in the generated body but hide the
    # unused revision slot from consumers. The snapshot is its ONLY owner.
    load = once(load, '                   struct ctl_revision **revision,struct ctl_store_root *root,',
                '                   struct ctl_store_root *root,')
    load = once(load, '    if(!revision||*revision||!out', '    if(!out')
    text = wrapper.read_text()
    sink = '#include "uninstall-catalog-projection.generated.h"'
    text = once(text, sink+'\n', '')
    text = once(text, '#include "target-source-owner.generated.h"',
                sink+'\n#include "recognition-target-view.inc"\n'
                '#include "target-view-owner.generated.h"')
    text += ('\n#include "recognition-target-view-api.inc"\n'
             '#include "target-view-load.generated.h"\n')
    outputs = {'target-view-owner.generated.h': owner,
               'target-view-load.generated.h': load,
               'target-view-wrapper.generated.c': text}
    if any((destination/name).exists() or (destination/name).is_symlink() for name in outputs):
        raise ValueError('refuse existing target view output')
    for name, content in outputs.items():
        with (destination/name).open('x', encoding='utf-8', newline='\n') as output:
            output.write(content)
    return dict(dependencies=PINS, materialized_dependencies=GENERATED_PINS,
                fixture_only=True, integrated=False,
                generated_sha256={name: hashlib.sha256((destination/name).read_bytes()).hexdigest()
                                  for name in outputs},
                flags=['-DLX06_RECOGNITION_TARGET_VIEW_FIXTURE'],
                wrapper=str(destination/'target-view-wrapper.generated.c'))
