"""Bind the existing whole-owner/state pipeline to one pre-START keeper.

Private host output only. Reuse the pinned instance exchange and original
read_proc; neither a second transport nor a second process parser lives here.
"""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-extension-state-access.inc': '39c9a08341465cb1419ff9f06cf282de90a19be41006a3423fe18f35412da481',
    'test-extension-state-access.c': '2e383351278cd73761accf06caa8958166e0a103a00dc2b2ac17b6b4ec4835bc',
    'test-extension-budget-client.c': 'b06db0519f8f98fae0c5ccbb5397fa655c70dc077ea476d294db1ec3941abf55',
    'test-keeper-session.c': '66225bc3da924b588a7e2041baa2705f743f5d4c522c3cf4cd27775964a41707',
    'keeper-instance.inc': 'abf8eb1ff42cccb292c1a94f0af2d9e5cfa8421c73c4c522f8e7234614792d9f',
    'prepare-keeper-instance.py': '49da65d7ba82abe450b916ea145185eabd76c7078c80626a017dbe38a886700e',
    'prepare-keeper-exchange.py': '1abd21aee036a85778e7583f933a88a13bc4ac649cb491d85e9b27c72f2caccc',
    'prepare-extension-output.py': '7c3e5cb0ed2cc69b2da30a563278f6419b6a08c4d525fc4a734b24f4a47e7fbd',
    'extension-keeper-source.inc': '2b9ed3f56b133bece9e4a3bdecac79ba57a52c835152fb19119a1fd7d05017d8',
}


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review keeper source seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    keeper, destination = Path(keeper), Path(destination)
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review original output dependency drift: '+name)
    metadata = module('source_output', 'prepare-extension-output.py').prepare(keeper, wrapper, destination)
    instance = module('source_instance', 'prepare-keeper-instance.py')
    details = instance.prepare(keeper.with_name('keeper_client.h'), destination/'instance')
    header = (destination/'instance/keeper_client.h').read_text()
    audit = module('source_audit', 'audit-writers.py')
    call = module('source_inline', 'prepare-keeper-exchange.py').function(header, 'lki_exchange')
    absolute = replace(call,
        '        int timeout_ms,const struct lk_instance *expected,struct lk_instance *identity,',
        '        int64_t until,const struct lk_instance *expected,struct lk_instance *identity,')
    absolute = replace(absolute, '    int64_t now = lk_now_ms(), until;\n', '')
    before = ('    if (timeout_ms < 1) { errno=EINVAL; return -1; }\n'
              '    if (now < 0) { errno=EIO; return -1; }\n'
              '    if (now > INT64_MAX-timeout_ms) { errno=EOVERFLOW; return -1; }\n'
              '    until = now + timeout_ms;')
    absolute = replace(absolute, before, '    if (lk_time_left(until)<0) return -1;')
    absolute = replace(absolute, 'static inline int lki_exchange(', 'static inline int lki_exchange_until(')
    relative = '''static inline int lki_exchange(const struct lk_request *req,struct lk_reply *reply,
        int timeout_ms,const struct lk_instance *expected,struct lk_instance *identity,
        lk_instance_reader reader,void *opaque) {
    int64_t now=lk_now_ms();
    memset(reply,0,sizeof(*reply));
    if(identity) memset(identity,0,sizeof(*identity));
    if(timeout_ms<1) {errno=EINVAL;return -1;}
    if(now<0) {errno=EIO;return -1;}
    if(now>INT64_MAX-timeout_ms) {errno=EOVERFLOW;return -1;}
    return lki_exchange_until(req,reply,now+timeout_ms,expected,identity,reader,opaque);
}
static inline int lk_call_until(const struct lk_request *req,struct lk_reply *reply,int64_t until) {
    return lki_exchange_until(req,reply,until,NULL,NULL,NULL,NULL);
}
static inline int lk_probe_instance_until(struct lk_reply *reply,struct lk_instance *identity,
        lk_instance_reader reader,void *opaque,int64_t until) {
    struct lk_request q={0};q.magic=LK_MAGIC;q.action=LK_STATUS;
    if(!identity) {memset(reply,0,sizeof(*reply));errno=EINVAL;return -1;}
    return lki_exchange_until(&q,reply,until,NULL,identity,reader,opaque);
}
static inline int lk_call_expected_until(const struct lk_request *req,struct lk_reply *reply,
        const struct lk_instance *expected,lk_instance_reader reader,void *opaque,int64_t until) {
    if(!expected) {memset(reply,0,sizeof(*reply));errno=EINVAL;return -1;}
    if(req->action!=LK_START&&req->action!=LK_STATUS&&req->action!=6U) {
        memset(reply,0,sizeof(*reply));errno=EOPNOTSUPP;return -1;
    }
    return lki_exchange_until(req,reply,until,expected,NULL,reader,opaque);
}
'''
    candidate = replace(header, call, absolute+'\n'+relative)
    (destination/'client/keeper_client.h').write_text(candidate)
    # The START extractor in the parent verifies the full original keeper pin.
    source = keeper.read_text()
    proc = audit.function(source, 'read_proc')
    begin = source.index('struct procinfo {')
    declaration = source[begin:source.index('\n', begin)]
    (destination/'source-proc.generated.h').write_text(declaration+'\n'+proc+'\n')
    budget = (DRAFT/'test-extension-budget-client.c').read_text()
    budget = replace(budget, 'int rxb_current(void) {',
        '#include "extension-keeper-source.inc"\nint rxb_current(void) {')
    budget = replace(budget, '    rxb.until=now+rxb_ms;rxb.last=now;rxb.active=1;return 0;',
        '    if(rks_begin()) return -1;\n'
        '    rxb.until=now+rxb_ms;rxb.last=now;rxb.active=1;return 0;')
    budget = replace(budget, '    assert(!rxb.busy);rxb.active=0;rxb.until=rxb.last=0;',
        '    assert(!rxb.busy);rks_finish();rxb.active=0;rxb.until=rxb.last=0;')
    budget = replace(budget, 'lk_call_until(q,r,until)', 'rks_call(q,r,until)')
    budget = replace(budget, '    if(rxb_current()) {memset(r,0,sizeof(*r));return -1;}',
        '    if(rxb_current()) {\n'
        '        rks_budget_failure(q);memset(r,0,sizeof(*r));return -1;\n    }')
    (destination/'source-budget.generated.c').write_text(budget)
    peer = (DRAFT/'test-keeper-session.c').read_text()
    peer = replace(peer,
        '    struct lk_request peek;assert(recv(fd,&peek,sizeof(peek),MSG_PEEK|MSG_TRUNC)==sizeof(peek));',
        '    struct lk_request peek;ssize_t size=recv(fd,&peek,sizeof(peek),MSG_PEEK|MSG_TRUNC);\n'
        '    if(!size) {close_client(0);return;} /* rejected before send */\n'
        '    assert(size==sizeof(peek));')
    peer = replace(peer, '    assert(argc==4);int listener=atoi(argv[1]);control_fd=atoi(argv[2]);',
        '    assert(argc==4);int listener=atoi(argv[1]);control_fd=atoi(argv[2]);\n'
        '    /* SO_PEERCRED records the listen creator. Create it in this peer,\n'
        '     * rather than authenticating the parent which passed its fd. */\n'
        '    struct sockaddr_un address;socklen_t address_size=sizeof(address);\n'
        '    assert(!getsockname(listener,(struct sockaddr *)&address,&address_size));\n'
        '    assert(address.sun_family==AF_UNIX&&address.sun_path[0]==\'/\');\n'
        '    assert(!close(listener)&&!unlink(address.sun_path));\n'
        '    listener=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);assert(listener>=0);\n'
        '    assert(!bind(listener,(struct sockaddr *)&address,address_size)&&!listen(listener,16));')
    (destination/'source-peer.generated.c').write_text(peer)
    metadata['keeper_source'] = dict(instance=details,
        absolute_client_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        original_read_proc_lf_sha256=hashlib.sha256(proc.encode()).hexdigest(),
        budget_candidate_lf_sha256=hashlib.sha256(budget.encode()).hexdigest(),
        peer_candidate_lf_sha256=hashlib.sha256(peer.encode()).hexdigest(),
        first_status_only=True, same_absolute_budget=True, phase_owner_unchanged=True,
        stop_implemented=False, actual_daemon=False, production_changed=False)
    return metadata
