"""Join the original same-call capture to the existing v2 store, private TMP."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-intent-handoff.py': 'ec4e52f32f48078044f8c0ad36b03db137dbe2251db7cd6d40a3b68632a7fdb2',
    'extension-job-store.inc': '28f6d3bda3f7cdce3af52ead9cbe720d11917191b8ee5a9e6f267daa7a4b7322',
    'extension-intent-handoff.inc': '27b2f6196018b647673a39626ae65c36605a3f3c1e0a4817a785ab902c90e724',
}


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review job handoff seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('review output dependency drift (job handoff): '+name)
    parent = module('job_handoff_parent', 'prepare-extension-intent-handoff.py')
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    running = destination/'cancel-running.generated.h'
    candidate = replace(running.read_text(), 'static struct rxr_work *rxr_active;',
        'static int rkg_after_capture(void);\nstatic struct rxr_work *rxr_active;')
    candidate = replace(candidate,
        '    if(rkc_capture(&w->canonical_request,&w->canonical)) goto done;',
        '    if(rkc_capture(&w->canonical_request,&w->canonical)) goto done;\n'
        '    w->checking=1;\n    int associated=rkg_after_capture();\n'
        '    w->checking=0;\n    if(associated) goto done;')
    running.write_text(candidate)
    # This function lives beside the ORIGINAL private rkc/rks/rxb states.
    # It cannot discover a job or mint an identity from a fresh STATUS.
    source = destination/'retained-source.generated.h'
    source.write_text(source.read_text()+'''
int rkg_snapshot(const struct lk_request *q,const struct lk_job_info *job,
        void *out,size_t size) {
    if(!q||!job||!out||size!=sizeof(struct rkd_intent)||!rkd.enabled||
       rkd.state!=RKD_COMMITTED||rkd.busy||!rkc.enabled||!rkc.pending||
       !rkc.has_job||rkc.attempted||rkc.outcome||!rks.active||!rks.has_source||
       rks.failed||rks.busy||!lki_equal(&rkc.keeper,&rks.fixed)||
       memcmp(q,&rkc.start,sizeof(*q))||memcmp(job,&rkc.job,sizeof(*job))) {
        errno=EACCES;return -1;
    }
    if(rxb_current()) return -1;
    struct rkd_intent v={0};v.version=1;v.deadline_ms=rxb.until;
    v.keeper=rkc.keeper;v.start=rkc.start;memcpy(out,&v,sizeof(v));
    memset(&v,0,sizeof(v));return 0;
}
''')
    store = replace((DRAFT/'extension-job-store.inc').read_text(),
        'o->store.script,rkj_merge,rkj_guard,edit',
        'o->store.script,rkg_capture_merge,rkj_guard,edit')
    (destination/'handoff-job-store.generated.h').write_text(store)
    path = destination/'exchange-wrapper.generated.c'
    path.write_text(path.read_text()+'\n#include "extension-job-handoff.inc"\n'
                    '#include "test-extension-job-handoff.c"\n')
    # New IO wrapper delegates inherited faults unchanged when the new seam is idle.
    io = replace((DRAFT/'test-extension-intent-handoff-io.c').read_text(),
        'int __wrap_fsync(int fd) {', 'int rkg_prior_fsync(int fd) {')
    (destination/'job-handoff-intent-io.generated.h').write_text(io)
    # Reuse the complete native resource harness; only the newly enabled path
    # expects a v2 record. Inherited RKH_NATIVE still expects its original v1.
    native = (destination/'handoff-native-main.generated.h').read_text()
    for old, new in {
        'RKH_NATIVE': 'RKG_NATIVE',
        'rkh_native_invoke(': 'rkg_native_invoke(',
        'struct rkd_intent v;assert(rki_from_record(record,&v)==1);':
            'struct rkj_record v;assert(rkj_from_record(record,&v)==1);',
        'rkh_native_entered': 'rkg_native_entered',
        'rkh_native_commits': 'rkg_native_commits',
        'durable_intent_full_phase=1 commits=20 both_locks=1 inert_jobs=1':
            'durable_job_full_phase=1 commits=20 both_locks=1 inert_jobs=1',
        '20 durable intent owner cycles': '20 durable job association owner cycles',
        'intent_writes=20': 'intent_and_job_writes=40',
    }.items():
        native = native.replace(old, new)
    (destination/'job-handoff-native-main.generated.h').write_text(native)
    observers = (destination/'handoff-native-observers.generated.h').read_text()
    observers = replace(observers, 'assert(rkh_test_loaded()==1);',
        'assert(rkh_test_loaded()==1&&rkg.state==RKG_COMMITTED);')
    (destination/'job-handoff-native-observers.generated.h').write_text(observers)
    metadata['same_call_job_handoff'] = dict(original_raw_sha256=PINS,
        fixture_only=True, original_capture_only=True, no_status_adoption=True,
        same_owner_lock_deadline=True, no_replay_or_retirement=True,
        generated_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in destination.iterdir() if p.suffix in ('.h', '.c')})
    return metadata
