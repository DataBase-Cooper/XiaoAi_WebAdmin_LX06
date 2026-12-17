"""Same generated roster artifact -> original typed FLOW -> original OPEN."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest
import test_t283_generated_entry as entry
import test_t283_generated_roster as roster
from test_t283_roster_chain import bound_schema

ROOT=entry.ROOT

def schema():
    result=bound_schema(True)
    for mapping in result['default_bindings'][0]['map']:
        mapping['target'].update(app='demo',op='perform')
    flow=deepcopy(result['default_bindings'][0]);flow['id']='flow_members'
    for mapping in flow['map']:
        mapping['target']={'kind':'flow_input','flow':'sample','name':'MEMBERS','item_field':mapping['field']}
    flow['selection'].pop('answer_patterns');flow['selection'].pop('all_patterns')
    result['default_bindings'].append(flow)
    result['list_slots']['flow_names']={**result['list_slots']['names'],'binding':'flow_members'}
    result['model_intents']=[{'intent':'demo.perform','examples':['选择名单成员'],'allow_model':True,
        'fields':{'flow_names':{'type':'array','required':True,'minItems':1,'maxItems':2,'items':{'type':'string','max':32}}},
        'mapping':{'kind':'flow','name':'sample','inputs':{'MEMBERS':{'slot':'flow_names'}}}}]
    return result

def array_schema():
    return {'type':'array','minItems':1,'maxItems':2,'items':{'type':'object','properties':{
        'name':{'type':'string','min':1,'max':64},'detail':{'type':'string','min':1,'max':64}}}}

def flow_document():
    return {'version':1,'flows':[{'name':'sample','inputs':{'MEMBERS':array_schema()},
        'steps':[{'id':'step0','action':'demo.perform','params':{'members':{'$ref':'input.MEMBERS'}}}]}]}

def caps():
    array=array_schema();array['optional']=False
    for field in array['items']['properties'].values():field['optional']=False
    return {'kind':'caps','bridge':True,'bridge_version':'2.0','apps':[{'app':'demo',
        'hook_protocol':{'min':'1.0','max':'1.0'},'audio':{'mic':'none','speaker':'output','ring':'none'},
        'ops':[{'name':'perform','params':{'members':array},'timeout_ms':5000}]}]}

class GeneratedSavedRosterFlow(unittest.TestCase):
    build=classmethod(roster.GeneratedSavedRoster.build.__func__)
    generate=roster.GeneratedSavedRoster.generate
    @classmethod
    def setUpClass(cls):
        roster.GeneratedSavedRoster.setUpClass.__func__(cls)
        entry.load('generated_entry_draft').stage_entry(cls,ROOT)
        fixture=ROOT/'kws/lx06-installer/tests/parallel/a/shared/t283_generated_roster_flow_fixture.c'
        (cls.work/fixture.name).write_bytes(fixture.read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "'+fixture.name+'"\n')
        cls.flow_runners=[]
        for name,flags in [('flow-native',[]),('flow-sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            path=cls.work/name;cls.build([*cls.command,'-DGRF_RUNNER',*flags,'-o',str(path)]);cls.flow_runners.append(path)
        (cls.work/'flows').mkdir(mode=0o700)

    def saved(self,definition=None):
        script,original,record,saved,rows=roster.GeneratedSavedRoster.saved(self,definition)
        body=json.loads(saved);body.update(json.loads(entry.record(False)));record.write_text(json.dumps(body,ensure_ascii=False,separators=(',',':')))
        if not getattr(self,'with_ctl',True):
            # Existing model-only source declaration, before generation.
            original=b''.join(line for line in original.splitlines(keepends=True) if not line.startswith(b'# LX06-DEMO-CTL:'))
            script.write_bytes(original)
        return script,original,record,record.read_bytes(),rows

    def consume(self,mode,with_ctl=True):
        self.with_ctl=with_ctl
        path,artifact,record,saved,rows=self.generate(schema())
        flow=json.dumps(flow_document(),ensure_ascii=False,separators=(',',':')).encode()
        flow_path=self.work/'flows/saved.json'
        for runner in self.flow_runners:
            path.write_bytes(artifact);path.chmod(0o700);record.write_bytes(saved);record.chmod(0o600)
            flow_path.write_bytes(flow);flow_path.chmod(0o600)
            result=subprocess.run([str(runner),str(mode),json.dumps(caps(),separators=(',',':'))],capture_output=True,text=True,timeout=30,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
            print('A12 generated roster FLOW='+json.dumps(dict(binary=runner.name,mode=mode,
                artifact_sha256=hashlib.sha256(artifact).hexdigest(),record_sha256=hashlib.sha256(saved).hexdigest(),
                flow_sha256=hashlib.sha256(flow).hexdigest(),exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)),flush=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            if mode in (0,10):
                wire=json.loads(next(line[5:] for line in result.stdout.splitlines() if line.startswith('OPEN ')))
                self.assertEqual(wire['params']['members'],[rows[1]['fields'],rows[0]['fields']])
                self.assertEqual(wire['action'],'demo.perform');self.assertEqual(wire['script_id'],'demo.sh')
            if mode!=4:self.assertEqual(record.read_bytes(),saved)
            if mode!=5:self.assertEqual(path.read_bytes(),artifact)
            if mode!=6:self.assertEqual(flow_path.read_bytes(),flow)

    def test_same_generated_list_artifact_reaches_original_typed_flow_and_open(self):
        self.consume(0)

    def test_unknown_duplicate_and_model_supplied_rows_never_reach_open(self):
        for mode in (1,2,3):self.consume(mode)

    def test_retained_record_script_flow_or_current_caps_changes_refuse_open(self):
        for mode in (4,5,6,7,8,9,11):self.consume(mode)

    def test_explicit_app_entry_keeps_original_refusal_and_script_entry_succeeds(self):
        self.consume(10)

    def test_existing_model_only_roster_declaration_reaches_same_original_open(self):
        self.consume(0,with_ctl=False)

if __name__=='__main__':unittest.main()
