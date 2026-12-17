"""Derive a single instance-bound client from the pinned deadline candidate."""
import difflib
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review keeper instance seam: '+old)
    return text.replace(old, new, 1)


def prepare(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('fresh private TMP output required')
    spec = importlib.util.spec_from_file_location('instance_exchange', DRAFT/'prepare-keeper-exchange.py')
    exchange = importlib.util.module_from_spec(spec);spec.loader.exec_module(exchange)
    # The existing preparer enforces the original full-file source pin.
    metadata = exchange.prepare(source, destination)
    original = (destination/'keeper_client.h').read_text()
    call = exchange.function(original, 'lk_call')
    candidate = replace(call,
        'static inline int lk_call(const struct lk_request *req, struct lk_reply *reply,\n'
        '                          int timeout_ms) {',
        'static inline int lki_exchange(const struct lk_request *req, struct lk_reply *reply,\n'
        '        int timeout_ms,const struct lk_instance *expected,struct lk_instance *identity,\n'
        '        lk_instance_reader reader,void *opaque) {')
    candidate = replace(candidate, '    ssize_t n;',
        '    ssize_t n;\n    struct lk_instance fixed={0},current={0};\n'
        '    int bound=expected||identity;\n'
        '    if(expected) fixed=*expected;\n'
        '    if(identity) memset(identity,0,sizeof(*identity));')
    candidate = replace(candidate, '    memset(reply, 0, sizeof(*reply));',
        '    memset(reply, 0, sizeof(*reply));\n'
        '    if(bound&&(!reader||(expected&&!lki_valid(&fixed)))) { errno=EINVAL; return -1; }')
    candidate = replace(candidate, '    if (peer.uid != 0) { err = EPERM; goto out; }',
        '    if (peer.uid != 0) { err = EPERM; goto out; }\n'
        '    if(bound) {\n'
        '        if(len!=sizeof(peer)) { err=EPROTO; goto out; }\n'
        '        if(lki_check(&peer,expected?&fixed:NULL,&current,reader,opaque,until)<0) { err=errno; goto out; }\n'
        '        if(!expected) fixed=current;\n    }')
    candidate = replace(candidate, '    n = send(fd, req, sizeof(*req), MSG_NOSIGNAL);',
        '    if(bound&&lki_check(&peer,&fixed,&current,reader,opaque,until)<0) { err=errno; goto out; }\n'
        '    n = send(fd, req, sizeof(*req), MSG_NOSIGNAL);')
    candidate = replace(candidate, '    if (reply->error) err = reply->error > 0 ? reply->error : EPROTO;',
        '    if (reply->error) err = reply->error > 0 ? reply->error : EPROTO;\n'
        '    if(!err&&bound&&lki_check(&peer,&fixed,&current,reader,opaque,until)<0) err=errno;')
    candidate = replace(candidate, '    return 0;\n}',
        '    if(identity) *identity=fixed;\n    return 0;\n}')
    wrappers = '''
/* Legacy API uses the same exchange without opting into new identity semantics. */
static inline int lk_call(const struct lk_request *req,struct lk_reply *reply,int timeout_ms) {
    return lki_exchange(req,reply,timeout_ms,NULL,NULL,NULL,NULL);
}
/* Probe is STATUS only. Publish a source only after complete timely success.
 * Caller owns distinct request/reply/identity objects for each synchronous call. */
static inline int lk_probe_instance(struct lk_reply *reply,struct lk_instance *identity,
        lk_instance_reader reader,void *opaque,int timeout_ms) {
    struct lk_request q={0};q.magic=LK_MAGIC;q.action=LK_STATUS;
    if(!identity) { memset(reply,0,sizeof(*reply)); errno=EINVAL; return -1; }
    return lki_exchange(&q,reply,timeout_ms,NULL,identity,reader,opaque);
}
static inline int lk_call_expected(const struct lk_request *req,struct lk_reply *reply,
        const struct lk_instance *expected,lk_instance_reader reader,void *opaque,int timeout_ms) {
    if(!expected) { memset(reply,0,sizeof(*reply)); errno=EINVAL; return -1; }
    /* Bound lifecycle never falls back to name STOP, RECOVER or FORGET.
     * 6 is the provisional conditional STOP, validated by its daemon owner. */
    if(req->action!=LK_START&&req->action!=LK_STATUS&&req->action!=6U) {
        memset(reply,0,sizeof(*reply)); errno=EOPNOTSUPP; return -1;
    }
    return lki_exchange(req,reply,timeout_ms,expected,NULL,reader,opaque);
}
'''
    guard = (DRAFT/'keeper-instance.inc').read_text()
    result = replace(original, call, guard+'\n'+candidate+'\n'+wrappers)
    path = 'kws/lx06-installer/hooks/robust/keeper_client.h'
    patch = ''.join(difflib.unified_diff(original.splitlines(True), result.splitlines(True),
        fromfile='a/'+path, tofile='b/'+path))
    (destination/'keeper_client.h').write_text(result)
    (destination/'keeper-instance.patch').write_text(patch)
    return dict(deadline_source=metadata,instance_candidate_lf_sha256=hashlib.sha256(result.encode()).hexdigest(),
        patch_lf_sha256=hashlib.sha256(patch.encode()).hexdigest(),
        protocol_changed=False,production_changed=False,instance_reader='trusted owner adapter required')
