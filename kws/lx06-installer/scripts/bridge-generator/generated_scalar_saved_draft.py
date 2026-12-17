"""Test-only composition of the existing saved-source/local-entry owners."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess


def stage(cls, root):
    root=Path(root)
    entry=Path(__file__).with_name('generated_entry_draft.py')
    spec=importlib.util.spec_from_file_location('gss_original_entry',entry)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.stage_entry(cls,root)
    fixture=root/'kws/lx06-installer/tests/parallel/a/shared/t283_generated_scalar_saved_fixture.c'
    (cls.work/fixture.name).write_bytes(fixture.read_bytes())
    cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "'+fixture.name+'"\n')
    dep=subprocess.run([*cls.command,'-M','-MT','a12-scalar-saved'],capture_output=True,text=True,timeout=60)
    if dep.returncode:raise AssertionError(dep.stdout+dep.stderr)
    paths=set()
    for line in dep.stdout.replace('\\\n',' ').splitlines():
        if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
    evidence=json.loads((cls.work/'a12-entry-dependencies.json').read_text())
    for p in (Path(__file__),fixture,root/'kws/lx06-installer/tests/parallel/a/test_t283_generated_scalar_saved.py'):
        evidence['source_inputs'][str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
    evidence['compiler_dependencies']=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)]
    evidence['command']=cls.command
    (cls.work/'a12-scalar-saved-dependencies.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('A12 scalar source-evidence='+json.dumps(evidence,sort_keys=True),flush=True)
