"""Complete retained template -> real settings exec and original typed startup."""
from dataclasses import replace
import hashlib,json,os,shlex,shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_t283_generated_entry import ROOT,load
from test_t283_generated_consumer import declaration,generator
from test_t283_startup_association import packed
import test_t283_startup_formal_rows as formal


class GeneratedTemplate(unittest.TestCase):
    schema=formal.StartupFormalRows.schema
    caps=formal.StartupFormalRows.caps
    binding=staticmethod(formal.StartupFormalRows.binding)

    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='generated-template-',dir='/var/tmp'))
        print('GENERATED_TEMPLATE_WORK='+str(cls.work),flush=True)
        module=load('generated_consumer_draft');module.stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        owner_inputs=cls.work/'owner-inputs';owner_inputs.mkdir()
        for p in cls.work.iterdir():
            if p.is_file():shutil.copy2(p,owner_inputs/p.name)
        owner_command=[str(owner_inputs/Path(item).name) if item.startswith(str(cls.work)+'/') else
            '-I'+str(owner_inputs) if item=='-I'+str(cls.work) else item for item in cls.command]
        builds=[]
        def compile_target(name,command):
            target=cls.work/name;cmd=[*command,'-o',str(target)]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            builds.append({'command':cmd,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
            (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            return target
        owner=compile_target('owner.so',[*owner_command,'-shared','-fPIC','-Wl,-z,defs'])
        cls.owner=module.NativePreparedDeclarationOwner(owner)
        load('generated_entry_draft').stage_entry(cls,ROOT)
        cls.command.remove(str(cls.work/'declaration-reader.c'))
        cls.wrapper.write_text('#include "declaration-reader.c"\n'+cls.wrapper.read_text())
        for name in ('t283_startup_association_fixture.c','t283_startup_formal_rows_fixture.c',
            't283_startup_list_witness.inc','t283_generated_template_fixture.c'):
            (cls.work/name).write_bytes((ROOT/'kws/lx06-installer/tests/parallel/a/shared'/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "t283_generated_template_fixture.c"\n')
        cls.command+=['-DLX06_RECOGNITION_STARTUP_FIXTURE','-DLX06_ROSTER_MATCHER_COMPOSITION']
        cls.helpers=[];cls.consumers=[]
        for mode,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            cls.helpers.append(compile_target('helper-'+mode,[*cls.command,'-DGT_HELPER_RUNNER',*flags]))
            cls.consumers.append(compile_target('consume-'+mode,[*cls.command,'-DSR_RUNNER',*flags]))
        units=[]
        for index,build in enumerate(builds):
            cmd=build['command'];cmd=cmd[:cmd.index('-o')]
            sources=[x for x in cmd[1:] if x.endswith('.c')];flags=[x for x in cmd if x not in sources]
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
        for name in ('scripts','settings','cases'):(cls.work/name).mkdir(exist_ok=True,mode=0o700)
        cls.env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
        cls.sequence=0;cls.module=load('generated_source_draft');cls.saved_owner=cls.module.NativeSavedDeclaration

    def install(self,body=None,interpreter='#!/bin/sh\n',extra=''):
        schema=self.schema([self.binding(branch=0,slots={'names':'choice'})])
        schema['fields'].append({'name':'message','label':'Message','type':'text','env':'LX06_TEMPLATE_MESSAGE','default':'declared-message','maxBytes':64})
        schema['actions'][0]['fields'].append('message')
        d=declaration('fixed => perform detail=declared','select{choice*}')
        fields=tuple((k,'fixed' if k=='小爱通道唤醒词' else v) for k,v in d.fields if k!='LX06-DEMO-CTL')
        d=replace(d,fields=fields,candidates=tuple(c for c in d.candidates if c[0]!=3),extension=packed(schema))
        if body is None:body='printf "BODY_VALUE=%s\\n" "${LX06_TEMPLATE_MESSAGE-unset}"\nprintf "BODY_ARG=%s\\n" "${1-}"\n'
        source=(interpreter+'# LX06-RUN: root\n# Retained application lifecycle marker\n'+d.header()+'\n'+body+extra).encode()
        self.script=self.work/'scripts/demo.sh';self.record=self.work/'settings/demo.sh.json'
        self.script.write_bytes(source);self.script.chmod(0o700)
        policy={'recognition':{'fixed_enabled':True,'regex_enabled':True},'model_understanding':{'enabled':False},
            'channels':{'local':{'mode':'regex'},'official':{'mode':'regex'}}}
        record={'fixture_rec':packed(policy),'private_value':'SYNTHETIC-PRIVATE','message':'stored-message',
            'lx06_ctl_v1':packed({'LX06-LOCAL-CHANNEL':'choose{choice*}'})}
        self.record.write_text(packed(record));self.record.chmod(0o600)
        return schema,source

    def template(self):
        record=self.record.read_bytes();inode=self.record.stat().st_ino
        with self.saved_owner(self.owner,startup_lists=True) as source:
            artifact=source.render_template(app='demo').encode();report=source.render_template(app='demo',report_only=True)
            self.assertEqual(report['artifact_sha256'],hashlib.sha256(artifact).hexdigest())
            self.assertEqual(report['source_sha256'],report['artifact_sha256'])
            self.assertFalse(report['runtime_authorized']);self.assertEqual(report['caps_status'],'unverified')
            self.assertEqual(report['status'],'native-checked-complete-source-template')
        self.assertEqual(self.record.read_bytes(),record);self.assertEqual(self.record.stat().st_ino,inode)
        type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
        (case/'artifact.sh').write_bytes(artifact);(case/'record.json').write_bytes(record);(case/'report.json').write_text(packed(report))
        return artifact

    def run_program(self,runner,args):
        run=subprocess.run([str(runner),*args],capture_output=True,text=True,timeout=30,env=self.env)
        result={'command':[str(runner),*args],'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr,
            'artifact_sha256':hashlib.sha256(self.script.read_bytes()).hexdigest()}
        print('GENERATED_TEMPLATE_RESULT='+packed(result),flush=True)
        type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
        (case/'result.json').write_text(packed(result));(case/'artifact.sh').write_bytes(self.script.read_bytes())
        self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertNotIn('SYNTHETIC-PRIVATE',run.stdout+run.stderr)
        return run.stdout

    def test_complete_body_uses_original_saved_settings_exec(self):
        _,original=self.install();artifact=self.template();self.assertEqual(artifact,original)
        self.assertIn(b'# LX06-RUN: root\n',artifact);self.assertNotIn(b'exit 2',artifact)
        self.assertNotIn(b'stored-message',artifact);self.assertNotIn(b'choose{choice*}',artifact)
        self.script.write_bytes(artifact)
        for helper in self.helpers:
            output=self.run_program(helper,['run',str(self.script),'/bin/sh',str(self.script),'probe'])
            self.assertEqual(output,'BODY_VALUE=stored-message\nBODY_ARG=probe\n')
            self.assertEqual(self.script.read_bytes(),artifact)

    def test_exact_complete_artifact_reaches_original_typed_startup(self):
        schema,_=self.install();artifact=self.template();self.script.write_bytes(artifact)
        a,b=[r['fields'] for r in schema['repeat_inputs'][0]['default']]
        for consumer in self.consumers:
            output=self.run_program(consumer,[packed(self.caps()),'choose示例成员乙和示例成员甲','local','','1'])
            wire=[json.loads(line[10:]) for line in output.splitlines() if line.startswith('OPEN_JSON=')]
            self.assertEqual(len(wire),1);self.assertEqual(wire[0]['params'],{'members':[b,a]})
            self.assertEqual(self.script.read_bytes(),artifact)

    def test_body_mutation_refused_by_native_binding_without_record_change(self):
        _,original=self.install();record=self.record.read_bytes();inode=self.record.stat().st_ino
        with self.saved_owner(self.owner,startup_lists=True) as source:
            owner=self.module._CompleteTemplateOwner(source);d=source.declaration()
            for bad in (original+b'echo injected\n',original.replace(b'BODY_VALUE=',b'OTHER_DATA='),
                        original.replace(b'# LX06-RUN: root',b'# LX06-RUN: user')):
                # Direct native path verifies the body even when Python's
                # exact-template guard is deliberately bypassed by this test.
                with self.assertRaises(generator.Invalid):owner._consume(d,bad,'demo')
            self.assertEqual(source.render_template(app='demo').encode(),original)
        self.assertEqual(self.record.read_bytes(),record);self.assertEqual(self.record.stat().st_ino,inode)
        self.assertEqual(self.script.read_bytes(),original)

    def test_source_and_record_drift_refuse_before_complete_output(self):
        for changed in ('script','record'):
            self.install()
            with self.saved_owner(self.owner,startup_lists=True) as source:
                path=getattr(self,changed);path.write_bytes(path.read_bytes()+b' ')
                retained=path.read_bytes();inode=path.stat().st_ino
                with self.assertRaises(generator.Invalid):source.render_template(app='demo')
                self.assertEqual(path.read_bytes(),retained);self.assertEqual(path.stat().st_ino,inode)

    def test_original_inert_and_capacity_interpreter_gates_remain(self):
        _,initial=self.install()
        with self.saved_owner(self.owner,startup_lists=True) as source:
            inert=source.render(app='demo');self.assertTrue(inert.endswith('\nexit 2\n'))
            self.assertIn('LX06_TEST_FIXTURE_ONLY',inert);self.assertNotIn('BODY_VALUE',inert)
        # The inherited rev11 declaration capacity is 65536, not the separate
        # 32768-byte FLOW carrier budget. Prove exact full-body capacity.
        exact='#'+('x'*(65536-len(initial)-2))+'\n'
        self.install(extra=exact);artifact=self.template();self.assertEqual(len(artifact),65536)
        for helper in self.helpers:
            output=self.run_program(helper,['run',str(self.script),'/bin/sh',str(self.script),'probe'])
            self.assertEqual(output,'BODY_VALUE=stored-message\nBODY_ARG=probe\n')
        for kwargs in ({'interpreter':'#!/bin/bash\n'},{'extra':exact+'\n'}):
            self.install(**kwargs);before=self.script.read_bytes();record=self.record.read_bytes()
            with self.saved_owner(self.owner,startup_lists=True) as source:
                with self.assertRaises(generator.Invalid):source.render_template(app='demo')
            self.assertEqual(self.script.read_bytes(),before);self.assertEqual(self.record.read_bytes(),record)

if __name__=='__main__':unittest.main()
