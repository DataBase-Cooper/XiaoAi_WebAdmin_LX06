"""Extend the original retained responsibility with a temporary output reader."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-input-consumption.py': 'a742fbe0c3a80928600f1b2d2c27e34459c11f42dcfa7637ad893550960ca86b',
    'extension-input-consumption.inc': '45683ef69dd72fd9d578263af3c7c3bd8d99e39ff963c34865c3cd03c1d5c082',
    'extract-extension-output.py': 'bd255e9a93890dab84056804926e31bc01621c15662a54d1c3c96a39c5130932',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review state snapshot seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('state snapshot dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('state_snapshot_parent', DRAFT/'prepare-extension-input-consumption.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    path = destination/'forward-retention.generated.inc'
    path.write_text(replace(path.read_text(), '    size_t consume_length;',
        '    size_t consume_length;\n    int snapshot_attempted;'))
    # Test-only read fault injection; source has no fault provider or new parser.
    candidate = replace(
        (DRAFT/'extension-state-snapshot.inc').read_text(),
        'ctl_pread_exact(w->fd,w->raw,w->length,0)',
        'rkzt_read(w->fd,w->raw,w->length,0)')
    (destination/'state-snapshot.generated.inc').write_text(replace(candidate,
        'close(w->fd)', 'rkzt_close(w->fd)'))
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), 'int rky_test_grant(const struct rec_extension_running *);',
        'extern int64_t rxb_value(int);\n'
        'void rkz_native_observe(const struct rec_extension_running *);\n'
        'int rky_test_grant(const struct rec_extension_running *);')
    source += '\n#include "test-extension-state-snapshot.c"\n'
    path.write_text(source)
    path = destination/'job-handoff-native-observers.generated.h'
    path.write_text(replace(path.read_text(), '    rkx_native_write();',
        '    rkx_native_write();\n#ifdef RKZ_NATIVE\n    rkz_native_observe(v);\n#endif'))
    # Diagnostics before the UNCHANGED parent assertion, only on a failure.
    path = destination/'retention-job-driver.generated.h'
    path.write_text(replace(path.read_text(),
        '        assert(!rc&&!receipt.consumer_result&&!receipt.current_failed&&rkh_test_loaded()==-1);',
        '#ifdef RKZ_NATIVE\n'
        '        if(rc||receipt.consumer_result||receipt.current_failed||rkh_test_loaded()!=-1)\n'
        '            fprintf(stderr,"snapshot unwind rc=%d observer=%d current=%d rpc=%lld error=%lld\\n",\n'
        '                rc,receipt.consumer_result,receipt.current_failed,(long long)rxb_value(2),(long long)rxb_value(1));\n'
        '#endif\n'
        '        assert(!rc&&!receipt.consumer_result&&!receipt.current_failed&&rkh_test_loaded()==-1);\n'
        '#ifdef RKZ_NATIVE\n'
        '        printf("snapshot_unwind_rpc_used=%lld\\n",(long long)rxb_value(2));\n'
        '#endif'))
    # The longer positive native scenario needs a declared test input before
    # BEGIN, like the existing cache rehearsal. Keep every ancestor at 128;
    # a separate new test proves 128 still refuses and retains responsibility.
    path = destination/'retained-budget.generated.c'
    path.write_text(replace(path.read_text(), 'static unsigned rxb_limit=128;',
        '#ifdef RKZ_NATIVE\nstatic unsigned rxb_limit=192; /* explicit host test input */\n'
        '#else\nstatic unsigned rxb_limit=128;\n#endif'))
    metadata['state_snapshot'] = dict(raw_pins=PINS, fixture_only=True,
        original_decoder=True, temporary_reader=True, same_original_responsibility=True,
        one_attempt=True, output_ownership=False, terminal_authority=False,
        actual_job_execution=False, integrated=False,
        positive_native_rpc_input=192, ancestor_native_rpc_input=128,
        original_128_rejection_test=True, budget_reset_during_call=False)
    return metadata
