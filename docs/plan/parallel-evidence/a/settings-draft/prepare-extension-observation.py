"""Extend the pinned retained sampler to the existing live phase, private TMP."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-retained.py': '3210042d72a6734bda6e7871bc947a968403a7b7558c479b020e20fdc030ab8f',
    'extension-retained.inc': '12dbc200a60baca3e6d22e4b8b78b16122808a754c2843cb4f03c9b78fa3c20a',
    'recognition-extension-running.inc': '46955ef59a9e563ac420d0bab2dbec7fd84df7887623dfdf63cb3f86065ff372',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review natural observation seam: '+old)
    return text.replace(old, new, 1)


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review output dependency drift (natural observation): '+name)
    parent = module('natural_retained', 'prepare-extension-retained.py')
    metadata = parent.prepare(keeper, wrapper, destination)
    destination = Path(destination)
    sampler = (DRAFT/'extension-retained.inc').read_text()
    sampler = replace(sampler, 'int rko_observe(void) {', 'static int rko_sample(int cancelled) {')
    sampler = replace(sampler, '    if(!rkc.attempted) {errno=EACCES;return -1;}',
        '    if(!!rkc.attempted!=cancelled) {errno=EACCES;return -1;}')
    sampler += '''
int rko_observe(void) {return rko_sample(1);}
int rko_source_failed(int error) {return rko_fail(error);}
int rko_running_sample(const struct lk_request *q,const struct lk_job_info *job) {
    if(!q||!job||!rkc.enabled||!rkc.pending||!rkc.has_job||rkc.attempted||
       memcmp(q,&rkc.start,sizeof(*q))||memcmp(job,&rkc.job,sizeof(*job))) {
        errno=EACCES;return -1;
    }
    return rko_sample(0);
}
'''
    (destination/'observation-sample.generated.h').write_text(sampler)
    source = destination/'retained-source.generated.h'
    source.write_text(replace(source.read_text(), '#include "extension-retained.inc"',
                              '#include "observation-sample.generated.h"'))
    running = destination/'cancel-running.generated.h'
    # Natural closure must not become a stop attempt. Keep the old cancellation
    # accounting for other failures (including a current() budget failure).
    candidate = replace(running.read_text(), 'int checking,borrowing;',
                        'int checking,borrowing,natural_closed;')
    candidate = replace(candidate,
        'if(!w||!w->borrowing||w->checking) {errno=EACCES;return -1;}',
        'if(!w||!w->borrowing||w->checking||w->natural_closed) {errno=EACCES;return -1;}')
    running.write_text(candidate+'\n#include "extension-observation.inc"\n')
    metadata['natural_observation'] = dict(
        original_dependencies_lf_sha256=PINS, original_sampler_reused=True,
        same_phase_and_absolute_budget=True, absence_closes_business=True,
        absence_is_completion=False, persistent=False, retirement_api=False,
        fixture_only=True,
        generated_lf_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in destination.iterdir()
                             if p.is_file() and p.suffix in ('.h', '.c')})
    return metadata
