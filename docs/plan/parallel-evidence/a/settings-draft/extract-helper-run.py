"""Borrow only the pinned helper's saved-value environment loop, excluding exec."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('run_audit', DRAFT / 'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['runtime/model-adapter/script-settings.c']:
        raise ValueError('review helper drift before run projection extraction')
    text = raw.decode()
    start = text.index('        for(int i=0;i<schema.nf;i++)if(present[i]) {\n')
    end = text.index('        execvp(argv[3],argv+3);return 127;\n', start)
    block = text[start:end]
    call = 'setenv(env,values[i],1)'
    if block.count(call) != 1 or block.count('return 2;') != 2:
        raise ValueError('review original environment projection boundary')
    prepared = ('static int rh_original_overlay(struct rec_helper_overlay *out) {\n' +
                block.replace(call, 'rec_helper_overlay_add(out,env,values[i])').replace(
                    'return 2;', 'return -1;') + '    return 0;\n}\n')
    destination.write_text('/* HOST ONLY: original saved environment loop, no setenv/exec. */\n' + prepared)
    return dict(original_helper_sha256=hashlib.sha256(raw).hexdigest(),
                original_environment_loop_sha256=hashlib.sha256(block.encode()).hexdigest(),
                adapted_loop_sha256=hashlib.sha256(prepared.encode()).hexdigest())
