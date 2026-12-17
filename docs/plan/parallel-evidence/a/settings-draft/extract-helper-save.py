"""Extract only the pinned original helper's request/value validation, no writer."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('save_audit', DRAFT / 'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def extract(source, destination):
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    raw = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != audit.PINS['runtime/model-adapter/script-settings.c']:
        raise ValueError('review helper drift before save extraction')
    text = raw.decode()
    start = text.index('static int save(int dir,const char*name) {\n')
    end_marker = '    used=0;if(object(0))return -1;\n'
    end = text.index(end_marker, start) + len(end_marker)
    block = text[start:end]
    signature = 'static int save(int dir,const char*name) {\n'
    input_line = '    char raw[EXT_CAP+2],action[33];size_t n=fread(raw,1,sizeof(raw)-1,stdin);raw[n]=0;\n'
    if block.count(signature) != 1 or block.count(input_line) != 1:
        raise ValueError('review original helper save boundary')
    prepared = block.replace(signature,
        'static int rh_original_values(const char *raw,size_t n) {\n').replace(
        input_line, '    char action[33];\n') + '    return 0;\n}\n'
    destination.write_text('/* HOST ONLY: original save validation, writer excluded. */\n' + prepared)
    return dict(original_helper_sha256=hashlib.sha256(raw).hexdigest(),
                original_save_validation_sha256=hashlib.sha256(block.encode()).hexdigest(),
                adapted_validation_sha256=hashlib.sha256(prepared.encode()).hexdigest())
