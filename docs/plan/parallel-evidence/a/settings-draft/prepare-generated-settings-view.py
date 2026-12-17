"""Reuse the original CTL public projection with a bounded, two-pass sink."""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PIN = '02baff6f1b9981bfaffd040765164dd432869af878ea04b3869a9832b391cda8'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review original public projection seam')
    return text.replace(old, new, 1)


def prepare(destination):
    destination = Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()):
        raise ValueError('existing direct private TMP directory required')
    raw = (DRAFT/'ctl-helper.inc').read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError('original public projection drift')
    source = raw.decode('utf-8')
    fragments = []
    for start, end in [('static int ctl_put(', 'static int ctl_find('),
                       ('static int ctl_public(', 'static int ctl_map_json(')]:
        if source.count(start) != 1 or source.count(end) != 1:
            raise ValueError('review original public projection boundary')
        fragments.append(source[source.index(start):source.index(end)])
    text = '\n'.join(fragments)
    text = once(text, 'char out[CFG_BYTES+1]) {', 'struct gsv_buf *b) {')
    text = once(text, '    struct ctl_buf b={out,0}; unsigned start,maximum;',
                '    unsigned start,maximum;')
    text = text.replace('struct ctl_buf', 'struct gsv_buf').replace('&b,', 'b,')
    for name in ('put', 'bytes', 'quote', 'number', 'public'):
        text = text.replace('ctl_'+name+'(', 'gsv_'+name+'(')
    text = ('#ifndef LX06_GENERATED_SETTINGS_VIEW_FIXTURE\n'
            '#error "generated settings view is host fixture only"\n#endif\n'+text)
    target = destination/'generated-settings-view.generated.h'
    if target.exists() or target.is_symlink():
        raise ValueError('refuse existing generated view output')
    with target.open('x', encoding='utf-8', newline='\n') as output:
        output.write(text)
    return dict(dependencies={'ctl-helper.inc': PIN},
                generated_sha256={target.name: hashlib.sha256(target.read_bytes()).hexdigest()},
                flags=['-DLX06_GENERATED_SETTINGS_VIEW_FIXTURE'])
