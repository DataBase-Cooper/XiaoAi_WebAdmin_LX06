"""Compose original managed web writer and existing record owners in private TMP."""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'ctl-web-writer.inc': 'cb9a6af256c79b4f4d4f9cd36c93ba8107d61409a2940fb7ba5f7eddb3a6265b',
    'ctl-web-declaration-catalog.inc': 'bbccce3356f76ff7bbcc77d125ad80e509b05361d254e41b7aeb4af50fa8ae6a',
    'extension-helper-records.inc': '41651d1fd8f4d83cd7250b6f8c29613ba9a992ee2f12f43b32ceb7f14c8c125f',
    'extension-mutation-gate.inc': 'e3394e03327eab9b0f29bf6fa13ed815568805c28f5627186b8f02ba5295897a',
    'extension-mutation-advance.inc': '33104d9634c1534ac324080175e9130986cfd8a809bc1728b2f1932a288c0158',
    'extension-intent-store.inc': '70feb726a8beebc52afbd78e1ae74289a4d77fb45cac10c850c3ba5362c30b35',
    'extension-job-store.inc': '28f6d3bda3f7cdce3af52ead9cbe720d11917191b8ee5a9e6f267daa7a4b7322',
    'extension-intent.inc': 'f92c581e3160bf0a0ccff7a66254e1852e5306ed54bb4b9ecfecd00f77454566',
    'keeper-instance.inc': 'abf8eb1ff42cccb292c1a94f0af2d9e5cfa8421c73c4c522f8e7234614792d9f',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('web mutation seam: '+old)
    return text.replace(old, new, 1)


def prepare(destination):
    destination = Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()):
        raise ValueError('existing direct private TMP directory required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() != pin:
            raise ValueError('web mutation dependency drift: '+name)
    pieces = []
    for name, symbol in [('keeper-instance.inc', 'lk_instance'), ('extension-intent.inc', 'rkd_intent')]:
        raw = (DRAFT/name).read_text()
        start = raw.index('struct '+symbol+' {')
        pieces.append(raw[start:raw.index('};', start)+2])
    catalog = (DRAFT/'ctl-web-declaration-catalog.inc').read_text()
    # SAME original bounded blob reader; no catalog, parser, or writer copy.
    blob = 'struct wc_blob '+catalog.split('struct wc_blob ', 1)[1].split(';\n', 1)[0]+';\n'
    blob += catalog[catalog.index('static void wc_blob_release('):catalog.index('static int wc_add(')]
    records = (DRAFT/'extension-helper-records.inc').read_text()
    records = records[:records.index('static int rhn_call(')]
    records = ('typedef int (*rhf_owner_check)(int,int,const char *,void *);\n'
               '#define rhm_view_current rkw_dependencies_current\n'+records+'\n#undef rhm_view_current\n')
    web = (DRAFT/'ctl-web-writer.inc').read_text()
    web = once(web, 'static int web_writer_current(void) {',
               'static int web_writer_current(void) {\n    if(rkw_current()) return -1;')
    web = once(web, 'static int web_writer_mutate(void *scope,void *ctx) {',
               'static int rkw_original_mutate(void *scope,void *ctx) {')
    web = once(web, 'rc=ctl_writer_run(web_writer_mutate,&c,gate,gate_ctx,result);',
               'rc=ctl_writer_run(rkw_mutate,&c,gate,gate_ctx,result);')
    source = ('#include "keeper_client.h"\n'+'\n'.join(pieces)+'\n'
        '#include "extension-intent-store.inc"\n#include "extension-job-store.inc"\n'
        '#include "extension-mutation-gate.inc"\n#include "extension-mutation-advance.inc"\n'
        'static int rkw_dependencies_current(void);\nstatic int rkw_current(void);\n'
        'static int rkw_mutate(void *,void *);\n#include <dirent.h>\n'+blob+records+web+
        '\n#include "extension-web-mutation.inc"\n')
    out = destination/'web-mutation.generated.h'
    if out.exists():
        raise ValueError('refuse existing generated output')
    out.write_text(source)
    return dict(dependencies=PINS, generated_sha256={out.name: hashlib.sha256(out.read_bytes()).hexdigest()},
                flags=['-DLX06_EXTENSION_WEB_MUTATION_FIXTURE', '-DLX06_EXTENSION_HELPER_RECORDS_FIXTURE',
                       '-DLX06_EXTENSION_INTENT_STORE_FIXTURE', '-DLX06_EXTENSION_JOB_STORE_FIXTURE',
                       '-DLX06_EXTENSION_MUTATION_GATE_FIXTURE', '-DLX06_EXTENSION_MUTATION_ADVANCE_FIXTURE',
                       '-I'+str(DRAFT.parents[4]/'kws/lx06-installer/hooks/robust')])
