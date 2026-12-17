"""Pinned original START dispatch/handshake in a private host fixture only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('start_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
PINS = {'keeper.c': 'eba363a15ec8b400de7593791c7cf37ff97651959894a469f6576f795029024c',
        'keeper_client.h': '5f16fdc52be3d7fd66364fb262dad6e525b939bcb7f2fe4051d4868f5510580c'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(keeper, destination):
    keeper, destination = Path(keeper), Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    texts = {}
    for name, expected in PINS.items():
        raw = keeper.with_name(name).read_bytes().replace(b'\r\n', b'\n')
        if digest(raw) != expected:
            raise ValueError('review original keeper START source drift: '+name)
        texts[name] = raw.decode('utf-8')
    text = texts['keeper.c']
    declarations = text[text.index('struct procinfo {'):text.index('static struct job jobs[')]
    names = ('valid_name', 'validate', 'set_reply', 'close_client', 'answer',
             'begin_start', 'exec_progress')
    anchors = {name: audit.function(text, name) for name in names}
    # Keep the exact recv/validate/START switch prefix. The other actions are
    # deliberately unavailable here; do not copy their implementations.
    request = audit.function(text, 'request')
    dispatch = request[:request.index('    case LK_STOP:')]
    dispatch = dispatch.replace('    int e,i,found=0; unsigned count;',
        '    int e,i,found=0; unsigned count;\n    (void)i;(void)found;(void)count;', 1)
    dispatch += '    default: abort(); /* fixture has START only */\n    }\n}'
    # Only process creation and exec-handshake read/wait are substituted.
    # Real socket recv/send/close and anonymous pipe allocation stay original.
    start = anchors['begin_start']
    for old, new in (('j->pid=fork();', 'j->pid=ks_fork();'),
                     ('child_exec(q,j,home,output[1],ex[1],keeper);',
                      'ks_child_exec(q,j,home,output[1],ex[1],keeper);')):
        if start.count(old) != 1:
            raise ValueError('review inert START boundary: '+old)
        start = start.replace(old, new, 1)
    progress = anchors['exec_progress']
    for old, new in (('read(j->execfd,&err,sizeof(err))', 'ks_read(j->execfd,&err,sizeof(err))'),
                     ('waitid(P_PID,', 'ks_waitid(P_PID,')):
        if progress.count(old) != 1:
            raise ValueError('review inert exec boundary: '+old)
        progress = progress.replace(old, new, 1)
    result = ('/* Exact original keeper functions, explicit inert dependency seams. */\n'
              '#ifndef LX06_KEEPER_START_FIXTURE\n#error "keeper START is fixture-only"\n#endif\n'+
              '#ifndef KS_ORIGINAL_DECLARATIONS\n#define KS_ORIGINAL_DECLARATIONS\n'+
              declarations+'\n#endif\n')
    # Separate declarations let the native harness define dependency stubs first.
    body = '\n'.join(anchors[n] for n in names[:5])+'\n'+start+'\n'+progress+'\n'+dispatch+'\n'
    result += '#ifdef KS_INCLUDE_BODY\n'+body+'#endif\n'
    destination.write_text(result, encoding='utf-8')
    return dict(source_lf_sha256=PINS,
                original_anchors_lf_sha256={n: digest(v.encode()) for n,v in anchors.items()},
                original_request_lf_sha256=digest(request.encode()),
                start_dispatch_lf_sha256=digest(dispatch.encode()),
                extracted_lf_sha256=digest(result.encode()),
                process_creation='inert seam, no fork/exec/signals/UID changes', integrated=False)
