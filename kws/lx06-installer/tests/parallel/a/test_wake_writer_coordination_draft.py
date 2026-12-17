"""Same original wake lock for the review source and original official writers."""
import ctypes as C
import fcntl
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import unittest

import test_wake_review_source_draft as wake
import test_web_writer_draft as writers


class Call(C.Structure):
    _fields_ = [('entered', C.c_int), ('result', C.c_int), ('release_failed', C.c_int)]


class WakeWriters(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send'):
        locals()[_name] = wake.WakeReview.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        wake.WakeReview.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('wake_writer_extract', writers.DRAFT/'extract-wake-writers.py')
        cls.writer_extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.writer_extractor)
        cls.writer_header = cls.work/'wake-writers.generated.h'
        cls.writer_pins = cls.writer_extractor.extract(cls.webd, wake.K/'hooks/xiaoai/official-bind.h',
            cls.writer_header, cls.work/'wake-source', cls.work/'wake-locks', cls.work/'route.default')
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-wake-writers.c"\n')
        cls.command += ['-DLX06_WAKE_WRITER_FIXTURE', '-iquote', str(wake.K/'hooks/xiaoai'), '-Wl,--wrap=close']
        cls.writer_runners = []
        old = cls.lib
        for name, flags in (('wake-writers.so', ['-shared','-fPIC','-Wl,-z,defs']),
            ('wake-writers-runner', ['-DWAKE_WRITER_RUNNER']),
            ('wake-writers-sanitized', ['-DWAKE_WRITER_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p = subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.writer_runners.append(cls.work/name)
        for name, function in old.__dict__.items():
            if isinstance(function, C._CFuncPtr):
                getattr(cls.lib,name).argtypes = function.argtypes
                getattr(cls.lib,name).restype = function.restype
        cls.lib.wm_run.argtypes = [C.c_int,C.c_int,C.c_char_p,writers.GATE,C.c_void_p,
                                   writers.GATE,C.c_void_p,C.POINTER(Call)]
        cls.lib.wm_enrollment_wrapper.argtypes = [C.c_int]
        cls.lib.wm_config.argtypes = [C.c_int]*4
        cls.lib.uh_first_init();cls.addClassCleanup(cls.lib.wm_unhold)

    def setUp(self):
        wake.WakeReview.setUp(self)
        self.lib.wm_config(0,1,0,0)
        self.route = self.work/'route.default';self.route.unlink(missing_ok=True)
        self.put(self.persistent/'demo.sh', b'#!/bin/sh\n# LX06-OFFICIALWAKEUP: on\nexit 2\n')

    @staticmethod
    def writer_response(client):
        client.settimeout(1)
        chunks=[]
        while True:
            data=client.recv(65536)
            if not data:return b''.join(chunks)
            chunks.append(data)

    def run_writer(self, kind=1, body=b'{"on":"1"}', *, gate=None, inside=None):
        errors = []
        def wrap(fn):
            def callback(ctx):
                try:return fn()
                except BaseException as error:errors.append(error);return -1
            return writers.GATE(callback) if fn else writers.GATE()
        out = Call(77,77,77)
        left,right = socket.socketpair()
        try:
            rc = self.lib.wm_run(kind,left.fileno(),body,wrap(gate),None,wrap(inside),None,C.byref(out))
            left.close();response = self.writer_response(right)
        finally:left.close();right.close()
        if errors:raise errors[0]
        self.assertEqual(self.lib.wm_value(2),0)
        self.assertEqual(self.lib.wm_value(4),0)
        return rc, (out.entered,out.result,out.release_failed), response

    def original_modify(self):
        left,right = socket.socketpair()
        try:
            called = self.lib.wm_enrollment_wrapper(left.fileno())
            left.close();response = self.writer_response(right)
            return called,response
        finally:left.close();right.close()

    def no_change(self, snapshot):
        for path, expected in snapshot.items():
            self.assertEqual((path.read_bytes(),path.stat().st_ino),expected)
        self.assertFalse(self.route.exists())

    def snapshot_files(self):
        return {p:(p.read_bytes(),p.stat().st_ino) for p in (self.conf,self.switch,self.binding)}

    def assert_free(self):
        with self.lock.open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_original_toggle_and_binding_handlers_write_original_bytes_and_keep_lock_inode(self):
        inode = self.lock.stat().st_ino
        rc,out,response = self.run_writer()
        self.assertEqual((rc,out),(0,(1,0,0)));self.assertIn(b'200 OK',response)
        self.assertEqual(self.switch.read_bytes(),b'1');self.assertEqual(self.route.read_bytes(),b'official')
        self.assertEqual((self.lib.wm_value(0),self.lib.wm_value(1)),(1,1))
        rc,out,response = self.run_writer(2,b'{"script":"demo.sh","confirm":"1"}')
        self.assertEqual((rc,out),(0,(1,0,0)));self.assertIn(b'200 OK',response)
        self.assertEqual(self.binding.read_bytes(),b'demo.sh\n')
        self.assertEqual(self.lock.stat().st_ino,inode);self.assert_free()

    def test_same_review_lease_blocks_all_official_writers_and_original_enrollment_wrapper(self):
        snapshot = self.snapshot_files()
        def finish(*args):
            for kind,body in ((1,b'{"on":"1"}'),(2,b'{"script":""}'),(3,b''),(4,b'demo.sh')):
                rc,out,response = self.run_writer(kind,body)
                self.assertEqual((rc,out,response),(-1,(0,-1,0),b''))
            child=subprocess.run([str(self.writer_runners[0]),'--blocked'],capture_output=True,timeout=10)
            self.assertEqual(child.returncode,0,child.stderr.decode())
            self.assertIn(b'callbacks=0 fd_stable=1',child.stdout)
            self.assertEqual(self.lib.wr_current(),0);self.no_change(snapshot);return 0
        self.actions['finish'] = finish
        self.decode(self.source_send(),200);self.done(accepted=1,managed=0)
        self.assert_free()

    def test_held_writer_scope_blocks_review_acquisition_then_release_allows_it(self):
        self.assertEqual(self.lib.wm_hold(),0)
        try:
            self.decode(self.source_send(),503)
            self.assertEqual((self.source_acquired,self.released),(0,0));self.unchanged()
        finally:self.assertEqual(self.lib.wm_unhold(),0)
        self.setUp()
        self.decode(self.source_send(),200);self.done(accepted=1,managed=0)

    def test_external_recorder_lock_blocks_both_paths_without_being_unlocked(self):
        snapshot = self.snapshot_files()
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.run_writer()[:2],(-1,(0,-1,0)))
            called,response = self.original_modify();self.assertEqual(called,0);self.assertIn(b'409',response)
            with self.lock.open('rb') as second:
                with self.assertRaises(BlockingIOError):fcntl.flock(second,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.no_change(snapshot);self.assert_free()

    def test_original_binding_clear_pause_stale_cleanup_and_uninstall_decisions(self):
        self.assertEqual(self.run_writer(3,b'')[:2],(0,(1,1,0)))  # armed
        self.lib.wm_config(0,0,0,0)
        prior=self.binding.read_bytes(),self.binding.stat().st_ino
        self.assertEqual(self.run_writer(3,b'')[:2],(0,(1,2,0)))  # paused retains binding
        self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
        self.lib.wm_config(0,1,0,0);(self.persistent/'demo.sh').unlink()
        self.assertEqual(self.run_writer(3,b'')[:2],(0,(1,3,0)))
        self.assertEqual(self.binding.read_bytes(),b'')
        self.put(self.binding,b'demo.sh\n')
        self.run_writer(4,b'other.sh');self.assertEqual(self.binding.read_bytes(),b'demo.sh\n')
        self.run_writer(4,b'demo.sh');self.assertEqual(self.binding.read_bytes(),b'')
        self.put(self.binding,b'../bad\n')
        self.assertEqual(self.run_writer(3,b'')[:2],(0,(1,3,0)))
        self.assertEqual(self.binding.read_bytes(),b'');self.assert_free()

    def test_original_binding_validation_and_confirmation_remain_in_handler(self):
        prior=self.binding.read_bytes(),self.binding.stat().st_ino
        for body in (b'{"script":"demo.sh"}',b'{"script":"../bad","confirm":"1"}',
                     b'{"script":"absent.sh","confirm":"1"}',b'{}',b'{"script":"a","script":"b"}'):
            rc,out,response=self.run_writer(2,body)
            self.assertEqual((rc,out),(0,(1,0,0)));self.assertIn(b'400 Bad Request',response)
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
        rc,out,response=self.run_writer(2,b'{"script":""}')
        self.assertEqual((rc,out),(0,(1,0,0)));self.assertIn(b'200 OK',response)
        self.assertEqual(self.binding.read_bytes(),b'')

    def test_missing_unsafe_or_replaced_lock_never_creates_a_writer_participant(self):
        for mode in ('missing','symlink','hardlink','fifo','writeable','directory'):
            with self.subTest(mode=mode):
                self.setUp();snapshot=self.snapshot_files();self.lock.unlink()
                if mode=='symlink':self.lock.symlink_to(self.conf)
                elif mode=='hardlink':os.link(self.conf,self.lock)
                elif mode=='fifo':os.mkfifo(self.lock,0o600)
                elif mode=='writeable':self.put(self.lock,b'');self.lock.chmod(0o666)
                elif mode=='directory':self.lock.mkdir()
                self.assertEqual(self.run_writer()[:2],(-1,(0,-1,0)));self.no_change(snapshot)
                if mode=='missing':self.assertFalse(self.lock.exists())

    def test_gate_refusal_and_changes_before_dispatch_preserve_original_targets(self):
        snapshot=self.snapshot_files()
        self.assertEqual(self.run_writer(gate=lambda:1)[:2],(-1,(0,-1,0)))
        self.no_change(snapshot);self.assert_free()
        def replace_lock():
            self.lock.unlink();self.put(self.lock,b'');return 0
        self.assertEqual(self.run_writer(gate=replace_lock)[:2],(-1,(0,-1,0)))
        self.no_change(snapshot);self.assert_free()
        def replace_directory():
            moved=self.work/'retired-writer-wake';self.wake.rename(moved);self.wake.mkdir(mode=0o700)
            return 0
        try:self.assertEqual(self.run_writer(gate=replace_directory)[:2],(-1,(0,-1,0)))
        finally:
            self.wake.rmdir();(self.work/'retired-writer-wake').rename(self.wake)
        self.no_change(snapshot)

    def test_original_rename_failure_and_fsync_boundary_gate_do_not_apply_engine_side_effects(self):
        for kind,body in ((1,b'{"on":"1"}'),(2,b'{"script":""}')):
            self.setUp();snapshot=self.snapshot_files();self.lib.wm_config(0,1,1,0)
            rc,out,response=self.run_writer(kind,body)
            self.assertEqual((rc,out),(0,(1,0,0)));self.assertIn(b'HTTP/1.1 500 ',response)
            self.no_change(snapshot);self.assertEqual((self.lib.wm_value(0),self.lib.wm_value(1)),(0,0))
            self.assertFalse(list(self.wake.glob('*.tmp*')));self.assert_free()
        self.setUp();snapshot=self.snapshot_files();calls=[]
        def gate():calls.append(1);return len(calls)>1
        rc,out,response=self.run_writer(gate=gate)
        self.assertEqual((rc,out),(0,(1,0,0)));self.assertIn(b'500',response)
        self.no_change(snapshot);self.assertEqual(len(calls),2);self.assert_free()

    def test_real_fsync_owner_revocation_and_lock_replacement_refuse_original_rename(self):
        for mode in ('revoke','replace-lock'):
            self.setUp();snapshot=self.snapshot_files();revoked=[];events=[]
            def event(stage):
                if stage!=101:return
                events.append(stage)
                if mode=='revoke':revoked.append(1)
                else:self.lock.unlink();self.put(self.lock,b'')
            self.event=wake.bundle.EVENT(event);self.lib.uh_set_event(self.event)
            rc,out,response=self.run_writer(gate=lambda:bool(revoked))
            self.assertEqual((rc,out),(0,(1,0,0)));self.assertIn(b'HTTP/1.1 500 ',response)
            self.assertEqual(events,[101]);self.assertEqual(self.values(8),(1,))
            self.no_change(snapshot);self.assertEqual((self.lib.wm_value(0),self.lib.wm_value(1)),(0,0))
            self.assertFalse(list(self.wake.glob('*.tmp*')));self.assert_free()

    def test_successful_write_survives_release_error_without_retry(self):
        self.lib.wm_config(0,1,0,1)
        rc,out,response=self.run_writer()
        self.assertEqual((rc,out),(0,(1,0,1)));self.assertIn(b'200 OK',response)
        self.assertEqual(self.switch.read_bytes(),b'1');self.assertEqual(self.lib.wm_value(3),1)
        self.assert_free()

    def test_original_enrollment_wrapper_recording_busy_and_normal_dispatch(self):
        self.lib.wm_config(1,1,0,0)
        called,response=self.original_modify();self.assertEqual(called,0);self.assertIn(b'409',response)
        self.lib.wm_config(0,1,0,0)
        called,response=self.original_modify();self.assertEqual((called,response),(1,b''));self.assert_free()

    def test_normal_and_sanitized_original_writer_cycles(self):
        for runner in self.writer_runners:
            p=subprocess.run([str(runner)],capture_output=True,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertIn(b'cases=80 fd_stable=1',p.stdout)

    def test_source_pins_distinct_output_and_fixture_guard(self):
        with self.assertRaises(ValueError):
            self.writer_extractor.extract(self.webd,wake.K/'hooks/xiaoai/official-bind.h',self.writer_header,
                self.wake,self.locks,self.route)
        modified=self.work/'changed-webd.c';modified.write_bytes(self.webd.read_bytes()+b'\n')
        with self.assertRaises(ValueError):
            self.writer_extractor.extract(modified,wake.K/'hooks/xiaoai/official-bind.h',self.work/'refused.h',
                self.wake,self.locks,self.route)
        p=subprocess.run(['gcc','-x','c','-fsyntax-only',str(writers.DRAFT/'ctl-wake-mutation.inc')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'fixture-only',p.stderr)


if __name__ == '__main__':unittest.main()
