"""Private whole-owner budget rehearsal. Never emits production files."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent


def prepare(keeper, wrapper, destination):
    spec = importlib.util.spec_from_file_location('unbudgeted_exchange', DRAFT/'prepare-extension-exchange.py')
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    metadata = prior.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    client = destination/'client/keeper_client.h'
    source = client.read_text()
    call = prior.load('deadline_source', 'prepare-keeper-exchange.py').function(source, 'lk_call')
    old = ('static inline int lk_call(const struct lk_request *req, struct lk_reply *reply,\n'
           '                          int timeout_ms) {')
    absolute = call.replace(old, old.replace('lk_call(', 'lk_call_until(').replace('int timeout_ms', 'int64_t until'))
    before = ('    int64_t now = lk_now_ms(), until;\n    ssize_t n;\n'
              '    memset(reply, 0, sizeof(*reply));\n'
              '    if (timeout_ms < 1) { errno=EINVAL; return -1; }\n'
              '    if (now < 0) { errno=EIO; return -1; }\n'
              '    if (now > INT64_MAX-timeout_ms) { errno=EOVERFLOW; return -1; }\n'
              '    until = now + timeout_ms;')
    if absolute == call or absolute.count(before) != 1:
        raise ValueError('review deadline candidate entry')
    absolute = absolute.replace(before,
        '    ssize_t n;\n    memset(reply, 0, sizeof(*reply));\n'
        '    if (lk_time_left(until)<0) return -1;')
    relative = '''static inline int lk_call(const struct lk_request *req, struct lk_reply *reply,
                          int timeout_ms) {
    int64_t now=lk_now_ms();
    memset(reply,0,sizeof(*reply));
    if(timeout_ms<1) {errno=EINVAL;return -1;}
    if(now<0) {errno=EIO;return -1;}
    if(now>INT64_MAX-timeout_ms) {errno=EOVERFLOW;return -1;}
    return lk_call_until(req,reply,now+timeout_ms);
}'''
    candidate = source.replace(call, absolute+'\n'+relative, 1)
    client.write_text(candidate)
    seam = destination/'admission-exchange.generated.c'
    text = seam.read_text()
    old = '    return rec_extension_admission_loaded('
    if text.count(old) != 1:
        raise ValueError('review outer owner entry')
    text = text.replace(old,
        '    extern int rxb_begin(void),rxb_finish(void);\n'
        '    if(rxb_begin()) return -1;\n'
        '    int result=rec_extension_admission_loaded(', 1)
    old = '        consume,ctx,receipt,dynamic);\n}'
    if text.count(old) != 1:
        raise ValueError('review outer owner exit')
    text = text.replace(old,
        '        consume,ctx,receipt,dynamic);\n'
        '    int final=rxb_finish();\n    return final?1:result;\n}', 1)
    seam.write_text(text)
    metadata['whole_owner_budget'] = dict(
        absolute_client_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        original_candidate_lf_sha256=hashlib.sha256(source.encode()).hexdigest(),
        outer_seam_lf_sha256=hashlib.sha256(text.encode()).hexdigest(),
        absolute_call_lf_sha256=hashlib.sha256(absolute.encode()).hexdigest(),
        relative_compatibility=True, wire_changed=False, product_defaults=False)
    return metadata
