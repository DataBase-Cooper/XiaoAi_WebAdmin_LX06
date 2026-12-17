"""Pinned original official event/dedup/cancel blocks with explicit host patch."""
import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile

PATCH_PIN = '9199ffb2679134cf3a2bc2cc0bd89bd8e906d01ccdb39715b4a465b31fa5c989'
INSTRUCTION_PIN = '23b21d2864c76189fb03a86581d4dab2d3d8f6524dd05647cb9f7d20f0aa0311'

def extract(router, session, destination, marker, gate, canceled):
    root = Path(__file__).parent
    spec = importlib.util.spec_from_file_location('original_router_extract', root/'extract-wake-router.py')
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    texts = {}
    for name, path in (('official-router.c', router), ('session-owner.h', session)):
        raw = Path(path).read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != original.PINS[name]:
            raise ValueError('original instruction input drift: ' + name)
        texts[name] = raw.decode('utf-8')
    paths = [Path(p).resolve() for p in (destination, marker, gate, canceled)]
    if any(not str(p).startswith('/tmp/') or re.search(r'["\\\n\r]', str(p)) for p in paths):
        raise ValueError('private TMP paths required')
    if len(set(paths)) != 4 or paths[0].exists():
        raise ValueError('distinct new private output required')
    text = texts['official-router.c']
    patch = (root/'rev12-recognition-instruction.patch').read_bytes()
    if hashlib.sha256(patch).hexdigest() != PATCH_PIN:
        raise ValueError('instruction patch drift')
    with tempfile.TemporaryDirectory(prefix='lx06-recognition-instruction-', dir='/tmp') as work:
        target = Path(work)/'official-router.c'
        target.write_bytes(text.encode())
        result = subprocess.run(['patch', '--batch', '--fuzz=0', '--no-backup-if-mismatch',
                                 '-p1', '-d', work], input=patch, capture_output=True)
        if result.returncode:
            raise ValueError('explicit instruction patch refused')
        patched = target.read_text()
    blocks = {'original_state_and_save': text[text.index('#define ROUTES 64'):text.index('static int logfd=')],
              'original_process_ticks': original.block(texts['session-owner.h'], 'lx06_process_ticks')}
    for name in ('find_dialog', 'snapshot', 'gate_ready'):
        blocks['original_' + name] = original.block(text, name)
    blocks['patched_instruction'] = original.block(patched, 'instruction')
    if hashlib.sha256(blocks['patched_instruction'].encode()).hexdigest() != INSTRUCTION_PIN:
        raise ValueError('patched instruction drift')
    symbols = ('route','routes','route_count','tpl','templates','template_count','matched_name',
               'prompt_kind','dialog','dialogs','dialog_count','observation','observations',
               'observation_next','save_canceled','load_canceled','lx06_process_ticks',
               'find_dialog','snapshot','gate_ready','instruction','worker','lk_now_ms','note')
    output = ('/* Explicit HOST PATCH; original event/dedup/save/gate blocks. */\n'
              '#ifndef LX06_RECOGNITION_INSTRUCTION_FIXTURE\n'
              '#error "recognition instruction is fixture-only"\n#endif\n'
              '#include "official-router-protocol.h"\n'
              '#undef OR_NATIVE\n' + f'#define OR_NATIVE "{paths[1]}"\n'
              '#undef OR_GATE_PID\n' + f'#define OR_GATE_PID "{paths[2]}"\n'
              '#undef OR_CANCELED\n' + f'#define OR_CANCELED "{paths[3]}"\n' +
              ''.join(f'#define {name} oi_{name}\n' for name in symbols) +
              'static pid_t worker;\nstatic int64_t lk_now_ms(void);\n'
              'static void note(const char *,const char *);\n'
              'static void oi_recognize(const char *,const char *);\n'
              '#define rename wm_guarded_rename\n' + '\n'.join(blocks.values()) +
              '\n#undef rename\n' + ''.join(f'#undef {name}\n' for name in symbols))
    paths[0].write_text(output, encoding='utf-8')
    return {name: hashlib.sha256(value.encode()).hexdigest() for name, value in blocks.items()}
