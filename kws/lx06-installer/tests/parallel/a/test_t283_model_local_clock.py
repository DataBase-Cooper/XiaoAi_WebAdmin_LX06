"""Compile the real local-script owner and verify its borrowed clock lifetime.

No keeper, script action, device or account is started. The original webd
translation unit is composed with its existing private adapter seam.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[5]
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'


def load(name):
    spec=importlib.util.spec_from_file_location(name,DRAFT/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


class LocalModelClock(unittest.TestCase):
    def test_original_local_owner_retains_one_clock_across_idle_checks(self):
        with tempfile.TemporaryDirectory(prefix='model-local-clock-',dir='/tmp') as tmp:
            work=Path(tmp);web=ROOT/'kws/lx06-installer/hooks/webd';rob=web.parent/'robust'
            common=ROOT/'kws/lx06-installer/runtime/common'
            load('prepare-keeper-instance').prepare(rob/'keeper_client.h',work/'client')
            source=(rob/'keeper.c').read_text();at=source.index('struct procinfo {')
            declaration=source[at:source.index('\n',at)]
            (work/'source-proc.generated.h').write_text(declaration+'\n'+load('audit-writers').function(source,'read_proc')+'\n')
            source=(web/'webd.c').read_text()
            anchor='static struct lk_reply keeper_cached;';self.assertEqual(source.count(anchor),1)
            source=source.replace(anchor,'static int rmio_keeper_call(const struct lk_request *,struct lk_reply *,int);\n#define lk_call rmio_keeper_call\n'+anchor)
            anchor='#include "app-extension-api.h"';self.assertEqual(source.count(anchor),1)
            source=source.replace(anchor,anchor+'\n#include "recognition-model-io.inc"')
            self.assertEqual(source.count('int main(void) {'),1)
            source=source.replace('int main(void) {','int unused_original_webd_main(void) {')
            source+='''
#include <assert.h>
static int local_clock_owner(void *unused,uint64_t epoch,uint64_t revision) {
    (void)unused;return epoch!=4||revision!=9;
}
int main(void) {
    assert(rmio_reference_clock(NULL)==NULL);
    struct rmio_context *owner=rmio_create(local_clock_owner,NULL,4,9);assert(owner);
    struct lx06_system_clock *clock=rmio_reference_clock(owner);assert(clock);
    int64_t wall=0;uint64_t mono=0;
    int trust=lx06_system_clock_read(clock,&wall,&mono);assert(trust==0);
    struct lx06_system_clock prior=*clock;
    assert(!rmio_current(owner,4,9));rmio_cancel(owner,"inactive");
    assert(rmio_reference_clock(owner)==clock&&!memcmp(clock,&prior,sizeof(prior)));
    rmio_destroy(owner);
    owner=rmio_create(local_clock_owner,NULL,4,9);assert(owner);
    assert(rmio_reference_clock(owner)==clock&&!memcmp(clock,&prior,sizeof(prior)));
    rmio_destroy(owner);
    puts("PASS original local adapter owner keeps its clock; no action or keeper started");return 0;
}
'''
            wrapper=work/'local-clock-webd.c';wrapper.write_text(source)
            evidence=[]
            for name,extra in [('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined',
                                     '-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
                binary=work/('local-clock-'+name);dep=work/(name+'.d')
                command=['gcc','-O2','-ffunction-sections','-fdata-sections','-Werror=implicit-function-declaration',
                    '-I'+str(work/'client'),'-I'+str(work),'-I'+str(DRAFT),'-I'+str(web),'-I'+str(rob),'-I'+str(common),
                    '-DLX06_RECOGNITION_MODEL_IO_FIXTURE','-DLX06_KEEPER_INSTANCE_FIXTURE',*extra,
                    str(wrapper),'-MD','-MF',str(dep),'-Wl,--gc-sections','-lm','-o',str(binary)]
                built=subprocess.run(command,capture_output=True,text=True,timeout=180)
                evidence.append(dict(command=command,exit_code=built.returncode,stdout=built.stdout,stderr=built.stderr))
                self.assertEqual(built.returncode,0,built.stdout+built.stderr)
                run=subprocess.run([str(binary)],capture_output=True,text=True,timeout=20,env={**os.environ,
                    'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
                evidence.append(dict(command=[str(binary)],exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                self.assertIn('PASS original local adapter owner',run.stdout)
                dependencies=subprocess.run([*command[:command.index(str(wrapper))],str(wrapper),
                                             '-M','-MT','local-clock'],capture_output=True,text=True,timeout=60)
                self.assertEqual(dependencies.returncode,0,dependencies.stderr)
                paths={Path(p) for line in dependencies.stdout.replace('\\\n',' ').splitlines()
                       for p in shlex.split(line.partition(':')[2])}
                (work/(name+'-closure.json')).write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest()
                                            for p in sorted(paths)},indent=2)+'\n')
            report=os.environ.get('LX06_MODEL_REFERENCE_REPORT')
            if report:
                shutil.copytree(work,Path(report)/'local-clock-build')
                (Path(report)/'local-clock.json').write_text(json.dumps(evidence,indent=2)+'\n')


if __name__=='__main__':unittest.main()
