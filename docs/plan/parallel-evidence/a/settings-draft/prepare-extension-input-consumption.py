"""Compose original input consumption without adopting any replacement."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-output-namespace.py': 'b19b452189651f0cf151e934ae5bfb9a48cef4f59b10bf795c399d6dbe794d71',
    'extension-output-namespace.inc': 'e10d93f46f6149ac9161997f302feda89b1326b2b4c3aa22d28a56670ded732d',
    'extension-forward-input.inc': '73b07cd465aa0065583a85e2094ff4604e61e82cba64ed84ddd5852dcb94aed7',
    'test-extension-resource-retention.c': '4cc0a1c30a70647a078ef59cf0f0fc0f56fd434c1149e90395cf21fb5f4bc2c5',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review input consumption seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('input consumption dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('input_consumption_parent', DRAFT/'prepare-extension-output-namespace.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    path = destination/'forward-retention.generated.inc'
    source = replace(path.read_text(), '    size_t output_length;',
        '    size_t output_length;\n'
        '    int consume_attempted,consume_busy,consume_granted,consume_failed;\n'
        '    char consume_original[EXT_CAP];\n    size_t consume_length;')
    source = replace(source, 'static struct rkp_owner *rkp_pending;',
        'static int rky_input_audit(struct rkp_owner *);\nstatic struct rkp_owner *rkp_pending;')
    source = replace(source,
        '       fstat(p->input,&st)||!ctl_same_stat(&st,&p->input_stat)||\n'
        '       fstatat(p->dir,p->input_name,&st,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,&p->input_stat)||',
        '       rky_input_audit(p)||')
    path.write_text(source)
    source = replace((DRAFT/'extension-forward-input.inc').read_text(),
        '    struct rkp_owner *p=rkp_pending;\n    if(!p||p->input_owner!=w||',
        '    struct rkp_owner *p=rkp_pending;\n'
        '    if(p&&p->consume_granted) return rky_input(w);\n    if(!p||p->input_owner!=w||')
    (destination/'consumption-input.generated.inc').write_text('static int rky_input(struct rxi_work *);\n'+source)
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), '#include "extension-forward-input.inc"',
        '#include "consumption-input.generated.inc"')
    source = replace(source, 'int rkx_test_grant(const struct rec_extension_running *);',
        'int rky_test_grant(const struct rec_extension_running *);\n'
        'void rky_native_consume(void);\nvoid rky_native_verify(void);\n'
        'int rkx_test_grant(const struct rec_extension_running *);')
    source = replace(source, '#include "test-extension-resource-retention.c"',
        '#include "consumption-dispose.generated.c"')
    source += '\n#include "extension-input-consumption.inc"\n#include "test-extension-input-consumption.c"\n'
    path.write_text(source)
    # Only the synthetic native disposer changes: an already consumed input
    # must be ABSENT, never silently re-created for the old cleanup assertion.
    source = replace((DRAFT/'test-extension-resource-retention.c').read_text(),
        '        assert(!unlinkat(p->dir,p->input_name,0)&&!unlinkat(p->dir,p->state_name,0));',
        '#ifdef RKY_NATIVE\n'
        '        if(p->consume_granted) assert(!rxt_absent(p->dir,p->input_name));\n'
        '        else assert(!unlinkat(p->dir,p->input_name,0));\n'
        '        assert(!unlinkat(p->dir,p->state_name,0));\n'
        '#else\n'
        '        assert(!unlinkat(p->dir,p->input_name,0)&&!unlinkat(p->dir,p->state_name,0));\n'
        '#endif')
    (destination/'consumption-dispose.generated.c').write_text(source)
    path = destination/'job-handoff-native-observers.generated.h'
    path.write_text(replace(path.read_text(), '    assert(!rkx_test_grant(v));rkx_native_write();',
        '    assert(!rkx_test_grant(v));\n#ifdef RKY_NATIVE\n'
        '    assert(!rky_test_grant(v));rky_native_consume();\n'
        '    assert(!v->current(v));\n#endif\n    rkx_native_write();'))
    path = destination/'retention-job-driver.generated.h'
    path.write_text(replace(path.read_text(), '    rkx_native_verify();',
        '    rkx_native_verify();\n#ifdef RKY_NATIVE\n    rky_native_verify();\n#endif'))
    metadata['input_consumption'] = dict(raw_pins=PINS, fixture_only=True,
        same_original_responsibility=True, one_way=True, bounded_original_copy='EXT_CAP',
        replacement_adoption=False, persistent_grant=False, execution_receipt=False,
        actual_job_execution=False, integrated=False)
    return metadata
