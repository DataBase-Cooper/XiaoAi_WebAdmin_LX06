"""HOST ONLY: full target preview through the original locked audit chain.

Extract the existing algorithms, change only explicit public-output plumbing.
All original exported entries and record/request limits remain unchanged.
"""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-catalog.inc': '4a9352b6511e47647f6d0678ef305cd3e823020fefc741e82b7b11dc0f80d254',
    'ctl-helper.inc': '02baff6f1b9981bfaffd040765164dd432869af878ea04b3869a9832b391cda8',
    'ctl-owner.inc': '3a0ea40fae76a070daaa67d4baf53d0007ecc531f51b59edebaff64760871162',
    'recognition-owner.inc': 'cb2c9181deb81389cd775974674beb2f9147a5e1d57eecbdefcbc5540a358499',
    'recognition-selection.inc': 'a830fc74d89190879ed861ab1da7c260077c08c6f6245b9bc25fe52d1a35ee39',
    'prepare-recognition-target-view.py': 'f601628775717c8b5913ec12170e90b8ef2cbdf6723ba02b7007c65776880d02',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('original full target preview seam drift')
    return text.replace(old, new, 1)


def section(text, start, end):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('original full target preview boundary drift')
    return text[text.index(start):text.index(end)]


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file() or wrapper.is_symlink()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('target preview dependency drift: '+name)
    # Pin all materialized inputs before extracting any code.
    from importlib.util import spec_from_file_location, module_from_spec
    spec = spec_from_file_location('target_preview_view', DRAFT/'prepare-recognition-target-view.py')
    prior = module_from_spec(spec)
    spec.loader.exec_module(prior)
    generated = dict(prior.GENERATED_PINS)
    # The view owner has one explicit sink field; derive it with the exact prior
    # preparer in a separate call, then check its relationship to the pinned input.
    owner = (destination/'target-view-owner.generated.h').read_text()
    expected = (destination/'target-source-owner.generated.h').read_text()
    for name, pin in generated.items():
        path = destination/name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError('target preview materialized dependency drift: '+name)
    expected = once(expected, '    struct ctl_edit edit;\n',
                    '    struct ctl_edit edit;\n    struct rtv_snapshot *full_view;\n')
    expected = once(expected, 'ctl_public(&effective,&map,o->edit.public_json)) return -1;',
                    '(o->full_view?rtv_render(&effective,&map,o->full_view):\n'
                    '                     ctl_public(&effective,&map,o->edit.public_json))) return -1;')
    if owner != expected:
        raise ValueError('target preview owner view drift')
    helper = section((DRAFT/'ctl-helper.inc').read_text(),
                     'static int ctl_edit_record(', 'static int ctl_request_bytes(')
    helper = once(helper, 'static int ctl_edit_record(', 'static int rtp_edit_record(')
    helper = once(helper, 'void *opaque)', 'void *opaque,struct rtv_snapshot *view)')
    helper = once(helper, 'ctl_public(effective,merged,edit->public_json)',
                  'rtv_render(effective,merged,view)')
    record = section(owner, 'static int ctl_owner_edit_record(', 'static int ctl_owner_load_record(')
    record = once(record, 'static int ctl_owner_edit_record(', 'static int rtp_owner_edit_record(')
    record = once(record, 'ctl_edit_record(current,next,&o->edit)',
                  'rtp_edit_record(current,next,&o->edit,o->full_view)')
    record = once(record, 'ctl_public(cfg,map,o->edit.public_json)',
                  'rtv_render(cfg,map,o->full_view)')
    # Both scoped and unscoped original audit paths see the SAME full candidate.
    record = record.replace('o->edit.public_json', 'o->full_view->data')
    apply = section(owner, 'static int ctl_owner_apply_composed_impl(',
                    '/* Preserve the old internal call shape')
    apply = once(apply, 'static int ctl_owner_apply_composed_impl(', 'static int rtp_owner_apply(')
    apply = once(apply, 'char out[CFG_BYTES+1]) {',
                 'char out[CFG_BYTES+1],struct rtv_snapshot *view) {')
    apply = once(apply, '    o->scripts=scripts;', '    o->full_view=view;\n    o->scripts=scripts;')
    apply = once(apply, 'ctl_owner_edit_record,ctl_owner_guard,o)',
                 'rtp_owner_edit_record,ctl_owner_guard,o)')
    apply = once(apply, 'if(!rc) memcpy(out,o->edit.public_json,strlen(o->edit.public_json)+1);',
                 'if(!rc) strcpy(out,"{}"); /* full candidate is owned by view */')
    recognition = section((destination/'target-source-recognition.generated.h').read_text(),
                          'static int rec_owner_apply_loaded_impl(',
                          '/* Preserve the old entry and its exact call shape.')
    recognition = once(recognition, 'static int rec_owner_apply_loaded_impl(', 'static int rtp_rec_apply(')
    recognition = once(recognition, 'const struct rec_owner_dependency *dependency) {',
                       'const struct rec_owner_dependency *dependency,struct rtv_snapshot *view) {')
    recognition = once(recognition, 'ctl_owner_apply_composed_impl(', 'rtp_owner_apply(')
    recognition = once(recognition, '&transform,public);', '&transform,public,view);')
    policy = (destination/'uninstall-catalog-policy.generated.h').read_text()
    # This is the exact existing complete-review materialization.
    original_policy = (DRAFT/'recognition-catalog.inc').read_text()
    original_policy = once(original_policy, 'ctl_public(&w->effective,&w->map,w->public)',
                           'udn_catalog_validate(&w->effective,&w->map)')
    original_policy = once(original_policy, 's->audit(public,scope,s->audit_ctx)',
                           'rdn_catalog_audit(public,scope,s)')
    if policy != original_policy:
        raise ValueError('target preview complete catalog audit drift')
    catalog = section(policy, 'static int rec_catalog_apply_loaded_impl(', 'int rec_catalog_apply_loaded(')
    catalog = once(catalog, 'static int rec_catalog_apply_loaded_impl(', 'static int rtp_catalog_apply(')
    catalog = once(catalog, 'const struct rec_catalog_provider *provider) {',
                   'const struct rec_catalog_provider *provider,struct rtv_snapshot *view) {')
    catalog = once(catalog, 'rec_owner_apply_loaded_impl(', 'rtp_rec_apply(')
    catalog = once(catalog, 'ctl_out,rec_out,&dependency);', 'ctl_out,rec_out,&dependency,view);')
    selection = (DRAFT/'recognition-selection.inc').read_text()
    selection = selection[selection.index('int rec_selection_apply_loaded('):]
    selection = once(selection, 'int rec_selection_apply_loaded(', 'int recognition_target_preview(')
    selection = once(selection, 'struct ctl_revision *revision,', 'struct rtv_snapshot *loaded,')
    selection = once(selection, 'struct ctl_store_root *const ancestors[3]) {',
                     'struct ctl_store_root *const ancestors[3],size_t budget,struct rtv_snapshot **out) {')
    selection = once(selection, '    if(!roots||!ancestors) return -1;',
        '    if(!roots||!ancestors||!loaded||!loaded->revision||!out||*out||!gate||\n'
        '       preview!=1||budget>GSV_BYTES) return -1;\n'
        '    struct rtv_snapshot *view=calloc(1,sizeof(*view));\n'
        '    if(!view) return -1;\n    view->budget=budget;')
    selection = once(selection, 'return rec_catalog_apply_loaded_impl(', 'int rc=rtp_catalog_apply(')
    selection = once(selection, 'name,revision,field,app,', 'name,loaded->revision,field,app,')
    selection = once(selection, 'ctl_out,rec_out,&provider);',
        'ctl_out,rec_out,&provider,view);\n'
        '    if(!rc) *out=view;else recognition_target_view_close(view);\n    return rc;')
    text = wrapper.read_text()
    if text.count('#include "recognition-target-view-api.inc"') != 1:
        raise ValueError('complete view wrapper required')
    outputs = {'target-preview.generated.h': helper+record+apply+recognition+catalog+selection,
               'target-preview-wrapper.generated.c': text+'\n#include "target-preview.generated.h"\n'
                    '#include "recognition-target-preview-api.inc"\n'}
    if any((destination/name).exists() or (destination/name).is_symlink() for name in outputs):
        raise ValueError('refuse existing target preview output')
    for name, content in outputs.items():
        with (destination/name).open('x', encoding='utf-8', newline='\n') as output:
            output.write(content)
    return dict(dependencies=PINS, materialized_dependencies=generated,
                fixture_only=True, integrated=False, preview_only=True,
                generated_sha256={name:hashlib.sha256((destination/name).read_bytes()).hexdigest()
                                  for name in outputs},
                wrapper=str(destination/'target-preview-wrapper.generated.c'))
