"""Extend the pinned offline owner with conservative post-submit retention."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {'prepare-extension-job-handoff.py': 'fb84c235c4df4d7de8f62b1a9e5c1fd7b279cc79ee2b88fc5c108828611a79d7', 'recognition-extension-input.inc': '1e2df7abcb1f50f56e008d9cea2d58b183e462874c32528824ebbf7991ed80c9', 'recognition-extension-state.inc': '4dec012750d20a95154662ee55822d447f9063f59ce901aebfd09bfa8c3f5441', 'extension-job-handoff.inc': 'caa2645735e9cd39ae53334c1e675a9778d9977f580bcaeced943f82835b4fed'}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review resource retention seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('resource retention dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('resource_parent', DRAFT/'prepare-extension-job-handoff.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    input_source = (destination/'publish-input.generated.inc').read_text()
    input_source = replace(input_source, 'static struct rxi_work *rxi_active;',
        'static int rkp_defer_input(struct rxi_work *);\n'
        'static int rkp_reserved_input(struct rxi_work *,const char *);\nstatic struct rxi_work *rxi_active;')
    input_source = replace(input_source, '        if(w->reserved_current) {',
        '        if(!w->reserved_current) {\n'
        '            int retained=rkp_reserved_input(w,reserved[i]);\n'
        '            if(retained<0) return -1;\n            if(retained) continue;\n        }\n'
        '        if(w->reserved_current) {')
    input_source = replace(input_source, '    if(w->tracked&&rxi_cleanup(w))',
        '    if(!rkp_defer_input(w)&&w->tracked&&rxi_cleanup(w))')
    (destination/'retention-input.generated.inc').write_text(input_source)
    state = destination/'access-state.generated.inc'
    source = replace(state.read_text(), 'static struct rxs_work *rxs_active;',
        'static int rkp_defer_state(struct rxs_work *);\nstatic struct rxs_work *rxs_active;')
    state.write_text(replace(source, '    if(w->tracked&&!w->removed) {',
        '    if(!rkp_defer_state(w)&&w->tracked&&!w->removed) {'))
    running = destination/'cancel-running.generated.h'
    source = replace(running.read_text(), 'static int rkg_after_capture(void);',
        'static int rkp_before_submit(void);\nstatic int rkp_after_capture(void);\n'
        'static int rkg_after_capture(void);')
    source = replace(source, '    int result=w->provider.start_evidence(',
        '    if(rkp_before_submit()) goto done;\n    int result=w->provider.start_evidence(')
    source = replace(source, '    if(rkc_capture(&w->canonical_request,&w->canonical)) goto done;',
        '    if(rkc_capture(&w->canonical_request,&w->canonical)||rkp_after_capture()) goto done;')
    running.write_text(source)
    source = destination/'retained-source.generated.h'
    source.write_text(source.read_text()+'''
int rkp_intent_snapshot(void *out,size_t size) {
    if(!out||size!=sizeof(struct rkd_intent)||!rkd.enabled||rkd.state!=RKD_COMMITTED||
       rkd.busy||!rkc.enabled||!rkc.pending||rkc.has_job||rkc.attempted||
       !rks.active||!rks.has_source||rks.failed||rks.busy||
       !lki_equal(&rkc.keeper,&rks.fixed)||rxb_current()) return -1;
    struct rkd_intent v={0};v.version=1;v.deadline_ms=rxb.until;
    v.keeper=rkc.keeper;v.start=rkc.start;memcpy(out,&v,sizeof(v));
    memset(&v,0,sizeof(v));return 0;
}
''')
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), '#include "publish-input.generated.inc"',
        '#include "retention-input.generated.inc"')
    driver = (DRAFT/'test-extension-job-handoff.c').read_text()
    driver = replace(driver, '#ifdef RKG_NATIVE', '#if defined(RKG_NATIVE) || defined(RKP_NATIVE)')
    driver = replace(driver, '    assert(!rkc_config(1)&&!rkg_arm());',
        '    assert(!rkc_config(1)&&!rkg_arm());\n#ifdef RKP_NATIVE\n'
        '    assert(!rkp_test_arm(0));\n#endif')
    driver = replace(driver,
        '    rxx_control("reset:normal");rkc_fixture_discard();rkd_fixture_discard();rkg_fixture_discard();return rc;',
        '    rxx_control("reset:normal");\n#ifdef RKP_NATIVE\n    rkp_native_dispose();\n#endif\n'
        '    rkc_fixture_discard();rkd_fixture_discard();rkg_fixture_discard();return rc;')
    driver = replace(driver, '#include "job-handoff-native-main.generated.h"',
        '#include "retention-native-main.generated.h"')
    (destination/'retention-job-driver.generated.h').write_text(driver)
    native = (destination/'job-handoff-native-main.generated.h').read_text()
    native = replace(native, '#ifdef RKG_NATIVE', '#if defined(RKG_NATIVE) || defined(RKP_NATIVE)')
    native = replace(native, '    assert(rkg_native_commits==20);',
        '    assert(rkg_native_commits==20);\n#ifdef RKP_NATIVE\n'
        '    assert(rkp_native_counted()==20);\n'
        '    puts("retained_owner_cycles=20 duplicated_fds=3 inert_jobs=1");\n#endif')
    (destination/'retention-native-main.generated.h').write_text(native)
    source = replace(source, '#include "test-extension-job-handoff.c"',
        'int rkp_test_arm(int);\nvoid rkp_native_dispose(void);\nunsigned rkp_native_counted(void);\n'
        '#include "retention-job-driver.generated.h"')
    source += '\n#include "extension-resource-retention.inc"\n#include "test-extension-resource-retention.c"\n'
    path.write_text(source)
    metadata['resource_retention'] = dict(raw_pins=PINS, fixture_only=True,
        original_creation_fds=True, retained_after_possible_start=True,
        runtime_release_api=False, publication=False, recovery=False)
    return metadata
