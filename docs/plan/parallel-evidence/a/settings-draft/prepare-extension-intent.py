"""Add a pre-START durable intent seam to the pinned offline phase owner."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-observation.py': 'd97cbea6cd159df05d632bdd62afd35a48849d4b32d71a4a10c0f43c2f76f22b',
    'extension-cancel.inc': '55b188b130af35814e2ff6fb2a0d39bcbe353ffad2515ca60324e65cc5887bed',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review intent seam: '+old)
    return text.replace(old, new, 1)


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review output dependency drift (intent): '+name)
    parent = module('intent_observation', 'prepare-extension-observation.py')
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    cancel = (DRAFT/'extension-cancel.inc').read_text()
    cancel = parent.replace(cancel, 'int rkc_starting(const struct lk_request *q) {',
        'static int rkd_before_start(void);\nstatic int rkd_without_responsibility(void);\n'
        'int rkc_starting(const struct lk_request *q) {')
    cancel = parent.replace(cancel, '    if(!rkc.enabled) return 0;\n    if(rkc.pending',
        '    if(!rkc.enabled) return rkd_without_responsibility();\n    if(rkc.pending')
    cancel = parent.replace(cancel, '    rkc.outcome=2;return 0;',
                            '    rkc.outcome=2;return rkd_before_start();')
    (destination/'intent-cancel.generated.h').write_text(cancel+'\n#include "extension-intent.inc"\n')
    source = destination/'retained-source.generated.h'
    source.write_text(parent.replace(source.read_text(), '#include "extension-cancel.inc"',
                                     '#include "intent-cancel.generated.h"'))
    # The observer cannot reenter phase business operations while the writer
    # holds its borrowed snapshot. Revalidate original sources before START.
    running = destination/'cancel-running.generated.h'
    running.write_text(parent.replace(running.read_text(),
        '    if(rkc_starting(&w->submitted)) goto done;',
        '    w->checking=1;\n    int intent=rkc_starting(&w->submitted);\n'
        '    w->checking=0;\n'
        '    if(intent||rxr_source(w)||rxr_original_scopes()) goto done;'))
    metadata['intent_gate'] = dict(original_dependencies_lf_sha256=PINS,
        fixture_only=True, writer='trusted owner callback seam, no disk implementation',
        same_phase_and_absolute_budget=True, rejected_or_uncertain_zero_start=True,
        no_automatic_retry=True, retirement_api=False, recovery_api=False,
        generated_lf_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in destination.iterdir()
                             if p.is_file() and p.suffix in ('.h', '.c')})
    return metadata
