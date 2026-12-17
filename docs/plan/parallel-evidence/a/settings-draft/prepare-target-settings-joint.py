"""HOST ONLY: full public output through the ORIGINAL joint save/readback.

Extract the pinned algorithms; adapt only the output sink and snapshot loan.
Original entry points, writer, lock order and partial outcomes remain intact.
"""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
PINS = {
    'recognition-unbind.inc': '80b7b9c59de17d34559ac45af8fe50e7d311fe0f8f8a3e9db635e82f87f85954',
    'recognition-readback.inc': '2ea1aba8c18bf8fe22b12a772260d46b8b4cfe90dde5888b1bdae0112580dd8d',
    'prepare-recognition-target-preview.py': '394c0ebc106d28cddd1bfcd45172ab351da43eb726c2c4f38994530d55af12a4',
    'extract-recognition-unbind.py': 'fcdf5942e2c56da897b42c9557979b0cabc049d51e53c16ce4462986c9994777',
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('original full target joint seam drift')
    return text.replace(old, new, 1)


def section(text, start, end):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('original full target joint boundary drift')
    return text[text.index(start):text.index(end)]


def prepare(wrapper, destination, webd, official):
    wrapper, destination = Path(wrapper), Path(destination)
    if (not destination.is_absolute() or destination.resolve() != destination
            or not destination.is_relative_to('/tmp') or not destination.is_dir()
            or wrapper.parent != destination or not wrapper.is_file() or wrapper.is_symlink()):
        raise ValueError('existing direct private TMP wrapper required')
    for name, pin in PINS.items():
        if hashlib.sha256((DRAFT/name).read_bytes()).hexdigest() != pin:
            raise ValueError('target joint dependency drift: '+name)
    preview = destination/'target-preview.generated.h'
    if preview.is_symlink() or hashlib.sha256(preview.read_bytes()).hexdigest() != \
            'b9cd8abff2a662b93c98fdaed94485a2f9b9282b25f672f0b355f4307d212541':
        raise ValueError('complete original target preview required')
    original = (DRAFT/'recognition-unbind.inc').read_text()
    locked = section(original, 'static int rec_unbind_locked(', '/* Private result:')
    locked = once(locked, 'static int rec_unbind_locked(', 'static int rjt_locked(')
    locked = once(locked, 'ctl_owner_edit_record,ctl_owner_guard,o)',
                  'rtp_owner_edit_record,ctl_owner_guard,o)')
    core = section(original, 'static int rec_unbind_apply_core_loaded(',
                   '/* Existing operation consumers')
    core = once(core, 'static int rec_unbind_apply_core_loaded(', 'static int rjt_core(')
    core = once(core, 'int (*observe)(struct rec_unbind_work *)) {',
                'int (*observe)(struct rec_unbind_work *),struct rtv_snapshot *view) {')
    core = once(core, '.request=ctl,.request_size=ctl_length,',
                '.full_view=view,.request=ctl,.request_size=ctl_length,')
    core = once(core, 'ctl_writer_run(rec_unbind_locked,', 'ctl_writer_run(rjt_locked,')
    core = once(core, 'strcpy(ctl_out,w->owner.edit.public_json);',
                'strcpy(ctl_out,"{}"); /* complete public bytes belong to view */')
    readback = (DRAFT/'recognition-readback.inc').read_text()
    readback = section(readback, 'static int rec_readback_locked(', 'int rec_readback_rooted(') + \
        (DRAFT/'recognition-readback.inc').read_text().split('int rec_readback_rooted(', 1)[1]
    # Keep the original observation and releases verbatim, with only a new
    # full-output function boundary and the same retained snapshot as owner.
    readback = once(readback, 'static int rec_readback_locked(', 'static int rjt_read_locked(')
    readback = once(readback, 'rec_unbind_locked(scope,op)', 'rjt_locked(scope,op)')
    marker = 'int scripts,int parent,const char *entry,const char *name,'
    readback = once(readback, marker, 'int recognition_target_joint_read('+marker)
    readback = once(readback, 'struct ctl_revision **loaded,char ctl_out[CFG_BYTES+1],char rec_out[CFG_BYTES+1],',
                    'struct rtv_snapshot **loaded,char ctl_out[CFG_BYTES+1],char rec_out[CFG_BYTES+1],')
    readback = once(readback, 'struct rec_readback_observation *observation) {',
                    'struct rec_readback_observation *observation,size_t budget) {')
    readback = once(readback, 'if(rec_unbind_active||scripts<0',
                    'if(budget>GSV_BYTES||rec_unbind_active||scripts<0')
    readback = once(readback, '    struct ctl_revision *revision=NULL;',
                    '    struct ctl_revision *revision=NULL;\n    struct rtv_snapshot *view=NULL;')
    readback = once(readback,
        'int rc=ctl_owner_load_guarded_rooted(scripts,parent,entry,name,&revision,root,\n'
        '        gate,gate_ctx,op->owner.edit.public_json);\n    if(rc) goto done;',
        'int rc=recognition_target_view_load(scripts,parent,entry,name,root,gate,gate_ctx,budget,&view);\n'
        '    if(rc) goto done;\n'
        '    revision=view->revision;view->revision=NULL;\n'
        '    /* The guarded preview renders the exact loaded revision again.\n'
        '     * Retire the initial public buffer before selecting this sink. */\n'
        '    rtv_wipe(view->data,view->bytes+1);RTV_FREE(view->data,view->bytes+1);\n'
        '    view->data=NULL;view->bytes=0;')
    readback = once(readback, '.scoped_audit=rec_catalog_audit,',
                    '.full_view=view,.scoped_audit=rec_catalog_audit,')
    readback = once(readback, 'ctl_writer_run(rec_readback_locked,', 'ctl_writer_run(rjt_read_locked,')
    readback = once(readback, 'strcpy(ctl_out,op->owner.edit.public_json);', 'strcpy(ctl_out,"{}");')
    readback = once(readback, '*observation=w->observation;*loaded=revision;revision=NULL;',
                    '*observation=w->observation;view->revision=revision;revision=NULL;\n'
                    '        *loaded=view;view=NULL;')
    readback = once(readback, '    ctl_owner_release(revision);',
                    '    recognition_target_view_close(view);\n    ctl_owner_release(revision);')
    text = wrapper.read_text()
    if text.count('#include "target-preview.generated.h"') != 1:
        raise ValueError('complete original preview wrapper required')
    names = ('target-joint.generated.h', 'target-joint-wrapper.generated.c',
             'joint-unbind-original.generated.h', 'joint-wake-readers.generated.h')
    if any((destination/name).exists() or (destination/name).is_symlink() for name in names):
        raise ValueError('refuse existing target joint output')
    spec = importlib.util.spec_from_file_location('target_joint_extract', DRAFT/'extract-recognition-unbind.py')
    extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(extractor)
    pins = extractor.extract(webd, official, destination/names[2], owned_temp=True)
    readers = extractor.readers.extract(webd, official, destination/names[3])
    outputs = {names[0]: locked+core+readback,
        names[1]: text+'\n#include "ctl-writer.inc"\n'
        '#include "joint-wake-readers.generated.h"\n#include "joint-unbind-original.generated.h"\n'
        '#include "ctl-wake-review.inc"\n#include "recognition-unbind.inc"\n'
        '#include "recognition-readback.inc"\n#include "target-joint.generated.h"\n'
        '#include "target-settings-joint-api.inc"\n'}
    for name, content in outputs.items():
        with (destination/name).open('x', encoding='utf-8', newline='\n') as output:
            output.write(content)
    return dict(dependencies=PINS, original_writer_sha256=pins, original_readers_sha256=readers,
        generated_sha256={name:hashlib.sha256((destination/name).read_bytes()).hexdigest() for name in names},
        fixture_only=True, integrated=False, wrapper=str(destination/names[1]),
        flags=['-DLX06_RECOGNITION_UNBIND_FIXTURE', '-DLX06_RECOGNITION_READBACK_FIXTURE',
               '-DLX06_WAKE_REVIEW_FIXTURE', '-DLX06_WEB_DECLARATION_CATALOG_FIXTURE',
               '-DLX06_TARGET_SETTINGS_JOINT_FIXTURE', '-Wl,--wrap=rename'])
