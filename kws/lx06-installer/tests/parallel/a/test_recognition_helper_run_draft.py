"""Private saved-environment projection, original helper loop and joint preview."""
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
from settings_draft import Invalid

DRAFT, ROOT = prior.DRAFT, prior.ROOT
CAP = 8192 + 24*65 + 1


class Overlay(C.Structure):
    _fields_ = [('size', C.c_size_t), ('count', C.c_size_t), ('bytes', C.c_char*CAP)]


class RecognitionHelperRun(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session',
                  'declare', 'visible', 'apply', 'show', 'original', 'assert_free',
                  'cache_bytes', 'write_cache', 'invoke'):
        locals()[_name] = prior.RecognitionHelperCatalog.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionHelperCatalog.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('run_extract', DRAFT/'extract-helper-run.py')
        cls.run_extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.run_extractor)
        cls.run_pins = cls.run_extractor.extract(cls.helper, cls.work/'helper-run.generated.h')
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-helper-run.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-helper-run.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_HELPER_RUN_FIXTURE']
        cls.build('helper-run.so', ['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'helper-run.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int]
        cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.re_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            ScopedAudit,Gate,C.c_char_p,C.c_char_p,C.POINTER(Root),C.POINTER(C.c_void_p),
            C.POINTER(Overlay),C.c_int]
        cls.lib.rd_fixture.argtypes=[C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            C.c_char_p,C.c_char_p,C.c_int,ScopedAudit,Gate,C.c_char_p,C.c_char_p,
            C.POINTER(Root),C.POINTER(C.c_void_p),C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p]
        cls.run_runners=[];cls.run_outputs=[]
        for name,flags in [('run-project-runner',[]),('run-project-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_HELPER_RUN_PROJECT_RUNNER',*flags]);cls.run_runners.append(cls.work/name)
        cls.build('run-original',['-DREC_HELPER_RUN_ORIGINAL','-Wl,--wrap=setenv,--wrap=execvp'])
        if os.environ.get('LX06_HELPER_RUN_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'helper-run.generated.h',cls.library,
                       *cls.run_runners,cls.work/'run-original']
                Path(os.environ['LX06_HELPER_RUN_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.run_pins,actually_executed_runners=cls.run_outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionHelperCatalog.setUp(self)
        for field in self.schema['fields']:field['env']='LX06_FIXTURE_RUN_'+field['name'].upper()
        self.schema['fields'][0]['type']='textarea'
        self.declare();self.write_cache()

    def project(self, *, audit=None, gate=None, dynamic=1, nested=False):
        errors=[]
        @ScopedAudit
        def review(raw,scope,ctx):
            try:
                for p in (self.lock,self.store/'.lock'):
                    with p.open('rb') as f:
                        with self.assertRaises(BlockingIOError):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertEqual(self.lib.rh_buffers_clear(),1)
                self.assertNotIn(b'fixture_private',raw)
                return 0 if (audit or self.audit)(json.loads(raw)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        out=Overlay();C.memset(C.byref(out),ord('Z'),C.sizeof(out));s=self.session
        rc=self.lib.re_fixture(s.dir,s.parent,s.entry,s.name,s.revision,review,check,
            os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,C.byref(out),dynamic)
        if errors:raise errors[0]
        if rc:self.assertEqual(bytes(out),b'Z'*C.sizeof(out))
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        data=C.string_at(C.addressof(out)+Overlay.bytes.offset,out.size) if rc==0 else b''
        if rc==0:
            self.assertLessEqual(out.size,CAP);self.assertLessEqual(out.count,24)
            self.assertEqual(len(data.split(b'\0'))-1,2*out.count)
            self.assertEqual(bytes(out)[Overlay.bytes.offset+out.size:],b'\0'*(C.sizeof(out)-Overlay.bytes.offset-out.size))
        # The caller owns the private result and must erase it after use.
        C.memset(C.byref(out),0,C.sizeof(out))
        return rc,data

    def original_run(self):
        p=subprocess.run([str(self.work/'run-original'),'run',str(self.script),
            '--never-exec-fixture','fixture-only'],capture_output=True,timeout=10)
        self.assertEqual((p.returncode,p.stderr),(0,b''));return p.stdout

    def store_values(self, **values):
        self.policy(name='target.sh',**values);self.session.load()

    def test_saved_assignments_equal_original_loop_including_password_and_exact_utf8(self):
        self.store_values(label=' 原话 "\\\n中文！ ',credential='fixture_private',count='4',model='fresh',removed='omit')
        before=self.visible();rc,data=self.project();self.assertEqual(rc,0)
        self.assertEqual(data,self.original_run())
        self.assertIn(b'fixture_private\0',data);self.assertNotIn(b'omit',data)
        self.assertEqual(self.visible(),before);self.assert_free()

    def test_missing_record_does_not_overlay_schema_or_environment_defaults(self):
        key='LX06_FIXTURE_RUN_COUNT';old=os.environ.get(key);os.environ[key]='invalid-number'
        try:
            before=self.visible();self.assertEqual(self.project(),(0,b''))
            self.assertEqual(self.original_run(),b'');self.assertEqual(self.visible(),before)
            self.assertEqual(os.environ[key],'invalid-number')
        finally:
            if old is None:os.environ.pop(key,None)
            else:os.environ[key]=old

    def test_explicit_empty_is_emitted_and_absent_values_remain_absent(self):
        self.store_values(label='',credential='')
        rc,data=self.project();self.assertEqual(rc,0);self.assertEqual(data,self.original_run())
        self.assertEqual(data,b'LX06_FIXTURE_RUN_LABEL\0\0LX06_FIXTURE_RUN_CREDENTIAL\0\0')

    def test_fields_without_env_are_validated_but_not_emitted(self):
        del self.schema['fields'][0]['env'];self.declare();self.write_cache()
        self.store_values(label='saved',credential='fixture_private')
        rc,data=self.project();self.assertEqual(rc,0);self.assertEqual(data,self.original_run())
        self.assertEqual(data,b'LX06_FIXTURE_RUN_CREDENTIAL\0fixture_private\0')
        self.store_values(count='99');before=self.visible()
        self.assertLess(self.project()[0],0);self.assertEqual(self.visible(),before)

    def test_same_env_assignments_preserve_original_declaration_order_without_global_mutation(self):
        for f in self.schema['fields']:f['env']='LX06_FIXTURE_RUN_DUPLICATE'
        self.declare();self.write_cache();self.store_values(label='first',count='3',model='fresh')
        before=dict(os.environ);rc,data=self.project();self.assertEqual(rc,0)
        self.assertEqual(data,self.original_run());self.assertEqual(dict(os.environ),before)
        self.assertEqual(data.split(b'\0')[1::2],[b'first',b'3',b'fresh'])

    def test_dynamic_current_is_not_a_saved_override_and_old_entry_refuses_dynamic(self):
        self.write_cache(current=dict(values=dict(model='current-only')))
        self.assertEqual(self.project(),(0,b''));self.assertLess(self.project(dynamic=0)[0],0)
        self.store_values(model='retired');rc,data=self.project();self.assertEqual(rc,0)
        self.assertEqual(data,self.original_run());self.assertIn(b'retired',data)

    def test_full_8192_record_and_2048_field_then_overflow_refuse_without_truncation(self):
        self.store_values(label='x'*2048,credential='fixture_private',count='4')
        raw=json.loads(self.record.read_bytes())
        raw.update(removed1='u'*2048,removed2='u'*2048,removed3='')
        encoded=json.dumps(raw,separators=(',',':')).encode()
        raw['removed3']='u'*(8192-len(encoded));self.record.write_text(json.dumps(raw,separators=(',',':')))
        self.assertEqual(self.record.stat().st_size,8192);self.session.load();before=self.visible()
        self.assertEqual(self.project()[1],self.original_run());self.assertEqual(self.visible(),before)
        self.record.write_bytes(self.record.read_bytes()+b' ')
        self.assertLess(self.project()[0],0)
        self.store_values(label='x'*2049);before=self.visible()
        self.assertLess(self.project()[0],0);self.assertEqual(self.visible(),before)

    def test_24_long_env_names_fit_private_overlay_without_expanding_record_limit(self):
        self.schema['fields']=[dict(name='f'+str(i),label='Field',type='text',
            env='LX06_FIXTURE_'+('X'*49)+f'{i:02d}') for i in range(24)]
        self.schema['actions']=[dict(id='save',label='Save',fields=[f['name'] for f in self.schema['fields']])]
        self.declare();self.store_values(**{'f'+str(i):'x'*300 for i in range(24)})
        before=self.visible();self.assertLessEqual(len(before[0]),8192)
        rc,data=self.project(dynamic=0);self.assertEqual(rc,0)
        self.assertGreater(len(data),8192);self.assertLessEqual(len(data),CAP)
        self.assertEqual(data,self.original_run());self.assertEqual(self.visible(),before)

    def test_no_declaration_and_reserved_fields_refuse_without_stale_singleton(self):
        for name in ('fixture_rec','lx06_ctl_v1'):
            with self.subTest(name=name):
                self.schema['fields']=[dict(name=name,label='Reserved',type='text')]
                self.schema['actions']=[dict(id='save',label='Save',fields=[name])]
                with self.assertRaises(Invalid):self.declare()
                self.assertLess(self.project(dynamic=0)[0],0)
        self.script.write_bytes(b'# LX06-OFFICIALWAKEUP: on\nexit 2\n');self.session.load()
        self.assertLess(self.project(dynamic=0)[0],0)

    def test_corrupt_cache_and_reset_marker_refuse_private_projection(self):
        p=self.cache/'dynamic.json';valid=p.read_bytes();before=self.visible()
        for raw in (b'',b'bad',valid+b'x'):
            p.write_bytes(raw);self.assertLess(self.project()[0],0);self.assertEqual(self.visible(),before)
        p.write_bytes(valid);reset=self.cache/'dynamic.reset';reset.write_bytes(b'');reset.chmod(0o600)
        self.assertLess(self.project()[0],0);self.assertEqual(self.visible(),before)

    def test_audit_revocations_withhold_entire_private_overlay(self):
        for target in ('permission','cache','reset','script','record','binding','peer'):
            with self.subTest(target=target):
                self.declare();self.write_cache();self.store_values(credential='fixture_private')
                held=self.script.read_bytes();allowed=True
                def audit(candidate):
                    nonlocal allowed
                    self.audit(candidate)
                    if target=='permission':allowed=False
                    elif target=='cache':(self.cache/'dynamic.json').unlink()
                    elif target=='reset':
                        p=self.cache/'dynamic.reset';p.write_bytes(b'');p.chmod(0o600)
                    elif target=='script':self.script.write_bytes(held+b'# changed\n')
                    elif target=='record':self.record.write_bytes(b'{}')
                    elif target=='binding':self.binding.write_bytes(b'other.sh\n')
                    else:self.peer(self.persistent,'target.sh',raw=held)
                    return True
                self.assertLess(self.project(audit=audit,gate=lambda:allowed)[0],0);self.assert_free()
                (self.cache/'dynamic.reset').unlink(missing_ok=True)
                (self.persistent/'target.sh').unlink(missing_ok=True)

    def test_late_gate_cache_change_is_checked_after_callback_returns(self):
        audited=False
        def audit(candidate):
            nonlocal audited
            self.audit(candidate);audited=True;return True
        def gate():
            if audited:(self.cache/'dynamic.json').unlink(missing_ok=True)
            return True
        self.store_values(credential='fixture_private')
        self.assertLess(self.project(audit=audit,gate=gate)[0],0)

    def test_projection_does_not_repair_binding_or_advance_revision(self):
        self.store_values(policy={'channels':{'official':{'mode':'off'}}},label='saved')
        before=self.visible();self.assertEqual(self.project()[0],0);self.assertEqual(self.visible(),before)
        # Same loaded revision still supports an explicit, separate transaction.
        self.assertEqual(self.invoke(changes={'official.mode':'off'})[0],0)
        self.assertEqual(self.binding.read_bytes(),b'')

    def test_partial_save_requires_explicit_reload_and_never_replays(self):
        self.lib.ru_io_config(os.fsencode(self.wake),1)
        self.assertEqual(self.invoke(changes={'official.mode':'off'})[0],2)
        before=self.visible();self.assertLess(self.project()[0],0)
        self.lib.ru_io_config(os.fsencode(self.wake),0);self.session.load()
        self.assertEqual(self.project()[0],0);self.assertEqual(self.visible(),before)

    def test_nested_request_cannot_reset_outer_helper_or_private_output(self):
        self.store_values(credential='fixture_private')
        def audit(candidate):
            self.audit(candidate);self.assertLess(self.project(nested=True)[0],0);return True
        self.assertEqual(self.project(audit=audit)[0],0)

    def test_observed_allocation_failures_withhold_output_and_release_every_owner(self):
        self.store_values(credential='fixture_private');self.lib.ro_fault(0)
        self.assertEqual(self.project()[0],0);count=self.lib.ro_memory(0)
        baseline=len(os.listdir('/proc/self/fd'));before=self.visible()
        for at in range(1,count+1):
            self.lib.ro_fault(at);self.assertLess(self.project()[0],0)
            self.assertEqual(self.visible(),before);self.assertEqual(len(os.listdir('/proc/self/fd')),baseline)
        self.lib.ro_fault(0)

    def test_extractor_refuses_source_drift_and_existing_output(self):
        with self.assertRaises(ValueError):self.run_extractor.extract(self.helper,self.work/'helper-run.generated.h')
        changed=self.work/'changed-run-source.c';changed.write_bytes(self.helper.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.run_extractor.extract(changed,self.work/'changed-run.generated.h')

    def test_native_normal_and_sanitizer_saved_only_projection_and_revocations(self):
        for binary in self.run_runners:
            p=subprocess.run([str(binary),str(self.work)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'},timeout=90)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(p.stderr,'')
            self.assertIn('20 run-projection cycles; cases=140',p.stdout)
            self.run_outputs.append(dict(binary=binary.name,stdout=p.stdout.strip()))


if __name__=='__main__':unittest.main()
