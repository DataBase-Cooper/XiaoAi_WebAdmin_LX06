"""Saved original roster declaration -> exact artifact -> original roster owner."""
import ctypes as C
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_t283_generated_entry as entry
from test_t283_generated_consumer import declaration, generator
from test_t283_roster_chain import bound_schema

ROOT=entry.ROOT

class GeneratedSavedRoster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='a12-roster-',dir='/tmp');cls.addClassCleanup(cls.temp.cleanup)
        cls.work=Path(cls.temp.name)
        assert subprocess.check_output(['stat','-f','-c','%T',str(cls.work)],text=True).strip() in ('tmpfs','ext2/ext3','ext4')
        module=entry.load('generated_consumer_draft');module.stage(cls,ROOT)
        entry.load('generated_entry_draft').stage_saved_source(cls,ROOT)
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#ifdef GS_SETTINGS_RUNNER\nint main(int n,char **v){return a07_original_settings_cli(n,v);}\n#endif\n')
        cls.helper=cls.work/'settings-helper';library=cls.work/'source-owner.so'
        for target,flags in ((library,['-shared','-fPIC','-Wl,-z,defs']),(cls.helper,['-DGS_SETTINGS_RUNNER'])):
            cls.build([*cls.command,*flags,'-o',str(target)])
        cls.owner=module.NativePreparedDeclarationOwner(library)
        cls.saved_owner=entry.load('generated_source_draft').NativeSavedDeclaration
        # Compile the complete unchanged A09 native consumer in its original
        # include environment; this class supplies only inputs/assertions.
        draft=ROOT/'docs/plan/parallel-evidence/a/settings-draft';installer=ROOT/'kws/lx06-installer'
        consumer=cls.work/'original-roster';consumer.mkdir()
        wt1=draft.parent/'wt1-draft'
        pins=json.loads((wt1/'inputs.json').read_text())['source_refs']
        for name,expected in pins.items():
            data=(ROOT/name).read_bytes();assert hashlib.sha256(data).hexdigest()==expected,name
            (consumer/Path(name).name).write_bytes(data)
        for name in ('ctl-config.h','ctl-config.c','template-expression.h','template-expression.inc','template-runtime.h','template-runtime.inc'):
            (consumer/name).write_bytes((draft/name).read_bytes())
        for path in [*draft.glob('*.h'),*draft.glob('*.inc'),draft/'test-t283-roster-chain.c',draft/'declaration-reader.c']:
            (consumer/path.name).write_bytes(path.read_bytes())
        (consumer/'channel-route.h').write_bytes((installer/'hooks/xiaoai/channel-route.h').read_bytes())
        raw=(draft/'recognition-record.inc').read_text()
        (consumer/'a09-record-type.inc').write_text(raw[raw.index('struct rec_record {'):raw.index('static void rec_record_close')])
        for patch in (wt1/'matcher-listen.patch',draft/'rev11-matcher-capacity.patch',draft/'rev11-declaration-capacity.patch',
                      draft/'rev12-expression.patch',draft/'rev12-runtime.patch',draft/'rev12-declaration.patch',
                      draft/'rev12-window.patch',draft/'rev12-recognition-window.patch'):
            result=subprocess.run(['patch','--batch','--fuzz=0','-p1','-i',str(patch)],cwd=consumer,capture_output=True,text=True)
            assert result.returncode==0,result.stdout+result.stderr
        fixture=installer/'tests/parallel/a/shared/t283_roster_chain_fixture.c'
        driver=cls.work/'a12-roster-consumer.c'
        driver.write_text(r"""
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int a09_source_open(const char*);void a09_source_close(void);
int a09_answer(const char*);const char*a09_output(void);
int main(int argc,char**argv){
 assert(argc==4);assert(!a09_source_open(argv[1]));
 int expected=atoi(argv[3]),rc=a09_answer(argv[2]);
 assert(rc==expected);
 if(!rc)puts(a09_output());else assert(!*a09_output());
 a09_source_close();puts("PASS same generated artifact -> original roster matcher/selector");return 0;
}
""")
        macros=('LX06_SETTINGS_DRAFT_FIXTURE','LX06_REV11_DECLARATION_FIXTURE','LX06_REV12_DECLARATION_FIXTURE','LX06_REV12_EXPRESSION_FIXTURE','LX06_REV12_RUNTIME_FIXTURE')
        command=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation','-Wno-sign-compare',
            *['-D'+x for x in macros],'-DLX06_SETTINGS_DIR="'+str(cls.work/'settings')+'"',
            '-I'+str(consumer),'-I'+str(installer/'hooks/webd'),'-I'+str(draft),'-I'+str(draft.parent/'wt1-draft'),
            str(fixture),str(consumer/'ctl-config.c'),str(driver),'-Wl,-z,defs','-lm']
        cls.runners=[]
        for name,flags in [('roster-native',[]),('roster-sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            path=cls.work/name;cls.build([*command,*flags,'-o',str(path)]);cls.runners.append(path)
        for name in ('scripts','settings'):(cls.work/name).mkdir(mode=0o700,exist_ok=True)

    @classmethod
    def build(cls,command):
        result=subprocess.run(command,capture_output=True,text=True,timeout=180)
        print('A12 roster compile='+json.dumps(dict(command=command,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)),flush=True)
        if result.returncode:raise AssertionError(result.stdout+result.stderr)

    def saved(self,schema=None):
        if schema is None:
            schema=bound_schema(True)
            for mapping in schema['default_bindings'][0]['map']:
                mapping['target'].update(app='demo',op='perform')
        row='给{names*} => perform members={names}'
        d=declaration(row,'fixed')
        d=replace(d,candidates=tuple(c for c in d.candidates if c[0]!=3)+((3,0,'给{names*}',row),),
            extension=json.dumps(schema,ensure_ascii=False,separators=(',',':')))
        script=self.work/'scripts/demo.sh';original=('#!/bin/sh\n'+d.header()+'\nexit 2\n').encode()
        script.write_bytes(original);script.chmod(0o700)
        record=self.work/'settings/demo.sh.json';record.write_text('{"private_value":"SYNTHETIC-ROSTER-SECRET"}');record.chmod(0o600)
        rows=[dict(id='member_a',fields=dict(name='保存成员甲',detail='保存资料甲')),
              dict(id='member_b',fields=dict(name='保存成员乙',detail='保存资料乙'))]
        body=dict(name='demo.sh',action='save',values=dict(use_members='1',members=json.dumps(rows,ensure_ascii=False,separators=(',',':'))))
        result=subprocess.run([str(self.helper),'save',str(script)],input=json.dumps(body,ensure_ascii=False),capture_output=True,text=True,timeout=30)
        print('A12 original roster save='+json.dumps(dict(exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)),flush=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        return script,original,record,record.read_bytes(),rows

    def generate(self,schema=None):
        script,original,record,saved,rows=self.saved(schema)
        with self.saved_owner(self.owner) as source:
            artifact=source.render(app='demo').encode();report=source.render(app='demo',report_only=True)
        self.assertEqual(report['source_sha256'],hashlib.sha256(original).hexdigest())
        self.assertEqual(report['record_sha256'],hashlib.sha256(saved).hexdigest())
        self.assertEqual(report['artifact_sha256'],hashlib.sha256(artifact).hexdigest())
        for text in ('保存成员甲','保存资料乙','SYNTHETIC-ROSTER-SECRET','private_value'):
            self.assertNotIn(text.encode(),artifact)
        self.assertIn('示例成员甲'.encode(),artifact);self.assertEqual(record.read_bytes(),saved)
        script.write_bytes(artifact);script.chmod(0o700)
        print('A12 saved roster artifact='+json.dumps(report,sort_keys=True),flush=True)
        return script,artifact,record,saved,rows

    def test_saved_list_declaration_same_artifact_reaches_original_roster(self):
        script,artifact,record,saved,rows=self.generate()
        for runner in self.runners:
            result=subprocess.run([str(runner),str(script),'给保存成员乙和保存成员甲','0'],capture_output=True,text=True,timeout=30,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
            print('A12 roster consumer='+json.dumps(dict(binary=runner.name,artifact_sha256=hashlib.sha256(artifact).hexdigest(),exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)),flush=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            output=json.loads(result.stdout.splitlines()[0]);self.assertEqual(output,[rows[1]['fields'],rows[0]['fields']])
            self.assertEqual(script.read_bytes(),artifact);self.assertEqual(record.read_bytes(),saved)

    def test_saved_list_unknown_and_duplicate_names_refuse_without_partial_rows(self):
        script,artifact,record,saved,_=self.generate()
        for runner in self.runners:
            for text,expected in [('给保存成员甲和未知成员',-2),('给保存成员甲和保存成员甲',-4)]:
                result=subprocess.run([str(runner),str(script),text,str(expected)],capture_output=True,text=True,timeout=30,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertEqual(script.read_bytes(),artifact);self.assertEqual(record.read_bytes(),saved)

    def test_original_list_approval_rejects_foreign_mapping_and_missing_binding(self):
        for field,value in (('app','foreign'),('op','other'),('name','other')):
            script,original,record,saved,_=self.saved()
            schema=bound_schema(True)
            for mapping in schema['default_bindings'][0]['map']:
                mapping['target'].update(app='demo',op='perform')
            initial=json.dumps(schema,ensure_ascii=False,separators=(',',':')).encode()
            schema['default_bindings'][0]['map'][1]['target'][field]=value
            changed=json.dumps(schema,ensure_ascii=False,separators=(',',':')).encode()
            self.assertIn(initial,original);broken=original.replace(initial,changed)
            script.write_bytes(broken)
            with self.assertRaisesRegex(generator.Invalid,'saved_source_refused'):
                self.saved_owner(self.owner)
            self.assertEqual(script.read_bytes(),broken);self.assertEqual(record.read_bytes(),saved)
        script,original,record,saved,_=self.saved()
        broken=original.replace(b'"binding":"members_binding"',b'"binding":"missing_binding"')
        self.assertNotEqual(broken,original);script.write_bytes(broken)
        with self.assertRaisesRegex(generator.Invalid,'saved_source_refused'):
            self.saved_owner(self.owner)
        self.assertEqual(script.read_bytes(),broken);self.assertEqual(record.read_bytes(),saved)

    def test_emitted_schema_must_match_original_with_same_declaration_projection(self):
        script,original,record,saved,_=self.saved()
        with self.saved_owner(self.owner) as source:
            declaration=source.declaration();schema=json.loads(declaration.extension)
            schema['title']='Different schema with same CTL projection'
            changed=replace(declaration,extension=json.dumps(schema,ensure_ascii=False,separators=(',',':')))
            self.assertEqual(declaration.fields,changed.fields);self.assertEqual(declaration.candidates,changed.candidates)
            with self.assertRaisesRegex(generator.Invalid,'declaration_native_refused'):
                generator.render_declaration(source.artifact_owner,changed,app='demo')
            with self.assertRaisesRegex(generator.Invalid,'declaration_native_refused'):
                source.render(app='foreign')
            self.assertTrue(source.render(app='demo').startswith('#!/bin/sh'))
        self.assertEqual(script.read_bytes(),original);self.assertEqual(record.read_bytes(),saved)

    def test_saved_roster_record_changes_before_or_during_generation_refuse(self):
        for during in (False,True):
            script,original,record,saved,_=self.saved()
            with self.saved_owner(self.owner) as source:
                declaration=source.declaration();consume=source.artifact_owner.consume_artifact
                def change(declaration,artifact,*,app):
                    result=consume(declaration,artifact,app=app)
                    record.write_bytes(saved+b'\n')
                    return result
                if during:
                    source.artifact_owner.consume_artifact=change
                    with self.assertRaisesRegex(generator.Invalid,'saved_source_changed'):
                        source.render(app='demo')
                else:
                    record.write_bytes(saved+b'\n')
                    with self.assertRaisesRegex(generator.Invalid,'declaration_native_refused'):
                        generator.render_declaration(source.artifact_owner,declaration,app='demo')
                    with self.assertRaisesRegex(generator.Invalid,'saved_source_changed'):
                        source.render(app='demo')
            self.assertEqual(script.read_bytes(),original);self.assertEqual(record.read_bytes(),saved+b'\n')

if __name__=='__main__':unittest.main()
