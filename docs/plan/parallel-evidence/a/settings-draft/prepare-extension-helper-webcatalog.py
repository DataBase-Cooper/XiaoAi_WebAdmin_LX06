"""Borrow the existing web88 catalog reader under the original helper lock."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-helper-directory.py': '7c4a876f2e84617669fb053f0267a79b6b318ae08c3ae02afc2f2dcaf930f4cd',
    'extension-helper-directory.inc': 'f3e3a4565650096eb3aefc698bc204a152ee19bdfcdfe27564bf4083d6d16df9',
    'test-extension-helper-directory.c': '1e20743d9b1417cdc85900d54a7a693242fb88d84a49c9da4ea9e619a8a364bd',
    'ctl-web-writer.inc': 'cb9a6af256c79b4f4d4f9cd36c93ba8107d61409a2940fb7ba5f7eddb3a6265b',
    'ctl-web-declaration-catalog.inc': 'bbccce3356f76ff7bbcc77d125ad80e509b05361d254e41b7aeb4af50fa8ae6a',
}


def prepare(helper, destination):
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() != pin:
            raise ValueError('helper webcatalog dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('webcatalog_directory', DRAFT/'prepare-extension-helper-directory.py')
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    web = DRAFT.parents[4]/'kws/lx06-installer/hooks/webd/webd.c'
    raw = web.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != module.WEB_SHA:
        raise ValueError('original web reader drift')
    writer = (DRAFT/'ctl-web-writer.inc').read_text()
    catalog = (DRAFT/'ctl-web-declaration-catalog.inc').read_text()
    # Extract the SAME readonly reader and owner shape. No upload writer,
    # metadata writer, record parser, declaration validator or lock acquisition.
    shape = writer[writer.index('typedef int (*web_writer_review)'):writer.index('#ifdef LX06_WEB_REVIEW_BUNDLE_FIXTURE')]
    core = catalog[:catalog.index('static void web_catalog_renamed(')]
    # begin is externally visible in the original, unlike the static readers.
    begin = catalog[catalog.index('int web_catalog_begin('):catalog.index('int web_catalog_visit(')]
    seam = '    c=calloc(1,sizeof(*c));if(!c) goto bad;'
    if begin.count(seam) != 1:
        raise ValueError('catalog accounting seam')
    begin = begin.replace(seam, seam+'\n    c->used=o->length; /* already retained target copies, same total budget */')
    def block(name):
        text=raw.decode()
        start=re.search(r'(?m)^static (?:int|long) '+name+r'\(',text)
        end=re.search(r'(?m)^}\s*$',text[start.start():]) if start else None
        if not start or not end:
            raise ValueError('original metadata reader seam: '+name)
        return text[start.start():start.start()+end.end()]
    readers = '\n'.join(block(n) for n in ('app_name_safe','appmeta_read_all','appmeta_count','appmeta_get'))
    seam = 'app_trusted_dir("/data/lx06", 0755, 0)'
    if readers.count(seam) != 1:
        raise ValueError('metadata read directory seam')
    readers = readers.replace(seam, 'rhm_meta_dir()')
    core = shape+'\n'+readers+'\n'+core+'\n'+begin
    driver = (DRAFT/'test-extension-helper-directory.c').read_text()
    seam = 'int main(int argc,char **argv) {'
    if driver.count(seam) != 1:
        raise ValueError('directory driver seam')
    driver = driver.replace(seam, 'static int rhm_inherited_driver(int argc,char **argv) {', 1)
    driver = '#define __wrap_fsync rhm_previous_fsync\n'+driver+'\n#undef __wrap_fsync\n'
    result = module.prepare(helper, destination)
    paths = [Path(destination)/'webcatalog-core.generated.h', Path(destination)/'webcatalog-inherited-driver.generated.h']
    for path, body in zip(paths, (core, driver)):
        path.write_text(body)
    result['flags'] += ['-DLX06_EXTENSION_HELPER_WEBCATALOG_FIXTURE',
                        '-DLX06_WEB_DECLARATION_CATALOG_FIXTURE','-DLX06_WEB_DECLARATION_REVIEW_FIXTURE']
    result['webcatalog_dependencies'] = PINS
    result['generated_sha256'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return result
