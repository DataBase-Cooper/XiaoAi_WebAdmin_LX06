"""Layer exact metadata sources onto the pinned request-long script fixture."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-extension-uninstall-scripts.py': 'd25c30c3bc8469a32d1d499270ce4b7e28150ea04a37c9730c17ae2ded10d3b7',
    'extension-uninstall-scripts.inc': '843c05de07508735fa05b6d7e8656e799fcecb15ad73c8400008395df9b652d0',
    'extract-web-writers.py': '01e9b40a28c5a6bff30232dd536c1e17a87929bc7e5053824863109422402212',
}


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('uninstall metadata dependency drift: '+name)
    spec = importlib.util.spec_from_file_location('uninstall_metadata_prior',
        DRAFT/'prepare-extension-uninstall.py')
    prior = importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    once = prior.once
    owner = (destination/'extension-uninstall-scripts-owner.generated.h').read_text()
    owner = once(owner, 'struct rks_work;', 'struct rkt_work;\nstruct rks_work;')
    owner = once(owner, '    struct rks_work *scripts;',
        '    struct rks_work *scripts;\n    struct rkt_work *metadata;')
    owner = once(owner, 'static struct rkn_work *rkn_active;',
        'static struct rkn_work *rkn_active;\nstatic int rkt_begin(struct rkn_work *);\n'
        'static int rkt_current(struct rkn_work *);\nstatic void rkt_release(struct rkn_work *);')
    owner = once(owner, '||rks_current(w)?-1:0;', '||rks_current(w)||rkt_current(w)?-1:0;')
    owner = once(owner, 'if(rks_begin(w))', 'if(rkt_begin(w)||rks_begin(w))')
    owner = once(owner, '    rks_release(w);', '    rkt_release(w);\n    rks_release(w);')
    scripts = (DRAFT/'extension-uninstall-scripts.inc').read_text()
    scripts = once(scripts, 'w->call!=uninstall_active||rks_current(w))',
        'w->call!=uninstall_active||rks_current(w)||rkt_current(w))')
    owner = once(owner, '#include "extension-uninstall-scripts.inc"',
        '#include "extension-uninstall-metadata-scripts.generated.h"\n'
        '#include "extension-uninstall-metadata.inc"')
    writers = (destination/'web-writers.generated.h').read_text()
    writers = once(writers, 'static int appmeta_write(const char *data, size_t n) {',
        'static int rkt_original_write(const char *data, size_t n) {')
    writers = once(writers, 'static int appmeta_append(const char *name) {',
        'static int rkt_write(const char *,size_t);\n'
        'static int appmeta_write(const char *data,size_t n) {return rkt_write(data,n);}\n'
        'static int appmeta_append(const char *name) {')
    # Only the original app_atomic used by original metadata RMW is adapted.
    start = writers.index('static int uninstall_observed_app_atomic(')
    end = writers.index('\nstatic int app_atomic(', start)
    body = writers[start:end]
    body = once(body, '  if (fd < 0) return -1;',
        '  if (fd < 0) return -1;\n  if(rkt_opened(fd,dir,name,tmp)) goto fail;')
    body = once(body, 'unlinkat(dir, tmp, 0)', 'rkt_temp_unlink(dir, tmp, 0)')
    writers = writers[:start]+body+writers[end:]
    writers = ('static int rkt_opened(int,int,const char *,const char *);\n'
        'static int rkt_temp_unlink(int,const char *,int);\n'+writers)
    web = (destination/'extension-uninstall-scripts-web.generated.h').read_text()
    web = once(web, '    int rc=renameat(a,from,b,to);', '    int rc=rkt_rename(a,from,b,to);')
    web = 'static int rkt_rename(int,const char *,int,const char *);\n'+web
    text = wrapper.read_text()
    for old, new in [('web-writers.generated.h','extension-uninstall-metadata-writers.generated.h'),
                     ('extension-uninstall-scripts-owner.generated.h','extension-uninstall-metadata-owner.generated.h'),
                     ('extension-uninstall-scripts-web.generated.h','extension-uninstall-metadata-web.generated.h')]:
        text = once(text, '#include "'+old+'"', '#include "'+new+'"')
    outputs = {'extension-uninstall-metadata-owner.generated.h': owner,
        'extension-uninstall-metadata-scripts.generated.h': scripts,
        'extension-uninstall-metadata-writers.generated.h': writers,
        'extension-uninstall-metadata-web.generated.h': web,
        'extension-uninstall-metadata-wrapper.generated.c': text}
    if any((destination/n).exists() for n in outputs):
        raise ValueError('refuse existing metadata generated output')
    for name, content in outputs.items():
        (destination/name).write_text(content)
    return dict(dependencies=PINS,
        generated_sha256={n:hashlib.sha256((destination/n).read_bytes()).hexdigest() for n in outputs},
        flags=['-DLX06_EXTENSION_UNINSTALL_METADATA_FIXTURE'],
        wrapper=str(destination/'extension-uninstall-metadata-wrapper.generated.c'))
