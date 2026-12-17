"""A13 initial object contract, original extension parser, native B consumer."""
import copy
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
GENERATOR = ROOT/'kws/lx06-installer/scripts/bridge-generator'
sys.path.insert(0,str(GENERATOR))
from extension_objects_draft import Objects, Origin, Consumer, Nfc, origin
from settings_draft import Invalid


def encoded(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()


def flows(n=1,steps=1):
    return dict(version=1,flows=[dict(name='sample'+str(i),inputs={'TEXT':{'type':'string','max':32}},
        steps=[dict(id='s'+str(s),action='sample.play',params={'text':{'$ref':'input.TEXT'}})
               for s in range(steps)],output={'$ref':'steps.s0.text'}) for i in range(n)])


def build(work):
    work=Path(work);web=ROOT/'kws/lx06-installer/hooks/webd'
    flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function',
           '-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE',
           '-I'+str(web),'-I'+str(DRAFT)]
    flags += ['-DARGTYPE=4','-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75'),
              '-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/headers')]
    sources=[str(DRAFT/'test-extension-objects.c'),str(DRAFT/'extension-objects.c'),str(DRAFT/'ctl-config.c')]
    sources += list(map(str,[DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']))
    commands=[]
    for name,extra in [('objects.so',['-shared','-fPIC']),('objects-native',['-DEO_NATIVE_RUNNER']),
                      ('objects-asan',['-DEO_NATIVE_RUNNER','-O1','-g','-fsanitize=address,undefined',
                                      '-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
        command=[*flags,*extra,*sources,'-o',str(work/name)]
        result=subprocess.run(command,capture_output=True,text=True,timeout=90)
        if result.returncode:raise AssertionError(result.stderr)
        commands.append(command)
    return commands


def emit_report(cls,package):
    folder=os.environ.get('LX06_T267_REPORT_DIR')
    if not folder:return
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.work.iterdir()
           if p.is_file() and (p.suffix in ('.so','.h','.json') or p.name.endswith(('-native','-asan')))}
    Path(folder,package+'.json').write_text(json.dumps(dict(fixture_only=True,
        package=package,commands=cls.commands,artifacts_sha256=files,
        native_runs=getattr(cls,'native_runs',[]),original_http_extraction=getattr(cls,'http_pins',{}),
        runtime_authorized=False),indent=2)+'\n')


class FlowObjects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='lx06-t267-objects-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work=Path(cls.temp.name);cls.commands=build(cls.work)
        cls.library=cls.work/'objects.so'
        cls.native_runs=[]

    @classmethod
    def tearDownClass(cls):emit_report(cls,'A13-object')

    def setUp(self):
        self.owner=Objects(self.library,fixture_only=True)
        self.addCleanup(self.owner.close)

    def load(self,value,revision=1):
        raw=value if type(value) is bytes else encoded(value)
        source=origin(b'#!/bin/sh\n# retained fixture\n',b'{}',raw,revision)
        self.owner.load(raw,source)
        return source

    def test_typed_native_b_consumer_16_by_16_and_immutable_python_copy(self):
        source=self.load(flows(16,16))
        self.owner.lib.eo_test_flow_consume.argtypes=[C.c_void_p,C.POINTER(Origin)]
        self.assertEqual(self.owner.lib.eo_test_flow_consume(self.owner.handle,C.byref(source)),256)
        view=self.owner.consume(source)
        with self.assertRaises(TypeError):view['version']=2
        with self.assertRaises(TypeError):view['flows'][0]['steps'][0]['id']='replacement'
        self.assertEqual(view['flows'][0]['steps'][0]['params']['text']['$ref'],'input.TEXT')

    def test_failed_replacement_keeps_original_and_accepted_revision_revokes(self):
        old=self.load(flows())
        with self.assertRaises(Invalid):self.load(flows(17),2)
        self.assertEqual(self.owner.consume(old)['version'],1)
        new=self.load(flows(2),2)
        with self.assertRaises(Invalid):self.owner.consume(old)
        self.assertEqual(len(self.owner.consume(new)['flows']),2)
        self.assertEqual(self.owner.lib.eo_revoke(self.owner.handle),0)
        with self.assertRaises(Invalid):self.owner.consume(new)
        with self.assertRaises(Invalid):self.load(flows(2),2)

    def test_exact_32k_carrier_and_separate_8192_byte_record_binding(self):
        raw=encoded(flows());raw+=b' '*(32768-len(raw))
        record=b' '*(8192-2)+b'{}'
        source=origin(b'retained',record,raw,1);self.owner.load(raw,source)
        wrong=Origin.from_buffer_copy(source);wrong.settings=b'd'*64
        with self.assertRaises(Invalid):self.owner.consume(wrong)
        with self.assertRaises(Invalid):origin(b'retained',record+b' ',raw,2)
        with self.assertRaises(Invalid):self.load(raw+b' ',2)
        self.assertEqual(len(self.owner.consume(source)['flows']),1)

    def test_nfc_duplicate_names_identifiers_and_complete_limits(self):
        good=flows();good['flows'][0]['name']='示例流程';self.load(good)
        for bad in ['e\u0301','a/b','a:b','a\\b','x\x7f','x'*33,'']:
            value=flows();value['flows'][0]['name']=bad
            with self.subTest(name=repr(bad)),self.assertRaises(Invalid):self.load(value,2)
        for value in (flows(17),flows(1,17),flows(1,0)):
            with self.assertRaises(Invalid):self.load(value,2)
        value=flows(2);value['flows'][1]['name']=value['flows'][0]['name']
        with self.assertRaises(Invalid):self.load(value,2)

    def test_strict_duplicates_unknown_types_and_malformed_scalars(self):
        self.load(flows())
        for raw in [b'{"version":1,"version":1,"flows":[]}',b'{"version":true,"flows":[]}',
                    b'{"version":01,"flows":[]}',b'{"version":1.0,"flows":[]}',
                    b'{"version":1,"flows":[],"ignored":{}}',b'{"version":1,"flows":[],"x":"\\u0000"}',
                    b'{"version":1,"flows":[],"x":"\\ud800"}',b'{"version":1,"flows":[]}\v',
                    b'{"version":1,"flows":["\xff"]}']:
            with self.subTest(raw=raw),self.assertRaises(Invalid):self.load(raw,2)

    def test_unicode_c1_control_names_refuse_and_keep_original(self):
        source=self.load(flows())
        for cp in range(0x80,0xa0):
            value=flows();value['flows'][0]['name']='sample'+chr(cp)
            for raw in (encoded(value),json.dumps(value,ensure_ascii=True).encode()):
                with self.subTest(codepoint=hex(cp),escaped=b'\\u' in raw):
                    with self.assertRaises(Invalid):self.load(raw,2)
                    self.assertEqual(self.owner.consume(source)['flows'][0]['name'],'sample0')
        value=flows();value['flows'][0]['name']='sample\u00a0\u00a1'
        self.load(value,2)

    def test_empty_unknown_keys_refuse_at_each_schema_object_and_keep_original(self):
        revision=1
        value=flows();step=value['flows'][0]['steps'][0]
        step.update(policy='force-restart',restart={'action':'sample.restart'},
                    fallback={'action':'sample.fallback'},precondition=probe(),done=probe(),
                    retry={'max_attempts':2,'backoff_ms':300},audio={'mic':'close'})
        paths=[(),('flows',0),('flows',0,'inputs','TEXT'),('flows',0,'steps',0)]
        paths += [('flows',0,'steps',0,key) for key in
                  ('restart','fallback','precondition','done','retry','audio')]
        paths += [('flows',0,'steps',0,key,'all',0) for key in ('precondition','done')]
        for path in paths:
            for unknown in (None,{},[]):
                source=self.load(flows(),revision)
                bad=copy.deepcopy(value);node=bad
                for key in path:node=node[key]
                node['']=unknown
                with self.subTest(path=path,value=unknown):
                    with self.assertRaises(Invalid):self.load(bad,revision+1)
                    self.assertEqual(self.owner.consume(source)['flows'][0]['name'],'sample0')
                revision+=2
        # Empty string values are valid; only the undeclared empty key is refused.
        value['flows'][0]['steps'][0]['params']['text']=''
        value['flows'][0]['output']=''
        self.assertEqual(self.owner.consume(self.load(value,revision))['flows'][0]['output'],'')

    def test_references_prior_success_only_no_skip_output_or_deep_paths(self):
        for ref in ('steps.s1.text','steps.s0.json.deep.path','input.MISSING','steps.s0.json'):
            value=flows(1,2);value['flows'][0]['steps'][0]['params']['text']={'$ref':ref}
            with self.subTest(ref=ref),self.assertRaises(Invalid):self.load(value)
        value=flows(1,2);value['flows'][0]['steps'][1]['params']['text']={'$ref':'steps.s0.json.title'}
        self.load(value)
        value['flows'][0]['steps'][0].update(policy='skip-if-done',done=probe())
        with self.assertRaises(Invalid):self.load(value,2)

    def test_enhanced_fields_preserved_but_never_capability_authority(self):
        value=flows();step=value['flows'][0]['steps'][0]
        step.update(policy='force-restart',restart={'action':'sample.restart'},precondition=probe(),
                    done=probe(),timeout_ms=25000,retry={'max_attempts':2,'backoff_ms':300})
        source=self.load(value);view=self.owner.consume(source)
        self.assertEqual(view['flows'][0]['steps'][0]['done']['all'][0]['equals'],True)
        for key,bad in [('timeout_ms',True),('policy','ignored'),('restart',{'action':'sample.restart','target':'other'}),
                        ('done',dict(probe(),interval_ms=99)),('retry',{'max_attempts':4,'backoff_ms':0})]:
            changed=copy.deepcopy(value);changed['flows'][0]['steps'][0][key]=bad
            with self.subTest(key=key),self.assertRaises(Invalid):self.load(changed,2)

    def test_native_normal_and_sanitizer_lifecycles(self):
        path=self.work/'full.json';path.write_bytes(encoded(flows(16,16)))
        for name in ('objects-native','objects-asan'):
            result=subprocess.run([str(self.work/name),str(path)],capture_output=True,text=True,timeout=60,
                                  env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'})
            self.native_runs.append(dict(command=[str(self.work/name),str(path)],exit_code=result.returncode,
                                         stdout=result.stdout,stderr=result.stderr))
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('20 typed 16x16',result.stdout)

    def test_unicode_owner_callback_cannot_reenter_or_revoke_parse(self):
        observed=[]
        @Nfc
        def reenter(_,name):
            observed.append(self.owner.lib.eo_revoke(self.owner.handle))
            return int(name.startswith(b'sample'))
        raw=encoded(flows());source=origin(b'retained',b'{}',raw,1)
        self.assertEqual(self.owner.lib.eo_load(self.owner.handle,raw,len(raw),1,C.byref(source),reenter,None),0)
        self.assertEqual(observed,[-1])
        self.assertEqual(self.owner.consume(source)['version'],1)


def probe():
    return dict(action='sample.inspect',all=[dict(field='json.ready',equals=True)],
                timeout_ms=3000,interval_ms=300,max_attempts=3)


if __name__=='__main__':unittest.main()
