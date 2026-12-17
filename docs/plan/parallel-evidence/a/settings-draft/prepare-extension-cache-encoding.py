"""Original complete cache encoding inside the retained catalogue borrow."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-catalog-preview.py': '5e9182802f9c56bde1ba47b0578f8ca801a04cd17e876b566cbfa09bdb111970',
    'extension-catalog-preview.inc': '133c3f697c7b04f4ce00886308e313e9be32eba784533caebc3508a7e7bd3f74',
    'test-extension-catalog-preview.c': '5c67cfb584359492b0892b52ec53cc05bb639e54009f3801c17d8d542cbc4250',
    'audit-writers.py': '0cebbf28459a13da77a219edd1459323b9a7805f080788d750815e763dc3cb7a',
}
OPTIONS_PIN = '7055d786ecdc78656d868c46c986e75d8c69f8dd83452ca17b3501c4fbadc080'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review cache encoding seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('cache encoding dependency drift: '+name)
    options = Path(keeper).parent.parent/'webd/app-extension-options.h'
    raw = options.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != OPTIONS_PIN:
        raise ValueError('review original catalogue functions source drift: original cache encoder source drift')
    metadata = load('cache_encoding_parent', DRAFT/'prepare-extension-catalog-preview.py').prepare(
        keeper, wrapper, destination)
    destination = Path(destination)
    audit = load('cache_encoding_extract', DRAFT/'audit-writers.py')
    functions = {n: audit.function(raw.decode(), n) for n in ('ext_cache_write_bytes', 'ext_cache_commit')}
    aliases = dict(ext_cache_write_bytes='rlb_original_write', ext_cache_commit='rlb_original_commit',
        openat='rlb_open', unlinkat='rlb_unlink', write='rlbt_write', close='rlbt_close', renameat='rlbt_rename')
    generated = ('/* HOST ONLY. Exact original encoder; all file calls are memory-only. */\n'
        '#ifndef LX06_EXTENSION_CACHE_ENCODING_FIXTURE\n#error "cache encoder is fixture-only"\n#endif\n'+
        ''.join('#define '+k+' '+v+'\n' for k, v in aliases.items())+
        '\n'.join(functions.values())+'\n'+''.join('#undef '+k+'\n' for k in aliases))
    (destination/'cache-encoding-original.generated.h').write_text(generated)
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), '#include "test-extension-catalog-preview.c"',
        '#include "cache-encoding-preview-test.generated.c"\n#include "test-extension-cache-encoding.c"')
    path.write_text(source)
    candidate = replace((DRAFT/'extension-catalog-preview.inc').read_text(),
        '    int checking,failed;', '    int checking,failed,encoding_attempted;')
    (destination/'cache-encoding-catalog.generated.inc').write_text(candidate)
    native = replace((DRAFT/'test-extension-catalog-preview.c').read_text(),
        '#include "extension-catalog-preview.inc"', '#include "cache-encoding-catalog.generated.inc"')
    native = ('struct rec_extension_catalog_preview;\n'
        'void rlb_native_observe(const struct rec_extension_catalog_preview *);\n'+native)
    native = replace(native, '    puts("catalog_preview_cycles=1',
        '    rlb_native_observe(v);\n    puts("catalog_preview_cycles=1')
    (destination/'cache-encoding-preview-test.generated.c').write_text(native)
    metadata['cache_encoding'] = dict(raw_pins=PINS, original_options_lf_sha256=OPTIONS_PIN,
        original_functions_lf_sha256={k: hashlib.sha256(v.encode()).hexdigest() for k, v in functions.items()},
        generated_lf_sha256=hashlib.sha256(generated.encode()).hexdigest(),
        same_catalog_borrow=True, memory_only_encoder=True, original_serializer=True,
        cache_published=False, terminal_authority=False, integrated=False)
    return metadata
