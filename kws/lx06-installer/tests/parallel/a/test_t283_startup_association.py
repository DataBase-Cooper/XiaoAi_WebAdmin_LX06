"""Original deterministic startup associations, with no model service configured."""
from dataclasses import replace
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
from test_t283_generated_entry import ROOT,load
from test_t283_generated_consumer import declaration

def packed(value):return json.dumps(value,separators=(',',':'),ensure_ascii=False)

class StartupAssociation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='startup-association-',dir='/var/tmp'))
        print('STARTUP_WORK='+str(cls.work),flush=True)
        load('generated_consumer_draft').stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        load('generated_entry_draft').stage_entry(cls,ROOT)
        fixture=ROOT/'kws/lx06-installer/tests/parallel/a/shared/t283_startup_association_fixture.c'
        (cls.work/fixture.name).write_bytes(fixture.read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "'+fixture.name+'"\n')
        cls.command+=['-DLX06_RECOGNITION_STARTUP_FIXTURE']
        cls.runners=[];builds=[]
        for name,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            target=cls.work/name;cmd=[*cls.command,'-DSU_RUNNER',*flags,'-o',str(target)]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            builds.append({'command':cmd,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
            (cls.work/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            cls.runners.append(target)
        deps=subprocess.run([*cls.command,'-DSU_RUNNER','-M','-MT','startup'],capture_output=True,text=True,timeout=60)
        if deps.returncode:raise AssertionError(deps.stderr)
        paths=set()
        for line in deps.stdout.replace('\\\n',' ').splitlines():
            if line.strip():paths.update(Path(p).resolve() for p in shlex.split(line.partition(':')[2]))
        (cls.work/'compiler-dependencies.json').write_text(json.dumps([{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)],indent=2)+'\n')
        for name in ('scripts','settings','cases'):(cls.work/name).mkdir(exist_ok=True,mode=0o700)
        cls.env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
        cls.sequence=0

    def schema(self,bindings=None,default='script-default'):
        field={'name':'detail','label':'Detail','type':'text','maxBytes':64}
        if default is not None:field['default']=default
        return {'version':1,'title':'Explicit startup','fields':[field],
            'actions':[{'id':'save','label':'Save','fields':['detail']}],
            'default_bindings':[{'id':'detail_default','source':'settings.detail','map':[{'target':{'kind':'slot','name':'detail'}}]}],
            'model_intents':[{'intent':'demo.perform','allow_model':False,'examples':['perform'],
                'fields':{'detail':{'type':'string','max':64,'required':True}},
                'mapping':{'kind':'op','app':'demo','op':'perform','params':{'detail':{'slot':'detail'}}}}],
            'startup_bindings':bindings if bindings is not None else [self.binding()]}

    @staticmethod
    def binding(row=0,branch=-1,slots=None,scope='local'):
        return {'scope':scope,'row':row,'branch':branch,'intent':'demo.perform','slots':{} if slots is None else slots}

    def caps(self):return {'kind':'caps','bridge':True,'bridge_version':'2.0','apps':[{'app':'demo',
        'hook_protocol':{'min':'1.0','max':'1.0'},'audio':{'mic':'none','speaker':'output','ring':'none'},
        'ops':[{'name':'perform','params':{'detail':{'type':'string','max':64}},'timeout_ms':5000}]}]}

    def case(self,local='fixed',text='fixed',schema=None,saved=None,policy=None,scope='local',fault='',expect=1,value='script-default'):
        schema=self.schema() if schema is None else schema
        d=declaration('fixed => perform detail=declared',local)
        fields=[(k,local.replace('|',',') if k=='小爱通道唤醒词' else v) for k,v in d.fields if k!='LX06-DEMO-CTL']
        d=replace(d,fields=tuple(fields),candidates=tuple(c for c in d.candidates if c[0]!=3),extension=schema if isinstance(schema,str) else packed(schema))
        script=('#!/bin/sh\n'+d.header()+'\nexit 2\n').encode()
        pol={'recognition':{'fixed_enabled':True,'regex_enabled':True},'model_understanding':{'enabled':False},
            'channels':{'local':{'mode':'regex'},'official':{'mode':'regex'}}}
        if policy:pol.update(policy)
        record={'fixture_rec':packed(pol),'private_value':'SYNTHETIC-PRIVATE'}
        if saved is not None:record['detail']=saved
        for runner in self.runners:
            self.script=self.work/'scripts/demo.sh';self.record=self.work/'settings/demo.sh.json'
            self.script.write_bytes(script);self.script.chmod(0o700);self.record.write_text(packed(record));self.record.chmod(0o600)
            run=subprocess.run([str(runner),packed(self.caps()),text,scope,fault,str(expect)],capture_output=True,text=True,timeout=30,env=self.env)
            type(self).sequence+=1;case=self.work/'cases'/str(type(self).sequence);case.mkdir()
            (case/'script.sh').write_bytes(script);(case/'record.json').write_text(packed(record));(case/'result.json').write_text(packed({'args':[text,scope,fault,expect],'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}))
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertNotIn('SYNTHETIC-PRIVATE',run.stdout+run.stderr)
            outputs=[json.loads(x[10:]) for x in run.stdout.splitlines() if x.startswith('OPEN_JSON=')]
            if expect==1:self.assertEqual(len(outputs),1);self.assertEqual(outputs[0]['params'],{'detail':value});self.assertEqual(outputs[0]['wake_source'],scope)
            else:self.assertEqual(outputs,[])

    def test_fixed_default_and_saved_priority(self):
        self.case();self.case(saved='saved',value='saved')
    def test_explicit_renamed_capture_overrides_saved(self):
        self.case(local='play{query}',text='playspoken',schema=self.schema([self.binding(branch=0,slots={'detail':'query'})]),saved='saved',value='spoken')
    def test_actual_row_branch_and_scope(self):
        bindings=[self.binding(row=1,branch=1,slots={'detail':'query'})]
        self.case(local='fixed|(play OR hear){query}',text='hearspoken',schema=self.schema(bindings),value='spoken')
        self.case(local='play{query}',text='playspoken',scope='official',schema=self.schema([self.binding(branch=0,slots={'detail':'query'},scope='official')]),value='spoken')
    def test_unassociated_candidate_preserves_original_delivery(self):
        self.case(local='fixed|other',text='other',expect=2)
    def test_reject_invalid_associations(self):
        bad=[self.binding(row=8),self.binding(branch=0),self.binding(slots={'detail':'query'}),self.binding(branch=99),
            self.binding(row=1.5),self.binding(row=True),{**self.binding(),'intent':'unknown'},
            {**self.binding(),'unknown':True},self.binding(scope='ctl')]
        for binding in bad:
            with self.subTest(binding=binding):self.case(schema=self.schema([binding]),expect=0)
        self.case(schema=self.schema([self.binding(),self.binding()]),expect=0)
        self.case(local='play{query}',text='playspoken',schema=self.schema([self.binding(branch=0,slots={'detail':'unknown'})]),expect=0)
        self.case(local='play{query}',text='playspoken',schema=self.schema([self.binding(branch=0,slots={'missing':'query'})]),expect=0)
        self.case(schema=packed(self.schema()).replace('"scope":"local"','"scope":"local","scope":"local"'),expect=0)
    def test_disabled_scope_and_path_refuse(self):
        self.case(policy={'channels':{'local':{'mode':'off'},'official':{'mode':'regex'}}},expect=0)
        self.case(policy={'recognition':{'fixed_enabled':False,'regex_enabled':True}},expect=0)
    def test_stale_cancel_owner_epoch_and_single_delivery(self):
        for fault in ('record','source','cancel','owner','epoch'):
            with self.subTest(fault=fault):self.case(fault=fault,expect=0)
    def test_missing_required_never_opens(self):
        self.case(schema=self.schema(default=None),expect=0)
    def test_existing_script_without_optional_field_keeps_original_path(self):
        schema=self.schema();del schema['startup_bindings']
        self.case(schema=schema,fault='no-binding',expect=2)
    def test_original_single_reply_with_explicit_capture_mapping(self):
        bindings=[self.binding(),self.binding(row=1,branch=0,slots={'detail':'answer'})]
        self.case(local='fixed|value{answer}',schema=self.schema(bindings,default=None),fault='reply:valuespoken',value='spoken')
        self.case(local='fixed|value{answer}',schema=self.schema(bindings,default=None),fault='reply:unrelated',expect=0)
        self.case(local='fixed|value{answer}',schema=self.schema(bindings,default=None),fault='reply-cancel',expect=0)
    def test_initial_window_reply_cannot_grant_another_budget(self):
        bindings=[self.binding(),self.binding(row=1,branch=0,slots={'detail':'answer'})]
        self.case(local='fixed|play{answer}',text='play',schema=self.schema(bindings,default=None),fault='spent',expect=0)
    def test_original_guarded_save_checks_proposed_effective_declarations(self):
        self.case()
        original=self.record.read_bytes()
        for runner in self.runners:
            for policy,accepted in (({'recognition':{'fixed_enabled':True,'regex_enabled':False}},True),
                ({'recognition':{'fixed_enabled':False,'regex_enabled':True}},False),
                ({'channels':{'local':{'mode':'off'},'official':{'mode':'regex'}}},False)):
                self.record.write_bytes(original);before=self.record.read_bytes();inode=self.record.stat().st_ino
                run=subprocess.run([str(runner),'save-policy',packed(policy),str(int(accepted))],capture_output=True,text=True,timeout=30,env=self.env)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                if accepted:self.assertEqual(json.loads(json.loads(self.record.read_text())['fixture_rec']),policy)
                else:self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(before,inode))
        overlay=json.loads(original);overlay['lx06_ctl_v1']=packed({'LX06-LOCAL-CHANNEL':''})
        for runner in self.runners:
            self.record.write_text(packed(overlay));before=self.record.read_bytes();inode=self.record.stat().st_ino
            run=subprocess.run([str(runner),'save-policy','{}','0'],capture_output=True,text=True,timeout=30,env=self.env)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(before,inode))

if __name__=='__main__':unittest.main()
