"""Compose the pinned original complete HTTP uninstall with rkm/rhn, TMP only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-web-mutation.py': '5cfddcaa3dd4f1266ae2a4d0f4839e57cdcb3d9183a2b3c69575cb49b154031d',
    'ctl-web-writer.inc': 'cb9a6af256c79b4f4d4f9cd36c93ba8107d61409a2940fb7ba5f7eddb3a6265b',
    'ctl-web-uninstall.inc': '8c5258a0fa42e2d5bf6bedaa8c6300058bf74bb48787b9b25b2412c2e00f4f0c',
    'recognition-uninstall.inc': 'e3cc04ac281ee67c2fad096452470570496f863557876cb44aa724b01c121219',
    'test-recognition-uninstall-binding-http.c': 'ecbf781c39209cd25a85adf258961f982e9846c8d7d15d29f938aa94054d1f11',
    'recognition-uninstall-binding-http.inc': '935b94a76e48d1871f07b2b1164d29a92a357fbb3879f5c687fbae61160b0a17',
    'ctl-web-uninstall-http.inc': '6286eac8c05f252c4a995386e41b53f064953f4ca974ba9f7ed95c7f0f41e96e',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('uninstall composition seam: '+old)
    return text.replace(old, new, 1)


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('uninstall dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('uninstall_mutation',
        DRAFT/'prepare-extension-web-mutation.py')
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result = module.prepare(destination)
    source = (destination/'web-mutation.generated.h').read_text()
    # Reuse only the pinned ORIGINAL codecs/blob reader/namespace observer.
    # Uninstall owns its existing writer; the upload rkw owner is not imported.
    source = source[:source.index('/* T21/T24 HOST FIXTURE ONLY.')]
    source = once(source, 'static int rkw_dependencies_current(void);',
        'static int rkn_dependencies_current(void);')
    source = once(source, 'static int rkw_current(void);\nstatic int rkw_mutate(void *,void *);\n', '')
    source = once(source, '#define rhm_view_current rkw_dependencies_current',
        '#define rhm_view_current rkn_dependencies_current')
    # The original conditional binding extractor already supplies this exact
    # catalog blob reader. Retain ONE definition and its original keeper stub.
    start = source.index('struct wc_blob {')
    end = source.index('typedef int (*rhf_owner_check)')
    source = source[:start]+source[end:]
    web = (DRAFT/'ctl-web-writer.inc').read_text()
    web = once(web, 'static int web_writer_current(void) {',
        'static int web_writer_current(void) {\n    if(rkn_current()) return -1;')
    uninstall = (DRAFT/'ctl-web-uninstall.inc').read_text()
    uninstall = once(uninstall, 'static int uninstall_checkpoint(void) {',
        'static int uninstall_checkpoint(void) {\n    if(rkn_checkpoint()) return -1;')
    uninstall = once(uninstall, 'static int uninstall_scoped(void *scope,void *ctx) {',
        'static int rkn_original_scoped(void *scope,void *ctx) {')
    uninstall = once(uninstall, 'ctl_writer_run(uninstall_scoped,uninstall_active,',
        'ctl_writer_run(rkn_scoped,uninstall_active,')
    uninstall = once(uninstall, '    uninstall_active=&c;',
        '    uninstall_active=&c;\n    if(rkn_begin(&c)) {rkn_end();uninstall_active=NULL;'
        'app_http_error(response_fd,503,"extension responsibility unavailable");goto done;}')
    uninstall = once(uninstall, '    uninstall_active=NULL;',
        '    rkn_end();uninstall_active=NULL;')
    recognition = once((DRAFT/'recognition-uninstall.inc').read_text(),
        'int rc=unlinkat(dir,name,flags);', 'int rc=rkn_forget_unlink(dir,name,flags);')
    text = wrapper.read_text()
    text = once(text, '#include "ctl-web-writer.inc"',
        'static int rkn_current(void);\n#include "extension-uninstall-web.generated.h"')
    text = once(text, '#include "ub-original.generated.h"',
        '#include "ub-original.generated.h"\n#include "extension-uninstall-codecs.generated.h"')
    text = once(text, '#include "ctl-web-uninstall.inc"',
        'struct web_uninstall_call;\nstatic int rkn_checkpoint(void);\n'
        'static int rkn_scoped(void *,void *);\nstatic int rkn_begin(struct web_uninstall_call *);\n'
        'static void rkn_end(void);\n#include "extension-uninstall-owner.generated.h"')
    text = once(text, '#include "recognition-uninstall.inc"',
        'static int rkn_forget_unlink(int,const char *,int);\n'
        '#include "extension-uninstall-recognition.generated.h"')
    text = once(text, '#include "test-recognition-uninstall-binding-http.c"',
        '#include "extension-uninstall.inc"\n#include "extension-uninstall-driver.generated.h"')
    outputs = {'extension-uninstall-codecs.generated.h': source,
        'extension-uninstall-web.generated.h': web,
        'extension-uninstall-owner.generated.h': uninstall,
        'extension-uninstall-recognition.generated.h': recognition,
        'extension-uninstall-wrapper.generated.c': text}
    if any((destination/name).exists() for name in outputs):
        raise ValueError('refuse existing uninstall generated output')
    for name, content in outputs.items():
        (destination/name).write_text(content)
    result['generated_sha256'].update({n:hashlib.sha256((destination/n).read_bytes()).hexdigest()
        for n in outputs})
    result['dependencies'] = {**result['dependencies'], **PINS}
    result['flags'] += ['-DLX06_EXTENSION_UNINSTALL_FIXTURE']
    result['wrapper'] = str(destination/'extension-uninstall-wrapper.generated.c')
    return result
