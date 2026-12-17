"""Cache-only original forget-options under the same joint settings/wake owner."""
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


class Receipt(C.Structure):
    _fields_=[(n,C.c_int) for n in ('helper_result','removed_json','removed_new','reset_created','release_failed')]

    def __iter__(self):
        return iter(tuple(getattr(self,n) for n,_ in self._fields_))


class RecognitionHelperCacheForget(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session',
                  'declare','visible','cache_bytes','write_cache','assert_free'):
        locals()[_name]=prior.RecognitionHelperCatalog.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionHelperCatalog.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('cache_forget_extract',DRAFT/'extract-helper-cache-forget.py')
        cls.cf_extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.cf_extractor)
        cls.options_header=ROOT/'kws/lx06-installer/hooks/webd/app-extension-options.h'
        cls.cf_pins=cls.cf_extractor.extract(cls.options_header,cls.helper,cls.work/'helper-cache-forget.generated.h')
        with cls.wrapper.open('a') as out:out.write('#include "test-recognition-helper-cache-forget.c"\n')
        cls.flags+=['-DLX06_RECOGNITION_HELPER_CACHE_FORGET_FIXTURE']
        cls.build('helper-cache-forget.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'helper-cache-forget.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rhcf_fault.argtypes=[C.c_int]
        cls.lib.rhcf_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,C.c_int,
            ScopedAudit,Gate,C.c_char_p,C.c_char_p,C.POINTER(Root),C.POINTER(C.c_void_p),C.POINTER(Receipt)]
        cls.cf_runners=[];cls.cf_outputs=[]
        with cls.wrapper.open('a') as out:out.write('#include "test-recognition-helper-cache-forget-native.c"\n')
        for name,flags in [('cache-forget-runner',[]),('cache-forget-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_HELPER_CACHE_FORGET_RUNNER',*flags]);cls.cf_runners.append(cls.work/name)
        if os.environ.get('LX06_HELPER_CACHE_FORGET_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'helper-cache-forget.generated.h',cls.library,
                       *cls.cf_runners,cls.work/'catalog-original']
                Path(os.environ['LX06_HELPER_CACHE_FORGET_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.cf_pins,actually_executed_runners=cls.cf_outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionHelperCatalog.setUp(self)
        self.lib.rhcf_fault(0)

    def forget(self,*,preview=False,audit=None,gate=None,nested=False):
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
        r=Receipt(*([77]*5));s=self.session
        rc=self.lib.rhcf_fixture(s.dir,s.parent,s.entry,s.name,s.revision,preview,review,check,
            os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,C.byref(r))
        if errors:raise errors[0]
        if rc<0:self.assertEqual(tuple(r),(77,)*5)
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,r

    def reset(self):
        p=self.cache/'dynamic.reset';p.write_bytes(b'');p.chmod(0o600);return p

    def pending(self):
        p=self.cache/'dynamic.new';p.write_bytes(b'partial cache');p.chmod(0o600);return p

    def original_forget(self):
        p=subprocess.run([str(self.work/'catalog-original'),'forget-options',str(self.script)],capture_output=True,timeout=10)
        self.assertEqual((p.stdout,p.stderr),(b'',b''));return p.returncode

    def test_original_cache_forget_removes_both_files_creates_reset_and_preserves_settings_binding(self):
        self.write_cache();self.pending();self.policy(name='target.sh',credential='fixture_private',removed='keep')
        self.session.load();before=self.visible()
        rc,r=self.forget();self.assertEqual(rc,0);self.assertEqual(tuple(r),(0,1,1,1,0))
        self.assertFalse((self.cache/'dynamic.json').exists());self.assertFalse((self.cache/'dynamic.new').exists())
        self.assertEqual((self.cache/'dynamic.reset').read_bytes(),b'');self.assertEqual(self.visible(),before)
        self.assertLess(self.forget()[0],0);self.session.load()
        self.assertEqual(self.forget()[0],0);self.assert_free()

    def test_preview_has_same_audit_and_never_mutates_or_invalidates_editor(self):
        p=self.write_cache();q=self.pending();before=(self.visible(),p.read_bytes(),q.read_bytes())
        for _ in range(2):
            rc,r=self.forget(preview=True);self.assertEqual(rc,0);self.assertEqual(tuple(r),(-1,0,0,0,0))
        self.assertEqual((self.visible(),p.read_bytes(),q.read_bytes()),before)
        self.assertFalse((self.cache/'dynamic.reset').exists());self.assertEqual(self.forget()[0],0)

    def test_missing_cache_and_already_reset_keep_original_idempotent_semantics(self):
        self.assertEqual(self.forget()[0],0);self.session.load()
        reset=self.cache/'dynamic.reset';inode=reset.stat().st_ino
        self.write_cache();self.pending();rc,r=self.forget();self.assertEqual(rc,0)
        self.assertEqual(tuple(r),(0,1,1,0,0));self.assertEqual(reset.stat().st_ino,inode)

    def test_safe_malformed_and_stale_cache_can_be_invalidated_without_parse(self):
        for raw in (b'',b'bad',b'bad\0',self.cache_bytes(declaration=b'{"version":0}')):
            p=self.cache/'dynamic.json';p.write_bytes(raw);p.chmod(0o600)
            self.assertEqual(self.forget()[0],0);self.session.load()
        self.assertEqual(self.original_forget(),0)

    def test_original_equivalence_for_valid_missing_stale_and_reset(self):
        for kind in ('valid','missing','stale','reset'):
            for original in (False,True):
                for n in ('dynamic.json','dynamic.new','dynamic.reset'):(self.cache/n).unlink(missing_ok=True)
                if kind!='missing':self.write_cache(declaration=b'old' if kind=='stale' else None)
                if kind=='reset':self.reset()
                self.pending();self.session.load()
                self.assertEqual(self.original_forget() if original else self.forget()[0],0)
                self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.reset'])

    def test_forget_skips_saved_value_validation_and_environment_defaults(self):
        self.policy(name='target.sh',count='99');self.session.load();self.write_cache();before=self.visible()
        self.assertEqual(self.forget()[0],0);self.assertEqual(self.visible(),before)

    def test_untrusted_nodes_are_refused_before_any_delete(self):
        for name in ('dynamic.json','dynamic.new','dynamic.reset'):
            for kind in ('mode','link','hardlink','fifo','directory','oversize'):
                with self.subTest(name=name,kind=kind):
                    for n in ('dynamic.json','dynamic.new','dynamic.reset'):(self.cache/n).unlink(missing_ok=True)
                    p=self.cache/name;other=self.cache/'held';p.write_bytes(b'');p.chmod(0o600)
                    if kind=='mode':p.chmod(0o644)
                    elif kind=='link':p.rename(other);p.symlink_to(other)
                    elif kind=='hardlink':os.link(p,other)
                    elif kind=='fifo':p.unlink();os.mkfifo(p,0o600)
                    elif kind=='directory':p.unlink();p.mkdir(mode=0o700)
                    else:p.write_bytes(b'x'*(1 if name=='dynamic.reset' else 24641))
                    self.assertLess(self.forget()[0],0)
                    self.assertTrue(p.exists());self.assertFalse((self.cache/'dynamic.reset').exists() and name!='dynamic.reset')
                    if p.is_dir():p.rmdir()
                    else:p.unlink()
                    other.unlink(missing_ok=True)

    def test_cache_or_pending_or_reset_mutation_during_audit_is_sticky_refusal(self):
        for name in ('dynamic.json','dynamic.new','dynamic.reset'):
            self.write_cache();self.pending();(self.cache/'dynamic.reset').unlink(missing_ok=True)
            def audit(candidate):
                self.audit(candidate);p=self.cache/name;p.write_bytes(b'' if name=='dynamic.reset' else b'changed');p.chmod(0o600);return True
            self.assertLess(self.forget(audit=audit)[0],0)
            self.assertTrue((self.cache/'dynamic.json').exists());self.assertTrue((self.cache/'dynamic.new').exists())

    def test_environment_ancestor_and_gate_change_are_refused(self):
        self.write_cache()
        for kind in ('environment','directory','gate'):
            def audit(candidate):
                self.audit(candidate)
                if kind=='environment':os.environ.pop('LX06_EXTENSION_DIR')
                elif kind=='directory':self.cache.chmod(0o755)
                return kind!='gate'
            self.assertLess(self.forget(audit=audit)[0],0)
            os.environ['LX06_EXTENSION_DIR']=str(self.cache);self.cache.chmod(0o700)
        self.assertTrue((self.cache/'dynamic.json').exists())

    def test_failed_first_unlink_is_refusal_and_preserves_editor(self):
        self.write_cache();self.pending();self.lib.rhcf_fault(1)
        self.assertLess(self.forget()[0],0);self.assertFalse((self.cache/'dynamic.reset').exists())
        self.lib.rhcf_fault(0);self.assertEqual(self.forget()[0],0)

    def test_late_unlink_and_marker_creation_failures_publish_partial_receipt_no_retry(self):
        for mode in (2,3):
            self.write_cache();self.pending();(self.cache/'dynamic.reset').unlink(missing_ok=True)
            self.session.load();self.lib.rhcf_fault(mode);before=self.visible()
            rc,r=self.forget();self.assertEqual(rc,1)
            self.assertEqual(tuple(r),(2,1,int(mode==3),0,0));self.assertEqual(self.visible(),before)
            self.assertFalse((self.cache/'dynamic.reset').exists());self.assertLess(self.forget()[0],0)
        self.lib.rhcf_fault(0)

    def test_cancellation_after_delete_is_partial_and_never_enoent_success(self):
        p=self.write_cache();self.pending()
        def gate():return p.exists()
        rc,r=self.forget(gate=gate);self.assertEqual(rc,1);self.assertEqual(tuple(r),(2,1,0,0,0))
        self.assertTrue((self.cache/'dynamic.new').exists());self.assertFalse((self.cache/'dynamic.reset').exists())

    def test_final_cancellation_after_marker_is_partial_even_when_original_helper_succeeded(self):
        self.write_cache()
        rc,r=self.forget(gate=lambda:not (self.cache/'dynamic.reset').exists())
        self.assertEqual(rc,1);self.assertEqual(tuple(r),(0,1,0,1,0))
        self.assertEqual((self.cache/'dynamic.reset').read_bytes(),b'')

    def test_created_reset_inode_is_held_through_final_gate_and_replacement_is_not_adopted(self):
        self.write_cache();reset=self.cache/'dynamic.reset';held=[]
        def gate():
            if reset.exists() and not held:
                identity=reset.stat()
                for fd in Path('/proc/self/fd').iterdir():
                    try:st=fd.stat()
                    except FileNotFoundError:continue
                    if (st.st_dev,st.st_ino)==(identity.st_dev,identity.st_ino):held.append(fd)
                self.assertTrue(held)
                reset.unlink();reset.write_bytes(b'');reset.chmod(0o600)
                self.assertEqual(held[0].stat().st_nlink,0)
            return True
        rc,r=self.forget(gate=gate);self.assertEqual(rc,1);self.assertEqual(tuple(r),(0,1,0,1,0))
        self.assertEqual(reset.read_bytes(),b'')
        for fd in held:self.assertFalse(fd.exists())

    def test_static_schema_and_missing_managed_environment_are_outside_this_explicit_slice(self):
        self.write_cache();os.environ.pop('LX06_EXTENSION_DIR')
        self.assertLess(self.forget()[0],0);os.environ['LX06_EXTENSION_DIR']=str(self.cache)
        self.schema['fields'].pop()
        for action in self.schema['actions']:action['fields'].remove('model')
        self.declare();self.assertLess(self.forget()[0],0)
        self.assertTrue((self.cache/'dynamic.json').exists())

    def test_official_off_does_not_clear_binding_and_stale_loaded_record_refuses(self):
        self.write_cache();self.policy(name='target.sh',policy={'channels':{'official':{'mode':'off'}}})
        self.assertLess(self.forget()[0],0);self.session.load();before=self.visible()
        self.assertEqual(self.forget()[0],0);self.assertEqual(self.visible(),before)

    def test_nested_refusal_does_not_destroy_outer_state(self):
        self.write_cache()
        def audit(candidate):
            self.assertLess(self.forget(nested=True)[0],0);return self.audit(candidate)
        self.assertEqual(self.forget(audit=audit)[0],0);self.assert_free()

    def test_extractor_refuses_source_drift_and_existing_or_non_tmp_output(self):
        for source,helper in ((self.work/'drift-options.h',self.helper),(self.options_header,self.work/'drift-helper.c')):
            if source!=self.options_header:source.write_bytes(self.options_header.read_bytes()+b'\n')
            if helper!=self.helper:helper.write_bytes(self.helper.read_bytes()+b'\n')
            with self.assertRaises(ValueError):self.cf_extractor.extract(source,helper,self.work/'rejected.h')
        for p in (self.work/'helper-cache-forget.generated.h',ROOT/'_input/reject-cache.h'):
            with self.assertRaises(ValueError):self.cf_extractor.extract(self.options_header,self.helper,p)

    def test_native_and_sanitized_lifecycles(self):
        for runner in self.cf_runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,env=env,timeout=30)
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout);self.assertIn(b'cases=160',p.stdout)
            self.cf_outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))


if __name__=='__main__':unittest.main()
