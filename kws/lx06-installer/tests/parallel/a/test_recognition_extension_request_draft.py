"""Original extension request validation inside the retained joint owner."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_helper_catalog_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class RecognitionExtensionRequest(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session',
                  'declare','visible','invoke','assert_free','cache_bytes','write_cache'):
        locals()[_name] = prior.RecognitionHelperCatalog.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionHelperCatalog.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('request_extract',DRAFT/'extract-extension-request.py')
        cls.extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.api=ROOT/'kws/lx06-installer/hooks/webd/app-extension-api.h'
        cls.pins=cls.extractor.extract(cls.api,cls.work/'extension-request.generated.h')
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-extension-request.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-extension-request.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_EXTENSION_REQUEST_FIXTURE']
        cls.build('extension-request.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'extension-request.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int]
        cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.ra_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            C.c_void_p,C.c_size_t,ScopedAudit,Gate,C.c_char_p,C.c_char_p,
            C.POINTER(Root),C.POINTER(C.c_void_p),C.c_void_p,C.c_int]
        cls.runners=[];cls.outputs=[]
        for name,flags in [('request-runner',[]),('request-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_REQUEST_RUNNER',*flags]);cls.runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_REQUEST_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-request.generated.h',cls.library,*cls.runners]
                Path(os.environ['LX06_EXTENSION_REQUEST_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.pins,actually_executed_runners=cls.outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionHelperCatalog.setUp(self)
        self.schema['actions'].append(dict(id='connect',label='Connect',fields=['model','credential']))
        self.declare();self.write_cache()

    def observe(self,raw=None,*,audit=None,gate=None,dynamic=1,nested=False):
        errors=[]
        @ScopedAudit
        def review(raw,scope,ctx):
            try:
                for p in (self.lock,self.store/'.lock'):
                    with p.open('rb') as fd:
                        with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertEqual(self.lib.rh_buffers_clear(),1)
                self.assertNotIn(b'fixture_private',raw)
                return 0 if (audit or self.audit)(json.loads(raw)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        if raw is None:raw=self.request()
        s=self.session;out=C.create_string_buffer(b'Z'*33,33)
        source=(C.c_char*len(raw)).from_buffer_copy(raw)
        rc=self.lib.ra_fixture(s.dir,s.parent,s.entry,s.name,s.revision,source,len(raw),review,check,
            os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,out,dynamic)
        if errors:raise errors[0]
        if rc:self.assertEqual(out.raw,b'Z'*33)
        else:self.assertEqual(out.raw[len(out.value):],b'\0'*(33-len(out.value)))
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,out.value

    def request(self,**kwargs):
        obj=dict(name='target.sh',action='connect',values=dict(model='fresh',credential='fixture_private'))
        obj.update(kwargs);return json.dumps(obj,ensure_ascii=False).encode()

    def test_valid_action_observation_is_repeatable_and_zero_write(self):
        before=(self.visible(),(self.cache/'dynamic.json').read_bytes())
        self.assertEqual(self.observe(),(0,b'connect'));self.assertEqual(self.observe(),(0,b'connect'))
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
        self.assert_free()

    def test_original_request_rejects_missing_extra_wrong_type_duplicate_and_unknown_fields(self):
        for values in ({},{'model':'fresh'},{'model':'fresh','credential':'','count':'3'},
                       {'model':True,'credential':''},{'model':'not-listed','credential':''}):
            self.assertLess(self.observe(self.request(values=values))[0],0)
        for raw in (b'{"name":"target.sh","action":"connect","values":{"model":"fresh","model":"other","credential":""}}',
                    self.request()+b'garbage',b'[]',b'{}'):
            self.assertLess(self.observe(raw)[0],0)

    def test_name_is_mandatory_safe_and_bound_to_loaded_target(self):
        for name in ('peer.sh','../target.sh','',None,42):
            self.assertLess(self.observe(self.request(name=name))[0],0)
        raw=json.loads(self.request());del raw['name']
        self.assertLess(self.observe(json.dumps(raw).encode())[0],0)

    def test_only_declared_action_and_its_exact_fields_are_accepted(self):
        self.assertLess(self.observe(self.request(action='unknown'))[0],0)
        self.assertLess(self.observe(self.request(action='save'))[0],0)
        fields={f['name']:('fresh' if f['name']=='model' else '3' if f['name']=='count' else '')
                for f in self.schema['fields']}
        self.assertEqual(self.observe(self.request(action='save',values=fields)),(0,b'save'))
        # A save identifier is still just preflight: it cannot edit settings.
        self.assertFalse(self.record.exists())

    def test_legacy_barge_field_and_environment_alias_both_refuse(self):
        for field in (dict(name='MODEL_BARGE_ANY',env='LX06_FIXTURE_BARGE'),
                      dict(name='barge_alias',env='MODEL_BARGE_ANY')):
            self.schema['fields'].append(dict(label='Legacy',type='text',**field))
            self.schema['actions'][-1]['fields'].append(field['name']);self.declare();self.write_cache()
            self.assertLess(self.observe(self.request(values=dict(model='fresh',credential='',**{field['name']:'1'})))[0],0)
            self.schema['fields'].pop();self.schema['actions'][-1]['fields'].pop()

    def test_invalid_utf8_embedded_nul_and_request_capacity_refuse(self):
        for raw in (b'',self.request()+b'\0',self.request().replace(b'fresh',b'\xff'),b'x'*8193):
            self.assertLess(self.observe(raw)[0],0)

    def test_static_schema_uses_original_seed_options_without_cache(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare()
        self.assertEqual(self.observe(self.request(values=dict(model='seed',credential='')),dynamic=0),(0,b'connect'))
        self.assertLess(self.observe(dynamic=0)[0],0)

    def test_dynamic_schema_cannot_bypass_explicit_cache_borrower(self):
        self.assertLess(self.observe(dynamic=0)[0],0)

    def test_missing_stale_corrupt_reset_cache_and_missing_environment(self):
        p=self.cache/'dynamic.json';p.unlink()
        self.assertLess(self.observe()[0],0)
        self.assertEqual(self.observe(self.request(values=dict(model='seed',credential=''))),(0,b'connect'))
        self.write_cache(declaration=b'{"version":0}')
        self.assertLess(self.observe()[0],0)
        p.write_bytes(b'bad');self.assertLess(self.observe()[0],0)
        self.write_cache();reset=self.cache/'dynamic.reset';reset.write_bytes(b'');reset.chmod(0o600)
        self.assertLess(self.observe()[0],0);reset.unlink()
        os.environ.pop('LX06_EXTENSION_DIR');self.assertLess(self.observe()[0],0)

    def test_cache_change_after_audit_withholds_identifier(self):
        before=self.visible()
        def audit(candidate):
            self.audit(candidate);(self.cache/'dynamic.json').unlink();return True
        self.assertLess(self.observe(audit=audit)[0],0);self.assertEqual(self.visible(),before)

    def test_late_permission_revocation_withholds_identifier(self):
        audited=False
        def audit(candidate):
            nonlocal audited
            audited=True;return self.audit(candidate)
        self.assertLess(self.observe(audit=audit,gate=lambda:not audited)[0],0)

    def test_record_script_and_peer_snapshots_are_not_replaced_by_request(self):
        self.policy(name='target.sh',label='changed');self.assertLess(self.observe()[0],0)
        self.session.load();self.assertEqual(self.observe(),(0,b'connect'))
        def audit(candidate):self.audit(candidate);self.peer(self.uploads);return True
        self.assertLess(self.observe(audit=audit)[0],0)
        self.script.chmod(0o666);self.assertLess(self.observe()[0],0)

    def test_observation_does_not_apply_saved_defaults_or_repair_official_binding(self):
        self.policy(name='target.sh',count='99',credential='fixture_private',
                    policy={'channels':{'official':{'mode':'off'}}});self.session.load()
        before=self.visible();self.assertEqual(self.observe(),(0,b'connect'))
        self.assertEqual(self.visible(),before);self.assertNotEqual(self.binding.read_bytes(),b'')

    def test_nested_request_refuses_without_corrupting_outer_observation(self):
        def audit(candidate):
            self.assertLess(self.observe(nested=True)[0],0);return self.audit(candidate)
        self.assertEqual(self.observe(audit=audit),(0,b'connect'))

    def test_maximum_identifier_and_empty_action_fields_use_original_registry(self):
        identifier='a'*32
        self.schema['actions'].append(dict(id=identifier,label='Empty fields',fields=[]))
        self.declare();self.write_cache()
        self.assertEqual(self.observe(self.request(action=identifier,values={})),(0,identifier.encode()))
        self.assertLess(self.observe(self.request(action=identifier+'a',values={}))[0],0)

    def test_observed_allocation_failures_preserve_output_and_release_all_owners(self):
        self.lib.ro_fault(0);self.assertEqual(self.observe(),(0,b'connect'))
        count=self.lib.ro_memory(0);baseline=len(os.listdir('/proc/self/fd'));before=self.visible()
        self.assertGreater(count,0)
        for at in range(1,count+1):
            self.lib.ro_fault(at);self.assertLess(self.observe()[0],0)
            self.assertEqual(self.visible(),before);self.assertEqual(len(os.listdir('/proc/self/fd')),baseline)
        self.lib.ro_fault(0)

    def test_extraction_rejects_source_drift_or_existing_non_tmp_output(self):
        changed=self.work/'changed-api.h';changed.write_bytes(self.api.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.extractor.extract(changed,self.work/'reject.h')
        for p in (self.work/'extension-request.generated.h',ROOT/'_input/reject-request.h'):
            with self.assertRaises(ValueError):self.extractor.extract(self.api,p)

    def test_native_and_sanitized_lifecycles(self):
        for runner in self.runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,env=env,timeout=30)
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout)
            self.assertIn(b'cases=160',p.stdout)
            self.outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))


if __name__=='__main__':unittest.main()
