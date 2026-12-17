"""Private UID cache staging over the original whole-owner budget fixture."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
OPTIONS_PIN = '7055d786ecdc78656d868c46c986e75d8c69f8dd83452ca17b3501c4fbadc080'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(keeper, wrapper, destination):
    destination = Path(destination)
    api = Path(keeper).parent.parent/'webd/app-extension-options.h'
    raw = api.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != OPTIONS_PIN:
        raise ValueError('review original cache handoff source drift')
    prior = load('cache_budget', DRAFT/'prepare-extension-budget.py')
    metadata = prior.prepare(keeper, wrapper, destination)
    audit = load('cache_audit', DRAFT/'audit-writers.py')
    functions = {n: audit.function(raw.decode(), n) for n in
                 ('ext_cache_write_bytes', 'ext_cache_commit', 'ext_cache_handoff')}
    aliases = dict(ext_cache_write_bytes='rxc_original_bytes', ext_cache_commit='rxc_original_commit',
                   ext_cache_handoff='rxc_original_handoff', openat='rxc_open', unlinkat='rxc_unlink',
                   renameat='rxc_rename', close='rxc_close', fchown='rxc_chown', write='rxc_write',
                   EXT_OPTIONS_STAT='struct stat', EXT_OPTIONS_FSTAT='fstat')
    # The original header undefines its stat aliases after use. Do not assume
    # any production macro survives the helper TU's inclusion sequence.
    generated = ('/* HOST ONLY. Original cache functions, scoped syscall aliases. */\n'
                 '#ifndef LX06_RECOGNITION_EXTENSION_CACHE_FIXTURE\n'
                 '#error "extension cache source is fixture-only"\n#endif\n'+
                 ''.join('#ifdef '+k+'\n#undef '+k+'\n#endif\n#define '+k+' '+v+'\n'
                         for k, v in aliases.items())+
                 '\n'.join(functions.values())+'\n'+
                 ''.join('#undef '+k+'\n' for k in aliases))
    (destination/'extension-cache.generated.h').write_text(generated)
    seam = (DRAFT/'recognition-extension-cache.inc').read_text()
    replacements = {
        'write(fd,bytes,n)': 'rxct_write(fd,bytes,n)',
        'renameat(from,name,to,dest)': 'rxct_rename(from,name,to,dest)',
        'fchown(fd,uid,gid)': 'rxct_chown(fd,uid,gid)',
    }
    for old, new in replacements.items():
        if seam.count(old) != 1:
            raise ValueError('review scoped syscall seam: '+old)
        seam = seam.replace(old, new)
    (destination/'cache-scope.generated.h').write_text(seam)
    combined = destination/'exchange-wrapper.generated.c'
    text = combined.read_text()
    marker = '#include "test-recognition-extension-exchange.c"'
    if text.count(marker) != 1:
        raise ValueError('review cache composition boundary')
    text = text.replace(marker, '#include "test-extension-cache.c"\n#include "cache-exchange.generated.c"')
    combined.write_text(text)
    native = (DRAFT/'test-recognition-extension-exchange.c').read_text()
    old = '    return rxx_mode==3?-9:0;'
    if native.count(old) != 1:
        raise ValueError('review native stage observation')
    native = native.replace(old,
        '    rxct_native_stage(v);\n'+old)
    old = '    int rc=rex_fixture('
    if native.count(old) != 1:
        raise ValueError('review native budget entry')
    native = native.replace(old, '    assert(!rxb_config(2000,512)); /* explicit staging test input */\n'+old)
    (destination/'cache-exchange.generated.c').write_text(native)
    metadata['uid_cache_staging'] = dict(
        options_source_lf_sha256=OPTIONS_PIN,
        original_functions_lf_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in functions.items()},
        generated_lf_sha256=hashlib.sha256(generated.encode()).hexdigest(),
        syscall_seam_lf_sha256=hashlib.sha256(seam.encode()).hexdigest(),
        source_cache_replaced=False, input_published=False, actual_file_uid_changes=True,
        actual_job_uid_change=False)
    return metadata
