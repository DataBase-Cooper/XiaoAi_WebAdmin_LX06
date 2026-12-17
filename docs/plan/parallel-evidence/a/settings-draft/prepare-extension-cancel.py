"""Compose the existing phase, source and conditional STOP; private TMP only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-keeper-source.py': 'b0f86c3b7e864e680381a920844972a6568a5516e602fbb929f34fd563cf377f',
    'recognition-extension-running.inc': '46955ef59a9e563ac420d0bab2dbec7fd84df7887623dfdf63cb3f86065ff372',
    'prepare-keeper-stop-expected.py': 'd04ac282266e345e27e0da4c81bf207497446a536b5f65d21faf29c4fa7d43b5',
    'keeper-stop-expected.inc': 'bab92fd58780c478e72ac08b16a8009d519d648172d1e9b6dd4157e7b6bf2484',
}


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, DRAFT/file)
    result = importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review cancellation seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    keeper, destination = Path(keeper), Path(destination)
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review output dependency drift (cancellation): '+name)
    parent = module('cancel_source', 'prepare-extension-keeper-source.py')
    metadata = parent.prepare(keeper, wrapper, destination)
    stop = module('cancel_stop', 'prepare-keeper-stop-expected.py')
    details = stop.prepare(keeper, destination/'stop')
    # Reuse the conditional predicate and original START/status dispatcher.
    header = (destination/'keeper-start.generated.h').read_text()
    header = replace(header, 'static int validate(',
        (DRAFT/'keeper-stop-expected.inc').read_text()+'\nstatic int validate(')
    header = replace(header, 'q->action>LK_FORGET', 'q->action>LK_STOP_EXPECTED')
    header = replace(header, '    if (q->action!=LK_START) {',
        '    if (q->action==LK_STOP_EXPECTED) return lkse_validate(q,NULL);\n'
        '    if (q->action!=LK_START) {')
    header = replace(header, '    case LK_STATUS:',
        '    case LK_STOP_EXPECTED: e=lkse_stop(&q); break;\n    case LK_STATUS:')
    (destination/'keeper-start.generated.h').write_text(header)
    driver = (destination/'start-source.generated.c').read_text()
    # Same original parser under a private name, not a second /proc parser.
    proc = (destination/'source-proc.generated.h').read_text().split('\n', 1)[1]
    driver = replace(driver, 'static int read_proc(pid_t pid,struct procinfo *p) {',
        proc.replace('static int read_proc(', 'static int rkc_peer_proc(')+
        '\nstatic int read_proc(pid_t pid,struct procinfo *p) {\n'
        '    if(pid==getpid()) return rkc_peer_proc(pid,p);')
    driver = replace(driver, '    reply_sends++;return __real_send(fd,bytes,size,flags);',
        '    reply_sends++;\n'
        '    if(stops&&mode("stop-lost")) {errno=EPIPE;return -1;}\n'
        '    return __real_send(fd,bytes,size,flags);')
    driver = replace(driver, 'ssize_t __wrap_send(', 'static int mode(const char *);\nssize_t __wrap_send(')
    (destination/'start-source.generated.c').write_text(driver)
    peer = (destination/'source-peer.generated.c').read_text()
    peer = replace(peer, 'peek.action==LK_STATUS||peek.action==LK_START',
        'peek.action==LK_STATUS||peek.action==LK_START||peek.action==LK_STOP_EXPECTED')
    peer = replace(peer, '    } else {\n        struct lk_request expected={0};',
        '    } else if(peek.action==LK_STOP_EXPECTED) {\n'
        '        if(mode("stop-pid")) jobs[0].pid++;\n'
        '        if(mode("stop-ticks")) jobs[0].ticks^=UINT64_C(1)<<40;\n'
        '        if(mode("stop-uid")) jobs[0].uid++;\n'
        '        if(mode("stop-missing")) jobs[0].used=0;\n'
        '    } else {\n        struct lk_request expected={0};')
    (destination/'source-peer.generated.c').write_text(peer)
    budget = (destination/'source-budget.generated.c').read_text()
    source = (DRAFT/'extension-keeper-source.inc').read_text()
    source = replace(source, 'static int rks_injected;',
        '#include "extension-cancel.inc"\nstatic int rks_injected;')
    source = replace(source, '    if(rks.active) {errno=EBUSY;return -1;}',
        '    if(rks.active||rkc.pending) {errno=EBUSY;return -1;}')
    source = replace(source, 'q->action!=LK_START&&q->action!=LK_STATUS',
        'q->action!=LK_START&&q->action!=LK_STATUS&&q->action!=6U')
    source = replace(source, '    rks.busy=1;rks.action=(int)q->action;rks.call_reads=0;',
        '    if(q->action==6U&&q!=&rkc.stop) {errno=EACCES;return -1;}\n'
        '    rks.busy=1;rks.action=(int)q->action;rks.call_reads=0;')
    (destination/'cancel-source.generated.h').write_text(source)
    budget = replace(budget, '#include "extension-keeper-source.inc"',
        '#include "cancel-source.generated.h"')
    budget = replace(budget, 'q->action!=LK_START&&q->action!=LK_STATUS',
        'q->action!=LK_START&&q->action!=LK_STATUS&&q->action!=6U')
    budget = replace(budget, 'unsigned used,starts,statuses;', 'unsigned used,starts,statuses,stops;')
    budget = replace(budget, 'case 5:return rxb.until;',
        'case 5:return rxb.until;case 6:return rxb.stops;')
    budget = replace(budget, 'if(q->action==LK_START)rxb.starts++;else rxb.statuses++;',
        'if(q->action==LK_START)rxb.starts++;else if(q->action==6U)rxb.stops++;else rxb.statuses++;')
    (destination/'cancel-budget.generated.c').write_text(budget)
    # Hook only the original validated phase; no caller-supplied name/tuple.
    running = (DRAFT/'recognition-extension-running.inc').read_text()
    running = replace(running, 'static struct rxr_work *rxr_active;',
        'extern int rkc_starting(const struct lk_request *);\n'
        'extern int rkc_capture(const struct lk_request *,const struct lk_job_info *);\n'
        'extern int rkc_request(const struct lk_request *,const struct lk_job_info *);\n'
        'static struct rxr_work *rxr_active;')
    running = replace(running, '    int result=w->provider.start_evidence(',
        '    if(rkc_starting(&w->submitted)) goto done;\n'
        '    int result=w->provider.start_evidence(')
    running = replace(running, '    w->receipt.start_valid=1;',
        '    w->receipt.start_valid=1;\n'
        '    if(rkc_capture(&w->canonical_request,&w->canonical)) goto done;')
    running += '''
int rkc_cancel(void) {
    struct rxr_work *w=rxr_active;
    if(!w||!w->borrowing||w->checking) {errno=EACCES;return -1;}
    if(rxr_source(w)) {rxr_close(w);errno=EACCES;return -1;}
    /* Local cancellation closes the business borrow even if STOP cannot send. */
    rxr_close(w);
    return rkc_request(&w->canonical_request,&w->canonical);
}
'''
    path = destination/'exchange-wrapper.generated.c'
    text = path.read_text()
    text = replace(text, '#include "recognition-extension-running.inc"',
        '#include "cancel-running.generated.h"')
    path.write_text(text)
    (destination/'cancel-running.generated.h').write_text(running)
    result = dict(source_preparation_intermediate=metadata)
    result['cancellation'] = dict(conditional_stop=details, actual_daemon=False,
        original_dependencies_lf_sha256=PINS,
        same_absolute_budget=True, persistent=False, fixture_only=True,
        stop_job='original START fixture counter seam, real stop chain separately regressed',
        retained_until_process_end=True, no_runtime_forget=True,
        phase_owner_reused_and_extended=True,
        generated_lf_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in destination.iterdir() if p.is_file() and p.suffix in ('.h','.c')})
    return result
