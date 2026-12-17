"""Pinned original OR_TEST instruction path, private host fixture only."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

PINS = {
    'official-router.c': 'a88445158a0e200ed3ba1b888efffd8c1006c3998def0a3e0bb4d320f8a3ba4a',
    'session-owner.h': 'b0ad6645f4f217a70964a3ac5f5ec8cf0bbc76532618dbf2d570cd747edef2aa',
}
FUNCTIONS = ('normalize', 'name_ok', 'add_template', 'exact_claimed',
             'template_resolve', 'add_aliases', 'registry', 'match', 'find_dialog',
             'snapshot', 'gate_ready', 'instruction')
SYMBOLS = ('route', 'routes', 'route_count', 'tpl', 'templates', 'template_count',
           'matched_name', 'prompt_kind', 'dialog', 'dialogs', 'dialog_count',
           'observation', 'observations', 'observation_next', 'save_canceled', 'load_canceled',
           'worker', 'note', 'lk_now_ms', 'lx06_process_ticks', *FUNCTIONS)


def block(text, name):
    start = re.search(r'(?m)^static [^\n]*\b' + re.escape(name) + r'\(', text)
    if start is None:
        raise ValueError('original router function missing: ' + name)
    end = re.search(r'(?m)^}\s*$', text[start.start():])
    if end is None:
        raise ValueError('original router boundary missing: ' + name)
    return text[start.start():start.start() + end.end()]


SCOPE_PATCH_PIN = '81368f17d8c8f228356aa606aed65d49283cbb12477e48129a9ca27018b650d8'
SCOPE_SOURCE_PIN = 'b84bac093030a0dac2d2ad8ed2240c8522c559417880329f6db86dcb0f5e00f1'


def scoped_source(text):
    """Apply the pinned draft only to a private copy; never edit the input."""
    patch = Path(__file__).with_name('wake-router-scope.patch').read_bytes()
    if hashlib.sha256(patch).hexdigest() != SCOPE_PATCH_PIN:
        raise ValueError('router scope patch drift')
    with tempfile.TemporaryDirectory(prefix='lx06-router-scope-', dir='/tmp') as work:
        source = Path(work)/'official-router.c'
        source.write_bytes(text.encode())
        result = subprocess.run(['patch', '--batch', '--fuzz=0', '--no-backup-if-mismatch',
                                 '-p1', '-d', work], input=patch, capture_output=True)
        if result.returncode:
            raise ValueError('router scope patch refused')
        raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SCOPE_SOURCE_PIN:
        raise ValueError('scoped router source drift')
    return raw.decode('utf-8')


def extract(router, session, destination, marker, gate, canceled, *, scoped=False):
    texts = {}
    for name, path in (('official-router.c', router), ('session-owner.h', session)):
        raw = Path(path).read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != PINS[name]:
            raise ValueError('original router input drift: ' + name)
        texts[name] = raw.decode('utf-8')
    paths = [Path(p).resolve() for p in (destination, marker, gate, canceled)]
    if any(not str(p).startswith('/tmp/') or re.search(r'["\\\n\r]', str(p)) for p in paths):
        raise ValueError('private TMP paths required')
    if len(set(paths)) != len(paths) or paths[0].exists():
        raise ValueError('distinct new private output required')
    text = texts['official-router.c']
    if scoped:
        text = scoped_source(text)
    first, last = text.index('#define ROUTES 64'), text.index('static int logfd=')
    blocks = {'state_and_save': text[first:last],
              'lx06_process_ticks': block(texts['session-owner.h'], 'lx06_process_ticks')}
    blocks.update({name: block(text, name) for name in FUNCTIONS})
    if scoped:
        ordered = {}
        for name, body in blocks.items():
            if name == 'registry':
                ordered['registry_scoped'] = block(text, 'registry_scoped')
            ordered[name] = body
        blocks = ordered
    symbols = (*SYMBOLS, 'registry_scoped') if scoped else SYMBOLS
    guard = ('#ifndef LX06_WAKE_ROUTER_SCOPE_FIXTURE\n'
             '#error "scoped router is fixture-only"\n#endif\n') if scoped else ''
    output = (('/* Pinned scope PATCH draft; OR_TEST never dispatches. */\n' if scoped else
               '/* Exact original blocks; OR_TEST never forks or dispatches. */\n') +
              '#ifndef LX06_WAKE_ROUTER_FIXTURE\n#error "wake router is fixture-only"\n#endif\n'
              + guard +
              '#include "official-router-protocol.h"\n#include "template-matcher.h"\n'
              '#define OR_TEST 1\n#define OR_APPS APPPERSIST\n'
              f'#define OR_NATIVE "{paths[1]}"\n#define OR_GATE_PID "{paths[2]}"\n'
              '#undef OR_CANCELED\n' + f'#define OR_CANCELED "{paths[3]}"\n' +
              ''.join(f'#define {name} rr_{name}\n' for name in symbols) +
              'static pid_t worker;\nstatic int64_t lk_now_ms(void);\n'
              'static void note(const char *,const char *);\n'
              '#define rename wm_guarded_rename\n' + '\n'.join(blocks.values()) +
              '\n#undef rename\n' + ''.join(f'#undef {name}\n' for name in symbols) +
              '#undef OR_TEST\n')
    paths[0].write_text(output, encoding='utf-8')
    return {name: hashlib.sha256(value.encode()).hexdigest() for name, value in blocks.items()}
