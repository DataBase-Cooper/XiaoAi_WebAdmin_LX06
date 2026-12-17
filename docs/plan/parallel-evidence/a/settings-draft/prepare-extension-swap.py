"""Private reversible inode transition over the original UID staging fixture."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
CATALOG_PIN = '68692d6845df2a16b8aea29751b8ef90864367784927a84ea79fab9b9ac8319d'


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review cache transition seam: '+old)
    return text.replace(old, new)


def prepare(keeper, wrapper, destination):
    source = (DRAFT/'recognition-helper-catalog.inc').read_text()
    catalog_pin = hashlib.sha256(source.encode()).hexdigest()
    if catalog_pin != CATALOG_PIN:
        raise ValueError('review original catalogue observation drift')
    spec = importlib.util.spec_from_file_location('swap_cache', DRAFT/'prepare-extension-cache.py')
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    metadata = prior.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    catalog = replace(source, '    int dir,loaded,failed,result;',
        '    int dir,loaded,failed,result;\n'
        '    int (*transition_current)(struct rec_helper_catalog *,void *);\n'
        '    void *transition_ctx;')
    catalog = replace(catalog,
        'wc_blob_current(c->dir,"dynamic.json",&c->snapshot)',
        '(c->transition_current?c->transition_current(c,c->transition_ctx):\n'
        '        wc_blob_current(c->dir,"dynamic.json",&c->snapshot))')
    (destination/'swap-catalog.generated.inc').write_text(catalog)
    helper = replace((DRAFT/'recognition-helper-save.inc').read_text(),
        '#include "recognition-helper-catalog.inc"', '#include "swap-catalog.generated.inc"')
    (destination/'swap-helper-save.generated.inc').write_text(helper)
    combined = destination/'exchange-wrapper.generated.c'
    text = replace(combined.read_text(),
        '#include "recognition-helper-save.inc"', '#include "swap-helper-save.generated.inc"')
    combined.write_text(replace(text, '#include "test-extension-cache.c"',
        '#include "swap-cache-driver.generated.c"'))
    path = destination/'cache-scope.generated.h'
    scope = replace(path.read_text(), '    int parent,dir,held,tracked,checking,failed,renamed,reader;',
        '    int parent,dir,held,tracked,checking,failed,renamed,reader;\n'
        '    int swap_attempted;\n    int (*published_current)(struct rxc_work *);')
    scope = replace(scope, '    if(!w->tracked) return 0;',
        '    if(w->published_current) return w->published_current(w);\n'
        '    if(!w->tracked) return 0;')
    path.write_text(scope)
    source = (DRAFT/'recognition-extension-swap.inc').read_text()
    candidate = replace(source, 'renameat(from,src,to,dst)', 'rxtt_rename(from,src,to,dst)')
    (destination/'swap-scope.generated.h').write_text(candidate)
    driver = (DRAFT/'test-extension-cache.c').read_text()
    driver = replace(driver, '#include "cache-scope.generated.h"',
        '#include "cache-scope.generated.h"\n#include "test-extension-swap.c"')
    driver = replace(driver, '    puts("uid_cache_staged=1 source_unchanged=1 input_published=0");return 0;',
        '    rxtt_native_stage(v);\n'
        '    puts("uid_cache_staged=1 source_unchanged=1 input_published=0");return 0;')
    driver = replace(driver, '    assert(!v->current(v)&&v->fd>=0&&v->length>0);',
        '#ifdef LX06_EXTENSION_SEED_NATIVE\n'
        '    assert(!v->current(v)&&v->fd==-1&&!v->length);\n'
        '#else\n    assert(!v->current(v)&&v->fd>=0&&v->length>0);\n#endif')
    driver = replace(driver,
        '    assert(!fstat(v->fd,&st)&&st.st_uid==v->running->job->uid&&st.st_gid==st.st_uid);',
        '    if(v->fd>=0) assert(!fstat(v->fd,&st)&&st.st_uid==v->running->job->uid&&st.st_gid==st.st_uid);')
    driver = replace(driver, '    struct rec_extension_cache_receipt r={0};rxct_config(fault);',
        '#ifdef LX06_EXTENSION_SEED_NATIVE\n    success=1; /* no file syscalls to fault */\n#endif\n'
        '    struct rec_extension_cache_receipt r={0};rxct_config(fault);')
    (destination/'swap-cache-driver.generated.c').write_text(driver)
    native_path = destination/'cache-exchange.generated.c'
    native_path.write_text(replace(native_path.read_text(), '#include "exchange-native.generated.h"',
        '#ifdef LX06_EXTENSION_SEED_NATIVE\n#include "seed-native.generated.h"\n'
        '#else\n#include "exchange-native.generated.h"\n#endif'))
    metadata['reversible_cache_transition'] = dict(
        prior_catalog_lf_sha256=catalog_pin,
        catalog_candidate_lf_sha256=hashlib.sha256(catalog.encode()).hexdigest(),
        cache_scope_lf_sha256=hashlib.sha256(scope.encode()).hexdigest(),
        transition_candidate_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        driver_candidate_lf_sha256=hashlib.sha256(driver.encode()).hexdigest(),
        ordinary_renameat=True, existing_cache_only=False, missing_and_seed=True, input_published=False,
        workspace_uid_changed=False, product_changed=False)
    return metadata
