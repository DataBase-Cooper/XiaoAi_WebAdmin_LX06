"""Unpublished original action input under the SAME locked runtime admission."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_admission_draft as prior

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class InputView(C.Structure):
    _fields_ = [('request', C.POINTER(prior.prior.View)), ('dir', C.c_int), ('fd', C.c_int),
                ('current', C.c_void_p)]


class InputReceipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('created', 'prepared', 'entered', 'observer_result',
                                    'current_failed', 'cleanup_failed', 'close_failed')]


Observe = C.CFUNCTYPE(C.c_int, C.POINTER(InputView), C.c_void_p)


class RecognitionExtensionInput(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session','declare',
                  'visible','invoke','assert_free','cache_bytes','write_cache','request','handoff','state'):
        locals()[_name] = prior.RecognitionExtensionAdmission.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionExtensionAdmission.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('input_extract',DRAFT/'extract-extension-input.py')
        cls.input_extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.input_extractor)
        cls.input_pins=cls.input_extractor.extract(cls.api.with_name('webd.c'),cls.work/'extension-input.generated.h')
        native=(cls.work/'admission-native.generated.h').read_text()
        for old,new in {'REC_EXTENSION_ADMISSION_RUNNER':'REC_EXTENSION_INPUT_RUNNER',
                        'rex_native_invoke(':'rxit_native_invoke(',
                        '20 runtime admission cycles':'20 unpublished input cycles',
                        'zero_writes=1':'zero_settings_writes=1',
                        '    free(ctl);close(ra_cache);':
                            '    assert(rxit_native_attempts==160);\n'
                            '    puts("unpublished_input_attempts=160");\n'
                            '    free(ctl);close(ra_cache);'}.items():
            if native.count(old)!=1:raise AssertionError('input native drift: '+old)
            native=native.replace(old,new)
        (cls.work/'input-native.generated.h').write_text(native)
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-extension-input.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-extension-input.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_EXTENSION_INPUT_FIXTURE','-Wl,--wrap=write']
        cls.build('extension-input.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'extension-input.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int];cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.rex_config.argtypes=[C.c_int,C.c_int]
        cls.lib.rex_fixture.argtypes=[
            C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t,C.c_int,
            prior.prior.ScopedAudit,prior.prior.Gate,C.c_char_p,C.c_char_p,
            C.POINTER(prior.prior.Root),C.POINTER(C.c_void_p),prior.prior.Consume,C.c_void_p,
            C.POINTER(prior.prior.Receipt),C.c_int]
        cls.lib.rah_fixture=cls.lib.rex_fixture
        cls.lib.rah_current.argtypes=[C.POINTER(prior.prior.View)]
        cls.lib.rah_check_view.argtypes=[C.POINTER(prior.prior.View)]
        cls.lib.rxit_consume.argtypes=[C.POINTER(prior.prior.View),Observe,C.c_void_p,C.POINTER(InputReceipt)]
        cls.lib.rxit_current.argtypes=[C.POINTER(InputView)]
        cls.input_runners=[];cls.input_outputs=[]
        for name,flags in [('input-runner',[]),('input-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_INPUT_RUNNER',*flags]);cls.input_runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_INPUT_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-input.generated.h',cls.work/'input-native.generated.h',
                       cls.library,*cls.input_runners]
                Path(os.environ['LX06_EXTENSION_INPUT_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.input_pins,actually_executed_runners=cls.input_outputs,
                    compile_flags=cls.flags,compile_sources=cls.sources,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionExtensionAdmission.setUp(self);self.lib.rxit_write_fault(0)

    def stage(self, *, observe=None, allocation_fault=None, **kwargs):
        errors=[];seen=[];r=InputReceipt(*([77]*7));fds=len(os.listdir('/proc/self/fd'))
        @Observe
        def observer(p,ctx):
            try:
                seen.append(C.cast(p,C.c_void_p).value)
                if allocation_fault is None:self.assertEqual(self.lib.rxit_current(p),0)
                return 0 if observe is None else observe(p)
            except BaseException as e:errors.append(e);return -1
        def consume(p):
            # Fault only the real input consumer; inherited Python view-check
            # assertions before entry must not consume this synthetic failure.
            allocation_start=self.lib.ro_memory(0)
            if allocation_fault is not None:self.lib.rxit_scope_fault(allocation_fault)
            try:return self.lib.rxit_consume(p,observer,None,C.byref(r))
            finally:
                if allocation_fault is not None:
                    self.stage_allocations=self.lib.ro_memory(0)-allocation_start
                    self.lib.rxit_scope_fault(0)
        rc,joint,entry=self.handoff(consume=consume,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(len(os.listdir('/proc/self/fd')),fds)
        self.assertEqual(self.lib.rxit_active(),0)
        return rc,joint,r,seen

    def test_exact_private_bytes_held_inode_both_locks_and_cleanup(self):
        before=self.visible(),(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            v=p.contents;fd=os.open(self.cache/'input.new',os.O_RDONLY)
            try:
                self.assertEqual(os.read(fd,8193),self.request())
                a,b=os.fstat(v.fd),os.fstat(fd)
                self.assertEqual((a.st_ino,a.st_dev,a.st_uid,a.st_mode&0o7777),(b.st_ino,b.st_dev,0,0o600))
            finally:os.close(fd)
            self.assertFalse((self.cache/'input.json').exists())
            self.assertEqual(self.lib.rah_check_view(v.request),0);return 0
        rc,j,r,seen=self.stage(observe=observe)
        self.assertEqual((rc,j.entered,r.created,r.prepared,r.entered,r.observer_result),(0,1,1,1,1,0))
        self.assertEqual((r.current_failed,r.cleanup_failed,r.close_failed),(0,0,0))
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
        self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.json'])
        self.assertLess(self.lib.rxit_current(C.cast(seen[0],C.POINTER(InputView))),0);self.assert_free()

    def test_preview_never_stages_or_invalidates_editor(self):
        rc,j,r,seen=self.stage(preview=True)
        self.assertEqual((rc,j.entered,seen),(0,0,[]));self.assertEqual(r.created,77)
        self.assertEqual(self.stage()[0],0)

    def test_existing_inputs_and_results_never_removed_or_overwritten(self):
        for name in ('input.new','input.json','state.new','state.json'):
            for kind in ('regular','symlink','fifo','directory'):
                self.session.load();p=self.cache/name
                if kind=='regular':p.write_bytes(b'previous');p.chmod(0o600)
                elif kind=='symlink':p.symlink_to('/dev/null')
                elif kind=='fifo':os.mkfifo(p,0o600)
                else:p.mkdir(mode=0o700)
                stat=p.lstat();rc,j,r,seen=self.stage()
                self.assertEqual((rc,j.entered,r.created,seen),(1,1,0,[]));self.assertEqual(p.lstat(),stat)
                if kind=='directory':p.rmdir()
                else:p.unlink()

    def test_original_file_directory_fsync_and_rename_failures_clean_owned_input(self):
        for mode in (1,2,3):
            self.session.load();self.lib.wo_fault(mode)
            try:rc,j,r,seen=self.stage()
            finally:self.lib.wo_fault(0)
            self.assertEqual((rc,j.entered,r.created,r.prepared,seen),(1,1,1,0,[]))
            self.assertEqual((r.cleanup_failed,r.close_failed),(0,0))
            self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.json'])

    def test_full_and_partial_enospc_clean_only_own_temp(self):
        for mode in (1,2):
            self.session.load();self.lib.rxit_write_fault(mode)
            rc,j,r,seen=self.stage();self.lib.rxit_write_fault(0)
            self.assertEqual((rc,j.entered,r.created,r.prepared,seen),(1,1,1,0,[]))
            self.assertEqual(r.cleanup_failed,0)
            self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.json'])

    def test_source_revoked_during_atomic_write_cleans_temp_before_observer(self):
        def gate():
            if any(p.stat().st_size for p in self.cache.glob('.webd-*')):
                self.state('autostart',b'off')
            return True
        rc,j,r,seen=self.stage(gate=gate)
        self.assertEqual((rc,j.entered,r.created,r.prepared,r.current_failed,r.cleanup_failed,seen),
                         (1,1,1,0,1,0,[]))
        self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.json'])

    def test_successful_syscall_followed_by_shortening_or_substitution_is_not_prepared(self):
        for mode in (3,4):
            self.session.load();self.lib.rxit_write_fault(mode)
            rc,j,r,seen=self.stage();self.lib.rxit_write_fault(0)
            self.assertEqual((rc,j.entered,r.created,r.prepared,seen),(1,1,1,0,[]))
            temps=list(self.cache.glob('.webd-*'))
            if mode==3:
                self.assertEqual((r.cleanup_failed,temps),(0,[]))
            else:
                self.assertEqual((r.current_failed,r.cleanup_failed,len(temps)),(1,1,1))
                self.assertTrue(temps[0].read_bytes().startswith(b'X'));temps[0].unlink()

    def test_foreign_destination_arriving_before_rename_is_preserved(self):
        def gate():
            if any(p.stat().st_size for p in self.cache.glob('.webd-*')) and not (self.cache/'input.new').exists():
                (self.cache/'input.new').write_bytes(b'foreign')
            return True
        rc,j,r,seen=self.stage(gate=gate)
        self.assertEqual((rc,r.created,r.prepared,r.cleanup_failed,seen),(1,1,0,0,[]))
        self.assertEqual((self.cache/'input.new').read_bytes(),b'foreign')
        self.assertFalse(list(self.cache.glob('.webd-*')))

    def test_full_8192_byte_request_preserves_exact_bytes(self):
        raw=self.request();raw+=b' '*(8192-len(raw))
        def observe(p):self.assertEqual((self.cache/'input.new').read_bytes(),raw);return 0
        self.assertEqual(self.stage(raw=raw,observe=observe)[0],0)

    def test_allocation_failures_release_owners_and_leave_no_private_input(self):
        self.lib.ro_fault(0);self.assertEqual(self.stage(allocation_fault=0)[0],0)
        count=self.stage_allocations
        for at in range(1,count+1):
            self.session.load()
            self.assertNotEqual(self.stage(allocation_fault=at)[0],0)
            self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.json'])
        self.lib.ro_fault(0)

    def test_callback_error_and_revocation_clean_input_without_retry(self):
        for mode in ('error','off','busy','cache','error-off'):
            self.session.load();self.lib.rex_reset()
            def observe(p):
                if mode in ('off','error-off'):self.state('autostart',b'off')
                elif mode=='busy':self.lib.rex_config(1,1)
                elif mode=='cache':(self.cache/'dynamic.reset').write_bytes(b'')
                return -8 if mode in ('error','error-off') else 0
            rc,j,r,seen=self.stage(observe=observe)
            self.assertEqual((rc,j.entered,r.prepared,r.entered,len(seen),r.cleanup_failed),(1,1,1,1,1,0))
            self.assertEqual(r.current_failed,int(mode!='error'))
            self.assertFalse((self.cache/'input.new').exists())
            (self.cache/'dynamic.reset').unlink(missing_ok=True)

    def test_foreign_replacement_or_inplace_change_is_preserved_and_reported(self):
        for mode in ('replace','same-inode','hardlink'):
            self.session.load()
            def observe(p):
                path=self.cache/'input.new'
                if mode=='replace':path.unlink();path.write_bytes(b'foreign');path.chmod(0o600)
                elif mode=='same-inode':path.write_bytes(b'foreign')
                else:os.link(path,self.cache/'held-by-other')
                self.assertLess(self.lib.rxit_current(p),0);return 0
            rc,j,r,_=self.stage(observe=observe)
            self.assertEqual((rc,j.entered,r.current_failed,r.cleanup_failed),(1,1,1,1))
            self.assertTrue((self.cache/'input.new').exists());(self.cache/'input.new').unlink()
            (self.cache/'held-by-other').unlink(missing_ok=True)

    def test_unrelated_new_result_preserved_while_own_input_is_cleaned(self):
        def observe(p):(self.cache/'state.json').write_bytes(b'foreign');return 0
        rc,j,r,_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.cleanup_failed),(1,1,0))
        self.assertEqual((self.cache/'state.json').read_bytes(),b'foreign')
        self.assertFalse((self.cache/'input.new').exists())

    def test_cleanup_after_directory_replacement_does_not_touch_new_directory(self):
        old=self.cache.with_name(self.cache.name+'-held')
        def observe(p):
            self.cache.rename(old);self.cache.mkdir(mode=0o700)
            (self.cache/'input.new').write_bytes(b'foreign');return 0
        rc,j,r,_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.cleanup_failed),(1,1,0))
        self.assertFalse((old/'input.new').exists());self.assertEqual((self.cache/'input.new').read_bytes(),b'foreign')

    def test_reported_close_error_still_closes_held_fd_and_marks_uncertain(self):
        def observe(p):self.lib.rxit_close_fault();return 0
        rc,j,r,_=self.stage(observe=observe)
        self.assertEqual((rc,r.entered,r.cleanup_failed,r.close_failed),(1,1,0,1))
        self.assertFalse((self.cache/'input.new').exists())

    def test_missing_or_unsafe_managed_environment_never_creates_directory(self):
        for env in (None,str(self.cache/'missing')):
            self.session.load()
            if env is None:os.environ.pop('LX06_EXTENSION_DIR',None)
            else:os.environ['LX06_EXTENSION_DIR']=env
            self.assertLess(self.stage()[0],0)
        os.environ['LX06_EXTENSION_DIR']=str(self.cache)
        self.assertFalse((self.cache/'missing').exists())

    def test_nested_stage_refuses_and_lifetime_failure_latches(self):
        def observe(p):
            @Observe
            def never(v,ctx):self.fail('nested observer');return 0
            r=InputReceipt(*([77]*7))
            self.assertLess(self.lib.rxit_consume(p.contents.request,never,None,C.byref(r)),0)
            self.assertEqual(r.created,77)
            self.state('autostart',b'off');self.assertLess(self.lib.rxit_current(p),0)
            (self.runtime_policy/'autostart').unlink();self.assertLess(self.lib.rxit_current(p),0);return 0
        self.assertEqual(self.stage(observe=observe)[0],1)

    def test_forged_handoff_cannot_substitute_a_permissive_current_callback(self):
        calls=[]
        @prior.prior.Gate
        def fake_current(ctx):calls.append('current');return 0
        @Observe
        def never(p,ctx):calls.append('observe');return 0
        def consume(p):
            fake=prior.prior.View.from_buffer_copy(p.contents)
            fake.current=C.cast(fake_current,C.c_void_p).value
            r=InputReceipt(*([77]*7))
            self.assertLess(self.lib.rxit_consume(C.byref(fake),never,None,C.byref(r)),0)
            self.assertEqual(r.created,77);return 0
        self.assertEqual(self.handoff(consume=consume)[0],0)
        self.assertEqual(calls,[]);self.assertEqual(sorted(p.name for p in self.cache.iterdir()),['dynamic.json'])

    def test_extractor_refuses_changed_input_existing_and_nonprivate_output(self):
        changed=self.work/'input-changed.c';changed.write_bytes(self.api.with_name('webd.c').read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.input_extractor.extract(changed,self.work/'refuse-input.h')
        for out in (self.work/'extension-input.generated.h',ROOT/'_input/refuse-input.h'):
            with self.assertRaises(ValueError):self.input_extractor.extract(self.api.with_name('webd.c'),out)

    def test_native_and_sanitized_input_lifecycles(self):
        for runner in self.input_runners:
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,timeout=45,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout);self.assertIn(b'cases=220',p.stdout)
            self.assertIn(b'unpublished_input_attempts=160',p.stdout)
            self.input_outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))


if __name__=='__main__':unittest.main()
