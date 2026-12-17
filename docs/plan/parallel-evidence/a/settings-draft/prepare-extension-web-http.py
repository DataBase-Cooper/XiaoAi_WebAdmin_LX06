"""Compose pinned original HTTP/catalog/wake review with the existing rkw owner."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-web-mutation.py': '5cfddcaa3dd4f1266ae2a4d0f4839e57cdcb3d9183a2b3c69575cb49b154031d',
    'extension-web-mutation.inc': '97ba601d5a8f982e9079b0b77fc745ac6ec91ce3616d3c731b685fb9d4eda7c9',
    'ctl-web-review-bundle.inc': '1e2ead282dde9fab6db3bac4149d5e0a9c68e7103bc92d0218a5fb9c20dd1ef1',
    'ctl-wake-review.inc': '1779623282a2dc6e0340b17ec3b1d19ca71c7287fdcf78767d55eb3c283a91c2',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('web HTTP composition seam: '+old)
    return text.replace(old, new, 1)


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('web HTTP dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('http_web_mutation',
        DRAFT/'prepare-extension-web-mutation.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Existing preparer checks its source pins and refuses existing output.
    result = module.prepare(destination)
    mutation = destination/'web-mutation.generated.h'
    # These codecs need only the original protocol structs/constants. Keep
    # the HTTP fixture's existing clock; do not import keeper client clocks.
    keeper = DRAFT.parents[4]/'kws/lx06-installer/hooks/robust/keeper_client.h'
    if hashlib.sha256(keeper.read_bytes()).hexdigest() != '5f16fdc52be3d7fd66364fb262dad6e525b939bcb7f2fe4051d4868f5510580c':
        raise ValueError('keeper protocol dependency drift')
    keeper_text = keeper.read_text()
    seam = 'static inline int64_t lk_now_ms(void) {'
    if keeper_text.count(seam) != 1:
        raise ValueError('review original keeper protocol seam')
    protocol = destination/'http-mutation-keeper.generated.h'
    if protocol.exists():
        raise ValueError('refuse existing keeper protocol output')
    protocol.write_text(keeper_text[:keeper_text.index(seam)]+'#endif\n')
    mutation_text = once(mutation.read_text(), '#include "keeper_client.h"',
        '#include "http-mutation-keeper.generated.h"\nstatic int rku_dependencies_current(void);')
    # Same original guard, no second transaction or lock. The whole HTTP
    # lease also participates in rka's own pre-rename guard checks.
    owner = destination/'http-mutation-owner.generated.h'
    if owner.exists():
        raise ValueError('refuse existing HTTP owner output')
    owner.write_text(once((DRAFT/'extension-web-mutation.inc').read_text(),
        'return !w||ctl_writer_current(w->scope)||',
        'return !w||rku_dependencies_current()||ctl_writer_current(w->scope)||'))
    mutation_text = once(mutation_text, '#include "extension-web-mutation.inc"',
        '#include "http-mutation-owner.generated.h"')
    result['generated_sha256'][owner.name] = hashlib.sha256(owner.read_bytes()).hexdigest()
    mutation.write_text(mutation_text)
    result['generated_sha256'][protocol.name] = hashlib.sha256(protocol.read_bytes()).hexdigest()
    result['generated_sha256'][mutation.name] = hashlib.sha256(mutation.read_bytes()).hexdigest()
    result['http_dependencies'] = PINS
    catalog = (DRAFT/'ctl-web-declaration-catalog.inc').read_text()
    # rkw materializes these EXACT original readers before the writer. Reuse
    # them in the later full catalog; retain every catalog check/visitor.
    start = catalog.index('static void wc_blob_release(')
    end = catalog.index('static int wc_add(')
    catalog = catalog[:start]+catalog[end:]
    catalog = once(catalog,
        'struct wc_blob { struct stat stat; size_t size; unsigned char *bytes; int present; };\n', '')
    text = wrapper.read_text()
    text = once(text, '#include "ctl-web-writer.inc"',
        '#include "web-mutation.generated.h"')
    text = once(text, '#include "ctl-web-declaration-catalog.inc"',
        '#include "http-mutation-catalog.generated.h"')
    text += '\n#include "extension-web-http.inc"\n'
    outputs = {destination/'http-mutation-catalog.generated.h': catalog,
               destination/'http-mutation-wrapper.generated.c': text}
    if any(p.exists() for p in outputs):
        raise ValueError('refuse existing HTTP generated output')
    for path, content in outputs.items():
        path.write_text(content)
    result['flags'] += ['-DLX06_EXTENSION_WEB_HTTP_FIXTURE']
    result['generated_sha256'].update({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in outputs})
    result['wrapper'] = str(destination/'http-mutation-wrapper.generated.c')
    return result
