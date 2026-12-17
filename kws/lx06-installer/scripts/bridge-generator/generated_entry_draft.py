"""Exact generated artifact into original local entry and FLOW owners."""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess


def stage_entry(cls, root):
    root=Path(root); draft=root/'docs/plan/parallel-evidence/a/settings-draft'
    installer=root/'kws/lx06-installer'; bridge=installer/'runtime/dialogue-core/bridge'
    fixture=installer/'tests/parallel/a/shared/t283_generated_entry_fixture.c'
    patch=draft/'rev12-recognition-channel.patch'
    staged=cls.work/patch.name;staged.write_bytes(patch.read_bytes().replace(b'\r\n',b'\n'))
    applied=subprocess.run(['patch','--batch','--fuzz=0','-p1','-i',str(staged)],cwd=cls.work,capture_output=True,text=True)
    if applied.returncode:raise AssertionError(applied.stdout+applied.stderr)
    (cls.work/fixture.name).write_bytes(fixture.read_bytes())
    cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "t283_generated_entry_fixture.c"\n')
    cls.command += ['-DLX06_RECOGNITION_CHANNEL_FIXTURE','-DLX06_RECOGNITION_FLOW_FIXTURE',
      '-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE',
      '-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(bridge),
      '-DGE_WORK="'+str(cls.work)+'"']
    cls.command += [str(bridge/n) for n in ('object_flow.c','wire.c','discovery.c','operation.c','system_op.c','system_file.c','flow.c')]
    # Separate original EO translation unit retains its shipped parser names
    # under an explicit link-only projection, as in the original EO consumers.
    eo=cls.work/'generated-entry-eo.c'
    eo.write_text(''.join('#define '+n+' ge_eo_'+n+'\n' for n in
      ('xz_json_parse','xz_json_destroy','xz_json_object_get','xz_json_get_string','xz_json_get_int'))+
      '#include "'+str(draft/'extension-objects.c')+'"\n')
    vendor=installer/'hooks/unified/dropbear-2017.75'
    cls.command += [str(eo),str(draft/'schedule-hash.c'),str(vendor/'libtomcrypt/src/hashes/sha2/sha256.c'),
      '-DARGTYPE=4','-I'+str(vendor),'-I'+str(vendor/'libtomcrypt/src/headers'),'-lcrypto']
    dep=subprocess.run([*cls.command,'-M','-MT','a12-entry'],capture_output=True,text=True,timeout=60)
    if dep.returncode:raise AssertionError(dep.stdout+dep.stderr)
    paths=set()
    for line in dep.stdout.replace('\\\n',' ').splitlines():
        if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
    inputs=json.loads((cls.work/'a07-source-inputs.json').read_text())
    for p in (fixture,Path(__file__),patch,draft/'extension-objects.c',draft/'parameter-open.inc',
        draft/'generator-source.inc',draft/'generator-declaration.c',draft/'generator-declaration.h',
        draft/'generator-declaration-scoped.c',draft/'generator-declaration-scoped.h',
        Path(__file__).with_name('generated_source_draft.py'),Path(__file__).with_name('generated_consumer_draft.py'),
        Path(__file__).with_name('generate_rev11_draft.py'),Path(__file__).with_name('recognition_preparation_draft.py'),
        installer/'tests/parallel/a/shared/t283_generated_source_fixture.c',
        installer/'tests/parallel/a/shared/t283_generated_consumer_fixture.c',
        installer/'tests/parallel/a/test_t283_generated_consumer.py',installer/'tests/parallel/a/test_t283_generated_entry.py',
        root/'docs/plan/LX06-总方案-latest.md',Path(__file__).with_name('template_table_draft.py')):
        inputs[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
    evidence={'source_inputs':inputs,'compiler_dependencies':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)]}
    print('A12 entry source-evidence='+json.dumps(evidence,sort_keys=True),flush=True)
    (cls.work/'a12-entry-dependencies.json').write_text(json.dumps(evidence,indent=2)+'\n')


def stage_saved_source(cls, root):
    root=Path(root)
    fixture=root/'kws/lx06-installer/tests/parallel/a/shared/t283_generated_source_fixture.c'
    (cls.work/fixture.name).write_bytes(fixture.read_bytes())
    cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "t283_generated_source_fixture.c"\n')
    cls.command += ['-lcrypto']
