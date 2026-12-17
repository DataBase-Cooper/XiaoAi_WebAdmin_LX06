"""Layer pinned request-long wake sources over the original uninstall chain."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-uninstall-metadata.py': '4519e59ee17a07bdde2fd84231fe2adba967fa0dea0e05edad5bd31070b7f784',
    'extension-uninstall-metadata.inc': '46abdbad27fcab0157019377f45ecb5bf8558d72362b03e64868f5194462da6a',
}


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('uninstall wake dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('uninstall_wake_prior',
        DRAFT/'prepare-extension-uninstall.py')
    prior = importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    once = prior.once
    owner = (destination/'extension-uninstall-metadata-owner.generated.h').read_text()
    owner = once(owner, 'struct rkt_work;', 'struct rku_work;\nstruct rkt_work;')
    owner = once(owner, '    struct rkt_work *metadata;',
        '    struct rkt_work *metadata;\n    struct rku_work *wake;')
    owner = once(owner, 'static struct rkn_work *rkn_active;',
        'static struct rkn_work *rkn_active;\nstatic int rku_begin(struct rkn_work *);\n'
        'static int rku_current(struct rkn_work *);\nstatic void rku_release(struct rkn_work *);')
    owner = once(owner, '||rkt_current(w)?-1:0;', '||rkt_current(w)||rku_current(w)?-1:0;')
    owner = once(owner, 'if(rkt_begin(w)||rks_begin(w))', 'if(rku_begin(w)||rkt_begin(w)||rks_begin(w))')
    owner = once(owner, '    rkt_release(w);', '    rku_release(w);\n    rkt_release(w);')
    owner += '\n#include "extension-uninstall-wake.inc"\n'
    scripts = (destination/'extension-uninstall-metadata-scripts.generated.h').read_text()
    scripts = once(scripts, '||rkt_current(w))', '||rkt_current(w)||rku_current(w))')
    owner = once(owner, '#include "extension-uninstall-metadata-scripts.generated.h"',
        '#include "extension-uninstall-wake-scripts.generated.h"')
    binding = (destination/'extension-uninstall-scripts-binding.generated.h').read_text()
    binding = once(binding, '    return rc;\n}\nstatic int rec_uninstall_binding_finalize',
        '    if(!rc) rku_binding_renamed(b->temp_fd);\n    return rc;\n}\n'
        'static int rec_uninstall_binding_finalize')
    binding = 'static void rku_binding_renamed(int);\n'+binding
    recognition = (destination/'extension-uninstall-scripts-recognition.generated.h').read_text()
    recognition = once(recognition, '#include "extension-uninstall-scripts-binding.generated.h"',
        '#include "extension-uninstall-wake-binding.generated.h"')
    text = wrapper.read_text()
    for old,new in [('extension-uninstall-metadata-owner.generated.h','extension-uninstall-wake-owner.generated.h'),
                    ('extension-uninstall-scripts-recognition.generated.h','extension-uninstall-wake-recognition.generated.h')]:
        text = once(text, '#include "'+old+'"', '#include "'+new+'"')
    outputs = {'extension-uninstall-wake-owner.generated.h':owner,
        'extension-uninstall-wake-scripts.generated.h':scripts,
        'extension-uninstall-wake-binding.generated.h':binding,
        'extension-uninstall-wake-recognition.generated.h':recognition,
        'extension-uninstall-wake-wrapper.generated.c':text}
    if any((destination/n).exists() for n in outputs):
        raise ValueError('refuse existing wake generated output')
    for name,content in outputs.items():
        (destination/name).write_text(content)
    return dict(dependencies=PINS,
        generated_sha256={n:hashlib.sha256((destination/n).read_bytes()).hexdigest() for n in outputs},
        flags=['-DLX06_EXTENSION_UNINSTALL_WAKE_FIXTURE'],
        wrapper=str(destination/'extension-uninstall-wake-wrapper.generated.c'))
