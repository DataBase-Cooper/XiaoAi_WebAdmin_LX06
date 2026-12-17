"""Same-source formal startup lists in original save/emitter and typed OPEN."""
from dataclasses import replace
import ctypes as C
import hashlib,json,os,shlex,shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_t283_generated_entry import ROOT,load
from test_t283_generated_consumer import declaration,generator
import test_t283_startup_formal_rows as formal
from test_t283_startup_association import packed


class StartupListSave(unittest.TestCase):
    schema=formal.StartupFormalRows.schema
    caps=formal.StartupFormalRows.caps
    binding=staticmethod(formal.StartupFormalRows.binding)

    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='startup-list-save-',dir='/var/tmp'))
        print('STARTUP_LIST_SAVE_WORK='+str(cls.work),flush=True)
        module=load('generated_consumer_draft');module.stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        # Preserve the exact owner inputs before stage_entry adds its separate
        # channel adapter patch. Paths in settings macros remain the same.
        owner_inputs=cls.work/'owner-inputs';owner_inputs.mkdir()
        for p in cls.work.iterdir():
            if p.is_file():shutil.copy2(p,owner_inputs/p.name)
        owner_command=[str(owner_inputs/Path(item).name) if item.startswith(str(cls.work)+'/') else
                       '-I'+str(owner_inputs) if item=='-I'+str(cls.work) else item for item in cls.command]
        owner_target=cls.work/'owner.so';owner_command+=['-shared','-fPIC','-Wl,-z,defs','-o',str(owner_target)]
        run=subprocess.run(owner_command,capture_output=True,text=True,timeout=180)
        builds=[{'command':owner_command,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}]
        (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
        if run.returncode:raise AssertionError(run.stdout+run.stderr)
        cls.owner=module.NativePreparedDeclarationOwner(owner_target)
        load('generated_entry_draft').stage_entry(cls,ROOT)
        cls.command.remove(str(cls.work/'declaration-reader.c'))
        cls.wrapper.write_text('#include "declaration-reader.c"\n'+cls.wrapper.read_text())
        for name in ('t283_startup_association_fixture.c','t283_startup_formal_rows_fixture.c',
                     't283_startup_list_witness.inc','t283_startup_list_save_fixture.c'):
            (cls.work/name).write_bytes((ROOT/'kws/lx06-installer/tests/parallel/a/shared'/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "t283_startup_list_save_fixture.c"\n')
        cls.command+=['-DLX06_RECOGNITION_STARTUP_FIXTURE','-DLX06_ROSTER_MATCHER_COMPOSITION']
        cls.runners=[];cls.consumers=[]
        cases=[]
        for mode,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            cases.extend([(mode,['-DSLS_RUNNER',*flags]),('consume-'+mode,['-DSR_RUNNER',*flags])])
        for name,flags in cases:
            target=cls.work/name;cmd=[*cls.command,*flags,'-o',str(target)]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            builds.append({'command':cmd,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
            (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            if name.startswith('consume-'):cls.consumers.append(target)
            else:cls.runners.append(target)
        # Record every exact compilation shape while its inputs are intact.
        # This is dependency preprocessing only, never a substitute test run.
        units=[]
        for index,build in enumerate(builds):
            cmd=build['command'];cmd=cmd[:cmd.index('-o')]
            sources=[x for x in cmd[1:] if x.endswith('.c')]
            flags=[x for x in cmd if x not in sources]
            for source in sources:
                command=[*flags,'-M','-MT','input',source]
                run=subprocess.run(command,capture_output=True,text=True,timeout=60)
                if run.returncode:raise AssertionError(run.stderr)
                paths=set()
                for line in run.stdout.replace('\\\n',' ').splitlines():
                    if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
                units.append({'build':index,'translation_unit':source,'command':command,
                    'macros':[x for x in flags if x.startswith('-D')],'exit_code':run.returncode,
                    'dependencies':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)]})
        (cls.work/'translation-units.json').write_text(json.dumps(units,indent=2)+'\n')
        deps=subprocess.run([*cls.command,'-DSLS_RUNNER','-M','-MT','startup-list-save'],capture_output=True,text=True,timeout=60)
        if deps.returncode:raise AssertionError(deps.stderr)
        paths=set()
        for line in deps.stdout.replace('\\\n',' ').splitlines():
            if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
        (cls.work/'compiler-dependencies.json').write_text(json.dumps([{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)],indent=2)+'\n')
        for name in ('scripts','settings','cases'):(cls.work/name).mkdir(exist_ok=True,mode=0o700)
        cls.env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
        cls.sequence=0;cls.saved_owner=load('generated_source_draft').NativeSavedDeclaration

    def install(self,schema=None,pattern='select{choice*}',saved=None):
        schema=self.schema([self.binding(branch=0,slots={'names':'choice'})]) if schema is None else schema
        d=declaration('fixed => perform detail=declared',pattern)
        fields=tuple((k,'fixed' if k=='小爱通道唤醒词' else v) for k,v in d.fields if k!='LX06-DEMO-CTL')
        d=replace(d,fields=fields,candidates=tuple(c for c in d.candidates if c[0]!=3),extension=packed(schema))
        self.script=self.work/'scripts/demo.sh';self.record=self.work/'settings/demo.sh.json'
        self.script.write_text('#!/bin/sh\n'+d.header()+'\nexit 2\n');self.script.chmod(0o700)
        pol={'recognition':{'fixed_enabled':True,'regex_enabled':True},'model_understanding':{'enabled':False},
             'channels':{'local':{'mode':'regex'},'official':{'mode':'regex'}}}
        record={'fixture_rec':packed(pol),'private_value':'SYNTHETIC-PRIVATE'}
        if saved:record.update(saved)
        self.record.write_text(packed(record));self.record.chmod(0o600)
        return schema

    def execute(self,runner,args):
        run=subprocess.run([str(runner),*args],capture_output=True,text=True,timeout=30,env=self.env)
        type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
        (case/'script.sh').write_bytes(self.script.read_bytes());(case/'record.json').write_bytes(self.record.read_bytes())
        result={'args':[str(runner),*args],'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}
        (case/'result.json').write_text(packed(result));print('STARTUP_LIST_SAVE_RESULT='+packed(result),flush=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertNotIn('SYNTHETIC-PRIVATE',run.stdout+run.stderr)
        return [json.loads(line[10:]) for line in run.stdout.splitlines() if line.startswith('OPEN_JSON=')]

    def save_case(self,pattern='choose{choice*}',expected=0,restoring=False,saved=None,fault='',text=None):
        if text is None:text=('choose' if expected==0 and not restoring else 'select')+'示例成员乙和示例成员甲'
        request=packed({'version':1,'keys':['LX06-LOCAL-CHANNEL']} if restoring else
                      {'version':1,'values':{'LX06-LOCAL-CHANNEL':pattern}})
        for runner in self.runners:
            schema=self.install(saved=saved);before=self.record.read_bytes();inode=self.record.stat().st_ino
            outputs=self.execute(runner,[packed(self.caps()),text,'local','','1',request,str(int(restoring)),str(expected),fault])
            if fault in ('source','record'):self.assertEqual(outputs,[])
            else:
                a,b=[r['fields'] for r in schema['repeat_inputs'][0]['default']]
                self.assertEqual(len(outputs),1);self.assertEqual(outputs[0]['params'],{'members':[b,a]})
            after=json.loads(self.record.read_text());self.assertEqual(after['private_value'],'SYNTHETIC-PRIVATE')
            if expected<0 and fault!='record':
                self.assertEqual(self.record.read_bytes(),before);self.assertEqual(self.record.stat().st_ino,inode)
            self.assertEqual(list((self.work/'settings').glob('*.new')),[])

    def test_saved_pattern_reopens_into_original_list_match_and_typed_open(self):
        self.save_case(fault='changed')

    def test_bad_capture_branch_and_row_are_atomic_rejections(self):
        for bad in ('select{wrong*}','(select OR choose){choice*}','fixed|select{choice*}','fixed','select{wrong}'):
            with self.subTest(pattern=bad):self.save_case(bad,-1)

    def test_restore_reuses_declared_list_pattern(self):
        self.save_case(restoring=True,saved={'lx06_ctl_v1':packed({'LX06-LOCAL-CHANNEL':'choose{choice*}'})},fault='changed')

    def test_retained_script_and_record_changes_refuse_original_transaction(self):
        for fault in ('source','record'):self.save_case(expected=-1,fault=fault)

    def generate(self):
        original=self.script.read_bytes();record=self.record.read_bytes()
        with self.saved_owner(self.owner,startup_lists=True) as source:
            projected=source.declaration();artifact=source.render(app='demo').encode();report=source.render(app='demo',report_only=True)
            self.assertIn(('LX06-LOCAL-CHANNEL','select{choice*}'),projected.fields)
            self.assertEqual(report['source_sha256'],hashlib.sha256(original).hexdigest())
            self.assertEqual(report['record_sha256'],hashlib.sha256(record).hexdigest())
            self.assertEqual(report['artifact_sha256'],hashlib.sha256(artifact).hexdigest())
            self.assertFalse(report['runtime_authorized'])
            for value in (projected.header().encode(),artifact,packed(report).encode()):self.assertNotIn(b'SYNTHETIC-PRIVATE',value)
        self.assertEqual(self.record.read_bytes(),record)
        type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
        (case/'original.sh').write_bytes(original);(case/'artifact.sh').write_bytes(artifact)
        (case/'record.json').write_bytes(record);(case/'report.json').write_text(packed(report))
        self.script.write_bytes(artifact);self.script.chmod(0o700)
        return artifact

    def test_original_emitter_preserves_defaults_and_generated_consumer_reads_saved_pattern(self):
        schema=self.install(saved={'lx06_ctl_v1':packed({'LX06-LOCAL-CHANNEL':'choose{choice*}'})})
        artifact=self.generate();a,b=[r['fields'] for r in schema['repeat_inputs'][0]['default']]
        for runner in self.consumers:
            outputs=self.execute(runner,[packed(self.caps()),'choose示例成员乙和示例成员甲','local','','1'])
            self.assertEqual(outputs[0]['params'],{'members':[b,a]});self.assertEqual(self.script.read_bytes(),artifact)

    def test_old_generic_generator_still_refuses_formal_startup_lists(self):
        self.install()
        with self.assertRaises(generator.Invalid):self.saved_owner(self.owner)

    def test_generation_refuses_wrong_same_fd_schema_and_source_drift(self):
        self.install()
        with self.saved_owner(self.owner,startup_lists=True) as source:
            d=source.declaration();schema=json.loads(d.extension);schema['startup_bindings'][0]['slots']['names']='wrong'
            bad=replace(d,extension=packed(schema))
            with self.assertRaises(generator.Invalid):source.artifact_owner._consume(bad,generator._artifact(bad).encode(),'demo')
            self.script.write_bytes(self.script.read_bytes()+b'\n')
            with self.assertRaises(generator.Invalid):source.render(app='demo')

    def test_source_load_rejects_missing_explicit_association(self):
        schema=self.schema([self.binding(branch=1,slots={'names':'choice'})]);self.install(schema=schema)
        with self.assertRaises(generator.Invalid):self.saved_owner(self.owner,startup_lists=True)

if __name__=='__main__':unittest.main()
