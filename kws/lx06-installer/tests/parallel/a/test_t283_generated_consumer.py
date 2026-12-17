"""Original generated artifact is read unchanged by original preparation owner."""
import ctypes as C
from dataclasses import replace
import hashlib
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
from settings_draft import Invalid

def declaration(row,phrase):
    fields=(("LX06-AUDIO-MODE","phone-bridge"),("LX06-BRIDGE","on"),
      ("LX06-BRIDGE-PROTO","2.0"),("LX06-LOCALWAKEUP","on"),("LX06-OFFICIALWAKEUP","on"),
      ("LX06-PHONE-APPS","demo"),("LX06-PHONE-HOST","@@HOST@@"),("LX06-PHONE-PORT","@@PORT@@"),
      ("LX06-PHONE-TOKEN","@@TOKEN@@"),("LX06-LOCAL-CHANNEL",phrase),("小爱通道唤醒词",phrase),
      ("LX06-DEMO-AUDIO","mic=close,speaker=open,ring=close"),("LX06-EXIT-DEMO","finish"),
      ("LX06-DEMO-CTL",row),("LX06-CHANNEL-WINDOW-START-MS","5000"),
      ("LX06-CHANNEL-WINDOW-MAX-MS","10000"),("LX06-DEMO-CTL-WINDOW-START-MS","5000"),
      ("LX06-DEMO-CTL-WINDOW-MAX-MS","10000"),("LX06-DEMO-CTL-TIMEOUT","resume"))
    return generator.Declaration(fields,((0,0,phrase,None),(1,0,phrase,None),(3,0,phrase,row)))

