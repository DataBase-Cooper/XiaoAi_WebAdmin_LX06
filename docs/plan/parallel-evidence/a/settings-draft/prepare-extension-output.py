"""Compose bounded state observations with the original same-job state grant."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-extension-state-access.inc': '39c9a08341465cb1419ff9f06cf282de90a19be41006a3423fe18f35412da481',
    'test-extension-state-access.c': '2e383351278cd73761accf06caa8958166e0a103a00dc2b2ac17b6b4ec4835bc',
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review output observation seam: '+old)
    return text.replace(old, new)


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, DRAFT/file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def prepare(keeper, wrapper, destination):
    for name, expected in PINS.items():
        if hashlib.sha256((DRAFT/name).read_text().encode()).hexdigest() != expected:
            raise ValueError('review original output dependency drift: '+name)
    metadata = module('output_access', 'prepare-extension-state-access.py').prepare(keeper, wrapper, destination)
    destination = Path(destination)
    metadata['output_decoder'] = module('output_extract', 'extract-extension-output.py').extract(
        Path(keeper).parent.parent/'webd/app-extension-api.h', destination/'extension-output-decoder.generated.h')
    path = destination/'state-access-scope.generated.h'
    path.write_text(replace(path.read_text(), '    int dir,held,owned,checking,failed;',
        '    int dir,held,owned,checking,failed;\n    int output_attempted;'))
    candidate = replace((DRAFT/'recognition-extension-output.inc').read_text(),
        'ctl_pread_exact(', 'rxot_read(')
    (destination/'output-scope.generated.h').write_text(candidate)
    driver = replace((DRAFT/'test-extension-state-access.c').read_text(),
        '#include "state-access-scope.generated.h"',
        '#include "state-access-scope.generated.h"\n#include "test-extension-output.c"')
    driver = replace(driver, '    puts("state_access_native=1 held_inode=1 same_uid=1 executor=0");return 0;',
        '    rxot_native_stage(v);\n'
        '    puts("state_access_native=1 held_inode=1 same_uid=1 executor=0");return 0;')
    (destination/'output-access-driver.generated.c').write_text(driver)
    path = destination/'access-directory-driver.generated.c'
    path.write_text(replace(path.read_text(), '#include "test-extension-state-access.c"',
        '#include "output-access-driver.generated.c"'))
    metadata['output'] = dict(original_source_lf_sha256=PINS, read_only=True,
        scope_lf_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
        actual_runner_output=False, actual_job_exit=False, product_changed=False)
    return metadata
