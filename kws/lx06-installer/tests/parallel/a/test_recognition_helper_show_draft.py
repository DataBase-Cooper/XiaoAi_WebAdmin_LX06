"""Original helper public projection over the retained joint read-only scope."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_helper_save_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root
from settings_draft import Invalid

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class RecognitionHelperShow(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session',
                  'declare', 'visible', 'apply'):
        locals()[_name] = prior.RecognitionHelperSave.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionHelperSave.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('show_extract', DRAFT/'extract-helper-show.py')
        cls.show_extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.show_extractor)
        cls.show_pins = cls.show_extractor.extract(cls.helper, cls.work/'helper-show.generated.h')
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-helper-show.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-helper-show.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_HELPER_SHOW_FIXTURE']
        cls.build('helper-show.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'helper-show.so';cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int]*3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_io_config.argtypes = [C.c_char_p, C.c_int]
        cls.lib.rh_fixture_apply.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
            C.c_void_p, C.c_void_p, C.c_size_t, C.c_char_p, C.c_char_p, C.c_int, C.c_int,
            ScopedAudit, Gate, C.c_char_p, C.c_char_p, C.POINTER(Root), C.POINTER(C.c_void_p),
            C.c_void_p, C.c_void_p, C.POINTER(prior.prior.Receipt)]
        cls.lib.rs_fixture_show.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
            C.c_void_p, ScopedAudit, Gate, C.c_char_p, C.c_char_p, C.POINTER(Root),
            C.POINTER(C.c_void_p), C.c_void_p, C.c_void_p, C.c_void_p]
        cls.show_runners=[];cls.show_outputs=[]
        for name, flags in [('show-runner', []), ('show-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_HELPER_SHOW_RUNNER',*flags]);cls.show_runners.append(cls.work/name)
        cls.build('show-original',['-DREC_HELPER_SHOW_ORIGINAL'])
        if os.environ.get('LX06_HELPER_SHOW_REPORT'):
            def report():
                paths=[cls.wrapper, cls.work/'helper-show.generated.h', cls.library,
                       *cls.show_runners, cls.work/'show-original']
                Path(os.environ['LX06_HELPER_SHOW_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.show_pins, actually_executed_runners=cls.show_outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionHelperSave.setUp(self)

    def show(self, audit=None, gate=None, nested=False):
        errors=[]
        @ScopedAudit
        def review(data, scope, ctx):
            try:
                with self.lock.open('rb') as f:
                    with self.assertRaises(BlockingIOError):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertEqual(self.lib.rh_buffers_clear(),1)
                return 0 if (audit or self.audit)(json.loads(data)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        buffers=[C.create_string_buffer(b'Z'*8193,8193) for _ in range(3)];s=self.session
        rc=self.lib.rs_fixture_show(s.dir,s.parent,s.entry,s.name,s.revision,review,check,
            os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,*buffers)
        if errors:raise errors[0]
        if rc:self.assertEqual([b.raw for b in buffers],[b'Z'*8193]*3)
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,[b.value for b in buffers]

    def original(self):
        p=subprocess.run([str(self.work/'show-original'),'show',str(self.script)],
            capture_output=True,env={k:v for k,v in os.environ.items() if k!='LX06_EXTENSION_DIR'},timeout=10)
        self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout)
        return p.stdout.rstrip(b'\n')

    def assert_free(self):
        for p in (self.lock,self.store/'.lock'):
            with p.open('rb') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_missing_record_uses_original_defaults_without_persisting_them(self):
        before=self.visible();rc,views=self.show()
        self.assertEqual(rc,0);self.assertEqual(views[0],self.original())
        self.assertEqual(json.loads(views[0])['values'],dict(label='fixture default',count='2'))
        self.assertEqual(self.visible(),before);self.assertFalse(self.record.exists());self.assert_free()

    def test_saved_public_bytes_equal_original_and_private_values_are_not_disclosed(self):
        self.schema['fields'][0]['type']='textarea';self.declare()
        self.policy(name='target.sh',label='Saved "text"\n中文',credential='fixture_private',removed='hidden')
        self.session.load();before=self.visible();rc,views=self.show()
        self.assertEqual(rc,0);self.assertEqual(views[0],self.original())
        self.assertEqual(json.loads(views[0])['values'],dict(label='Saved "text"\n中文',count='2'))
        for view in views:self.assertNotIn(b'fixture_private',view);self.assertNotIn(b'hidden',view)
        self.assertEqual(self.visible(),before)

    def test_explicit_empty_overrides_default_while_password_only_declaration_is_empty_public(self):
        self.policy(name='target.sh',label='');self.session.load()
        self.assertEqual(json.loads(self.show()[1][0])['values']['label'],'')
        self.schema['fields']=self.schema['fields'][1:2]
        self.schema['actions']=[dict(id='save',label='Save',fields=['credential'])]
        self.declare();self.policy(name='target.sh',credential='fixture_private');self.session.load()
        rc,views=self.show();self.assertEqual(rc,0)
        self.assertEqual(json.loads(views[0])['values'],{});self.assertEqual(views[0],self.original())

    def test_environment_defaults_are_validated_and_do_not_become_saved_overrides(self):
        self.schema['fields'][2]['env']='LX06_FIXTURE_HELPER_COUNT';self.declare()
        try:
            os.environ['LX06_FIXTURE_HELPER_COUNT']='99';self.assertLess(self.show()[0],0)
            os.environ['LX06_FIXTURE_HELPER_COUNT']='4';rc,views=self.show()
            self.assertEqual(rc,0);self.assertEqual(views[0],self.original())
            self.assertEqual(json.loads(views[0])['values']['count'],'4');self.assertFalse(self.record.exists())
        finally:os.environ.pop('LX06_FIXTURE_HELPER_COUNT',None)

    def test_bad_known_stored_value_refuses_even_though_there_is_nothing_to_save(self):
        self.policy(name='target.sh',count='99');self.session.load();before=self.visible()
        self.assertLess(self.show()[0],0);self.assertEqual(self.visible(),before)

    def test_read_does_not_repair_official_binding_or_advance_loaded_revision(self):
        self.policy(name='target.sh',policy={'channels':{'official':{'mode':'off'}}})
        self.session.load();before=self.visible()
        self.assertEqual(self.show()[0],0);self.assertEqual(self.visible(),before)
        rc,receipt=self.apply(changes={'official.mode':'off'})
        self.assertEqual(rc,0);self.assertEqual(receipt.attempted,1);self.assertEqual(self.binding.read_bytes(),b'')

    def test_partial_save_requires_explicit_reload_before_observation_without_repair(self):
        self.lib.ru_io_config(os.fsencode(self.wake),1)
        self.assertEqual(self.apply(changes={'official.mode':'off'})[0],2)
        before=self.visible();self.assertLess(self.show()[0],0)
        self.lib.ru_io_config(os.fsencode(self.wake),0);self.session.load()
        rc,views=self.show();self.assertEqual(rc,0)
        self.assertEqual(json.loads(views[0])['values']['label'],'fixture edited')
        self.assertEqual(self.visible(),before)

    def test_loaded_record_target_and_selected_directory_changes_refuse(self):
        self.policy(name='target.sh',label='newer');before=self.visible()
        self.assertLess(self.show()[0],0);self.assertEqual(self.visible(),before)
        self.session.load();self.peer(self.persistent,'target.sh',raw=self.script.read_bytes())
        self.assertLess(self.show()[0],0);self.assertEqual(self.visible(),before)

    def test_peer_validation_is_not_bypassed_by_read_only_request(self):
        self.peer(self.persistent,raw=b'# LX06-PHONE-APPS: last\n# LX06-LAST-CTL: play{query} => play q={query}\nexit 2\n')
        self.policy(policy={'recognition':{'regex_enabled':False}});before=self.visible()
        self.assertLess(self.show()[0],0);self.assertEqual(self.visible(),before);self.assertEqual(self.audits,0)

    def test_permission_and_source_changes_during_locked_audit_withhold_all_views(self):
        for target in ('permission','script','peer','record','binding','selection'):
            with self.subTest(target=target):
                self.setUp();p=self.peer(self.persistent);allowed=True
                def audit(candidate):
                    nonlocal allowed
                    self.audit(candidate)
                    if target=='permission':allowed=False
                    elif target=='script':self.script.write_bytes(self.script.read_bytes()+b'# change\n')
                    elif target=='peer':p.write_bytes(p.read_bytes()+b'# change\n')
                    elif target=='record':self.policy(name='target.sh',label='newer')
                    elif target=='binding':self.binding.write_bytes(b'other.sh\n')
                    else:self.peer(self.persistent,'target.sh',raw=self.script.read_bytes())
                    return True
                self.assertLess(self.show(audit,lambda:allowed)[0],0);self.assert_free()
                self.assertEqual(self.record.exists(),target=='record')

    def test_lock_contention_withholds_output_and_releases_other_scopes(self):
        for p in (self.lock,self.store/'.lock'):
            with self.subTest(path=p),p.open('rb') as f:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);self.assertLess(self.show()[0],0)
        self.assertEqual(self.show()[0],0);self.assert_free()

    def test_nested_show_and_save_refuse_without_clobbering_outer_projection(self):
        def audit(candidate):
            self.audit(candidate);self.assertLess(self.show(nested=True)[0],0)
            self.assertLess(self.apply(nested=True)[0],0);return True
        rc,views=self.show(audit);self.assertEqual(rc,0);self.assertEqual(views[0],self.original())
        self.assertFalse(self.record.exists())

    def test_missing_reserved_and_dynamic_schema_refuse_without_previous_values_leaking(self):
        self.policy(name='target.sh',credential='fixture_private');self.session.load();self.assertEqual(self.show()[0],0)
        self.script.write_bytes(b'# LX06-OFFICIALWAKEUP: on\nexit 2\n');self.session.load()
        self.assertLess(self.show()[0],0)
        self.schema['fields'].append(dict(name='fixture_rec',label='Forbidden',type='text',default='{}'))
        with self.assertRaises(Invalid):self.declare()
        self.assertLess(self.show()[0],0)
        self.schema['fields'].pop();self.schema['fields'].append(dict(name='model',label='Model',type='select',dynamic=True,options=['fixture']))
        self.declare();before=self.visible();self.assertLess(self.show()[0],0);self.assertEqual(self.visible(),before)
        self.schema['fields'].pop();self.declare();self.assertEqual(self.show()[0],0)

    def test_full_record_8192_bytes_is_observed_without_unknown_field_disclosure(self):
        head=b'{"label":"stored","opaque":"';tail=b'"}'
        self.record.write_bytes(head+b'x'*(8192-len(head)-len(tail))+tail);self.record.chmod(0o600)
        self.session.load();before=self.visible();rc,views=self.show()
        self.assertEqual(rc,0);self.assertEqual(views[0],self.original());self.assertEqual(self.visible(),before)

    def test_large_defaults_public_output_overflow_refuses_instead_of_truncating(self):
        self.schema['fields']=[dict(name='f'+str(i),label='Text',type='text',env='LX06_FIXTURE_SHOW_TEXT') for i in range(5)]
        self.schema['actions']=[dict(id='save',label='Save',fields=[f['name'] for f in self.schema['fields']])]
        self.declare()
        try:
            os.environ['LX06_FIXTURE_SHOW_TEXT']='x'*2048
            before=self.visible();self.assertLess(self.show()[0],0);self.assertEqual(self.visible(),before)
            os.environ['LX06_FIXTURE_SHOW_TEXT']='x'*1000;rc,views=self.show()
            self.assertEqual(rc,0);self.assertEqual(views[0],self.original());self.assertFalse(self.record.exists())
        finally:os.environ.pop('LX06_FIXTURE_SHOW_TEXT',None)

    def test_public_output_exact_8192_then_one_byte_overflow_preserves_record(self):
        fields=[dict(name='field_'+c,label='Text',type='text',env='LX06_FIXTURE_SHOW_'+c.upper()) for c in 'abcd']
        self.schema['fields']=fields
        self.schema['actions']=[dict(id='save',label='Save',fields=[f['name'] for f in fields])]
        self.declare()
        try:
            for f in fields:os.environ[f['env']]='x'
            rc,views=self.show();self.assertEqual(rc,0);overhead=len(views[0])-4
            remaining=8192-overhead-3*2048;self.assertTrue(0<remaining<2048)
            for f in fields[:3]:os.environ[f['env']]='x'*2048
            os.environ[fields[3]['env']]='x'*remaining
            rc,views=self.show();self.assertEqual(rc,0);self.assertEqual(len(views[0]),8192)
            self.assertEqual(views[0],self.original());self.assertFalse(self.record.exists())
            os.environ[fields[3]['env']]+='x';self.assertLess(self.show()[0],0)
            self.assertFalse(self.record.exists());self.assert_free()
        finally:
            for f in fields:os.environ.pop(f['env'],None)

    def test_observed_allocation_failures_withhold_views_and_clear_private_buffers(self):
        self.lib.ro_fault(0);self.assertEqual(self.show()[0],0);count=self.lib.ro_memory(0)
        for at in range(1,count+1):
            self.lib.ro_fault(at);before=self.visible();self.assertLess(self.show()[0],0)
            self.assertEqual(self.visible(),before);self.assert_free()
        self.lib.ro_fault(0)

    def test_extractor_source_pin_private_destination_and_fixture_guard(self):
        changed=self.work/'changed-show-helper.c';changed.write_bytes(self.helper.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.show_extractor.extract(changed,self.work/'bad-show.generated.h')
        with self.assertRaises(ValueError):self.show_extractor.extract(self.helper,self.helper)
        source=self.work/'forbidden-show.c';source.write_text('#include "'+str(DRAFT/'recognition-helper-show.inc')+'"\n')
        p=subprocess.run(['gcc','-fsyntax-only',str(source)],capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0);self.assertIn('recognition helper show is fixture-only',p.stderr)

    def test_native_normal_and_sanitizer_cycles_enter_real_read_only_owner(self):
        for binary in self.show_runners:
            p=subprocess.run([str(binary),str(self.work)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'},timeout=90)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(p.stderr,'')
            self.assertIn('20 show cycles; cases=100',p.stdout)
            self.show_outputs.append(dict(binary=binary.name,stdout=p.stdout.strip()))


if __name__=='__main__':unittest.main()
