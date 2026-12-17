"""Prepare a provisional conditional STOP in fresh private TMP, never the product."""
import difflib
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {'keeper.c': 'eba363a15ec8b400de7593791c7cf37ff97651959894a469f6576f795029024c',
        'keeper_client.h': '5f16fdc52be3d7fd66364fb262dad6e525b939bcb7f2fe4051d4868f5510580c'}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review conditional STOP seam: '+old)
    return text.replace(old, new)


def prepare(keeper, destination):
    keeper, destination = Path(keeper), Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    texts = {}
    for name, expected in PINS.items():
        raw = keeper.with_name(name).read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('review conditional STOP source drift: '+name)
        texts[name] = raw.decode()
    spec = importlib.util.spec_from_file_location('stop_audit', DRAFT/'audit-writers.py')
    audit = importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    original = texts['keeper.c']
    names = ('valid_name', 'set_reply', 'close_client', 'answer', 'identity_signal',
             'signal_launcher', 'stop_job', 'validate', 'request')
    functions = {name: audit.function(original, name) for name in names}
    guard = (DRAFT/'keeper-stop-expected.inc').read_text()
    validate = replace(functions['validate'], 'q->action>LK_FORGET', 'q->action>LK_STOP_EXPECTED')
    validate = replace(validate, '    if (q->action!=LK_START) {',
        '    if (q->action==LK_STOP_EXPECTED) return lkse_validate(q,NULL);\n'
        '    if (q->action!=LK_START) {')
    request = replace(functions['request'], '    case LK_STOP:',
        '    case LK_STOP_EXPECTED: e=lkse_stop(&q); break;\n    case LK_STOP:')
    candidate = replace(original, functions['validate'], guard+'\n'+validate)
    candidate = replace(candidate, functions['request'], request)
    declarations = original[original.index('struct procinfo {'):original.index('static struct job jobs[')]
    # Original STOP/STATUS recv/validate/answer pipeline. START/recover/forget
    # are unavailable in this new fixture, not reimplemented here.
    def dispatch(source):
        head = source[:source.index('    case LK_START:')]
        stop = source[source.index('    case LK_STOP:'):source.index('    case LK_RECOVER:')]
        return head+('    case LK_STOP_EXPECTED: e=lkse_stop(&q); break;\n' if source==request else '')+stop+(
            '    default: e=EOPNOTSUPP; break;\n    }\n    answer(c,e,NULL);\n}')
    prefix = '\n'.join(functions[n] for n in names[:7])+'\n'
    destination.mkdir(mode=0o700)
    (destination/'declarations.h').write_text(declarations)
    (destination/'stop-body.h').write_text(prefix+guard+'\n'+validate+'\n'+dispatch(request)+'\n')
    (destination/'legacy-body.h').write_text(prefix+functions['validate']+'\n'+dispatch(functions['request'])+'\n')
    (destination/'keeper-candidate.c').write_text(candidate)
    (destination/'keeper_client.h').write_text(texts['keeper_client.h'])
    path = 'kws/lx06-installer/hooks/robust/keeper.c'
    patch = ''.join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True),
        fromfile='a/'+path, tofile='b/'+path))
    (destination/'keeper-stop-expected.patch').write_text(patch)
    return dict(source_lf_sha256=PINS,
        original_functions_lf_sha256={n:hashlib.sha256(f.encode()).hexdigest() for n,f in functions.items()},
        candidate_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        patch_lf_sha256=hashlib.sha256(patch.encode()).hexdigest(),
        provisional='P-20261113-1841-A',actual_daemon=False,production_changed=False)
