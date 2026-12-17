"""Host A12 composition: original emitter bytes into original A07 source owner."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess

def stage(cls, root):
    root=Path(root);draft=root/'docs/plan/parallel-evidence/a/settings-draft'
    path=Path(__file__).with_name('recognition_preparation_draft.py')
    spec=importlib.util.spec_from_file_location('a12_original_preparation',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.stage(cls,root)
    source=cls.wrapper.read_text()
    old='#include "test-t283-preparation-chain.c"'
    assert source.count(old)==1
    source=source.replace(old,'#define main a07_registered_main\n'+old+'\n#undef main\n#include "t283_generated_consumer_fixture.c"')
    cls.wrapper.write_text(source)
    for name in ('generator-declaration.h','generator-declaration.c','generator-declaration-scoped.h','generator-declaration-scoped.c'):
        (cls.work/name).write_bytes((draft/name).read_bytes())
    fixture=root/'kws/lx06-installer/tests/parallel/a/shared/t283_generated_consumer_fixture.c'
    (cls.work/fixture.name).write_bytes(fixture.read_bytes())
    cls.command.extend(str(cls.work/name) for name in ('generator-declaration.c','generator-declaration-scoped.c'))
    run=subprocess.run([*cls.command,'-M','-MT','a12-input'],capture_output=True,text=True,timeout=60)
    if run.returncode:raise AssertionError(run.stdout+run.stderr)
    deps=set()
    for line in run.stdout.replace('\\\n',' ').splitlines():
        if line.strip():deps.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
    inputs=json.loads((cls.work/'a07-source-inputs.json').read_text())
    for path in (fixture,Path(__file__),draft/'generator-declaration.c',draft/'generator-declaration.h',draft/'generator-declaration-scoped.h',draft/'generator-declaration-scoped.c',Path(__file__).with_name('generate_rev11_draft.py')):
        inputs[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
    evidence={'source_inputs':inputs,'compiler_dependencies':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(deps)]}
    print('A12 source-evidence='+json.dumps(evidence,sort_keys=True),flush=True)


from generate_rev11_draft import NativeDeclarationOwner

class NativePreparedDeclarationOwner(NativeDeclarationOwner):
    """Explicit same-artifact native extension/completion verifier."""
    verification_symbol = "gen_verify_generated_fd"
    supports_extension = True

    def __init__(self, library):
        super().__init__(library)
        self.strict = NativeDeclarationOwner(library)

    def consume_artifact(self, declaration, artifact, *, app="qishui"):
        if declaration.extension is None:
            return self.strict.consume_artifact(declaration, artifact, app=app)
        return super().consume_artifact(declaration, artifact, app=app)
