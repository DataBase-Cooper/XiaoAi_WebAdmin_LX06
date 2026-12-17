"""Exact generated direct-param artifact uses the shared original proof."""
import hashlib
import os
import subprocess
import json
import unittest
from dataclasses import replace
import test_t283_generated_consumer as original

class GeneratedDirectDefaults(unittest.TestCase):
    setUpClass=classmethod(original.GeneratedConsumer.setUpClass.__func__)
    run_artifact=original.GeneratedConsumer.run_artifact

    @staticmethod
    def extension(default='script-default',wrong=None):
        value=json.loads(original.GeneratedConsumer.extension(default))
        target={'kind':'op_param','app':'demo','op':'perform','name':'detail'}
        if wrong:target[wrong]='other'
        value['default_bindings'][0]['map'][0]['target']=target
        return json.dumps(value,separators=(',',':'))

    def test_generated_direct_argument_default_and_saved_override(self):
        for mode,value in ((0,'script-default'),(1,'saved-detail')):
            self.run_artifact('inspect => perform detail={request}','inspect','inspect',value,-1,
                extension=self.extension(),record_mode=mode)

    def test_generated_direct_argument_missing_uses_one_reply(self):
        # Preserve the original reference name in the reply declaration.
        # The shared helper's detail capture belongs to its detail-slot tests.
        row='detail {request} => perform detail={request}'
        d=original.declaration('inspect => perform detail={request}','inspect')
        d=replace(d,extension=self.extension(None),fields=d.fields+(("LX06-DEMO-CTL",row),),
            candidates=d.candidates+((3,1,'detail {request}',row),))
        artifact=original.generator.render_declaration(self.owner,d,app='demo')
        report=original.generator.render_declaration(self.owner,d,app='demo',report_only=True)
        raw=artifact.encode();self.assertEqual(hashlib.sha256(raw).hexdigest(),report['artifact_sha256'])
        path=self.work/'scripts/demo.sh'
        for runner in self.runners:
            path.write_bytes(raw);path.chmod(0o700)
            run=subprocess.run([str(runner),'inspect','answer','-1','0','2'],capture_output=True,text=True,timeout=30,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
            print('A12 direct reply='+json.dumps({'binary':runner.name,'source_sha256':report['declaration_sha256'],
                'artifact_sha256':report['artifact_sha256'],'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr}),flush=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn('PASS',run.stdout);self.assertEqual(path.read_bytes(),raw)

    def test_generated_direct_argument_rejects_foreign_app_operation_or_key(self):
        declaration=original.declaration('inspect => perform detail={request}','inspect')
        for wrong in ('app','op','name'):
            with self.subTest(wrong=wrong),self.assertRaises(original.Invalid):
                original.generator.render_declaration(self.owner,replace(declaration,extension=self.extension(wrong=wrong)),app='demo')

if __name__=='__main__':unittest.main()
