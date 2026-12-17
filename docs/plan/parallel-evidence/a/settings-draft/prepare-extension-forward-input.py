"""Extend the retained original creator with one forward input transition."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-resource-retention.py': '2d94e7bff182168c004dd6389545ee943c1580fdffa6b1891878afe1452e9d1a',
    'extension-resource-retention.inc': 'c637464747fb1e56c4d2909c10b88edd92c3af0216d5786add603d91b19adc10',
    'test-extension-resource-retention.c': '4cc0a1c30a70647a078ef59cf0f0fc0f56fd434c1149e90395cf21fb5f4bc2c5',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review forward input seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('forward input dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('forward_input_parent', DRAFT/'prepare-extension-resource-retention.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    source = replace((DRAFT/'extension-resource-retention.inc').read_text(),
        '    int captured,input_deferred,state_deferred;',
        '    int captured,input_deferred,state_deferred;\n'
        '    int publish_attempted,publish_busy,publish_owned,publish_renamed;\n'
        '    int publish_durable,publish_uncertain,publish_failed;')
    (destination/'forward-retention.generated.inc').write_text(source)
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), '#include "extension-resource-retention.inc"',
        '#include "forward-retention.generated.inc"')
    source += '\n#include "extension-forward-input.inc"\n#include "test-extension-forward-input.c"\n'
    source = replace(source, 'int rkp_test_arm(int);',
        'int rku_test_publish(const struct rec_extension_running *);\n'
        'void rku_test_fault(int);\nvoid rku_native_verify(void);\nint rkp_test_arm(int);')
    path.write_text(source)
    # Native ancestor harness unchanged except for this opt-in input step.
    observers = destination/'job-handoff-native-observers.generated.h'
    observers.write_text(replace(observers.read_text(), '    assert(rkh_test_loaded()==1&&rkg.state==RKG_COMMITTED);',
        '    assert(rkh_test_loaded()==1&&rkg.state==RKG_COMMITTED);\n'
        '#ifdef RKU_NATIVE\n    assert(!rku_test_publish(v));\n#endif'))
    driver = destination/'retention-job-driver.generated.h'
    source = replace(driver.read_text(), '    assert(!rkp_test_arm(0));',
        '#ifdef RKU_NATIVE\n    rku_test_fault(0);\n#endif\n    assert(!rkp_test_arm(0));')
    driver.write_text(replace(source, '    rkp_native_dispose();',
        '#ifdef RKU_NATIVE\n    rku_native_verify();\n#endif\n    rkp_native_dispose();'))
    native = destination/'retention-native-main.generated.h'
    native.write_text(replace(native.read_text(), '    assert(rkp_native_counted()==20);',
        '    assert(rkp_native_counted()==20);\n#ifdef RKU_NATIVE\n'
        '    puts("forward_input_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1");\n#endif'))
    metadata['forward_input'] = dict(raw_pins=PINS, fixture_only=True,
        same_retained_creator=True, inverse_operations=False,
        input_uid_and_name_only=True, directory_and_state_handoff=False,
        runner_output_adoption=False, recovery=False, integrated=False)
    return metadata
