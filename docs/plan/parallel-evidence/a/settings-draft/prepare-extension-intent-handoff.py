"""Compose the original intent store with the same locked offline phase."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-intent.py': 'ea150dda1b227a0dde52aac65b820d7feea1dd8ca2d3109e1fe6da88b653e8c2',
    'extension-intent-store.inc': '70feb726a8beebc52afbd78e1ae74289a4d77fb45cac10c850c3ba5362c30b35',
    'keeper-instance.inc': 'abf8eb1ff42cccb292c1a94f0af2d9e5cfa8421c73c4c522f8e7234614792d9f',
    'extension-intent.inc': 'f92c581e3160bf0a0ccff7a66254e1852e5306ed54bb4b9ecfecd00f77454566',
    'test-recognition-unbind-io.c': 'b8b203bb69bf3e6c4aa8ba22cc99d16284e8ad31dcbda565abf0570263195615',
    'test-recognition-extension-state-io.c': 'e800f0b49081028c509589854bf82ce241871acc07f230150b5dfc3fbbde1409',
    'test-recognition-extension-exchange.c': 'fecb24848d62a5aca7b3dc9824414170ce04b441c7b755d5e5d83ef20bc5c763',
    'test-recognition-extension-request.c': 'ed76b94712d56e3712e4459a0114e8cce27be68fc78f7cc63e8df7ccbd343a0a',
}


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review intent handoff seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('review output dependency drift (intent handoff): '+name)
    spec = importlib.util.spec_from_file_location('handoff_intent', DRAFT/'prepare-extension-intent.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    pieces = []
    for name, symbol in (('keeper-instance.inc', 'lk_instance'), ('extension-intent.inc', 'rkd_intent')):
        source = (DRAFT/name).read_text()
        begin = source.index('struct '+symbol+' {')
        pieces.append(source[begin:source.index('};', begin)+2])
    (destination/'handoff-intent-types.generated.h').write_text('\n'.join(pieces)+'\n')
    # Capture the exact candidate from the ORIGINAL merger. The original
    # writer, codec, guards, limit, lock, and commit classification are reused.
    store = parent.replace((DRAFT/'extension-intent-store.inc').read_text(),
        'o->script,rki_merge,rki_guard,edit', 'o->script,rkh_capture_merge,rki_guard,edit')
    (destination/'handoff-intent-store.generated.h').write_text(store)
    io = parent.replace((DRAFT/'test-recognition-unbind-io.c').read_text(),
        'int __wrap_fsync(int fd) {', 'int rkh_prior_fsync(int fd) {')
    (destination/'handoff-unbind-io.generated.h').write_text(io)
    io = parent.replace((DRAFT/'test-recognition-extension-state-io.c').read_text(),
        '#include "test-recognition-unbind-io.c"', '#include "handoff-unbind-io.generated.h"')
    (destination/'handoff-state-io.generated.h').write_text(io)
    audit = parent.module('intent_handoff_audit', 'audit-writers.py')
    original = (DRAFT/'test-recognition-extension-exchange.c').read_text()
    observers = 'static int rxx_mode;\n'+'\n'.join(audit.function(original, name)
        for name in ('rxx_observe', 'rxx_launch', 'rxx_state', 'rxx_input', 'rxx_handoff'))
    observers = parent.replace(observers, '    assert(!v->current(v)&&',
        '    assert(rkh_test_loaded()==1);\n    assert(!v->current(v)&&')
    (destination/'handoff-native-observers.generated.h').write_text(observers+'\n')
    native = (DRAFT/'test-recognition-extension-request.c').read_text()
    native = native[native.index('#ifdef REC_EXTENSION_REQUEST_RUNNER'):]
    for old, new in {
        'REC_EXTENSION_REQUEST_RUNNER': 'RKH_NATIVE',
        'int rc=ra_fixture(': 'int rc=rkh_native_invoke(',
        'assert(!strcmp(record,ra_mode==6?"{\\"model\\":\\"changed\\"}":"{\\"model\\":\\"seed\\"}"));':
            'if(rkh_native_entered) {struct rkd_intent v;assert(rki_from_record(record,&v)==1);'
            'rki_wipe(&v,sizeof(v));} else '
            'assert(!strcmp(record,ra_mode==6?"{\\"model\\":\\"changed\\"}":"{\\"model\\":\\"seed\\"}"));',
        'assert(r->record_ready);ctl_owner_release(r);':
            'assert(r->record_ready==!rkh_native_entered);ctl_owner_release(r);',
        '    free(ctl);close(ra_cache);':
            '    assert(rkh_native_commits==20);\n'
            '    puts("durable_intent_full_phase=1 commits=20 both_locks=1 inert_jobs=1");\n'
            '    free(ctl);close(ra_cache);',
        '20 action request cycles': '20 durable intent owner cycles',
        'zero_writes=1': 'intent_writes=20',
    }.items():
        native = parent.replace(native, old, new)
    (destination/'handoff-native-main.generated.h').write_text(native)
    path = destination/'exchange-wrapper.generated.c'
    path.write_text(path.read_text()+'\n#include "extension-intent-handoff.inc"\n'
                    '#include "test-extension-intent-handoff.c"\n')
    metadata['intent_source_handoff'] = dict(original_raw_sha256=PINS,
        fixture_only=True, same_owner_lock_and_deadline=True, exact_candidate_only=True,
        uncertainty_never_adopted=True, no_replay_or_retirement=True,
        generated_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in destination.iterdir() if p.suffix in ('.h', '.c')})
    return metadata
