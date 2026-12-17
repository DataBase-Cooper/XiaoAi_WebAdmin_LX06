"""Compose an explicit state namespace transfer; no output inode adoption."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-forward-directory.py': '6ce761e593cc1a28a90645a6e04c32a0c771e70cb365d3e019c78d0ecfa1f647',
    'extension-forward-directory.inc': '0dee911d4b86ae984cbf107703132b13ee9a1c7881cdd411d4ca1f828245b21b',
    'extension-forward-state.inc': '46c59111a38d8e47909c560656a79e4b2f3cce8f562a56c67b70d5ed11bdb5b9',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review output namespace seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('output namespace dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('output_namespace_parent', DRAFT/'prepare-extension-forward-directory.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    path = destination/'forward-retention.generated.inc'
    source = replace(path.read_text(), '    int directory_uncertain,directory_failed;',
        '    int directory_uncertain,directory_failed;\n'
        '    int output_attempted,output_busy,output_granted,output_failed;\n'
        '    char output_original[EXT_EVENT_CAP+256];\n    size_t output_length;')
    source = replace(source, 'static struct rkp_owner *rkp_pending;',
        'static int rkx_state_audit(struct rkp_owner *);\nstatic struct rkp_owner *rkp_pending;')
    source = replace(source,
        '       fstat(p->state,&st)||!ctl_same_stat(&st,&p->state_stat)||\n'
        '       fstatat(p->dir,p->state_name,&st,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,&p->state_stat)) return -1;',
        '       rkx_state_audit(p)) return -1;')
    source = replace(source, 'static int rkp_reserved_input(struct rxi_work *w,const char *name) {',
        'static int rkp_reserved_input(struct rxi_work *w,const char *name) {\n'
        '    int delegated=rkx_reserved(w,name);if(delegated) return delegated;')
    path.write_text(source)
    path = destination/'retention-input.generated.inc'
    path.write_text('struct rxi_work;\nstatic int rkx_reserved(struct rxi_work *,const char *);\n'+path.read_text())
    path = destination/'access-state.generated.inc'
    path.write_text(replace(path.read_text(), '    if(!w||w->input!=input) return -1;',
        '    if(!w||w->input!=input) return -1;\n'
        '    int delegated=rkx_reserved(input,name);if(delegated) return delegated;'))
    source = replace((DRAFT/'extension-forward-state.inc').read_text(),
        '    struct rkp_owner *p=rkp_pending;\n    if(!p||!s||',
        '    struct rkp_owner *p=rkp_pending;\n'
        '    if(p&&p->output_granted) return rkx_state(s);\n    if(!p||!s||')
    (destination/'output-namespace-state.generated.inc').write_text(
        'static int rkx_state(struct rxs_work *);\n'+source)
    source = replace((DRAFT/'extension-forward-directory.inc').read_text(),
        '    struct stat st;\n    return !p||fstat(p->dir,&st)||!ctl_same_stat(&st,&p->directory)||\n'
        '        st.st_gid!=p->directory.st_gid||!S_ISDIR(st.st_mode)||\n'
        '        (st.st_mode&07777)!=0700?-1:0;', '    return rkx_directory(p);')
    (destination/'output-namespace-directory.generated.inc').write_text(
        'static int rkx_directory(struct rkp_owner *);\n'+source)
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), '#include "extension-forward-state.inc"',
        '#include "output-namespace-state.generated.inc"')
    source = replace(source, '#include "extension-forward-directory.inc"',
        '#include "output-namespace-directory.generated.inc"')
    source += '\n#include "extension-output-namespace.inc"\n#include "test-extension-output-namespace.c"\n'
    source = replace(source, 'int rkw_test_publish(const struct rec_extension_running *);',
        'int rkx_test_grant(const struct rec_extension_running *);\n'
        'void rkx_native_write(void);\nvoid rkx_native_verify(void);\n'
        'int rkw_test_publish(const struct rec_extension_running *);')
    path.write_text(source)
    path = destination/'job-handoff-native-observers.generated.h'
    path.write_text(replace(path.read_text(), '    assert(!rkw_test_publish(v));',
        '    assert(!rkw_test_publish(v));\n#ifdef RKX_NATIVE\n'
        '    assert(!rkx_test_grant(v));rkx_native_write();\n'
        '    assert(!v->current(v));\n#endif'))
    path = destination/'retention-job-driver.generated.h'
    path.write_text(replace(path.read_text(), '    rkw_native_verify();',
        '    rkw_native_verify();\n#ifdef RKX_NATIVE\n    rkx_native_verify();\n#endif'))
    # The original writer is used ONLY by the synthetic test, unmodified.
    spec = importlib.util.spec_from_file_location('output_namespace_audit', DRAFT/'audit-writers.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    runner = Path(keeper).parent.parent/'webd/app-extension-runner.h'
    raw = runner.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['hooks/webd/app-extension-runner.h']:
        raise ValueError('original runner writer drift')
    writer = audit.function(raw.decode(), 'ext_save_state')
    (destination/'namespace-original-writer.generated.h').write_text(
        'static int ext_values_updated;\n#define write_all rxi_original_write_all\n'+
        writer+'\n#undef write_all\n')
    metadata['output_namespace'] = dict(raw_pins=PINS, fixture_only=True,
        same_original_responsibility=True, one_way=True,
        output_inode_adoption=False, output_decoding=False, persistent_grant=False,
        actual_job_execution=False, integrated=False,
        original_writer_lf_sha256=hashlib.sha256(writer.encode()).hexdigest())
    return metadata
