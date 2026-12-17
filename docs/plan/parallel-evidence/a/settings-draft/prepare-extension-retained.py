"""Add bounded retained observations to the pinned inert cancellation owner."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-cancel.py': 'cf043c41dbbb2084d9cebff32d90090cb93a0851fac6663994029568f7fed6ea',
    'extension-cancel.inc': '55b188b130af35814e2ff6fb2a0d39bcbe353ffad2515ca60324e65cc5887bed',
    'recognition-extension-identity.inc': '1c0b03fa183198d62afc38adbdf95fe9b8b34473106377f8c5378dc2fb980bbf',
}


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review retained observation seam: '+old)
    return text.replace(old, new, 1)


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review output dependency drift (retained): '+name)
    keeper, destination = Path(keeper), Path(destination)
    parent = module('retained_cancel', 'prepare-extension-cancel.py')
    metadata = parent.prepare(keeper, wrapper, destination)
    audit = module('retained_audit', 'audit-writers.py')
    # Original keeper name validator and original identity selector/envelope;
    # no second handwritten status parser, no changes to their predicates.
    identity = (DRAFT/'recognition-extension-identity.inc').read_text()
    names = {'valid_name': audit.function(keeper.read_text(), 'valid_name'),
             **{n: audit.function(identity, n) for n in ('rxj_envelope', 'rxj_select')}}
    validator = '\n'.join(names.values())+'\n'
    for old, new in (('valid_name(', 'rko_name('), ('rxj_original_name(', 'rko_name('),
                     ('rxj_envelope(', 'rko_envelope('), ('rxj_select(', 'rko_select(')):
        validator = validator.replace(old, new)
    (destination/'retained-validator.generated.h').write_text(validator)
    source = (destination/'cancel-source.generated.h').read_text()
    source = replace(source, '#include "extension-cancel.inc"',
                     '#include "extension-cancel.inc"\n#include "extension-retained.inc"')
    (destination/'retained-source.generated.h').write_text(source)
    budget = (destination/'cancel-budget.generated.c').read_text()
    budget = replace(budget, '#include "cancel-source.generated.h"',
                     '#include "retained-source.generated.h"')
    # Refused begin/config must not wipe the retained owner's counters, clock
    # failure or budget configuration before rks_begin sees pending ownership.
    budget = replace(budget, 'int rxb_begin(void) {',
        'int rxb_begin(void) {\n'
        '    if(rkc.pending) {errno=EBUSY;return -1;}')
    budget = replace(budget, 'int rxb_config(int64_t ms,unsigned limit) {',
        'int rxb_config(int64_t ms,unsigned limit) {\n'
        '    if(rkc.pending) {errno=EBUSY;return -1;}')
    (destination/'retained-budget.generated.c').write_text(budget)
    peer = (destination/'source-peer.generated.c').read_text()
    peer = replace(peer, '            if(mode("missing"))jobs[0].used=0;',
        '            if(mode("missing"))jobs[0].used=0;\n'
        '            if(mode("duplicate")) {jobs[1]=jobs[0];\n'
        '                jobs[1].pipefd=jobs[1].execfd=jobs[1].logfd=-1;}\n'
        '            if(mode("zero-pid"))jobs[0].pid=0;\n'
        '            if(mode("zero-ticks"))jobs[0].ticks=0;')
    (destination/'source-peer.generated.c').write_text(peer)
    metadata['retained_observation'] = dict(
        original_dependencies_lf_sha256=PINS,
        original_validator_functions_lf_sha256={n: hashlib.sha256(t.encode()).hexdigest()
                                                for n, t in names.items()},
        validator_lf_sha256=hashlib.sha256(validator.encode()).hexdigest(),
        original_budget_only=True, absence_is_completion=False,
        persistent=False, retirement_api=False, fixture_only=True,
        generated_lf_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in destination.iterdir()
                             if p.is_file() and p.suffix in ('.h', '.c')})
    return metadata
