"""Dynamic has-options observes the retained joint owner; no cache mutation."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_recognition_helper_catalog_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class RecognitionHelperOptions(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session',
                  'declare','visible','invoke','assert_free','cache_bytes','write_cache'):
        locals()[_name] = prior.RecognitionHelperCatalog.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionHelperCatalog.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('options_extract',DRAFT/'extract-helper-options.py')
        cls.options_extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.options_extractor)
        cls.options_pins=cls.options_extractor.extract(cls.helper,cls.work/'helper-options.generated.h')
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-helper-options.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-helper-options.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_HELPER_OPTIONS_FIXTURE']
        cls.build('helper-options.so',['-shared','-fPIC','-Wl,-z,defs'])
        cache_lib=cls.lib
        cls.library=cls.work/'helper-options.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rd_fixture.argtypes=cache_lib.rd_fixture.argtypes
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int]
        cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.rho_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            ScopedAudit,Gate,C.c_char_p,C.c_char_p,C.POINTER(Root),C.POINTER(C.c_void_p),C.POINTER(C.c_int)]
        cls.options_runners=[];cls.options_outputs=[]
        for name,flags in [('options-runner',[]),('options-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_HELPER_OPTIONS_RUNNER',*flags]);cls.options_runners.append(cls.work/name)
        if os.environ.get('LX06_HELPER_OPTIONS_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'helper-options.generated.h',cls.library,
                       *cls.options_runners,cls.work/'catalog-original']
                Path(os.environ['LX06_HELPER_OPTIONS_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.options_pins,actually_executed_runners=cls.options_outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionHelperCatalog.setUp(self)

    def observe(self,*,audit=None,gate=None,nested=False):
        errors=[]
        @ScopedAudit
        def review(raw,scope,ctx):
            try:
                for p in (self.lock,self.store/'.lock'):
                    with p.open('rb') as fd:
                        with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertEqual(self.lib.rh_buffers_clear(),1)
                return 0 if (audit or self.audit)(json.loads(raw)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        s=self.session;status=C.c_int(77)
        rc=self.lib.rho_fixture(s.dir,s.parent,s.entry,s.name,s.revision,review,check,
            os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,C.byref(status))
        if errors:raise errors[0]
        if rc:self.assertEqual(status.value,77)
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,status.value

    def original_options(self):
        p=subprocess.run([str(self.work/'catalog-original'),'has-options',str(self.script)],
                         capture_output=True,timeout=10)
        self.assertEqual((p.stdout,p.stderr),(b'',b''));return p.returncode

    def test_available_status_equals_original_without_exposing_or_mutating_catalogue(self):
        p=self.write_cache();before=(self.visible(),p.read_bytes(),p.stat().st_ino)
        self.assertEqual(self.observe(),(0,0));self.assertEqual(self.original_options(),0)
        self.assertEqual((self.visible(),p.read_bytes(),p.stat().st_ino),before);self.assert_free()

    def test_missing_and_stale_are_unavailable_observations_not_errors(self):
        for stale in (False,True):
            if stale:self.write_cache(declaration=b'{"version":0}')
            self.assertEqual(self.observe(),(0,1));self.assertEqual(self.original_options(),1)
            self.assertFalse(self.record.exists())

    def test_empty_options_and_current_only_do_not_fabricate_available_catalogue(self):
        declaration=json.dumps(self.schema).encode()+b'\n'
        current=b'{"values":{"model":"current-only"}}'
        for tail in (b'',current):
            p=self.cache/'dynamic.json'
            p.write_bytes(f'{len(declaration)} 0 {len(tail)}\n'.encode()+declaration+tail);p.chmod(0o600)
            self.assertEqual(self.observe(),(0,1));self.assertEqual(self.original_options(),1)
        # An explicit, valid options object counts exactly as the original reader.
        self.write_cache(options=dict(options=dict(model=[])))
        self.assertEqual(self.observe(),(0,0));self.assertEqual(self.original_options(),0)

    def test_original_early_exit_skips_invalid_saved_values_and_environment_defaults(self):
        self.write_cache();self.schema['fields'][2]['env']='LX06_FIXTURE_OPTIONS_COUNT';self.declare()
        self.write_cache();self.policy(name='target.sh',count='99',credential='fixture_private');self.session.load()
        os.environ['LX06_FIXTURE_OPTIONS_COUNT']='invalid'
        self.addCleanup(os.environ.pop,'LX06_FIXTURE_OPTIONS_COUNT',None)
        before=self.visible();self.assertEqual(self.observe(),(0,0));self.assertEqual(self.original_options(),0)
        self.assertEqual(self.visible(),before)

    def test_corrupt_cache_is_error_and_preserves_result_sentinel(self):
        p=self.write_cache();valid=p.read_bytes()
        for raw in (b'',b'bad',valid+b'x',valid+b'\0',b'x'*24641,
                    self.cache_bytes(options=dict(options=dict(unknown=[]))),
                    self.cache_bytes(current=dict(values=dict(model=True)))):
            p.write_bytes(raw);before=self.visible()
            self.assertLess(self.observe()[0],0);self.assertEqual(self.original_options(),2)
            self.assertEqual(self.visible(),before);self.assert_free()

    def test_reset_is_explicit_refusal_not_missing_or_available(self):
        self.write_cache();p=self.cache/'dynamic.reset';p.write_bytes(b'');p.chmod(0o600)
        before=self.visible();self.assertLess(self.observe()[0],0);self.assertEqual(self.visible(),before)
        p.unlink();self.assertEqual(self.observe(),(0,0))

    def test_unsafe_cache_nodes_are_refused_without_following_or_deleting_them(self):
        p=self.write_cache();raw=p.read_bytes();other=self.cache/'held'
        for kind in ('mode','symlink','hardlink','fifo','directory'):
            p.unlink();p.write_bytes(raw);p.chmod(0o600)
            if kind=='mode':p.chmod(0o644)
            elif kind=='symlink':p.rename(other);p.symlink_to(other)
            elif kind=='hardlink':os.link(p,other)
            elif kind=='fifo':p.unlink();os.mkfifo(p,0o600)
            else:p.unlink();p.mkdir(mode=0o700)
            self.assertLess(self.observe()[0],0)
            if other.exists():other.unlink()
            if p.is_dir():p.rmdir();p.write_bytes(raw);p.chmod(0o600)

    def test_cache_mutations_after_prepare_are_sticky_refusals(self):
        for kind in ('delete','replace','bytes','reset','environment','directory','permissions'):
            with self.subTest(kind=kind):
                p=self.write_cache();before=self.visible();retired=self.cache.with_name(self.cache.name+'-retired')
                def audit(candidate):
                    self.audit(candidate)
                    if kind=='delete':p.unlink()
                    elif kind=='replace':
                        q=self.cache/'new';q.write_bytes(p.read_bytes());q.chmod(0o600);q.replace(p)
                    elif kind=='bytes':p.write_bytes(p.read_bytes().replace(b'Fresh',b'Other'))
                    elif kind=='reset':
                        q=self.cache/'dynamic.reset';q.write_bytes(b'');q.chmod(0o600)
                    elif kind=='environment':os.environ.pop('LX06_EXTENSION_DIR')
                    elif kind=='directory':self.cache.rename(retired);self.cache.mkdir(mode=0o700)
                    else:self.cache.chmod(0o755)
                    return True
                self.assertLess(self.observe(audit=audit)[0],0);self.assertEqual(self.visible(),before)
                if retired.exists():shutil.rmtree(self.cache);retired.rename(self.cache)
                self.cache.chmod(0o700);os.environ['LX06_EXTENSION_DIR']=str(self.cache)
                (self.cache/'dynamic.reset').unlink(missing_ok=True)

    def test_missing_cache_appearance_during_audit_is_not_adopted(self):
        def audit(candidate):self.audit(candidate);self.write_cache();return True
        self.assertLess(self.observe(audit=audit)[0],0)
        self.assertEqual(self.observe(),(0,0))

    def test_gate_revocation_and_late_cache_change_withhold_status(self):
        self.write_cache();self.assertLess(self.observe(gate=lambda:False)[0],0)
        audited=False
        def audit(candidate):
            nonlocal audited
            audited=True;return self.audit(candidate)
        def gate():
            if audited:(self.cache/'dynamic.json').unlink(missing_ok=True)
            return True
        self.assertLess(self.observe(audit=audit,gate=gate)[0],0)

    def test_loaded_record_and_selection_sources_remain_required(self):
        self.write_cache();self.policy(name='target.sh',label='changed');before=self.visible()
        self.assertLess(self.observe()[0],0);self.assertEqual(self.visible(),before)
        self.session.load();self.assertEqual(self.observe(),(0,0))
        self.script.chmod(0o666);self.assertLess(self.observe()[0],0)

    def test_official_off_observation_never_repairs_binding_or_advances_editor(self):
        self.write_cache();self.policy(name='target.sh',policy={'channels':{'official':{'mode':'off'}}})
        self.session.load();before=self.visible()
        self.assertEqual(self.observe(),(0,0));self.assertEqual(self.observe(),(0,0))
        self.assertEqual(self.visible(),before)
        rc,_,receipt=self.invoke(changes={'official.mode':'off'})
        self.assertEqual(rc,0);self.assertEqual(receipt.attempted,1);self.assertEqual(self.binding.read_bytes(),b'')

    def test_static_schema_is_outside_this_explicit_dynamic_borrower(self):
        self.schema['fields'].pop()
        for action in self.schema['actions']:action['fields'].remove('model')
        self.declare();self.assertLess(self.observe()[0],0)

    def test_nested_borrower_refuses_without_destroying_outer_observation(self):
        self.write_cache()
        def audit(candidate):
            self.assertLess(self.observe(nested=True)[0],0);return self.audit(candidate)
        self.assertEqual(self.observe(audit=audit),(0,0));self.assert_free()

    def test_extractor_rejects_drift_and_existing_or_non_tmp_output(self):
        changed=self.work/'changed-helper.c';changed.write_bytes(self.helper.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.options_extractor.extract(changed,self.work/'reject.h')
        for p in (self.work/'helper-options.generated.h',ROOT/'_input/reject-options.h'):
            with self.assertRaises(ValueError):self.options_extractor.extract(self.helper,p)

    def test_native_and_sanitized_lifecycles(self):
        for runner in self.options_runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,env=env,timeout=30)
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout)
            self.assertIn(b'cases=120',p.stdout)
            self.options_outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))


if __name__=='__main__':unittest.main()
