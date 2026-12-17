"""Extend original irreversible input ownership with an initial-state handoff."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-forward-input.py': 'acab3514e40476602a5c9dbb1a63e1b3fa6aed6b887083e29326ae46ed9c4c8c',
    'extension-forward-input.inc': '73b07cd465aa0065583a85e2094ff4604e61e82cba64ed84ddd5852dcb94aed7',
    'test-extension-forward-input.c': 'f6205c224351301820d5cb1e4f07f832ee0c4e2c0a55cbc9df84e279ff695cdf',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review forward state seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('forward state dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('forward_state_parent', DRAFT/'prepare-extension-forward-input.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    path = destination/'forward-retention.generated.inc'
    path.write_text(replace(path.read_text(),
        '    int publish_durable,publish_uncertain,publish_failed;',
        '    int publish_durable,publish_uncertain,publish_failed;\n'
        '    int state_attempted,state_busy,state_owned,state_durable,state_uncertain,state_failed;'))
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), 'int rku_test_publish(const struct rec_extension_running *);',
        'int rkv_test_publish(const struct rec_extension_running *);\n'
        'void rkv_test_fault(int);\nvoid rkv_native_verify(void);\n'
        'int rku_test_publish(const struct rec_extension_running *);')
    source += '\n#include "extension-forward-state.inc"\n#include "test-extension-forward-state.c"\n'
    path.write_text(source)
    path = destination/'job-handoff-native-observers.generated.h'
    path.write_text(replace(path.read_text(), '    assert(!rku_test_publish(v));',
        '    assert(!rku_test_publish(v));\n#ifdef RKV_NATIVE\n'
        '    assert(!rkv_test_publish(v));\n#endif'))
    path = destination/'retention-job-driver.generated.h'
    source = replace(path.read_text(), '    rku_test_fault(0);',
        '    rku_test_fault(0);\n#ifdef RKV_NATIVE\n    rkv_test_fault(0);\n#endif')
    # The unchanged input-only verifier correctly requires a root-owned state.
    # This opt-in branch has its own stricter input+state verifier instead.
    path.write_text(replace(source, '    rku_native_verify();',
        '#ifdef RKV_NATIVE\n    rkv_native_verify();\n#else\n    rku_native_verify();\n#endif'))
    path = destination/'retention-native-main.generated.h'
    path.write_text(replace(path.read_text(),
        '    puts("forward_input_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1");',
        '#ifdef RKV_NATIVE\n'
        '    puts("forward_state_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1");\n'
        '#else\n'
        '    puts("forward_input_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1");\n'
        '#endif'))
    metadata['forward_state'] = dict(raw_pins=PINS, fixture_only=True,
        same_retained_creator=True, original_initial_state_bytes=True,
        inverse_operations=False, directory_handoff=False,
        runner_output_adoption=False, recovery=False, integrated=False)
    return metadata
