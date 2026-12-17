"""Original initial state alongside root-only input under the SAME admission."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_input_draft as prior

DRAFT, ROOT = prior.DRAFT, prior.ROOT
Receipt = prior.InputReceipt


class StateView(C.Structure):
    _fields_ = [('input', C.POINTER(prior.InputView)), ('fd', C.c_int), ('current', C.c_void_p)]


Observe = C.CFUNCTYPE(C.c_int, C.POINTER(StateView), C.c_void_p)
EXPECTED = '{"running":true,"exit":0,"values_updated":false,"event":{"message":"正在启动…"}}'.encode()


class RecognitionExtensionState(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session','declare',
                  'visible','invoke','assert_free','cache_bytes','write_cache','request','handoff','state'):
        locals()[_name] = prior.RecognitionExtensionInput.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionExtensionInput.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('state_extract',DRAFT/'extract-extension-state.py')
        cls.extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.pins=cls.extractor.extract(cls.api,cls.api.with_name('app-extension-runner.h'),
                                     cls.work/'extension-state.generated.h')
        native=(cls.work/'admission-native.generated.h').read_text()
        changes={'REC_EXTENSION_ADMISSION_RUNNER':'REC_EXTENSION_STATE_RUNNER',
                 'rex_native_invoke(':'rxst_native_invoke(',
                 '20 runtime admission cycles':'20 initial-state cycles',
                 'zero_writes=1':'zero_settings_writes=1',
                 '    free(ctl);close(ra_cache);':
                     '    assert(rxst_attempts==120);\n'
                     '    puts("initial_state_attempts=120");\n'
                     '    free(ctl);close(ra_cache);'}
        for old,new in changes.items():
            if native.count(old)!=1:raise AssertionError('state native drift: '+old)
            native=native.replace(old,new)
        (cls.work/'state-native.generated.h').write_text(native)
        wrapper=cls.wrapper.read_text()
        marker='#include "test-recognition-extension-input.c"'
        if wrapper.count(marker)!=1:raise AssertionError('state wrapper drift')
        wrapper=wrapper.replace(marker,'#define __wrap_write rxst_input_wrap_write\n'+marker+'\n#undef __wrap_write')
        wrapper += ('\n#define calloc ro_calloc\n#define free ro_free\n'
                    '#include "recognition-extension-state.inc"\n#undef calloc\n#undef free\n'
                    '#include "test-recognition-extension-state.c"\n')
        cls.wrapper.write_text(wrapper)
        cls.flags += ['-DLX06_RECOGNITION_EXTENSION_STATE_FIXTURE']
        if Path(cls.sources[-1]).name!='test-recognition-unbind-io.c':raise AssertionError('state IO source drift')
        cls.sources[-1]=str(DRAFT/'test-recognition-extension-state-io.c')
        cls.build('extension-state.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'extension-state.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int];cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.rex_config.argtypes=[C.c_int,C.c_int]
        cls.lib.rex_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t,
            C.c_int,prior.prior.prior.ScopedAudit,prior.prior.prior.Gate,C.c_char_p,C.c_char_p,
            C.POINTER(prior.prior.prior.Root),C.POINTER(C.c_void_p),prior.prior.prior.Consume,C.c_void_p,
            C.POINTER(prior.prior.prior.Receipt),C.c_int]
        cls.lib.rah_fixture=cls.lib.rex_fixture
        cls.lib.rah_current.argtypes=[C.POINTER(prior.prior.prior.View)]
        cls.lib.rah_check_view.argtypes=[C.POINTER(prior.prior.prior.View)]
        cls.lib.rxit_consume.argtypes=[C.POINTER(prior.prior.prior.View),prior.Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxit_current.argtypes=[C.POINTER(prior.InputView)]
        cls.lib.rxst_consume.argtypes=[C.POINTER(prior.InputView),Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxst_current.argtypes=[C.POINTER(StateView)]
        cls.runners=[];cls.outputs=[]
        for name,flags in [('state-runner',[]),('state-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_STATE_RUNNER',*flags]);cls.runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_STATE_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-state.generated.h',cls.work/'state-native.generated.h',
                       cls.library,*cls.runners]
                Path(os.environ['LX06_EXTENSION_STATE_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.pins,actually_executed_runners=cls.outputs,
                    compile_flags=cls.flags,compile_sources=cls.sources,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionExtensionInput.setUp(self);self.lib.rxst_write_fault(0);self.lib.rxst_rename_fault(0)

    def stage(self, *, observe=None, input_observe=None, fault=0, allocation_fault=None, **kwargs):
        errors=[];seen=[];r=Receipt(*([77]*7));outer=Receipt(*([77]*7))
        before=len(os.listdir('/proc/self/fd'))
        @Observe
        def observer(p,ctx):
            try:
                seen.append(C.cast(p,C.c_void_p).value)
                if allocation_fault is None:self.assertEqual(self.lib.rxst_current(p),0)
                return 0 if observe is None else observe(p)
            except BaseException as e:errors.append(e);return -1
        @prior.Observe
        def input_observer(p,ctx):
            try:
                if input_observe:input_observe(p)
                start=self.lib.ro_memory(0)
                if allocation_fault is not None:self.lib.rxst_scope_fault(allocation_fault)
                self.lib.wo_fault(fault)
                try:return self.lib.rxst_consume(p,observer,None,C.byref(r))
                finally:
                    self.lib.wo_fault(0)
                    if allocation_fault is not None:
                        self.allocations=self.lib.ro_memory(0)-start;self.lib.rxst_scope_fault(0)
            except BaseException as e:errors.append(e);return -1
        def consume(p):return self.lib.rxit_consume(p,input_observer,None,C.byref(outer))
        rc,joint,_=self.handoff(consume=consume,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)
        self.assertEqual((self.lib.rxst_active(),self.lib.rxit_active()),(0,0))
        return rc,joint,outer,r,seen

    def clean(self):
        self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.json']);self.assert_free()

    def test_original_status_bytes_both_locks_input_and_owned_inode(self):
        before=self.visible(),(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            view=p.contents;self.assertEqual((self.cache/'state.json').read_bytes(),EXPECTED)
            self.assertEqual((self.cache/'input.new').read_bytes(),self.request())
            self.assertEqual(self.lib.rah_check_view(view.input.contents.request),0)
            a,b=os.fstat(view.fd),(self.cache/'state.json').stat()
            self.assertEqual((a.st_ino,a.st_dev,a.st_uid,a.st_nlink,a.st_mode&0o7777),
                             (b.st_ino,b.st_dev,0,1,0o600));return 0
        rc,j,o,r,seen=self.stage(observe=observe)
        self.assertEqual((rc,j.entered,o.prepared,r.created,r.prepared,r.entered,r.observer_result),(0,1,1,1,1,1,0))
        self.assertEqual((r.current_failed,r.cleanup_failed,r.close_failed),(0,0,0))
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before);self.clean()
        self.assertLess(self.lib.rxst_current(C.cast(seen[0],C.POINTER(StateView))),0)
        self.assertLess(self.stage()[0],0) # explicit reload after handoff entry

    def test_preview_zero_resource_writes_keeps_editor_current(self):
        rc,j,o,r,seen=self.stage(preview=True)
        self.assertEqual((rc,j.entered,o.created,r.created,seen),(0,0,77,77,[]));self.clean()
        self.assertEqual(self.stage()[0],0)

    def test_existing_four_reserved_names_and_file_kinds_preserved(self):
        for name in ('input.new','input.json','state.new','state.json'):
            for kind in ('regular','symlink','fifo','directory'):
                self.session.load();p=self.cache/name
                if kind=='regular':p.write_bytes(b'previous');p.chmod(0o600)
                elif kind=='symlink':p.symlink_to('/dev/null')
                elif kind=='fifo':os.mkfifo(p,0o600)
                else:p.mkdir(mode=0o700)
                stat=p.lstat();rc,j,o,r,seen=self.stage()
                self.assertEqual((rc,j.entered,o.created,r.created,seen),(1,1,0,77,[]))
                self.assertEqual(p.lstat(),stat)
                p.rmdir() if kind=='directory' else p.unlink()

    def test_foreign_state_arriving_after_input_preparation_is_preserved(self):
        for name in ('state.new','state.json'):
            self.session.load()
            def arrive(p):(self.cache/name).write_bytes(b'foreign')
            rc,j,o,r,seen=self.stage(input_observe=arrive)
            self.assertEqual((rc,o.current_failed,o.cleanup_failed,r.created,seen),(1,1,0,77,[]))
            self.assertEqual((self.cache/name).read_bytes(),b'foreign');(self.cache/name).unlink()

    def test_original_rename_failure_cleans_both_owned_resources(self):
        rc,j,o,r,seen=self.stage(fault=3)
        self.assertEqual((rc,o.prepared,r.created,r.prepared,r.cleanup_failed,seen),(1,1,1,0,0,[]));self.clean()

    def test_full_partial_enospc_and_successful_short_write_clean_only_own_files(self):
        for mode in (1,2,3):
            self.session.load();self.lib.rxst_write_fault(mode)
            rc,j,o,r,seen=self.stage();self.lib.rxst_write_fault(0)
            self.assertEqual((rc,r.created,r.prepared,r.cleanup_failed,seen),(1,1,0,0,[]));self.clean()

    def test_post_write_inplace_substitution_refuses_and_preserves_tampered_state(self):
        self.lib.rxst_write_fault(4);rc,j,o,r,seen=self.stage();self.lib.rxst_write_fault(0)
        self.assertEqual((rc,r.created,r.prepared,r.current_failed,r.cleanup_failed,seen),(1,1,0,1,1,[]))
        self.assertTrue((self.cache/'state.new').read_bytes().startswith(b'X'))
        self.assertFalse((self.cache/'input.new').exists())

    def test_source_revocation_after_state_write_before_observer(self):
        def gate():
            p=self.cache/'state.new'
            if p.exists() and p.stat().st_size:self.state('autostart',b'off')
            return True
        rc,j,o,r,seen=self.stage(gate=gate)
        self.assertEqual((rc,r.created,r.prepared,r.current_failed,r.cleanup_failed,seen),(1,1,0,1,0,[]));self.clean()

    def test_destination_arriving_before_rename_is_not_overwritten(self):
        def gate():
            p=self.cache/'state.new'
            if p.exists() and p.stat().st_size and not (self.cache/'state.json').exists():
                (self.cache/'state.json').write_bytes(b'foreign')
            return True
        rc,j,o,r,seen=self.stage(gate=gate)
        self.assertEqual((rc,r.created,r.prepared,r.cleanup_failed,seen),(1,1,0,0,[]))
        self.assertEqual((self.cache/'state.json').read_bytes(),b'foreign')
        self.assertFalse((self.cache/'state.new').exists());self.assertFalse((self.cache/'input.new').exists())

    def test_observer_error_and_runtime_revocation_clean_both_resources(self):
        for mode in ('error','off','busy','cache','error-off'):
            self.session.load();self.lib.rex_reset()
            def observe(p):
                if mode in ('off','error-off'):self.state('autostart',b'off')
                elif mode=='busy':self.lib.rex_config(1,1)
                elif mode=='cache':(self.cache/'dynamic.reset').write_bytes(b'')
                return -8 if mode in ('error','error-off') else 0
            rc,j,o,r,seen=self.stage(observe=observe)
            self.assertEqual((rc,r.prepared,r.entered,len(seen),r.cleanup_failed,o.cleanup_failed),(1,1,1,1,0,0))
            self.assertEqual(r.current_failed,int(mode!='error'))
            (self.cache/'dynamic.reset').unlink(missing_ok=True);self.clean()

    def test_state_replacement_inplace_edit_hardlink_preserved(self):
        for mode in ('replacement','inplace','hardlink'):
            self.session.load()
            def observe(p):
                path=self.cache/'state.json'
                if mode=='replacement':path.unlink();path.write_bytes(b'foreign');path.chmod(0o600)
                elif mode=='inplace':path.write_bytes(b'foreign')
                else:os.link(path,self.cache/'held-by-other')
                self.assertLess(self.lib.rxst_current(p),0);return 0
            rc,j,o,r,_=self.stage(observe=observe)
            self.assertEqual((rc,r.current_failed,r.cleanup_failed,o.cleanup_failed),(1,1,1,0))
            self.assertFalse((self.cache/'input.new').exists());(self.cache/'state.json').unlink()
            (self.cache/'held-by-other').unlink(missing_ok=True)

    def test_own_state_cleaned_when_input_is_tampered(self):
        def observe(p):(self.cache/'input.new').write_bytes(b'foreign');return 0
        rc,j,o,r,_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.cleanup_failed,o.cleanup_failed),(1,1,0,1))
        self.assertEqual((self.cache/'input.new').read_bytes(),b'foreign')
        self.assertFalse((self.cache/'state.json').exists())

    def test_directory_replacement_cleans_old_fd_only(self):
        old=self.cache.with_name(self.cache.name+'-held')
        def observe(p):
            self.cache.rename(old);self.cache.mkdir(mode=0o700)
            for name in ('input.new','state.json'):(self.cache/name).write_bytes(b'foreign')
            return 0
        rc,j,o,r,_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.cleanup_failed,o.cleanup_failed),(1,1,0,0))
        for name in ('input.new','state.json'):
            self.assertFalse((old/name).exists());self.assertEqual((self.cache/name).read_bytes(),b'foreign')

    def test_real_close_report_failure_is_visible_and_no_fd_leaks(self):
        def observe(p):self.lib.rxst_close_fault();return 0
        rc,j,o,r,_=self.stage(observe=observe)
        self.assertEqual((rc,r.entered,r.cleanup_failed,r.close_failed),(1,1,0,1));self.clean()

    def test_allocation_failures_report_stage_and_release_both_resources(self):
        self.lib.ro_fault(0);self.assertEqual(self.stage(allocation_fault=0)[0],0)
        count=self.allocations;self.assertGreater(count,0)
        for at in range(1,count+1):
            self.session.load();rc,j,o,r,seen=self.stage(allocation_fault=at)
            self.assertEqual(rc,1)
            if r.created==77:
                self.assertEqual([getattr(r,n) for n,_ in r._fields_],[77]*7);self.assertEqual(seen,[])
            else:
                self.assertIn(r.created,(0,1));self.assertEqual(r.entered,len(seen))
                self.assertEqual((r.prepared,r.cleanup_failed,r.close_failed),(int(bool(seen)),0,0))
                self.assertEqual(r.observer_result,0 if seen else -1)
            self.clean()
        self.lib.ro_fault(0)

    def test_successful_rename_followed_by_shortening_never_becomes_prepared(self):
        for mode in (1,2):
            self.session.load();self.lib.rxst_rename_fault(mode)
            rc,j,o,r,seen=self.stage();self.lib.rxst_rename_fault(0)
            self.assertEqual((rc,seen,o.cleanup_failed),(1,[],0))
            if mode==1:self.assertEqual((o.prepared,r.created,r.prepared,r.current_failed,r.cleanup_failed),(1,1,0,1,0))
            else:self.assertEqual((o.prepared,o.current_failed,r.created),(0,1,77))
            self.clean()

    def test_forged_input_does_not_call_fake_current(self):
        calls=[]
        @prior.prior.prior.Gate
        def fake_current(p):calls.append('fake');return 0
        @Observe
        def never(p,ctx):calls.append('observer');return 0
        def observe(p):
            fake=prior.InputView.from_buffer_copy(p.contents);fake.current=C.cast(fake_current,C.c_void_p).value
            r=Receipt(*([77]*7))
            self.assertLess(self.lib.rxst_consume(C.byref(fake),never,None,C.byref(r)),0)
            self.assertEqual(r.created,77)
        # A valid outer state still succeeds after the forged call is rejected.
        self.assertEqual(self.stage(input_observe=observe)[0],0);self.assertEqual(calls,[]);self.clean()

    def test_reentry_refuses_then_revocation_stays_latched(self):
        @Observe
        def never(p,ctx):self.fail('nested observer');return 0
        def observe(p):
            r=Receipt(*([77]*7))
            self.assertLess(self.lib.rxst_consume(p.contents.input,never,None,C.byref(r)),0)
            self.assertEqual(r.created,77)
            self.state('autostart',b'off');self.assertLess(self.lib.rxst_current(p),0)
            (self.runtime_policy/'autostart').unlink();self.assertLess(self.lib.rxst_current(p),0);return 0
        self.assertEqual(self.stage(observe=observe)[0],1);self.clean()

    def test_full_8192_input_and_static_schema_keep_same_state_path(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare()
        raw=self.request(values=dict(model='seed',credential=''));raw+=b' '*(8192-len(raw))
        def observe(p):
            self.assertEqual((self.cache/'input.new').read_bytes(),raw)
            self.assertEqual((self.cache/'state.json').read_bytes(),EXPECTED);return 0
        self.assertEqual(self.stage(raw=raw,dynamic=0,observe=observe)[0],0);self.clean()

    def test_extractor_rejects_source_drift_existing_and_nonprivate_outputs(self):
        for source in (self.api,self.api.with_name('app-extension-runner.h')):
            changed=self.work/('changed-'+source.name);changed.write_bytes(source.read_bytes()+b'\n')
            args=[self.api,self.api.with_name('app-extension-runner.h')];args[int(source!=self.api)]=changed
            with self.assertRaises(ValueError):self.extractor.extract(*args,self.work/('refuse-'+source.name))
        for path in (self.work/'extension-state.generated.h',ROOT/'_input/refuse-state.h'):
            with self.assertRaises(ValueError):self.extractor.extract(self.api,self.api.with_name('app-extension-runner.h'),path)

    def test_native_and_sanitized_initial_state_lifecycles(self):
        for runner in self.runners:
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,timeout=60,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout);self.assertIn(b'cases=220',p.stdout)
            self.assertIn(b'initial_state_attempts=120',p.stdout)
            self.outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))


if __name__=='__main__':unittest.main()
