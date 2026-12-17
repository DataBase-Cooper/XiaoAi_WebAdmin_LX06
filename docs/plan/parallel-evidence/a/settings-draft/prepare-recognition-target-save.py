"""HOST ONLY: one-shot complete target save using the pinned preview chain.

No copy of the merge/parser/audit/writer. Extract only its boundary, select
the original save branch, and consume editor readiness after an attempt.
"""
import hashlib
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'prepare-recognition-target-preview.py': '394c0ebc106d28cddd1bfcd45172ab351da43eb726c2c4f38994530d55af12a4',
}
GENERATED_PIN = 'b9cd8abff2a662b93c98fdaed94485a2f9b9282b25f672f0b355f4307d212541'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('original full target save seam drift')
    return text.replace(old, new, 1)


def prepare(wrapper, destination):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file() or wrapper.is_symlink()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('target save dependency drift: '+name)
    source = destination/'target-preview.generated.h'
    if source.is_symlink() or hashlib.sha256(source.read_bytes()).hexdigest() != GENERATED_PIN:
        raise ValueError('target save materialized dependency drift')
    text = source.read_text()
    boundary = 'int recognition_target_preview('
    if text.count(boundary) != 1:
        raise ValueError('original full target save boundary drift')
    save = text[text.index(boundary):]
    save = once(save, boundary, 'int recognition_target_save(')
    save = once(save, 'preview!=1||budget>GSV_BYTES',
                'preview!=0||budget>GSV_BYTES||!loaded->revision->record_ready')
    save = once(save, '    if(!rc) *out=view;else recognition_target_view_close(view);',
                '    /* One attempt consumes readiness, even after refusal. Explicit reread\n'
                '     * is required; the original writer owns commit/uncertainty semantics. */\n'
                '    loaded->revision->record_ready=0;\n'
                '    loaded->revision->profile_ready=rc==0;\n'
                '    if(!rc) *out=view;else recognition_target_view_close(view);')
    wrapper_text = wrapper.read_text()
    if wrapper_text.count('#include "target-preview.generated.h"') != 1:
        raise ValueError('complete preview wrapper required')
    outputs = {'target-save.generated.h': save,
               'target-save-wrapper.generated.c': wrapper_text+'\n#include "target-save.generated.h"\n'}
    if any((destination/name).exists() or (destination/name).is_symlink() for name in outputs):
        raise ValueError('refuse existing target save output')
    for name, content in outputs.items():
        with (destination/name).open('x', encoding='utf-8', newline='\n') as output:
            output.write(content)
    return dict(dependencies=PINS, materialized_dependency_sha256=GENERATED_PIN,
                fixture_only=True, integrated=False, one_shot=True,
                generated_sha256={name:hashlib.sha256((destination/name).read_bytes()).hexdigest()
                                  for name in outputs},
                wrapper=str(destination/'target-save-wrapper.generated.c'))
