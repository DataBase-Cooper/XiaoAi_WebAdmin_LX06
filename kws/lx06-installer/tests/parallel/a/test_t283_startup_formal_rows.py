"""Explicit ordinary startup captures/defaults into original roster and OPEN."""
from dataclasses import replace
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
from test_t283_generated_entry import ROOT,load
from test_t283_generated_consumer import declaration
from test_t283_roster_chain import bound_schema
from test_t283_startup_association import packed
import test_t283_startup_association as scalar

class StartupFormalRows(unittest.TestCase):
    binding=staticmethod(scalar.StartupAssociation.binding)

    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='startup-formal-rows-',dir='/var/tmp'))
        print('STARTUP_FORMAL_ROWS_WORK='+str(cls.work),flush=True)
        load('generated_consumer_draft').stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        load('generated_entry_draft').stage_entry(cls,ROOT)
        # Original roster answer consumes the original matcher's private
        # branch evaluator in the same TU, as A09's existing fixture does.
        cls.command.remove(str(cls.work/'declaration-reader.c'))
        cls.wrapper.write_text('#include "declaration-reader.c"\n'+cls.wrapper.read_text())
        for name in ('t283_startup_association_fixture.c','t283_startup_formal_rows_fixture.c','t283_startup_list_witness.inc'):
            (cls.work/name).write_bytes((ROOT/'kws/lx06-installer/tests/parallel/a/shared'/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "t283_startup_formal_rows_fixture.c"\n')
        cls.command+=['-DLX06_RECOGNITION_STARTUP_FIXTURE','-DLX06_ROSTER_MATCHER_COMPOSITION']
        cls.runners=[];builds=[]
        for name,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            target=cls.work/name;cmd=[*cls.command,'-DSR_RUNNER',*flags,'-o',str(target)]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            builds.append({'command':cmd,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
            (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            cls.runners.append(target)
        deps=subprocess.run([*cls.command,'-DSR_RUNNER','-M','-MT','startup-rows'],capture_output=True,text=True,timeout=60)
        if deps.returncode:raise AssertionError(deps.stderr)
        paths=set()
        for line in deps.stdout.replace('\\\n',' ').splitlines():
            if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
        (cls.work/'compiler-dependencies.json').write_text(json.dumps([{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)],indent=2)+'\n')
        for name in ('scripts','settings','cases'):(cls.work/name).mkdir(exist_ok=True,mode=0o700)
        cls.env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
        cls.sequence=0

    def schema(self,bindings=None,one=False):
        s=bound_schema(True)
        for m in s['default_bindings'][0]['map']:m['target'].update(app='demo',op='perform')
        if one:
            s['repeat_inputs'][0]['default']=s['repeat_inputs'][0]['default'][:1]
            s['fields'][1]['default']=packed(s['repeat_inputs'][0]['default'])
        s['model_intents']=[{'intent':'demo.perform','allow_model':False,'examples':['perform'],
            'fields':{'names':{'type':'array','items':{'type':'string','max':32},'minItems':1,'maxItems':2,'required':True}},
            'mapping':{'kind':'op','app':'demo','op':'perform','params':{'members':{'slot':'names'}}}}]
        s['startup_bindings']=bindings if bindings is not None else [self.binding()]
        return s

    def caps(self):
        c=scalar.StartupAssociation.caps(self)
        c['apps'][0]['ops'][0]['params']={'members':{'type':'array','minItems':1,'maxItems':2,'items':{'type':'object',
            'properties':{'name':{'type':'string','min':1,'max':64},'detail':{'type':'string','min':1,'max':64}}}}}
        return c

    def case(self,local='fixed',text='fixed',schema=None,saved=None,scope='local',fault='',expect=1,expected=None,policy=None):
        schema=self.schema(one=True) if schema is None else schema
        d=declaration('fixed => perform detail=declared',local)
        fields=[(k,(local.replace('|',',') if scope=='official' else 'fixed') if k=='小爱通道唤醒词' else
            ('fixed' if scope=='official' and k=='LX06-LOCAL-CHANNEL' else v)) for k,v in d.fields if k!='LX06-DEMO-CTL']
        d=replace(d,fields=tuple(fields),candidates=tuple(c for c in d.candidates if c[0]!=3),extension=packed(schema))
        script=('#!/bin/sh\n'+d.header()+'\nexit 2\n').encode()
        pol={'recognition':{'fixed_enabled':True,'regex_enabled':True},'model_understanding':{'enabled':False},
            'channels':{'local':{'mode':'regex'},'official':{'mode':'regex'}}}
        if policy:pol.update(policy)
        record={'fixture_rec':packed(pol),'private_value':'SYNTHETIC-PRIVATE'}
        if saved:record.update(saved)
        if expected is None:expected=[{'name':'示例成员甲','detail':'示例资料甲'}]
        for runner in self.runners:
            self.script=self.work/'scripts/demo.sh';self.record=self.work/'settings/demo.sh.json'
            self.script.write_bytes(script);self.script.chmod(0o700);self.record.write_text(packed(record));self.record.chmod(0o600)
            args=[str(runner),packed(self.caps()),text,scope,fault,str(expect)]
            run=subprocess.run(args,capture_output=True,text=True,timeout=30,env=self.env)
            type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
            (case/'script.sh').write_bytes(script);(case/'record.json').write_text(packed(record))
            (case/'result.json').write_text(packed({'args':args,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}))
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertNotIn('SYNTHETIC-PRIVATE',run.stdout+run.stderr)
            outputs=[json.loads(x[10:]) for x in run.stdout.splitlines() if x.startswith('OPEN_JSON=')]
            if expect==1:
                self.assertEqual(len(outputs),1);self.assertEqual(outputs[0]['params'],{'members':expected});self.assertEqual(outputs[0]['wake_source'],scope)
                if text!='fixed':
                    actual=[json.loads(x[11:]) for x in run.stdout.splitlines() if x.startswith('LIST_MATCH=')]
                    self.assertEqual(len(actual),1);self.assertEqual(actual[0]['captures'],{'choice':text[6:]})
            else:self.assertEqual(outputs,[])

    def test_formal_list_capture_reaches_original_open(self):
        schema=self.schema([self.binding(branch=0,slots={'names':'choice'})])
        a,b=[r['fields'] for r in schema['repeat_inputs'][0]['default']]
        self.case(local='select{choice*}',text='select示例成员乙和示例成员甲',schema=schema,expected=[b,a])

    def test_formal_list_row_correction_stays_in_original_window(self):
        schema=self.schema([self.binding(),self.binding(row=1,branch=0,slots={'names':'choice'})])
        a,b=[r['fields'] for r in schema['repeat_inputs'][0]['default']]
        local='fixed|select{choice*}'
        self.case(local=local,text='select示例成员甲和示例成员甲',schema=schema,fault='reply:select示例成员乙',expected=[b])
        self.case(local=local,text='fixed',schema=schema,fault='reply:select示例成员甲',expected=[a])
        self.case(local=local,text='fixed',schema=schema,fault='reply:select示例成员甲和示例成员甲',expect=0)
        self.case(local=local,text='fixed',schema=schema,fault='stale-reply:select示例成员甲',expect=0)

    def test_formal_list_typed_consumer_and_enabled_regex_are_required(self):
        schema=self.schema([self.binding(branch=0,slots={'names':'choice'})])
        for fault in ('scalar-api','rows-refuse','owner','epoch','cancel','source','record'):
            self.case(local='select{choice*}',text='select示例成员甲',schema=schema,fault=fault,expect=0)
        policy={'recognition':{'fixed_enabled':True,'regex_enabled':False},'model_understanding':{'enabled':False},
            'channels':{'local':{'mode':'regex'},'official':{'mode':'regex'}}}
        self.case(local='select{choice*}',text='select示例成员甲',schema=schema,policy=policy,expect=0)

if __name__=='__main__':unittest.main()
