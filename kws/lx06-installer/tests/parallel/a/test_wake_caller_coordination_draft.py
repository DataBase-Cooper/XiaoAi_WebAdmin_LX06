"""Original webd poll and native binding intercept consume the same wake lock."""
import ctypes as C
import fcntl
import importlib.util
import os
import subprocess
import unittest

import test_wake_writer_coordination_draft as previous

wake = previous.wake
writers = previous.writers


class WakeCallers(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send',
                  'snapshot_files', 'assert_free'):
        locals()[_name] = previous.WakeWriters.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        previous.WakeWriters.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('wake_caller_extract', writers.DRAFT/'extract-wake-callers.py')
        cls.caller_extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.caller_extractor)
        cls.caller_header = cls.work/'wake-callers.generated.h'
        cls.signal = cls.work/'official-bind.event'
        cls.native = wake.K/'hooks/xiaoai/native-wake-bridge.c'
        cls.caller_pins = cls.caller_extractor.extract(cls.webd,cls.native,
            wake.K/'hooks/xiaoai/official-bind.h',cls.caller_header,cls.signal)
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-wake-callers.c"\n')
        cls.command += ['-DLX06_WAKE_CALLER_FIXTURE']
        cls.caller_runners=[]
        old=cls.lib
        for name, flags in (('wake-callers.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('wake-callers-runner',['-DWAKE_CALLER_RUNNER']),
            ('wake-callers-sanitized',['-DWAKE_CALLER_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.caller_runners.append(cls.work/name)
        for name, function in old.__dict__.items():
            if isinstance(function,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=function.argtypes
                getattr(cls.lib,name).restype=function.restype
        cls.lib.cr_run.argtypes=[C.c_int,C.c_uint,writers.GATE,C.c_void_p,
                                writers.GATE,C.c_void_p,C.POINTER(previous.Call)]
        cls.lib.cr_config.argtypes=[C.c_int]*3
        cls.lib.cr_text.argtypes=[C.c_int];cls.lib.cr_text.restype=C.c_char_p
        cls.lib.uh_first_init()

    def setUp(self):
        previous.WakeWriters.setUp(self)
        self.lib.cr_config(0,0,0)
        self.signal.unlink(missing_ok=True)
        self.put(self.switch,b'1\n')

    def effects(self):
        return tuple(self.lib.cr_value(i) for i in range(7))

    def run_caller(self,kind=1,event=1,*,gate=None,inside=None):
        errors=[]
        def wrap(fn):
            def callback(ctx):
                try:return fn()
                except BaseException as error:errors.append(error);return -1
            return writers.GATE(callback) if fn else writers.GATE()
        out=previous.Call(77,77,77)
        rc=self.lib.cr_run(kind,event,wrap(gate),None,wrap(inside),None,C.byref(out))
        if errors:raise errors[0]
        self.assertEqual((self.lib.wm_value(2),self.lib.wm_value(4)),(0,0))
        return rc,(out.entered,out.result,out.release_failed)

    def test_original_poll_selects_same_empty_or_nonempty_local_channel(self):
        for channel in (False,True):
            self.setUp()
            self.put(self.persistent/'demo.sh',b'#!/bin/sh\n# LX06-OFFICIALWAKEUP: on\n'+
                (b'# LX06-LOCAL-CHANNEL: hello\n' if channel else b'')+b'exit 2\n')
            prior=self.binding.read_bytes(),self.binding.stat().st_ino
            self.put(self.signal,b'demo.sh\n')
            self.assertEqual(self.run_caller(),(0,(1,0,0)))
            self.assertEqual(self.effects(),(0,1,0,0,0,1,1) if channel else (1,0,0,0,0,1,1))
            self.assertEqual((self.lib.cr_text(0),self.lib.cr_text(1)),(b'demo.sh',b'official'))
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
            self.assertFalse(self.signal.exists());self.assert_free()

    def test_poll_uses_current_binding_instead_of_trusting_mailbox_name(self):
        self.put(self.signal,b'other.sh\n')
        self.assertEqual(self.run_caller(),(0,(1,0,0)))
        self.assertEqual(self.lib.cr_text(0),b'demo.sh')
        self.assertEqual(self.effects()[0],1)

    def test_poll_paused_off_empty_and_missing_event_keep_original_no_launch(self):
        for mode in ('paused','off','empty-bind','no-event','empty-event'):
            self.setUp()
            if mode!='no-event':self.put(self.signal,b'' if mode=='empty-event' else b'demo.sh\n')
            if mode=='paused':self.lib.wm_config(0,0,0,0)
            if mode=='off':self.put(self.switch,b'0\n')
            if mode=='empty-bind':self.put(self.binding,b'')
            prior=self.binding.read_bytes(),self.binding.stat().st_ino
            self.assertEqual(self.run_caller(),(0,(1,0,0)))
            self.assertEqual(self.effects(),(0,0,0,0,0,1,1))
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
            self.assertFalse(self.signal.exists())

    def test_both_original_callers_clear_missing_marker_and_corrupt_binding(self):
        for kind in (1,2):
            for mode in ('missing','marker','corrupt'):
                self.setUp();self.put(self.signal,b'demo.sh\n')
                if mode=='missing':(self.persistent/'demo.sh').unlink()
                elif mode=='marker':self.put(self.persistent/'demo.sh',b'#!/bin/sh\nexit 2\n')
                else:self.put(self.binding,b'../bad\n')
                self.assertEqual(self.run_caller(kind),(0,(1,0,0)))
                self.assertEqual(self.binding.read_bytes(),b'')
                self.assertEqual(self.effects(),(0,0,0,0,0,1,1));self.assert_free()

    def test_native_confirmed_bind_signals_original_bytes_and_preempts_once(self):
        for busy,pending in ((0,0),(1,0),(0,1),(1,1)):
            self.setUp();self.lib.cr_config(busy,pending,0)
            prior=self.binding.read_bytes(),self.binding.stat().st_ino
            self.assertEqual(self.run_caller(2),(0,(1,1,0)))
            self.assertEqual(self.effects(),(0,0,1,int(bool(busy or pending)),1,0,1))
            self.assertEqual(self.signal.read_bytes(),b'demo.sh\n')
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
            self.assertFalse(list(self.work.glob('official-bind.event.tmp*')))

    def test_native_suspect_nonwake_paused_or_empty_never_signals(self):
        for mode,event in (('suspect',0x101),('other',0),('paused',1),('empty',1)):
            self.setUp()
            if mode=='paused':self.lib.wm_config(0,0,0,0)
            if mode=='empty':self.put(self.binding,b'')
            prior=self.binding.read_bytes(),self.binding.stat().st_ino
            self.assertEqual(self.run_caller(2,event),(0,(1,0,0)))
            self.assertEqual(self.effects(),(0,0,0,0,0,1,1))
            self.assertFalse(self.signal.exists())
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)

    def test_same_http_review_blocks_callers_without_consuming_event_or_clearing(self):
        self.put(self.signal,b'demo.sh\n');prior=self.binding.read_bytes(),self.binding.stat().st_ino
        def finish(*args):
            for kind in (1,2):self.assertEqual(self.run_caller(kind),(-1,(0,-1,0)))
            child=subprocess.run([str(self.caller_runners[0]),'--blocked'],capture_output=True,timeout=10)
            self.assertEqual(child.returncode,0,child.stderr.decode())
            self.assertIn(b'effects=0 fd_stable=1',child.stdout)
            self.assertEqual(self.signal.read_bytes(),b'demo.sh\n')
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
            self.assertEqual(self.effects(),(0,0,0,0,0,1,1));return 0
        self.actions['finish']=finish
        self.decode(self.source_send(),200);self.done(accepted=1,managed=0)
        self.assertEqual(self.run_caller(),(0,(1,0,0)));self.assertEqual(self.effects()[0],1)

    def test_inside_owner_refusal_before_original_caller_preserves_event(self):
        self.put(self.signal,b'demo.sh\n')
        prior=self.binding.read_bytes(),self.binding.stat().st_ino
        self.assertEqual(self.run_caller(inside=lambda:1),(0,(1,-91,0)))
        self.assertEqual(self.effects(),(0,0,0,0,0,1,1))
        self.assertEqual(self.signal.read_bytes(),b'demo.sh\n')
        self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
        self.assert_free()

    def test_external_or_missing_mutation_lock_defers_with_original_event_intact(self):
        self.put(self.signal,b'demo.sh\n');prior=self.binding.read_bytes(),self.binding.stat().st_ino
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            for kind in (1,2):self.assertEqual(self.run_caller(kind),(-1,(0,-1,0)))
            with self.lock.open('rb') as second:
                with self.assertRaises(BlockingIOError):fcntl.flock(second,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.lock.unlink()
        for kind in (1,2):self.assertEqual(self.run_caller(kind),(-1,(0,-1,0)))
        self.assertFalse(self.lock.exists());self.assertEqual(self.signal.read_bytes(),b'demo.sh\n')
        self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)

    def test_owner_refusal_and_lock_replacement_before_dispatch_do_not_consume(self):
        self.put(self.signal,b'demo.sh\n')
        self.assertEqual(self.run_caller(gate=lambda:1),(-1,(0,-1,0)))
        def replace():self.lock.unlink();self.put(self.lock,b'');return 0
        self.assertEqual(self.run_caller(gate=replace),(-1,(0,-1,0)))
        self.assertEqual(self.signal.read_bytes(),b'demo.sh\n');self.assertEqual(self.effects()[0],0)

    def test_owner_revocation_after_acquire_is_rechecked_before_mailbox_read(self):
        self.put(self.signal,b'demo.sh\n');calls=[]
        def gate():calls.append(1);return len(calls)>1
        self.assertEqual(self.run_caller(gate=gate),(0,(1,-91,0)))
        self.assertEqual(len(calls),2)
        self.assertEqual(self.signal.read_bytes(),b'demo.sh\n')
        self.assertEqual(self.effects(),(0,0,0,0,0,1,1));self.assert_free()

    def test_same_process_reentry_is_rejected_without_overwriting_outer_receipt(self):
        self.put(self.signal,b'demo.sh\n')
        # The nested refusal has no authority to consume the event or close the
        # outer borrow. The original poll still runs once under that borrow.
        # run_caller's postcondition expects no active borrow, so call C directly.
        def nested():
            out=previous.Call(77,77,77)
            rc=self.lib.cr_run(2,1,writers.GATE(),None,writers.GATE(),None,C.byref(out))
            self.assertEqual((rc,out.entered,out.result,out.release_failed),(-1,0,-1,0));return 0
        self.assertEqual(self.run_caller(inside=nested),(0,(1,0,0)))
        self.assertEqual(self.effects()[0],1);self.assertFalse(self.signal.exists());self.assert_free()

    def test_original_stale_cleanup_failure_is_not_reported_as_persistence_success(self):
        for kind in (1,2):
            self.setUp();self.put(self.signal,b'demo.sh\n');(self.persistent/'demo.sh').unlink()
            prior=self.binding.read_bytes(),self.binding.stat().st_ino
            self.lib.wm_config(0,1,1,0)
            self.assertEqual(self.run_caller(kind),(0,(1,0,0)))
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
            self.assertEqual(self.effects(),(0,0,0,0,0,1,1))
            self.assertFalse(list(self.wake.glob('official_bind.tmp*')))

    def test_cleanup_commit_boundary_rechecks_owner_and_lock_before_original_rename(self):
        for kind in (1,2):
            for mode in ('owner','lock'):
                self.setUp();self.put(self.signal,b'demo.sh\n');(self.persistent/'demo.sh').unlink()
                prior=self.binding.read_bytes(),self.binding.stat().st_ino
                events=[]
                def gate():
                    if not self.lib.wm_value(3):return 0
                    events.append('rename')
                    if mode=='owner':return 1
                    self.lock.unlink();self.put(self.lock,b'');return 0
                self.assertEqual(self.run_caller(kind,gate=gate),(0,(1,0,0)))
                self.assertEqual(events,['rename']);self.assertEqual(self.values(8),(0,))
                self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
                self.assertEqual(self.effects(),(0,0,0,0,0,1,1))
                self.assertFalse(list(self.wake.glob('official_bind.tmp*')));self.assert_free()

    def test_signal_failure_and_post_record_revocation_preserve_original_suppression(self):
        for mode in ('rename','owner'):
            self.setUp()
            if mode=='rename':self.lib.wm_config(0,1,1,0)
            gate=(lambda:self.lib.cr_value(2)>0) if mode=='owner' else None
            self.assertEqual(self.run_caller(2,gate=gate),(0,(1,1,0)))
            self.assertFalse(self.signal.exists())
            self.assertEqual(self.effects(),(0,0,1,0,2,0,1))
            self.assertFalse(list(self.work.glob('official-bind.event.tmp*')))
        # A callback return of 1 is the original suppression choice, not delivery.

    def test_original_poll_launch_failure_consumes_event_and_restores_source(self):
        for channel in (False,True):
            self.setUp();self.lib.cr_config(0,0,1)
            if channel:self.put(self.persistent/'demo.sh',
                b'# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: hi\nexit 2\n')
            self.put(self.signal,b'demo.sh\n')
            self.assertEqual(self.run_caller(),(0,(1,0,0)))
            self.assertEqual(self.effects()[4:],(0,1,1))  # ww_log uses the original writer hook
            self.assertEqual(self.lib.wm_value(1),1);self.assertFalse(self.signal.exists())

    def test_release_error_does_not_repeat_successful_native_signal(self):
        self.lib.wm_config(0,1,0,1)
        self.assertEqual(self.run_caller(2),(0,(1,1,1)))
        self.assertEqual(self.signal.read_bytes(),b'demo.sh\n')
        self.assertEqual(self.effects()[2:4],(1,0));self.assertEqual(self.lib.wm_value(3),1)
        self.assert_free()

    def test_normal_and_sanitized_original_caller_cycles(self):
        for runner in self.caller_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=30,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertIn(b'cases=60 stale_cleanup=60 fd_stable=1',p.stdout)

    def test_source_pins_and_fixture_guard(self):
        with self.assertRaises(ValueError):
            self.caller_extractor.extract(self.webd,self.native,wake.K/'hooks/xiaoai/official-bind.h',
                self.caller_header,self.signal)
        for label,original in (('webd',self.webd),('native',self.native),
                               ('official',wake.K/'hooks/xiaoai/official-bind.h')):
            modified=self.work/('drift-'+label);modified.write_bytes(original.read_bytes()+b'\n')
            args=[self.webd,self.native,wake.K/'hooks/xiaoai/official-bind.h']
            args[('webd','native','official').index(label)]=modified
            with self.assertRaises(ValueError):
                self.caller_extractor.extract(*args,self.work/'drift-output.h',self.signal)
        p=subprocess.run(['gcc','-x','c','-fsyntax-only',str(writers.DRAFT/'test-wake-callers.c')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
