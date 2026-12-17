"""Opt-in full target parsing inside the ORIGINAL private editor composition.

Keep the complete directory audit, original store/writer, all public buffer
sizes and exported signatures. A large public target remains unsupported.
No product source is overwritten. Use only after the prior audit preparer.
"""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
EXTENSION = DRAFT.parents[4]/'kws/lx06-installer/hooks/webd/app-extension.h'
EXTENSION_PIN = 'ff7b18f2d7e6716b24a9796914f6da4c8701f8f6d4ddd022eeeac52ecd1b59f0'
PINS = {
    'ctl-owner.inc': '3a0ea40fae76a070daaa67d4baf53d0007ecc531f51b59edebaff64760871162',
    'recognition-owner.inc': 'cb2c9181deb81389cd775974674beb2f9147a5e1d57eecbdefcbc5540a358499',
    'prepare-recognition-declaration-review.py': '02b73dfec0093d09c98e020c0d17a9672e62b80ac5fd79ca8e131a98e9920c67',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('original target source seam drift')
    return text.replace(old, new, 1)


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file() or wrapper.is_symlink()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('recognition target source dependency drift: '+name)
    raw = EXTENSION.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXTENSION_PIN:
        raise ValueError('recognition target extension reader dependency drift')
    source = raw.decode('utf-8')
    start, end = 'static int ext_read(', '/* Values deliberately use strings'
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError('original extension reader boundary drift')
    extension = source[source.index(start):source.index(end)]
    extension = once(extension,
        'static int ext_read(int fd,struct ext_schema*s) {\n'
        '    char head[16385]; ssize_t n=pread(fd,head,sizeof(head)-1,0); int active=0;\n'
        '    size_t used=0; if(n<=0)return 0; head[n]=0; s->json[0]=0;',
        'static int rts_ext_header(char *head,struct ext_schema*s) {\n'
        '    int active=0;size_t used=0;s->json[0]=0;')
    owner = (DRAFT/'ctl-owner.inc').read_text()
    owner = once(owner, 'static int ctl_owner_defaults(struct ctl_owner_edit *o) {',
                 '#include "recognition-target-source.inc"\n'
                 'static int ctl_owner_defaults(struct ctl_owner_edit *o) {')
    owner = once(owner, '    size_t n=o->revision->size; if(n>CFG_BYTES) n=CFG_BYTES;\n', '')
    owner = once(owner, 'int rc=cfg_parse(o->revision->bytes,n,&o->edit.defaults),ext=ext_read(fd,&schema);',
                 'size_t extent=0;\n'
                 '    int rc=rts_defaults(o->revision,&o->edit.defaults,&extent);\n'
                 '    int ext=rc?-1:rts_extensions(o->revision->bytes,extent,&schema);')
    recognition = (DRAFT/'recognition-owner.inc').read_text()
    recognition = once(recognition, 'int rc=-1;size_t n=revision->size>CFG_BYTES?CFG_BYTES:revision->size;',
                       'int rc=-1;')
    recognition = once(recognition, 'cfg_parse(revision->bytes,n,defaults)',
                       'rts_defaults(revision,defaults,NULL)')
    text = wrapper.read_text()
    for old, new in [('ctl-owner.inc', 'target-source-owner.generated.h'),
                     ('recognition-owner.inc', 'target-source-recognition.generated.h')]:
        text = once(text, '#include "'+old+'"', '#include "'+new+'"')
    # The prior full directory reviewer and its original current check remain.
    if text.count('#include "recognition-declaration-review.inc"') != 1:
        raise ValueError('complete declaration review required')
    outputs = {'target-source-extension.generated.h': extension,
               'target-source-owner.generated.h': owner,
               'target-source-recognition.generated.h': recognition,
               'target-source-wrapper.generated.c': text}
    if any((destination/name).exists() or (destination/name).is_symlink() for name in outputs):
        raise ValueError('refuse existing target source output')
    for name, content in outputs.items():
        with (destination/name).open('x', encoding='utf-8', newline='\n') as output:
            output.write(content)
    return dict(dependencies=PINS, extension_dependency={str(EXTENSION.relative_to(DRAFT.parents[4])): EXTENSION_PIN},
                fixture_only=True, integrated=False,
                generated_sha256={name: hashlib.sha256((destination/name).read_bytes()).hexdigest()
                                  for name in outputs},
                flags=['-DLX06_RECOGNITION_TARGET_SOURCE_FIXTURE'],
                wrapper=str(destination/'target-source-wrapper.generated.c'))
