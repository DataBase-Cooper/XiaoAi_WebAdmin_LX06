"""Actual deterministic startup association into original typed FLOW and OPEN."""
from dataclasses import replace
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
from test_t283_generated_entry import ROOT,load
from test_t283_generated_consumer import declaration
import test_t283_startup_association as scalar
import test_t283_startup_rows as roster
packed=scalar.packed

class StartupFormalFlow(unittest.TestCase):
    binding=staticmethod(scalar.StartupAssociation.binding)
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='startup-formal-flow-',dir='/var/tmp'))
        print('STARTUP_FORMAL_FLOW_WORK='+str(cls.work),flush=True)
        load('generated_consumer_draft').stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        load('generated_entry_draft').stage_entry(cls,ROOT)
        for name in ('t283_startup_association_fixture.c','t283_startup_formal_flow_fixture.c','t283_startup_list_witness.inc'):
            (cls.work/name).write_bytes((ROOT/'kws/lx06-installer/tests/parallel/a/shared'/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "t283_startup_formal_flow_fixture.c"\n')
        cls.command+=['-DLX06_RECOGNITION_STARTUP_FIXTURE']
        cls.runners=[];builds=[]
        for name,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            target=cls.work/name;cmd=[*cls.command,'-DSF_RUNNER',*flags,'-o',str(target)]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            builds.append({'command':cmd,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
            (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            cls.runners.append(target)
        deps=subprocess.run([*cls.command,'-DSF_RUNNER','-M','-MT','startup-flow'],capture_output=True,text=True,timeout=60)
        if deps.returncode:raise AssertionError(deps.stderr)
        paths=set()
        for line in deps.stdout.replace('\\\n',' ').splitlines():
            if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
        (cls.work/'compiler-dependencies.json').write_text(json.dumps([{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)],indent=2)+'\n')
        for name in ('scripts','settings','flows','cases'):(cls.work/name).mkdir(exist_ok=True,mode=0o700)
        cls.env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
        cls.sequence=0

    def schema(self,bindings=None,default='script-default'):
        s=scalar.StartupAssociation.schema(self,bindings,default)
        s['model_intents'][0]['mapping']={'kind':'flow','name':'sample','inputs':{'TEXT':{'slot':'detail'}}}
        return s
    def rows_schema(self,bindings=None,one=False):
        s=roster.StartupRows.schema(self,bindings,one)
        s['model_intents'][0]['mapping']={'kind':'flow','name':'sample','inputs':{'MEMBERS':{'slot':'names'}}}
        for m in s['default_bindings'][0]['map']:
            m['target']={'kind':'flow_input','flow':'sample','name':'MEMBERS','item_field':m['field']}
        return s
    def caps(self):return scalar.StartupAssociation.caps(self)
    def case(self,local='fixed',text='fixed',schema=None,saved=None,scope='local',fault='',expect=1,
             expected=None,rows=False,flow=None,caps=None):
        schema=self.schema() if schema is None else schema
        caps=(roster.StartupRows.caps(self) if rows else self.caps()) if caps is None else caps
        if flow is None:
            flow={'version':1,'flows':[{'name':'sample','inputs':{'MEMBERS' if rows else 'TEXT':caps['apps'][0]['ops'][0]['params']['members' if rows else 'detail']},
                'steps':[{'id':'step0','action':'demo.perform','params':{'members' if rows else 'detail':{'$ref':'input.'+('MEMBERS' if rows else 'TEXT')}}}]}]}
        if expected is None:expected={'detail':'script-default'}
        d=declaration('fixed => perform detail=declared',local)
        d=replace(d,fields=tuple((k,(local.replace('|',',') if scope=='official' else 'fixed') if k=='小爱通道唤醒词' else
            ('fixed' if scope=='official' and k=='LX06-LOCAL-CHANNEL' else v)) for k,v in d.fields if k!='LX06-DEMO-CTL'),
            candidates=tuple(c for c in d.candidates if c[0]!=3),extension=packed(schema))
        script=('#!/bin/sh\n'+d.header()+'\nexit 2\n').encode()
        pol={'recognition':{'fixed_enabled':True,'regex_enabled':True},'model_understanding':{'enabled':False},
            'channels':{'local':{'mode':'regex'},'official':{'mode':'regex'}}}
        record={'fixture_rec':packed(pol),'private_value':'SYNTHETIC-PRIVATE'}
        if saved:record.update(saved)
        for runner in self.runners:
            for path,raw,mode in [(self.work/'scripts/demo.sh',script,0o700),
                (self.work/'settings/demo.sh.json',packed(record).encode(),0o600),(self.work/'flows/saved.json',packed(flow).encode(),0o600)]:
                path.write_bytes(raw);path.chmod(mode)
            args=[str(runner),packed(caps),text,scope,fault,str(expect)]
            run=subprocess.run(args,capture_output=True,text=True,timeout=30,env=self.env)
            type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
            (case/'script.sh').write_bytes(script);(case/'record.json').write_text(packed(record));(case/'flow.json').write_text(packed(flow))
            (case/'result.json').write_text(packed({'args':args,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}))
            self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertNotIn('SYNTHETIC-PRIVATE',run.stdout+run.stderr)
            outputs=[json.loads(x[10:]) for x in run.stdout.splitlines() if x.startswith('OPEN_JSON=')]
            if expect==1:
                self.assertEqual(len(outputs),1);self.assertEqual(outputs[0]['params'],expected);self.assertEqual(outputs[0]['wake_source'],scope)
                if text!='fixed':
                    actual=[json.loads(x[11:]) for x in run.stdout.splitlines() if x.startswith('LIST_MATCH=')]
                    self.assertEqual(len(actual),1);self.assertEqual(actual[0]['list_mask'],1)
                    self.assertEqual(actual[0]['captures'],{'choice':text[6:]})
            else:self.assertEqual(outputs,[])

    def test_formal_list_capture_reaches_original_flow(self):
        schema=self.rows_schema([self.binding(branch=0,slots={'names':'choice'})])
        a,b=[r['fields'] for r in schema['repeat_inputs'][0]['default']]
        self.case(rows=True,local='select{choice*}',text='select示例成员乙和示例成员甲',schema=schema,expected={'members':[b,a]})

    def test_formal_list_once_reply_and_terminal_unknown(self):
        schema=self.rows_schema([self.binding(),self.binding(row=1,branch=0,slots={'names':'choice'})])
        a,b=[r['fields'] for r in schema['repeat_inputs'][0]['default']]
        local='fixed|select{choice*}'
        self.case(rows=True,local=local,text='fixed',schema=schema,fault='reply:select示例成员甲',expected={'members':[a]})
        self.case(rows=True,local=local,text='select示例成员甲和示例成员甲',schema=schema,fault='reply:select示例成员乙',expected={'members':[b]})
        self.case(rows=True,local=local,text='select未知成员',schema=schema,expect=0)
        self.case(rows=True,local=local,text='fixed',schema=schema,fault='reply:select示例成员甲和示例成员甲',expect=0)

    def test_formal_list_source_owner_caps_and_cancellation(self):
        schema=self.rows_schema([self.binding(branch=0,slots={'names':'choice'})])
        for fault in ('record','source','flow','cancel','owner','epoch','caps'):
            self.case(rows=True,local='select{choice*}',text='select示例成员甲',schema=schema,fault=fault,expect=0)

    def test_formal_list_same_source_branch_binding_is_mandatory(self):
        for bindings in ([],[self.binding(row=1,branch=0,slots={'names':'choice'})],
                [self.binding(branch=0,slots={'names':'other'})]):
            schema=self.rows_schema(bindings)
            self.case(rows=True,local='select{choice*}',text='select示例成员甲',schema=schema,expect=0)
        schema=self.rows_schema([self.binding(branch=0,slots={'names':'choice'})])
        self.case(rows=True,local='(select OR choose){choice*}',text='select示例成员甲',schema=schema,expect=0)

    def test_formal_list_official_and_complete_alternatives(self):
        schema=self.rows_schema([self.binding(scope='official',branch=0,slots={'names':'choice'})])
        a=schema['repeat_inputs'][0]['default'][0]['fields']
        self.case(rows=True,local='select{choice*}',text='select示例成员甲',scope='official',schema=schema,expected={'members':[a]})
        schema=self.rows_schema([self.binding(branch=0,slots={'names':'choice'}),self.binding(branch=1,slots={'names':'choice'})])
        self.case(rows=True,local='(select OR choose){choice*}',text='choose示例成员甲',schema=schema,expected={'members':[a]})

    def test_formal_list_saved_pattern_and_source_bounds(self):
        schema=self.rows_schema([self.binding(branch=0,slots={'names':'choice'})])
        a=schema['repeat_inputs'][0]['default'][0]['fields']
        saved={'lx06_ctl_v1':packed({'LX06-LOCAL-CHANNEL':'choose{choice*}'})}
        self.case(rows=True,local='select{choice*}',text='choose示例成员甲',schema=schema,saved=saved,expected={'members':[a]})
        schema['list_slots']['names']['maxChars']=4
        self.case(rows=True,local='select{choice*}',text='select示例成员甲',schema=schema,expect=0)

    def test_formal_list_declared_span_can_exceed_scalar_64(self):
        schema=self.rows_schema([self.binding(branch=0,slots={'names':'choice'})])
        rows=schema['repeat_inputs'][0]['default']
        rows[0]['fields']['name']='a'*32;rows[1]['fields']['name']='b'*32
        schema['fields'][1]['default']=packed(rows)
        schema['list_slots']['names']['maxChars']=96
        schema['list_slots']['names']['itemMaxChars']=32
        text='select'+'b'*32+'和'+'a'*32
        self.case(rows=True,local='select{choice*}',text=text,schema=schema,expected={'members':[rows[1]['fields'],rows[0]['fields']]})

if __name__=='__main__':unittest.main()
