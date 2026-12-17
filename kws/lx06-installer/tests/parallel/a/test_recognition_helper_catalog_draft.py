"""Original dynamic-cache lifecycle in the retained joint save/show owner."""
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_recognition_helper_show_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class RecognitionHelperCatalog(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session',
                  'declare', 'visible', 'apply', 'show', 'original', 'assert_free'):
        locals()[_name] = prior.RecognitionHelperShow.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionHelperShow.setUpClass.__func__(cls)
        cls.cache_root = cls.work/'catalogue';cls.cache_root.mkdir(mode=0o755)
        cls.flags += [f'-DEXT_OPTIONS_ROOT="{cls.cache_root}"']
        with cls.wrapper.open('a') as out:out.write('#include "test-recognition-helper-catalog.c"\n')
        cls.build('helper-catalog.so', ['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'helper-catalog.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int]
        cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.rd_fixture.argtypes=[C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            C.c_char_p,C.c_char_p,C.c_int,ScopedAudit,Gate,C.c_char_p,C.c_char_p,
            C.POINTER(Root),C.POINTER(C.c_void_p),C.c_void_p,C.c_void_p,C.c_void_p,
            C.POINTER(prior.prior.prior.Receipt)]
        cls.catalog_runners=[];cls.catalog_outputs=[]
        for name,flags in [('catalog-runner',[]),('catalog-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_HELPER_CATALOG_RUNNER',*flags]);cls.catalog_runners.append(cls.work/name)
        cls.build('catalog-original',['-DREC_HELPER_CATALOG_ORIGINAL'])
        if os.environ.get('LX06_HELPER_CATALOG_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'helper-save.generated.h',cls.work/'helper-show.generated.h',
                       cls.library,*cls.catalog_runners,cls.work/'catalog-original']
                Path(os.environ['LX06_HELPER_CATALOG_REPORT']).write_text(json.dumps(dict(
                    actually_executed_runners=cls.catalog_outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionHelperShow.setUp(self)
        previous=os.environ.get('LX06_EXTENSION_DIR')
        def restore():
            if previous is None:os.environ.pop('LX06_EXTENSION_DIR',None)
            else:os.environ['LX06_EXTENSION_DIR']=previous
        self.addCleanup(restore)
        self.cache=self.cache_root/('ext-'+hashlib.sha256(self.id().encode()).hexdigest()[:32])
        self.cache.mkdir(mode=0o700)
        os.environ['LX06_EXTENSION_DIR']=str(self.cache)
        self.schema['fields'].append(dict(name='model',label='Model',type='select',dynamic=True,
                                         options=['seed'],default='seed'))
        for action in self.schema['actions']:action['fields'].append('model')
        self.declare()

    def cache_bytes(self, options=None, current=None, declaration=None):
        declaration=declaration if declaration is not None else json.dumps(self.schema).encode()+b'\n'
        options=json.dumps(options if options is not None else dict(options=dict(model=[
            dict(value='fresh',label='Fresh'),dict(value='other',label='Other')]))).encode()
        current=json.dumps(current).encode() if current is not None else b''
        return f'{len(declaration)} {len(options)} {len(current)}\n'.encode()+declaration+options+current

    def write_cache(self, **kwargs):
        p=self.cache/'dynamic.json';p.write_bytes(self.cache_bytes(**kwargs));p.chmod(0o600);return p

    def invoke(self, *, showing=False, model='fresh', preview=False, audit=None, gate=None,
               changes=None, nested=False):
        errors=[]
        @ScopedAudit
        def review(raw,scope,ctx):
            try:
                for path in (self.lock,self.store/'.lock'):
                    with path.open('rb') as f:
                        with self.assertRaises(BlockingIOError):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertEqual(self.lib.rh_buffers_clear(),1)
                return 0 if (audit or self.audit)(json.loads(raw)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        raw=json.dumps(dict(action='save',values=dict(label='edited',credential='',count='3',model=model))).encode()
        patch=json.dumps(changes or {}).encode();s=self.session
        buffers=[C.create_string_buffer(b'Z'*8193,8193) for _ in range(3)]
        receipt=prior.prior.prior.Receipt(*([77]*5))
        rc=self.lib.rd_fixture(showing,s.dir,s.parent,s.entry,s.name,s.revision,raw,patch,preview,
            review,check,os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,*buffers,C.byref(receipt))
        if errors:raise errors[0]
        if rc:self.assertEqual([b.raw for b in buffers],[b'Z'*8193]*3)
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,[b.value for b in buffers],receipt

    def original_cached(self):
        p=subprocess.run([str(self.work/'catalog-original'),'show',str(self.script)],
                         capture_output=True,timeout=10)
        self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout)
        return p.stdout.rstrip(b'\n')

    def test_dynamic_save_then_show_equals_original_without_disclosing_private_fields(self):
        cache=self.write_cache();before=cache.read_bytes()
        self.policy(name='target.sh',credential='fixture_private',removed='keep');self.session.load()
        self.assertEqual(self.invoke()[0],0)
        self.assertEqual(json.loads(self.record.read_bytes())['model'],'fresh')
        rc,views,_=self.invoke(showing=True);self.assertEqual(rc,0)
        self.assertEqual(views[0],self.original_cached());self.assertIn(b'Fresh',views[0])
        for view in views:self.assertNotIn(b'fixture_private',view)
        self.assertEqual(cache.read_bytes(),before);self.assert_free()

    def test_missing_and_stale_cache_allow_seeds_or_saved_id_but_never_invent_new_selection(self):
        for stale in (False,True):
            with self.subTest(stale=stale):
                if stale:self.write_cache(declaration=b'{"version":0}')
                self.assertLess(self.invoke()[0],0);self.assertFalse(self.record.exists())
                self.assertEqual(self.invoke(model='seed')[0],0)
                self.policy(name='target.sh',model='retired');self.session.load()
                self.assertEqual(self.invoke(model='retired')[0],0)
                self.assertEqual(self.invoke(showing=True)[1][0],self.original_cached())
                self.record.unlink();self.session.load()

    def test_current_cache_value_is_allowed_by_original_validator_without_becoming_saved_default(self):
        self.write_cache(current=dict(values=dict(model='current-only')))
        rc,views,_=self.invoke(showing=True);self.assertEqual(rc,0)
        self.assertEqual(json.loads(views[0])['values']['model'],'seed');self.assertFalse(self.record.exists())
        self.assertEqual(self.invoke(model='current-only')[0],0)
        self.assertEqual(json.loads(self.record.read_bytes())['model'],'current-only')

    def test_preview_keeps_settings_binding_and_revision_then_one_commit_unbinds(self):
        self.write_cache();before=self.visible()
        self.assertEqual(self.invoke(preview=True,changes={'official.mode':'off'})[0],0)
        self.assertEqual(self.visible(),before)
        rc,_,receipt=self.invoke(changes={'official.mode':'off'});self.assertEqual(rc,0)
        self.assertEqual((receipt.required,receipt.attempted),(1,1));self.assertEqual(self.binding.read_bytes(),b'')

    def test_corrupt_cache_refuses_show_and_save_without_replacing_any_record(self):
        p=self.write_cache();valid=p.read_bytes()
        for raw in (b'',b'bad',valid+b'x',valid+b'\0',b'x'*(8192*3+65),
                    self.cache_bytes(options={'options':{'missing':[]}}),
                    self.cache_bytes(current={'values':{'model':True}})):
            with self.subTest(length=len(raw)):
                p.write_bytes(raw);before=self.visible()
                for showing in (False,True):self.assertLess(self.invoke(showing=showing)[0],0)
                self.assertEqual(self.visible(),before);self.assert_free()

    def test_untrusted_cache_file_refuses_symlink_hardlink_fifo_and_wrong_mode(self):
        p=self.write_cache();raw=p.read_bytes();other=self.cache/'held'
        for kind in ('mode','symlink','hardlink','fifo'):
            with self.subTest(kind=kind):
                p.unlink();p.write_bytes(raw);p.chmod(0o600)
                if kind=='mode':p.chmod(0o644)
                elif kind=='symlink':p.rename(other);p.symlink_to(other)
                elif kind=='hardlink':os.link(p,other)
                else:p.unlink();os.mkfifo(p,0o600)
                before=self.visible();self.assertLess(self.invoke(showing=True)[0],0)
                self.assertLess(self.invoke()[0],0);self.assertEqual(self.visible(),before)
                if other.exists():other.unlink()

    def test_reset_marker_refuses_even_if_old_cache_was_republished(self):
        self.write_cache();reset=self.cache/'dynamic.reset';reset.write_bytes(b'');reset.chmod(0o600)
        for showing in (False,True):self.assertLess(self.invoke(showing=showing)[0],0)
        self.assertFalse(self.record.exists());reset.unlink();self.assertEqual(self.invoke()[0],0)

    def test_original_option_count_and_duplicate_id_bounds_remain_enforced(self):
        options=[dict(value='v'+str(i),label='Choice '+str(i)) for i in range(64)]
        self.write_cache(options=dict(options=dict(model=options)))
        self.assertEqual(self.invoke(model='v63',preview=True)[0],0)
        for invalid in (options+[dict(value='v64',label='Overflow')],options+[options[0]],
                        [options[0],options[0]]):
            self.write_cache(options=dict(options=dict(model=invalid)))
            self.assertLess(self.invoke(showing=True)[0],0);self.assertLess(self.invoke(model='v0')[0],0)
            self.assertFalse(self.record.exists())

    def test_large_catalogue_omits_options_from_public_line_without_losing_settings(self):
        options=[dict(value='v'+str(i),label='L'*150) for i in range(35)]
        self.write_cache(options=dict(options=dict(model=options)))
        self.policy(name='target.sh',label='x'*2048,model='v0');self.session.load();before=self.visible()
        rc,views,_=self.invoke(showing=True);self.assertEqual(rc,0)
        self.assertEqual(views[0],self.original_cached());public=json.loads(views[0])
        self.assertEqual(public['values']['label'],'x'*2048);self.assertNotIn('options',public)
        self.assertEqual(self.visible(),before)

    def test_dynamic_save_keeps_original_partial_and_uncertain_receipts_without_retry(self):
        self.write_cache()
        for mode,expected in ((1,2),(2,1)):
            with self.subTest(mode=mode):
                self.binding.write_bytes(b'target.sh\n');self.record.unlink(missing_ok=True);self.session.load()
                self.lib.ru_io_config(os.fsencode(self.wake),mode)
                rc,_,receipt=self.invoke(changes={'official.mode':'off'});self.assertEqual(rc,expected)
                self.assertEqual(receipt.attempted,1)
                self.assertEqual(json.loads(self.record.read_bytes())['model'],'fresh')
                before=self.visible();self.assertLess(self.invoke()[0],0);self.assertEqual(self.visible(),before)
                self.lib.ru_io_config(os.fsencode(self.wake),0);self.session.load()
                self.assertEqual(self.invoke(showing=True)[0],0);self.assertEqual(self.visible(),before)

    def test_cache_mutation_during_audit_withholds_views_and_never_commits(self):
        for showing in (False,True):
            for kind in ('delete','replace','bytes','reset','environment','directory','permissions'):
                with self.subTest(showing=showing,kind=kind):
                    p=self.write_cache();before=self.visible();retired=self.cache.with_name(self.cache.name+'-retired')
                    def audit(candidate):
                        self.audit(candidate)
                        if kind=='delete':p.unlink()
                        elif kind=='replace':
                            temp=self.cache/'new';temp.write_bytes(p.read_bytes());temp.chmod(0o600);temp.replace(p)
                        elif kind=='bytes':p.write_bytes(p.read_bytes().replace(b'Fresh',b'Other'))
                        elif kind=='reset':
                            r=self.cache/'dynamic.reset';r.write_bytes(b'');r.chmod(0o600)
                        elif kind=='environment':os.environ.pop('LX06_EXTENSION_DIR')
                        elif kind=='directory':self.cache.rename(retired);self.cache.mkdir(mode=0o700)
                        else:self.cache.chmod(0o755)
                        return True
                    self.assertLess(self.invoke(showing=showing,audit=audit)[0],0)
                    self.assertEqual(self.visible(),before);self.assert_free()
                    if retired.exists():shutil.rmtree(self.cache);retired.rename(self.cache)
                    self.cache.chmod(0o700);os.environ['LX06_EXTENSION_DIR']=str(self.cache)
                    (self.cache/'dynamic.reset').unlink(missing_ok=True)

    def test_missing_cache_appearance_during_audit_is_not_accepted_as_same_observation(self):
        def audit(candidate):self.audit(candidate);self.write_cache();return True
        before=self.visible()
        self.assertLess(self.invoke(model='seed',audit=audit)[0],0);self.assertEqual(self.visible(),before)

    def test_late_gate_cache_change_is_checked_after_callback_returns(self):
        self.write_cache();audited=False
        def audit(candidate):
            nonlocal audited
            self.audit(candidate);audited=True;return True
        def gate():
            if audited:(self.cache/'dynamic.json').unlink(missing_ok=True)
            return True
        self.assertLess(self.invoke(audit=audit,gate=gate)[0],0);self.assertFalse(self.record.exists())

    def test_invalid_environment_and_cache_directory_refuse_without_fallback_or_creation(self):
        old=os.environ['LX06_EXTENSION_DIR'];self.write_cache();before=self.visible()
        for path in ('',str(self.cache_root/'other'),str(self.cache)+'/',str(self.cache_root/('ext-'+'f'*32))):
            os.environ['LX06_EXTENSION_DIR']=path
            self.assertLess(self.invoke()[0],0);self.assertEqual(self.visible(),before)
        os.environ['LX06_EXTENSION_DIR']=old;self.cache.chmod(0o755)
        self.assertLess(self.invoke()[0],0);self.cache.chmod(0o700)
        self.assertEqual(self.invoke()[0],0)

    def test_old_static_entry_points_still_refuse_dynamic_even_when_environment_exists(self):
        self.write_cache();before=self.visible()
        self.assertLess(self.apply()[0],0);self.assertLess(self.show()[0],0);self.assertEqual(self.visible(),before)

    def test_nested_dynamic_request_refuses_without_mutating_outer_cache_owner(self):
        self.write_cache()
        def audit(candidate):
            self.audit(candidate);self.assertLess(self.invoke(showing=True,nested=True)[0],0);return True
        self.assertEqual(self.invoke(audit=audit)[0],0)

    def test_observed_allocation_failures_close_roots_and_leave_original_bytes(self):
        self.write_cache();self.lib.ro_fault(0)
        self.assertEqual(self.invoke(showing=True)[0],0);count=self.lib.ro_memory(0)
        baseline=len(os.listdir('/proc/self/fd'));before=self.visible()
        for at in range(1,count+1):
            self.lib.ro_fault(at);self.assertLess(self.invoke(showing=True)[0],0)
            self.assertEqual(self.visible(),before);self.assertEqual(len(os.listdir('/proc/self/fd')),baseline)
        self.lib.ro_fault(0)

    def test_native_normal_and_sanitizer_repeated_save_preview_show_and_revocations(self):
        for binary in self.catalog_runners:
            p=subprocess.run([str(binary),str(self.work)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'},timeout=90)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(p.stderr,'')
            self.assertIn('20 catalogue cycles; cases=200',p.stdout)
            self.catalog_outputs.append(dict(binary=binary.name,stdout=p.stdout.strip()))


if __name__=='__main__':unittest.main()
