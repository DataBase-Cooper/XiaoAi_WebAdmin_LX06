"""Bind the existing warning policy to the same current expression matcher."""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'matcher-preflight.c': '11085ac80f0b5a7d5d71c88341baa916f11fd809b4161cc8919f0f826c4bbfe8',
    'declaration-analysis.c': '9727c417f98bcb7ef7457f88ef675ade559bfd65f640f25b06060d2db50c78a3',
}


def prepare(destination):
    destination = Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()):
        raise ValueError('existing direct private TMP directory required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('original warning source drift: '+name)
    text = (DRAFT/'matcher-preflight.c').read_text()
    old = 'if (!index || lx06_template_match(text, c, n, &result)) return -1;'
    if text.count(old) != 1:
        raise ValueError('review original warning matcher seam')
    text = text.replace(old, 'int branch;\n    if (!index || lx06_expr_template_match('
        'text, c, n, &result, &branch, EXPR_MATCH_STEPS)) return -1;', 1)
    accessors = (DRAFT/'declaration-analysis.c').read_text()
    start = '_Static_assert(CFG_CANDIDATES==1024,'
    if accessors.count(start) != 1:
        raise ValueError('review original projection accessors')
    text = ('#ifndef LX06_GENERATED_SETTINGS_REVIEW_FIXTURE\n'
            '#error "generated review is fixture-only"\n#endif\n'
            '#define LX06_PREFLIGHT_MATCHER_INCLUDED\n' + text + '\n'
            + accessors[accessors.index(start):])
    target = destination/'generated-settings-review.generated.h'
    if target.exists() or target.is_symlink():
        raise ValueError('refuse existing generated review output')
    with target.open('x', encoding='utf-8', newline='\n') as output:
        output.write(text)
    return dict(dependencies=PINS,
        generated_sha256={target.name: hashlib.sha256(target.read_bytes()).hexdigest()},
        flags=['-DLX06_GENERATED_SETTINGS_REVIEW_FIXTURE', '-DLX06_PREFLIGHT_DRAFT_FIXTURE'])
