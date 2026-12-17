"""Reviewable original-helper forget composition, private TMP output only."""
import hashlib
import importlib.util
from pathlib import Path
import stat

DRAFT = Path(__file__).resolve().parent
HELPER_SHA = '287e31ef2ce4166ea89e25745ba6264a1d1475a352f62c79efc66bac687ae425'
PINS = {
    'prepare-extension-reserved-owners.py': 'a274d6c058c5d240cfe765de07f06e24fd3092bf4052b80d4b8c13f4e539264b',
    'extension-mutation-gate.inc': 'e3394e03327eab9b0f29bf6fa13ed815568805c28f5627186b8f02ba5295897a',
    'extension-intent-store.inc': '70feb726a8beebc52afbd78e1ae74289a4d77fb45cac10c850c3ba5362c30b35',
    'extension-job-store.inc': '28f6d3bda3f7cdce3af52ead9cbe720d11917191b8ee5a9e6f267daa7a4b7322',
    'keeper-instance.inc': 'abf8eb1ff42cccb292c1a94f0af2d9e5cfa8421c73c4c522f8e7234614792d9f',
    'extension-intent.inc': 'f92c581e3160bf0a0ccff7a66254e1852e5306ed54bb4b9ecfecd00f77454566',
}


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review original forget seam: '+old)
    return source.replace(old, new, 1)


def prepare(helper, destination):
    helper, destination = Path(helper), Path(destination)
    # Validate every local seam/pin BEFORE delegating output creation.
    if (not helper.is_absolute() or helper.resolve() != helper or
            not helper.is_relative_to('/tmp')):
        raise ValueError('direct private TMP helper required')
    info = helper.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('private regular helper required')
    if hashlib.sha256(helper.read_bytes()).hexdigest() != HELPER_SHA:
        raise ValueError('review original patched helper drift')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('helper forget dependency drift: '+name)
    source = helper.read_text()
    pieces = []
    for filename, symbol in [('keeper-instance.inc', 'lk_instance'), ('extension-intent.inc', 'rkd_intent')]:
        text = (DRAFT/filename).read_text()
        start = text.index('struct '+symbol+' {')
        pieces.append(text[start:text.index('};', start)+2])
    includes = ['keeper_client.h', 'forget-types.generated.h', 'extension-intent-store.inc',
                'extension-job-store.inc', 'extension-mutation-gate.inc', 'extension-helper-forget.inc']
    source = replace(source, '#include "ctl-store.c"', '#include "ctl-store.c"\n'+
                     '\n'.join('#include "'+name+'"' for name in includes))
    original = '''    if(forgetting) {
        char file[80];snprintf(file,sizeof(file),"%s.json",name);
        if(dir>=0&&unlinkat(dir,file,0)&&errno!=ENOENT)goto bad;
        if(dir>=0)fsync(dir);
        if(lock>=0)close(lock);
        if(dir>=0)close(dir);
        return 0;
    }'''
    source = replace(source, original, '''    if(forgetting) {
        int result=rhf_forget(dir,lock,name);
        if(result<0)goto bad;
        if(lock>=0)close(lock);
        if(dir>=0)close(dir);
        return result?message("durability_uncertain",3):0;
    }''')
    spec = importlib.util.spec_from_file_location('forget_reserved_owners',
                                                 DRAFT/'prepare-extension-reserved-owners.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Existing materializer validates its own source/header pins and paths.
    result = module.prepare(helper, destination)
    generated = Path(result['helper'])
    reserved_include = '#include "'+(destination/'reserved-app-extension.generated.h').as_posix()+'"'
    source = replace(source, '#include "../../hooks/webd/app-extension.h"', reserved_include)
    types = destination/'forget-types.generated.h'
    types.write_text('\n'.join(pieces)+'\n')
    generated.write_text(source)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_FORGET_FIXTURE',
        '-DLX06_EXTENSION_INTENT_STORE_FIXTURE', '-DLX06_EXTENSION_JOB_STORE_FIXTURE',
        '-DLX06_EXTENSION_MUTATION_GATE_FIXTURE',
        '-I'+str(DRAFT.parents[4]/'kws/lx06-installer/hooks/robust')]
    result.update(dependencies=PINS, missing_owner_refuses=True, scope=['forget'])
    result['generated_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in [generated, types, destination/'app-extension.h',
                                           destination/'reserved-app-extension.generated.h']}
    return result
