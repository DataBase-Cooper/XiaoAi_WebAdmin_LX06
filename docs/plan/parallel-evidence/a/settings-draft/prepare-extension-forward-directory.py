"""Compose a same-responsibility forward directory grant; host fixture only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-extension-handoff.inc': '282040a81f390fbcea1e5985ce22f36a5b3ac854f8b102c0ba066a05aee0e622',
    'prepare-extension-forward-state.py': '1fd18200feac3ea757a8e32d63835b6099910fe0692220f4496640fe5b63e93e',
    'extension-forward-state.inc': '46c59111a38d8e47909c560656a79e4b2f3cce8f562a56c67b70d5ed11bdb5b9',
    'test-extension-forward-state.c': 'a42e184e6b7bb53cdb4837ca0331d4f7344f562753eb88f85590bb5234c1bf1a',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review forward directory seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('forward directory dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('forward_directory_parent', DRAFT/'prepare-extension-forward-state.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    path = destination/'forward-retention.generated.inc'
    source = replace(path.read_text(),
        '    int state_attempted,state_busy,state_owned,state_durable,state_uncertain,state_failed;',
        '    int state_attempted,state_busy,state_owned,state_durable,state_uncertain,state_failed;\n'
        '    int directory_attempted,directory_busy,directory_owned,directory_durable;\n'
        '    int directory_uncertain,directory_failed;\n'
        '    struct stat directory_original;\n'
        '    struct ctl_store_root *directory_input_root,*directory_catalog_root;')
    path.write_text(replace(source, '!S_ISDIR(st.st_mode)||st.st_uid!=p->directory.st_uid||',
        '!S_ISDIR(st.st_mode)||st.st_uid!=p->directory.st_uid||st.st_gid!=p->directory.st_gid||'))
    # Scope the private leaf expectation through ALL original unwind checks.
    # Release root references before the enclosing catalog's own release.
    source = replace((DRAFT/'recognition-extension-handoff.inc').read_text(),
        '    rec_helper_catalog_release(&w->cache);',
        '    rkw_end();\n    rec_helper_catalog_release(&w->cache);')
    (destination/'forward-directory-handoff.generated.inc').write_text('static void rkw_end(void);\n'+source)
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), '#include "recognition-extension-handoff.inc"',
        '#include "forward-directory-handoff.generated.inc"')
    source = replace(source, 'int rkv_test_publish(const struct rec_extension_running *);',
        'int rkw_test_publish(const struct rec_extension_running *);\n'
        'void rkw_test_fault(int);\nvoid rkw_native_verify(void);\n'
        'void rkw_fixture_reset(int);\nunsigned rkw_fixture_reset_count(void);\n'
        'int rkv_test_publish(const struct rec_extension_running *);')
    source += '\n#include "extension-forward-directory.inc"\n#include "test-extension-forward-directory.c"\n'
    path.write_text(source)
    path = destination/'job-handoff-native-observers.generated.h'
    path.write_text(replace(path.read_text(), '    assert(!rkv_test_publish(v));',
        '    assert(!rkv_test_publish(v));\n#ifdef RKW_NATIVE\n'
        '    assert(!rkw_test_publish(v));\n#endif'))
    path = destination/'retention-job-driver.generated.h'
    source = replace(path.read_text(), '    rkv_test_fault(0);',
        '    rkv_test_fault(0);\n#ifdef RKW_NATIVE\n    rkw_test_fault(0);\n#endif')
    path.write_text(replace(source, '    rkv_native_verify();',
        '#ifdef RKW_NATIVE\n    rkw_native_verify();\n#else\n    rkv_native_verify();\n#endif'))
    path = destination/'retention-native-main.generated.h'
    source = replace(path.read_text(),
        '    puts("forward_state_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1");',
        '#ifdef RKW_NATIVE\n'
        '    assert(rkw_fixture_reset_count()==20);\n'
        '    puts("forward_directory_cycles=20 inverse_operations=0 original_root_checks=1 fixture_uid_resets=20 inert_jobs=1");\n'
        '#else\n'
        '    puts("forward_state_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1");\n'
        '#endif')
    path.write_text(replace(source,
        'assert(r->record_ready==!rkg_native_entered);ctl_owner_release(r);',
        'assert(r->record_ready==!rkg_native_entered);ctl_owner_release(r);\n'
        '#ifdef RKW_NATIVE\n'
        '        if(rkg_native_entered) rkw_fixture_reset(ra_cache);\n#endif'))
    metadata['forward_directory'] = dict(raw_pins=PINS, fixture_only=True,
        same_retained_creator=True, private_leaf_expectation=True,
        original_ancestor_checker=True, shared_root_snapshots_unchanged=True,
        inverse_operations=False, runner_output_adoption=False, recovery=False, integrated=False)
    return metadata
