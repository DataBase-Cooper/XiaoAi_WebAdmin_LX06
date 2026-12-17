"""Compose original cache semantics with the same retained snapshot owner."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-state-snapshot.py': 'dfd2db1d5f0a3211b688f240e5f6ae5ade5a02ee896fe7af2dc8f25da0d89fc9',
    'extension-state-snapshot.inc': '8d4e9123346a03c4c2a170785df003740f5bff553f7c8e70ae7e196d4093fe02',
    'test-extension-state-snapshot.c': '13e1f5ccc60ad3460e681c9152a13b4eed009d34aef009f6b33fbc989134963b',
    'test-extension-output-namespace.c': '8df5e43d352d3748217d6311ac9136d30dc8a94fd52ed1b51e7b895307f49fdd',
}
OPTIONS_PIN = '7055d786ecdc78656d868c46c986e75d8c69f8dd83452ca17b3501c4fbadc080'


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review catalogue preview seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('catalogue preview dependency drift: '+name)
    options = Path(keeper).parent.parent/'webd/app-extension-options.h'
    if hashlib.sha256(options.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != OPTIONS_PIN:
        raise ValueError('review original catalogue functions source drift')
    spec = importlib.util.spec_from_file_location('catalog_preview_parent', DRAFT/'prepare-extension-state-snapshot.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    path = destination/'state-snapshot.generated.inc'
    path.write_text(replace(path.read_text(), '    int fd,checking,failed;',
        '    int fd,checking,failed,catalog_preview_attempted;'))
    path = destination/'exchange-wrapper.generated.c'
    source = replace(path.read_text(), 'void rkz_native_observe(const struct rec_extension_running *);',
        'void rla_native_observe(const struct rec_extension_state_snapshot *);\n'
        'void rkz_native_observe(const struct rec_extension_running *);')
    # The state-snapshot type is defined later; a file-scope declaration avoids
    # accidentally declaring a distinct prototype-scope tag.
    source = replace(source, 'void rla_native_observe(',
        'struct rec_extension_state_snapshot;\nvoid rla_native_observe(')
    source = replace(source, '#include "test-extension-state-snapshot.c"',
        '#include "catalog-preview-state-test.generated.c"\n#include "test-extension-catalog-preview.c"')
    source = replace(source, '#include "test-extension-output-namespace.c"',
        '#include "catalog-preview-output-test.generated.c"')
    path.write_text(source)
    writer = (DRAFT/'test-extension-output-namespace.c').read_text()
    writer = replace(writer, 'ext_save_state(p->dir,0,0,"{\\"message\\":\\"synthetic output\\"}")',
        'ext_save_state(p->dir,0,0,rla_native_event())')
    writer = ('#ifdef RKX_NATIVE\nstatic const char *rla_native_event(void) {\n'
        '#ifdef RKZ_NATIVE\n'
        '    return "{\\"message\\":\\"synthetic output\\",\\"options\\":{\\"model\\":[{\\"value\\":\\"candidate\\",\\"label\\":\\"Candidate\\"}]},\\"values\\":{\\"model\\":\\"candidate\\"}}";\n'
        '#else\n    return "{\\"message\\":\\"synthetic output\\"}";\n#endif\n}\n#endif\n'+writer)
    (destination/'catalog-preview-output-test.generated.c').write_text(writer)
    native = (DRAFT/'test-extension-state-snapshot.c').read_text()
    native = replace(native, '    puts("state_snapshot_cycles=1',
        '    rla_native_observe(v);\n    puts("state_snapshot_cycles=1')
    (destination/'catalog-preview-state-test.generated.c').write_text(native)
    metadata['catalog_preview'] = dict(raw_pins=PINS, original_options_lf_sha256=OPTIONS_PIN,
        original_functions=['ext_cache_merge', 'ext_public_schema', 'ext_cache_current', 'ext_value', 'ext_dynamic_allowed'],
        same_snapshot_borrow=True, single_event_only=True, parser_duplicated=False,
        cache_published=False, settings_written=False, terminal_authority=False, integrated=False)
    return metadata
