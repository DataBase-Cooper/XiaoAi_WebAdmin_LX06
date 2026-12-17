"""Original saved scalar declarations reach typed original local OPEN output."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import tempfile
import unittest

from test_t283_generated_entry import ROOT, load, record
from test_t283_generated_consumer import declaration, generator


def packed(value):return json.dumps(value,separators=(',',':'))


class GeneratedScalarSaved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name!='posix':raise AssertionError('Linux required')
        cls.work=Path(tempfile.mkdtemp(prefix='a12-scalar-saved-',dir='/var/tmp'))
        if not os.environ.get('LX06_KEEP_SCALAR_EVIDENCE'):cls.addClassCleanup(shutil.rmtree,cls.work)
        print('A12 scalar work='+str(cls.work),flush=True)
        fs=subprocess.check_output(['stat','-f','-c','%T',str(cls.work)],text=True).strip()
        if fs not in ('tmpfs','ext2/ext3','ext4'):raise AssertionError('Linux filesystem required')
        module=load('generated_consumer_draft');module.stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        owner_wrapper=cls.work/'scalar-owner-caller.c';owner_wrapper.write_bytes(cls.wrapper.read_bytes())
        owner_command=[str(owner_wrapper) if item==str(cls.wrapper) else item for item in cls.command]
        owner_flags=['-shared','-fPIC','-Wl,-z,defs']
        dependencies=subprocess.run([*owner_command,*owner_flags,'-M','-MT','scalar-owner'],capture_output=True,text=True,timeout=60)
        if dependencies.returncode:raise AssertionError(dependencies.stdout+dependencies.stderr)
        paths=set()
        for line in dependencies.stdout.replace('\\\n',' ').splitlines():
            if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
        (cls.work/'scalar-owner-dependencies.json').write_text(json.dumps([
            {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)],indent=2)+'\n')
        target=cls.work/'owner.so';command=[*owner_command,*owner_flags,'-o',str(target)]
        run=subprocess.run(command,capture_output=True,text=True,timeout=180)
        builds=[{'binary':'owner.so','command':command,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}]
        (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
        if run.returncode:raise AssertionError(run.stdout+run.stderr)
        builds[0]['sha256']=hashlib.sha256(target.read_bytes()).hexdigest()
        cls.owner=module.NativePreparedDeclarationOwner(target)
        load('generated_scalar_saved_draft').stage(cls,ROOT)
        cls.runners=[];cls.save_runners=[]
        cases=[]
        for name,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            cases.extend([(name,['-DGSS_RUNNER',*flags]),('save-'+name,['-DGSS_SAVE_RUNNER',*flags])])
        for name,flags in cases:
            target=cls.work/name;command=[*cls.command,*flags,'-o',str(target)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=180)
            build={'binary':name,'command':command,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}
            builds.append(build);(cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
            print('A12 scalar build='+packed(build),flush=True)
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            build['sha256']=hashlib.sha256(target.read_bytes()).hexdigest()
            if name.startswith('save-'):cls.save_runners.append(target)
            else:cls.runners.append(target)
        (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
        cls.saved_owner=load('generated_source_draft').NativeSavedDeclaration
        cls.env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
        for name in ('scripts','settings','cases'):(cls.work/name).mkdir(mode=0o700,exist_ok=True)
        cls.sequence=0

    def schema(self,defaults=True,optional=False):
        fields=[{'name':'amount','label':'Amount','type':'number'},
            {'name':'enabled','label':'Enabled','type':'checkbox'},
            {'name':'choice','label':'Choice','type':'select','options':['quiet','loud']},
            {'name':'private_value','label':'Private','type':'password'}]
        if defaults:
            for f,v in zip(fields,('3','false','quiet')):f['default']=v
        model={'amount':{'type':'int','min':0,'max':10,'required':not optional},
            'enabled':{'type':'bool','required':not optional},
            'choice':{'type':'enum','values':['quiet','loud'],'required':not optional}}
        return {'version':1,'title':'Saved scalar original OPEN fixture','fields':fields,
            'actions':[{'id':'save','label':'Save','fields':[f['name'] for f in fields]}],
            'default_bindings':[{'id':f['name']+'_binding','source':'settings.'+f['name'],
                'map':[{'target':{'kind':'slot','name':f['name']}}]} for f in fields[:3]],
            'model_intents':[{'intent':'demo.perform','allow_model':True,'examples':['spoken 9 true loud'],
                'fields':model,'mapping':{'kind':'op','app':'demo','op':'perform',
                    'params':{name:{'slot':name} for name in model}}}]}

    def caps(self,optional=False):
        params={'amount':{'type':'int','min':0,'max':10,'optional':optional},
            'enabled':{'type':'bool','optional':optional},
            'choice':{'type':'enum','values':['quiet','loud'],'optional':optional}}
        return {'kind':'caps','bridge':True,'bridge_version':'2.0','apps':[{'app':'demo',
            'hook_protocol':{'min':'1.0','max':'1.0'},'audio':{'mic':'none','speaker':'output','ring':'none'},
            'ops':[{'name':'perform','params':params,'timeout_ms':5000}]}]}

    def install(self,schema=None,record_values=None):
        schema=self.schema() if schema is None else schema
        d=declaration('fixed => perform detail=declared','fixed')
        d=replace(d,fields=tuple((k,v) for k,v in d.fields if k!='LX06-DEMO-CTL'),
            candidates=tuple(c for c in d.candidates if c[0]!=3),extension=packed(schema))
        self.script=self.work/'scripts/demo.sh';self.store=self.work/'settings/demo.sh.json'
        original=('#!/bin/sh\n'+d.header()+'\nexit 2\n').encode()
        self.script.write_bytes(original);self.script.chmod(0o700)
        saved=json.loads(record(False));saved['private_value']='SYNTHETIC-SAVED-PRIVATE'
        if record_values:saved.update(record_values)
        self.store.write_text(packed(saved));self.store.chmod(0o600)
        return original

    def save(self,values,expected=0):
        request=packed({'name':'demo.sh','action':'save','values':{**values,'private_value':''}})
        for runner in self.save_runners:
            before=self.store.read_bytes();inode=self.store.stat().st_ino
            run=subprocess.run([str(runner),'save',str(self.script)],input=request,capture_output=True,text=True,timeout=30,env=self.env)
            print('A12 scalar save='+packed({'runner':runner.name,'expected':expected,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}),flush=True)
            self.assertEqual(run.returncode,expected,run.stdout+run.stderr)
            self.assertNotIn('SYNTHETIC-SAVED-PRIVATE',run.stdout+run.stderr)
            if expected:
                self.assertEqual(self.store.read_bytes(),before);self.assertEqual(self.store.stat().st_ino,inode)
            else:
                actual=json.loads(self.store.read_text());self.assertEqual(actual['private_value'],'SYNTHETIC-SAVED-PRIVATE')
                for key,value in values.items():self.assertEqual(actual[key],value)

    def generate(self):
        original=self.script.read_bytes();saved=self.store.read_bytes()
        with self.saved_owner(self.owner) as source:
            projected=source.declaration()
            artifact=source.render(app='demo').encode();report=source.render(app='demo',report_only=True)
            self.assertEqual(report['source_sha256'],hashlib.sha256(original).hexdigest())
            self.assertEqual(report['record_sha256'],hashlib.sha256(saved).hexdigest())
            self.assertEqual(report['artifact_sha256'],hashlib.sha256(artifact).hexdigest())
            for value in (projected.header().encode(),artifact,packed(report).encode()):
                self.assertNotIn(b'SYNTHETIC-SAVED-PRIVATE',value);self.assertNotIn(saved,value)
        self.assertEqual(self.store.read_bytes(),saved)
        self.script.write_bytes(artifact);self.script.chmod(0o700)
        type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
        (case/'original.sh').write_bytes(original);(case/'artifact.sh').write_bytes(artifact)
        (case/'record.json').write_bytes(saved);(case/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print('A12 scalar generated='+packed({'case':str(case),**report}),flush=True)
        return artifact,saved

    def consume(self,expected,fields=None,optional=False,refuse=False):
        fields={} if fields is None else fields
        artifact,saved=self.generate()
        self.consume_artifact(artifact,saved,expected,fields,optional,refuse)

    def consume_artifact(self,artifact,saved,expected,fields=None,optional=False,refuse=False):
        fields={} if fields is None else fields
        text='spoken 9 true loud 2 false quiet'
        for runner in self.runners:
            run=subprocess.run([str(runner),packed(self.caps(optional)),packed(fields),str(int(refuse)),text],capture_output=True,text=True,timeout=30,env=self.env)
            print('A12 scalar consumer='+packed({'runner':runner.name,'artifact_sha256':hashlib.sha256(artifact).hexdigest(),
                'expected':expected,'refuse':refuse,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}),flush=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertEqual(self.script.read_bytes(),artifact);self.assertEqual(self.store.read_bytes(),saved)
            self.assertNotIn('SYNTHETIC-SAVED-PRIVATE',run.stdout+run.stderr)
            lines=[s[10:] for s in run.stdout.splitlines() if s.startswith('OPEN_JSON=')]
            if refuse:self.assertEqual(lines,[])
            else:
                self.assertEqual(len(lines),1);wire=json.loads(lines[0]);self.assertEqual(wire['params'],expected)
                for key,value in expected.items():self.assertIs(type(wire['params'][key]),type(value))
                self.assertEqual(wire['action'],'demo.perform');self.assertEqual(wire['wake_source'],'local')

    def test_declared_defaults_reach_typed_open(self):
        self.install();self.consume({'amount':3,'enabled':False,'choice':'quiet'})

    def test_saved_values_reach_typed_open(self):
        self.install();self.save({'amount':'7','enabled':'true','choice':'loud'})
        self.consume({'amount':7,'enabled':True,'choice':'loud'})

    def test_user_fields_override_saved_values(self):
        self.install();self.save({'amount':'7','enabled':'true','choice':'loud'})
        self.consume({'amount':2,'enabled':False,'choice':'quiet'},fields={'amount':2,'enabled':False,'choice':'quiet'})

    def test_legal_missing_defaults_accept_complete_user_fields(self):
        self.install(self.schema(defaults=False))
        self.consume({'amount':9,'enabled':True,'choice':'loud'},fields={'amount':9,'enabled':True,'choice':'loud'})

    def test_optional_missing_defaults_omit_open_parameters(self):
        self.install(self.schema(defaults=False,optional=True));self.consume({},optional=True)

    def test_invalid_save_types_reject_atomically(self):
        for key,bad in (('amount','nonnumeric'),('amount',7),('enabled','yes'),('enabled',True),('choice','unknown'),('choice',False)):
            with self.subTest(key=key,bad=bad):
                self.install();values={'amount':'7','enabled':'true','choice':'loud'};values[key]=bad
                self.save(values,2)

    def test_invalid_defaults_reject_save_and_generation(self):
        for index,bad in ((0,'nonnumeric'),(0,3),(1,'yes'),(1,False),(2,'unknown')):
            with self.subTest(index=index,bad=bad):
                schema=self.schema();schema['fields'][index]['default']=bad;self.install(schema)
                self.save({'amount':'7','enabled':'true','choice':'loud'},2)
                with self.assertRaises(generator.Invalid):self.generate()

    def test_invalid_persisted_values_cannot_be_masked_by_user_fields(self):
        for key,bad in (('amount','nonnumeric'),('enabled','yes'),('choice','unknown')):
            with self.subTest(key=key,bad=bad):
                self.install()
                artifact,_=self.generate()
                record=json.loads(self.store.read_text());record[key]=bad
                self.store.write_text(packed(record))
                saved=self.store.read_bytes();inode=self.store.stat().st_ino
                # The retained original settings view now rejects the corrupt
                # source at generation, before any artifact can be returned.
                with self.assertRaises(generator.Invalid):self.generate()
                self.assertEqual(self.script.read_bytes(),artifact)
                self.assertEqual(self.store.read_bytes(),saved)
                self.assertEqual(self.store.stat().st_ino,inode)
                # Independently retain the original runtime refusal: a valid
                # previously generated artifact cannot mask later corruption.
                self.consume_artifact(artifact,saved,{},
                    fields={'amount':9,'enabled':True,'choice':'loud'},refuse=True)


if __name__=='__main__':unittest.main()
