"""Prepare the original keeper client's deadline candidate in private TMP only."""
import difflib
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PIN = '5f16fdc52be3d7fd66364fb262dad6e525b939bcb7f2fe4051d4868f5510580c'

REMAINING = '''/* Recheck the same absolute deadline after readiness and completed I/O.
 * Readiness is not evidence that the operation completed inside its budget. */
static inline int lk_time_left(int64_t until) {
    int64_t now=lk_now_ms(),left;
    if(now<0) { errno=EIO; return -1; }
    if(now>=until) { errno=ETIMEDOUT; return -1; }
    left=until-now;
    return left>1000?1000:(int)left;
}
'''
WAIT = '''static inline int lk_wait(int fd, short events, int64_t until) {
    struct pollfd p = {fd, events, 0};
    for (;;) {
        int left=lk_time_left(until),n;
        if(left<0) return -1;
        n=poll(&p,1,left);
        if(n<0&&errno==EINTR) continue;
        if(n<0) return -1;
        if(n==0) continue;
        if(lk_time_left(until)<0) return -1;
        if(p.revents&events) return 0;
        errno=ECONNRESET;
        return -1;
    }
}'''


def digest(data):
    return hashlib.sha256(data).hexdigest()


def function(text, name):
    signature = 'static inline '+('int64_t' if name=='lk_now_ms' else 'int')+' '+name+'('
    if text.count(signature)!=1:
        raise ValueError('review inline keeper function: '+name)
    start=text.index(signature)
    return text[start:text.index('\n}',start)+2]


def prepare(source, destination):
    source, destination = Path(source), Path(destination)
    resolved = destination.resolve()
    if resolved.parent == Path('/tmp') or not str(resolved).startswith('/tmp/') or destination.exists():
        raise ValueError('new nested private TMP output required')
    raw = source.read_bytes().replace(b'\r\n', b'\n')
    if digest(raw) != PIN:
        raise ValueError('review original keeper client source drift')
    original = raw.decode('utf-8')
    wait = function(original, 'lk_wait')
    call = function(original, 'lk_call')
    changes = (
        ('    if (now < 0 || timeout_ms < 1) { errno = EINVAL; return -1; }\n'
         '    until = now + timeout_ms;\n    memset(reply, 0, sizeof(*reply));',
         '    memset(reply, 0, sizeof(*reply));\n'
         '    if (timeout_ms < 1) { errno=EINVAL; return -1; }\n'
         '    if (now < 0) { errno=EIO; return -1; }\n'
         '    if (now > INT64_MAX-timeout_ms) { errno=EOVERFLOW; return -1; }\n'
         '    until = now + timeout_ms;'),
        ('    n = send(fd, req, sizeof(*req), MSG_NOSIGNAL);',
         '    if (lk_time_left(until)<0) { err=errno; goto out; }\n'
         '    n = send(fd, req, sizeof(*req), MSG_NOSIGNAL);'),
        ('    n = recv(fd, reply, sizeof(*reply), MSG_TRUNC);',
         '    n = recv(fd, reply, sizeof(*reply), MSG_TRUNC);\n'
         '    if (n>=0&&lk_time_left(until)<0) { err=errno; goto out; }'),
        ('    close(fd);\n    if (err) { errno = err; return -1; }',
         '    close(fd);\n'
         '    if (!err&&lk_time_left(until)<0) err=errno;\n'
         '    /* Failed/lost/late replies never leave a reusable identity. No retry. */\n'
         '    if (err) { memset(reply,0,sizeof(*reply)); errno=err; return -1; }'),
    )
    candidate_call = call
    for old, new in changes:
        if candidate_call.count(old) != 1:
            raise ValueError('review keeper exchange boundary: '+old)
        candidate_call = candidate_call.replace(old, new, 1)
    candidate = original.replace(wait, REMAINING+WAIT, 1).replace(call, candidate_call, 1)
    if function(original,'lk_now_ms') != function(candidate,'lk_now_ms'):
        raise ValueError('ARM clock ABI changed')
    # Everything before the clock reader is the original ABI, including structs,
    # flags, socket default and action numbers. No new wire field or transport.
    prefix = original[:original.index('static inline int64_t lk_now_ms')]
    if not candidate.startswith(prefix):
        raise ValueError('keeper ABI changed')
    path = 'kws/lx06-installer/hooks/robust/keeper_client.h'
    patch = ''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),
                    fromfile='a/'+path,tofile='b/'+path))
    destination.mkdir(mode=0o700)
    (destination/'keeper_client.h').write_text(candidate,encoding='utf-8')
    (destination/'keeper-exchange.patch').write_text(patch,encoding='utf-8')
    return dict(source_lf_sha256=PIN,candidate_lf_sha256=digest(candidate.encode()),
                patch_lf_sha256=digest(patch.encode()),abi_prefix_lf_sha256=digest(prefix.encode()),
                original_clock_lf_sha256=digest(function(original,'lk_now_ms').encode()),
                integrated=False,protocol_changed=False)
