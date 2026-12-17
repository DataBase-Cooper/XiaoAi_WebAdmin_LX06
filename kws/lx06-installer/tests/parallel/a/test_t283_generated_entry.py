"""Exact generated full scripts reach original local PP/OPEN and FLOW consumers."""
from dataclasses import replace
import hashlib
import ctypes as C
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[5]
GEN=ROOT/'kws/lx06-installer/scripts/bridge-generator'
sys.path.insert(0,str(GEN))
import generate_rev11_draft as generator
from test_t283_generated_consumer import declaration


def load(name):
    spec=importlib.util.spec_from_file_location(name,GEN/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def extension(flow):
    target={'kind':'flow_input','flow':'sample','name':'TEXT'} if flow else {'kind':'slot','name':'detail'}
    mapping={'kind':'flow','name':'sample','inputs':{'TEXT':{'slot':'detail'}}} if flow else {
        'kind':'op','app':'demo','op':'perform','params':{'detail':{'slot':'detail'}}}
    return json.dumps({'version':1,'title':'Generated local entry fixture',
        'fields':[{'name':'detail','label':'Detail','type':'text','maxBytes':64,'default':'script-default'}],
        'actions':[{'id':'save','label':'Save','fields':['detail']}],
        'default_bindings':[{'id':'detail_binding','source':'settings.detail','map':[{'target':target}]}],
        'model_intents':[{'intent':'demo.perform','allow_model':True,'examples':['perform spoken'],
            'fields':{'detail':{'type':'string','max':64,'required':True}},'mapping':mapping}]},separators=(',',':'))


def record(saved):
    connection={'id':'local','name':'Synthetic response','type':'local_script','script_id':'fixture.sh',
        'prompt':'Return declared fields only','enabled':True,'capabilities':['intent','extract']}
    policy={'recognition':{'fixed_enabled':True,'regex_enabled':False},
        'model_understanding':{'enabled':True,'connections':[connection],'intent_connections':['local'],'extract_connections':['local']},
        'channels':{'local':{'mode':'model','connection_id':'local'},'official':{'mode':'off'}}}
    result={'fixture_rec':json.dumps(policy,separators=(',',':')),'private_value':'SYNTHETIC-RECORD-SECRET'}
    if saved:result['detail']='saved-default'
    return json.dumps(result,separators=(',',':'))


class GeneratedEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name!='posix':raise AssertionError('Linux required')
        cls.temp=tempfile.TemporaryDirectory(prefix='a12-entry-',dir='/tmp');cls.addClassCleanup(cls.temp.cleanup)
        cls.work=Path(cls.temp.name)
        fs=subprocess.check_output(['stat','-f','-c','%T',str(cls.work)],text=True).strip()
        if fs not in ('tmpfs','ext2/ext3','ext4'):raise AssertionError('Linux filesystem required')
        module=load('generated_consumer_draft');module.stage(cls,ROOT)
        load('generated_entry_draft').stage_saved_source(cls,ROOT)
        owner=cls.work/'owner.so'
        run=subprocess.run([*cls.command,'-shared','-fPIC','-Wl,-z,defs','-o',str(owner)],capture_output=True,text=True,timeout=180)
        if run.returncode:raise AssertionError(run.stdout+run.stderr)
        cls.owner=module.NativePreparedDeclarationOwner(owner)
        cls.source_runner=cls.work/'source-sanitized'
        run=subprocess.run([*cls.command,'-DGS_RUNNER','-O1','-g','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-fno-pie','-no-pie','-o',str(cls.source_runner)],capture_output=True,text=True,timeout=180)
        if run.returncode:raise AssertionError(run.stdout+run.stderr)
        cls.saved_owner=load('generated_source_draft').NativeSavedDeclaration
        load('generated_entry_draft').stage_entry(cls,ROOT)
        cls.runners=[]
        for name,flags in (('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            runner=cls.work/name
            run=subprocess.run([*cls.command,'-DGE_RUNNER',*flags,'-o',str(runner)],capture_output=True,text=True,timeout=180)
            print('A12 entry compile='+json.dumps({'runner':name,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}),flush=True)
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            cls.runners.append(runner)
        for name in ('scripts','settings','flows'):(cls.work/name).mkdir(mode=0o700,exist_ok=True)

    def consume(self,flow=False,fault=0,expected='spoken',saved=True,full_record=None):
        d=declaration('fixed => perform detail=declared','fixed')
        # Entry has its own explicit model mapping and zero CTL declarations.
        d=replace(d,fields=tuple((k,v) for k,v in d.fields if k!='LX06-DEMO-CTL'),
            candidates=tuple(c for c in d.candidates if c[0]!=3),extension=extension(flow))
        path=self.work/'scripts/demo.sh'
        original=('#!/bin/sh\n'+d.header()+'\nexit 2\n').encode()
        path.write_bytes(original);path.chmod(0o700)
        record_path=self.work/'settings/demo.sh.json'
        record_path.write_text(record(saved) if full_record is None else full_record);record_path.chmod(0o600)
        request=json.dumps({'version':1,'values':{'LX06-LOCAL-CHANNEL':'saved fixed'}},separators=(',',':'))
        self.save_source(request)
        saved_record=record_path.read_bytes()
        with self.saved_owner(self.owner) as source:
            artifact=source.render(app='demo').encode()
            report=source.render(app='demo',report_only=True)
            self.assertEqual(report['source_sha256'],hashlib.sha256(original).hexdigest())
            self.assertEqual(report['record_sha256'],hashlib.sha256(saved_record).hexdigest())
            self.assertEqual(report['artifact_sha256'],hashlib.sha256(artifact).hexdigest())
        self.assertIn(b'# LX06-LOCAL-CHANNEL: fixed\n',artifact)
        for private in (b'saved fixed',b'saved-default',b'SYNTHETIC-RECORD-SECRET',b'private_value',b'lx06_ctl_v1'):
            self.assertNotIn(private,artifact)
        self.assertEqual(record_path.read_bytes(),saved_record)
        print('A12 saved source='+json.dumps(report,sort_keys=True),flush=True)
        flow_doc={'version':1,'flows':[{'name':'sample','inputs':{'TEXT':{'type':'string','min':1,'max':64}},
            'steps':[{'id':'step0','action':'demo.perform','params':{'detail':{'$ref':'input.TEXT'}}}]}]}
        for runner in self.runners:
            path.write_bytes(artifact);path.chmod(0o700)
            (self.work/'settings/demo.sh.json').write_bytes(saved_record)
            (self.work/'settings/demo.sh.json').chmod(0o600)
            (self.work/'flows/saved.json').write_text(json.dumps(flow_doc,separators=(',',':')))
            (self.work/'flows/saved.json').chmod(0o600)
            run=subprocess.run([str(runner),str(int(flow)),str(fault),expected],capture_output=True,text=True,timeout=30,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
            print('A12 entry consumer='+json.dumps({'runner':runner.name,'flow':flow,'fault':fault,
                'artifact_sha256':hashlib.sha256(artifact).hexdigest(),'expected':expected,'saved':saved,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}),flush=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            if fault!=1:self.assertEqual(path.read_bytes(),artifact)
            if fault!=3:self.assertEqual(record_path.read_bytes(),saved_record)

    def save_source(self, request, expected=0):
        run=subprocess.run([str(self.source_runner),request,str(expected)],capture_output=True,text=True,timeout=30,
            env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
        print('A12 original save='+json.dumps({'expected':expected,'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}),flush=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)

    def test_complete_record_capacity_and_atomic_overflow_reach_consumers(self):
        for flow in (False,True):
            base=json.loads(record(True));base['opaque']=''
            override={'LX06-LOCAL-CHANNEL':'saved fixed'}
            final={**base,'lx06_ctl_v1':json.dumps(override,separators=(',',':'))}
            padding=8192-len(json.dumps(final,separators=(',',':')).encode())
            self.assertGreater(padding,0);base['opaque']='x'*padding
            full=json.dumps(base,separators=(',',':'))
            self.consume(flow=flow,full_record=full)
            path=self.work/'settings/demo.sh.json';before=path.read_bytes();inode=path.stat().st_ino
            names={p.name for p in path.parent.iterdir()}
            self.assertEqual(len(before),8192)
            self.assertNotIn(('x'*padding).encode(),(self.work/'scripts/demo.sh').read_bytes())
            self.save_source(json.dumps({'version':1,'values':{'LX06-LOCAL-CHANNEL':'saved fixed!'}},separators=(',',':')),-1)
            self.assertEqual(path.read_bytes(),before);self.assertEqual(path.stat().st_ino,inode)
            self.assertEqual({p.name for p in path.parent.iterdir()},names)

    def test_saved_source_changes_before_or_during_generation_refuse(self):
        self.consume()
        path=self.work/'scripts/demo.sh';original=path.read_bytes()
        for during in (False,True):
            path.write_bytes(original)
            with self.saved_owner(self.owner) as source:
                consume=source.artifact_owner.consume_artifact
                def change(declaration, artifact, *, app):
                    result=consume(declaration,artifact,app=app)
                    path.write_bytes(original+b'# changed during generation\n')
                    return result
                try:
                    if during:source.artifact_owner.consume_artifact=change
                    else:path.write_bytes(original+b'# changed before generation\n')
                    with self.assertRaises(generator.Invalid):source.render(app='demo')
                finally:source.artifact_owner.consume_artifact=consume
        path.write_bytes(original)

    def test_generated_local_entry_reaches_original_open(self):
        self.consume()

    def test_generated_local_flow_reaches_original_flow_and_open(self):
        self.consume(flow=True)

    def test_generated_defaults_and_user_value_priority(self):
        for flow in (False,True):
            self.consume(flow=flow,expected='script-default',saved=False)
            self.consume(flow=flow,expected='saved-default')
            self.consume(flow=flow,expected='spoken')

    def test_original_open_rejects_invalid_command_and_short_wire_output(self):
        for fault in (5,6):self.consume(fault=fault)

    def test_same_epoch_unsupported_op_or_parameter_refuses(self):
        for flow in (False,True):
            for fault in (7,8):self.consume(flow=flow,fault=fault)

    def test_source_settings_cancel_and_live_caps_invalidation(self):
        for flow in (False,True):
            for fault in (1,2,3,4):self.consume(flow=flow,fault=fault)


if __name__=='__main__':unittest.main()
