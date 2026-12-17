"""Actual deterministic startup association into original typed FLOW and OPEN."""
from dataclasses import replace
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
from test_t283_generated_entry import ROOT,load
from test_t283_generated_consumer import declaration
import test_t283_startup_association as scalar
import test_t283_startup_rows as roster
packed=scalar.packed

class StartupFlow(unittest.TestCase):
    binding=staticmethod(scalar.StartupAssociation.binding)
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='startup-flow-',dir='/var/tmp'))
        print('STARTUP_FLOW_WORK='+str(cls.work),flush=True)
        load('generated_consumer_draft').stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        load('generated_entry_draft').stage_entry(cls,ROOT)
        for name in ('t283_startup_association_fixture.c','t283_startup_flow_fixture.c'):
            (cls.work/name).write_bytes((ROOT/'kws/lx06-installer/tests/parallel/a/shared'/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "t283_startup_flow_fixture.c"\n')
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
        d=replace(d,fields=tuple((k,local.replace('|',',') if k=='小爱通道唤醒词' else v) for k,v in d.fields if k!='LX06-DEMO-CTL'),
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
            else:self.assertEqual(outputs,[])

    def test_fixed_default_saved_and_actual_renamed_capture(self):
        self.case();self.case(saved={'detail':'saved'},expected={'detail':'saved'})
        self.case(local='play{query}',text='playspoken',schema=self.schema([self.binding(branch=0,slots={'detail':'query'})]),
            saved={'detail':'saved'},expected={'detail':'spoken'})
    def test_original_typed_flow_inputs_keep_integer_and_bool(self):
        schema=self.schema([self.binding(branch=0,slots={'number':'amount','flag':'enabled'})]);schema['default_bindings']=[]
        schema['model_intents'][0]['fields']={'number':{'type':'int','min':1,'max':9,'required':True},'flag':{'type':'bool','required':True}}
        schema['model_intents'][0]['mapping']['inputs']={'NUMBER':{'slot':'number'},'FLAG':{'slot':'flag'}}
        caps=self.caps();caps['apps'][0]['ops'][0]['params']={'number':{'type':'int','min':1,'max':9},'flag':{'type':'bool'}}
        flow={'version':1,'flows':[{'name':'sample','inputs':{'NUMBER':{'type':'int','min':1,'max':9},'FLAG':{'type':'bool'}},
            'steps':[{'id':'step0','action':'demo.perform','params':{'number':{'$ref':'input.NUMBER'},'flag':{'$ref':'input.FLAG'}}}]}]}
        self.case(local='set{amount}flag{enabled}',text='set3flagtrue',schema=schema,caps=caps,flow=flow,expected={'number':3,'flag':True})
        for text in ('set10flagtrue','set3flagyes','set1e0flagtrue'):
            self.case(local='set{amount}flag{enabled}',text=text,schema=schema,caps=caps,flow=flow,expect=0)
    def test_once_reply_matches_explicit_same_intent_and_missing_field(self):
        bindings=[self.binding(),self.binding(row=1,branch=0,slots={'detail':'answer'})]
        schema=self.schema(bindings,default=None)
        schema['default_bindings']=[]
        self.case(local='fixed|value{answer}',schema=schema,fault='reply:valuespoken',expected={'detail':'spoken'})
        self.case(local='fixed|value{answer}',schema=schema,fault='reply:unrelated',expect=0)
        self.case(local='fixed|value{answer}',schema=schema,fault='reply-cancel',expect=0)
        self.case(local='fixed|value{answer}',schema=schema,fault='stale-reply:valuespoken',expect=0)
        self.case(local='fixed|value{answer}',text='value',schema=schema,fault='spent',expect=0)
        # Existing FLOW defaults remain strict: an explicitly declared scalar
        # default source that supplies no value is refused, not made ready.
        self.case(schema=self.schema(default=None),expect=0)
    def test_array_defaults_actual_selector_and_once_duplicate_correction(self):
        a={'name':'示例成员甲','detail':'示例资料甲'};b={'name':'示例成员乙','detail':'示例资料乙'}
        self.case(rows=True,schema=self.rows_schema(one=True),expected={'members':[a]})
        bindings=[self.binding(),self.binding(row=1,branch=0,slots={'names':'choice'})]
        schema=self.rows_schema(bindings)
        self.case(rows=True,local='fixed|select{choice}',text='select示例成员乙和示例成员甲',schema=schema,expected={'members':[b,a]})
        self.case(rows=True,local='fixed|select{choice}',schema=schema,fault='reply:select示例成员甲',expected={'members':[a]})
        self.case(rows=True,local='fixed|select{choice}',text='select示例成员甲和示例成员甲',schema=schema,fault='reply:select示例成员乙',expected={'members':[b]})
        self.case(rows=True,local='fixed|select{choice}',text='select未知成员',schema=schema,expect=0)
        self.case(rows=True,local='fixed|select{choice}',schema=schema,fault='reply:select示例成员甲和示例成员甲',expect=0)
    def test_reply_locks_first_fields_and_cannot_switch_explicit_intent(self):
        bindings=[self.binding(branch=0,slots={'first':'value'}),self.binding(row=1,branch=0,slots={'second':'answer'}),
            self.binding(row=2,branch=0,slots={'first':'firstval','second':'secondval'})]
        schema=self.schema(bindings);schema['default_bindings']=[]
        fields={k:{'type':'string','max':64,'required':True} for k in ('first','second')}
        schema['model_intents'][0]['fields']=fields
        schema['model_intents'][0]['mapping']['inputs']={'FIRST':{'slot':'first'},'SECOND':{'slot':'second'}}
        caps=self.caps();caps['apps'][0]['ops'][0]['params']={k:{'type':'string','min':1,'max':64} for k in fields}
        flow={'version':1,'flows':[{'name':'sample','inputs':{k.upper():{'type':'string','min':1,'max':64} for k in fields},
            'steps':[{'id':'step0','action':'demo.perform','params':{k:{'$ref':'input.'+k.upper()} for k in fields}}]}]}
        local='start{value}|second{answer}|both{firstval}then{secondval}'
        self.case(local=local,text='startlocked',schema=schema,caps=caps,flow=flow,
            fault='reply:secondnext',expected={'first':'locked','second':'next'})
        self.case(local=local,text='startlocked',schema=schema,caps=caps,flow=flow,fault='reply:bothchangedthennext',expect=0)
        other=json.loads(packed(schema['model_intents'][0]));other['intent']='other.perform';schema['model_intents'].append(other)
        schema['startup_bindings'][1]['intent']='other.perform'
        self.case(local=local,text='startlocked',schema=schema,caps=caps,flow=flow,fault='reply:secondnext',expect=0)
    def test_source_identity_cancellation_caps_and_unique_take(self):
        for fault in ('record','source','flow','cancel','owner','epoch','caps'):self.case(fault=fault,expect=0)
    def test_formal_list_slot_startup_gate_remains_refused(self):
        schema=self.rows_schema([self.binding(branch=0,slots={'names':'choice'})])
        self.case(rows=True,local='select{choice*}',text='select示例成员甲',schema=schema,expect=0)

if __name__=='__main__':unittest.main()