class GeneratedConsumer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name!='posix':raise AssertionError('A12 requires real Linux')
        cls.temp=tempfile.TemporaryDirectory(prefix='a12-generated-',dir='/tmp');cls.addClassCleanup(cls.temp.cleanup)
        cls.work=Path(cls.temp.name)
        fs=subprocess.check_output(['stat','-f','-c','%T',str(cls.work)],text=True).strip()
        if fs not in ('tmpfs','ext2/ext3','ext4'):raise AssertionError('A12 requires ext4/tmpfs')
        spec=importlib.util.spec_from_file_location('a12_stage',GEN/'generated_consumer_draft.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.stage(cls,ROOT)
        cls.runners=[]
        for name,extra in (('owner.so',['-shared','-fPIC','-Wl,-z,defs']),('consumer',['-DGC_RUNNER']),
                ('consumer-sanitized',['-DGC_RUNNER','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            target=cls.work/name;cmd=[*cls.command,*extra,'-o',str(target)]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            if name.endswith('.so'):cls.owner=module.NativePreparedDeclarationOwner(target)
            else:cls.runners.append(target)
        (cls.work/'scripts').mkdir(exist_ok=True)

    def run_artifact(self,row,phrase,text,value,branch,fault=0,extension=None,record_mode=0,reply=False):
        d=replace(declaration(row,phrase),extension=extension)
        if reply:
            d=replace(d,fields=d.fields+(("LX06-DEMO-CTL","detail {detail} => perform detail={detail}"),),
                candidates=d.candidates+((3,1,"detail {detail}","detail {detail} => perform detail={detail}"),))
        artifact=generator.render_declaration(self.owner,d,app='demo')
        report=generator.render_declaration(self.owner,d,app='demo',report_only=True)
        raw=artifact.encode();self.assertEqual(hashlib.sha256(raw).hexdigest(),report['artifact_sha256'])
        path=self.work/'scripts/demo.sh'
        for runner in self.runners:
            path.write_bytes(raw);path.chmod(0o700)
            run=subprocess.run([str(runner),text,value,str(branch),str(fault),str(record_mode)],capture_output=True,text=True,timeout=30,
              env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
            print('A12 consumer='+json.dumps({'binary':runner.name,'source_sha256':report['declaration_sha256'],
              'artifact_sha256':report['artifact_sha256'],'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}),flush=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn('PASS',run.stdout)
            if fault!=1:self.assertEqual(path.read_bytes(),raw)

    def test_generated_fixed_constant_reaches_original_consumer_once(self):
        self.run_artifact('inspect => perform detail=declared','inspect','inspect','declared',-1)

    def test_generated_regex_capture_reaches_original_consumer_once(self):
        self.run_artifact('inspect {detail} => perform detail={detail}','inspect {detail}','inspect spoken','spoken',0)

    def test_same_artifact_source_change_and_cancel_refuse(self):
        for fault in (1,2):self.run_artifact('inspect => perform detail=declared','inspect','inspect','declared',-1,fault)

    def test_artifact_tamper_and_incomplete_projection_refused(self):
        d=declaration('inspect => perform detail=declared','inspect')
        artifact=generator.render_declaration(self.owner,d,app='demo')
        with self.assertRaises(Invalid):self.owner.consume_artifact(d,artifact+'echo unexpected\n',app='demo')
        with self.assertRaises(Invalid):generator.render_declaration(self.owner,replace(d,candidates=d.candidates[:-1]),app='demo')

    @staticmethod
    def extension(default="script-default"):
        field={"name":"detail","label":"Detail","type":"text"}
        if default is not None:field['default']=default
        return json.dumps({"version":1,"title":"Synthetic generated declaration","fields":[field],
          "actions":[{"id":"save","label":"Save","fields":["detail"]}],
          "default_bindings":[{"id":"detail_binding","source":"settings.detail",
            "map":[{"target":{"kind":"slot","name":"detail"}}]}]},separators=(',',':'))

    def test_generated_declared_default_and_saved_value_reach_original_consumer(self):
        for mode,value in ((0,'script-default'),(1,'saved-detail')):
            self.run_artifact('inspect => perform detail={detail}','inspect','inspect',value,-1,
                extension=self.extension(),record_mode=mode)

    def test_generated_user_capture_preserves_priority_over_defaults(self):
        self.run_artifact('inspect {detail} => perform detail={detail}','inspect {detail}','inspect spoken','spoken',0,
            extension=self.extension(),record_mode=1)

    def test_generated_missing_default_uses_original_single_reply(self):
        self.run_artifact('inspect => perform detail={detail}','inspect','inspect','answer',-1,
            extension=self.extension(None),record_mode=2,reply=True)

    def test_generation_refuses_invalid_extension_and_unproved_completion(self):
        d=declaration('inspect => perform detail={detail}','inspect')
        for extension in (None,'{',self.extension().replace('settings.detail','settings.unknown')):
            with self.subTest(extension=extension),self.assertRaises(Invalid):
                generator.render_declaration(self.owner,replace(d,extension=extension),app='demo')
        strict=generator.NativeDeclarationOwner(self.work/'owner.so')
        with self.assertRaises(Invalid):generator.render_declaration(strict,replace(d,extension=self.extension()),app='demo')

    def test_complete_large_metadata_keeps_extension_inside_original_scan_window(self):
        d=replace(generator.qishui_declaration(ctl=True),extension=self.extension())
        self.assertGreater(len(d.header().encode()),16384)
        self.assertEqual(d.header().encode().find(b'# LX06-EXTENSION-BEGIN'),0)
        artifact=generator.render_declaration(self.owner,d,app='qishui')
        self.assertIn(d.header(),artifact)
        report=generator.render_declaration(self.owner,d,app='qishui',report_only=True)
        self.assertEqual(report['candidate_counts'],[280,280,224,292])

    def test_oversized_extension_refuses_without_truncating_output(self):
        schema=json.loads(self.extension());schema['title']='x'*17000
        d=replace(declaration('inspect => perform detail={detail}','inspect'),extension=json.dumps(schema))
        with self.assertRaises(Invalid):generator.render_declaration(self.owner,d,app='demo')

    def test_extension_cannot_inject_native_comment_block_delimiters(self):
        d=declaration('inspect => perform detail={detail}','inspect')
        for marker in ('LX06-EXTENSION-END','LX06-EXTENSION-BEGIN'):
            for indent in ('',' ','\t'):
                malformed=self.extension()+'\n'+indent+marker+'\nignored trailing content'
                with self.subTest(marker=marker,indent=indent),self.assertRaises(Invalid):
                    generator.render_declaration(self.owner,replace(d,extension=malformed),app='demo')

    def test_pretty_multiline_extension_remains_valid_for_original_consumer(self):
        extension=json.dumps(json.loads(self.extension()),indent=2)
        self.run_artifact('inspect => perform detail={detail}','inspect','inspect','script-default',-1,extension=extension)

def load_tests(loader, tests, pattern):
    # The prescribed narrow A12 command includes the original entry/FLOW
    # consumers. Broad discovery already loads the companion module itself.
    import fnmatch
    if pattern is None or not fnmatch.fnmatch('test_t283_generated_entry.py',pattern):
        from test_t283_generated_entry import GeneratedEntry
        tests.addTests(loader.loadTestsFromTestCase(GeneratedEntry))
    if pattern is None or not fnmatch.fnmatch('test_t283_generated_direct_defaults.py', pattern):
        from test_t283_generated_direct_defaults import GeneratedDirectDefaults
        tests.addTests(loader.loadTestsFromTestCase(GeneratedDirectDefaults))
    if pattern is None or not fnmatch.fnmatch('test_t283_generated_roster.py', pattern):
        from test_t283_generated_roster import GeneratedSavedRoster
        tests.addTests(loader.loadTestsFromTestCase(GeneratedSavedRoster))
    if pattern is None or not fnmatch.fnmatch('test_t283_generated_roster_flow.py', pattern):
        from test_t283_generated_roster_flow import GeneratedSavedRosterFlow
        tests.addTests(loader.loadTestsFromTestCase(GeneratedSavedRosterFlow))
    if pattern is None or not fnmatch.fnmatch('test_t283_generated_scalar_saved.py', pattern):
        from test_t283_generated_scalar_saved import GeneratedScalarSaved
        tests.addTests(loader.loadTestsFromTestCase(GeneratedScalarSaved))
    return tests


if __name__=='__main__':unittest.main()
