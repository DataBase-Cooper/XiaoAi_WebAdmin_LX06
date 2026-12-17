"""Original binding interception consumes the retained effective official item."""
import ctypes as C
import fcntl
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_channel_draft as prior
from test_expression_source_draft import Delivery
from test_expression_window_draft import Outcome
from owner_transaction_draft import Gate


class RecognitionBinding(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send', 'snapshot_files',
                  'assert_free', 'effects', 'run_caller', 'fixture', 'poll', 'take', 'policy', 'stats'):
        locals()[_name] = prior.RecognitionChannel.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionChannel.setUpClass.__func__(cls)
        cls.caller_header.unlink()
        cls.binding_pins = cls.caller_extractor.extract(cls.webd, cls.native,
            Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h',
            cls.caller_header, cls.signal, bound=True, recognition=True)
        for name in ('recognition-binding.inc', 'test-recognition-binding.c'):
            (cls.work/name).write_bytes((prior.DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-binding.c"\n')
        cls.command += ['-DLX06_RECOGNITION_BINDING_FIXTURE']
        old = cls.lib
        cls.binding_runners = []
        for name, flags in (('recognition-binding.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('recognition-binding-runner', ['-DREC_BINDING_RUNNER']),
                ('recognition-binding-sanitized', ['-DREC_BINDING_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            p = subprocess.run([*cls.command, *flags, '-o', str(cls.work/name)], capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.binding_runners.append(cls.work/name)
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.rb_run.argtypes = [C.c_int, C.c_uint]
        cls.lib.rb_poll.argtypes = [C.c_char_p, C.POINTER(Outcome)]
        cls.lib.rb_take.argtypes = [C.c_uint64, C.c_uint64]
        cls.lib.rb_saved.argtypes = [C.POINTER(Delivery)]
        cls.lib.rb_option.argtypes = [C.c_int, C.c_int]
        cls.lib.rb_stat.argtypes = [C.c_int]

    def setUp(self):
        self.lib.rb_reset()
        prior.RecognitionChannel.setUp(self)
        self.lib.wm_config(0, 1, 0, 0)
        self.lib.cr_config(0, 0, 0)
        # Actual original native caller consumes these private paths.
        self.put(self.switch, b'1\n')
        self.put(self.binding, b'demo.sh\n')

    def tearDown(self):
        self.lib.rb_release()
        prior.RecognitionChannel.tearDown(self)

    def saved(self):
        out = Delivery(); self.lib.rb_saved(C.byref(out)); return out

    def final(self, text):
        out = Outcome(); rc = self.lib.rb_poll(text.encode(), C.byref(out)); return rc, out

    def intercept(self, expected=1):
        self.assertEqual(self.lib.rb_run(2, 1), expected)

    def start(self):
        self.intercept()
        self.assertEqual(self.lib.rb_run(1, 1), 0)

    def test_valid_native_checks_without_reader_then_poll_uses_official_candidates(self):
        self.intercept()
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.assertEqual(self.stats()[-1], 0)
        self.assertEqual(self.signal.read_bytes(), b'demo.sh\n')
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.final('官用 A => B，C！')[1].status, 1)
        self.assertEqual(self.lib.rb_take(3, 4), 0)
        self.assertEqual(self.lib.rb_take(3, 4), -1)
        self.assertEqual((self.saved().source, self.saved().script), (b'official', b'demo.sh'))
        self.assertEqual(self.saved().match.vars[0].value, 'A => B，C'.encode())

    def test_official_off_returns_stock_before_record_preempt_or_signal(self):
        self.policy({'channels': {'official': {'mode': 'off'}}})
        self.lib.cr_config(1, 1, 0); raw = self.binding.read_bytes()
        self.intercept(0)
        self.assertEqual(self.effects(), (0, 0, 0, 0, 0, 1, 1))
        self.assertFalse(self.signal.exists())
        self.assertEqual(self.binding.read_bytes(), raw)
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_unmodified_native_caller_reproduces_off_policy_interception(self):
        # Compile the same pinned original consumer without the new decision
        # adaptation; no production source or authority pin is changed.
        saved = self.caller_header.read_bytes()
        try:
            self.caller_header.unlink()
            self.caller_extractor.extract(self.webd, self.native,
                Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h',
                self.caller_header, self.signal, bound=True)
            p = subprocess.run([*self.command, '-shared', '-fPIC', '-Wl,-z,defs',
                                '-o', str(self.work/'binding-before.so')], capture_output=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
        finally:
            self.caller_header.write_bytes(saved)
        old = C.CDLL(str(self.work/'binding-before.so'))
        class Call(C.Structure):
            _fields_ = [('entered', C.c_int), ('result', C.c_int), ('release_failed', C.c_int)]
        old.cr_run.argtypes = [C.c_int, C.c_uint, Gate, C.c_void_p, Gate, C.c_void_p, C.POINTER(Call)]
        old.wm_config(0, 1, 0, 0); old.cr_config(1, 1, 0)
        self.policy({'channels': {'official': {'mode': 'off'}}})
        result = Call()
        self.assertEqual(old.cr_run(2, 1, Gate(), None, Gate(), None, C.byref(result)), 0)
        self.assertEqual((result.entered, result.result, result.release_failed), (1, 1, 0))
        self.assertEqual((old.cr_value(2), old.cr_value(3)), (1, 1))
        self.signal.unlink(); self.intercept(0)
        self.assertFalse(self.signal.exists()); self.assertEqual(self.effects()[2:4], (0, 0))

    def test_empty_effective_official_item_returns_stock(self):
        self.put(self.record, json.dumps({'lx06_ctl_v1': json.dumps(
            {'小爱通道唤醒词': ''}, ensure_ascii=False)}, ensure_ascii=False).encode())
        self.intercept(0); self.assertEqual(self.lib.rb_stat(0), 0)
        self.assertFalse(self.signal.exists())

    def test_local_off_official_on_is_direct_without_reader_or_matcher(self):
        self.policy({'channels': {'local': {'mode': 'off'}}})
        self.start(); self.assertEqual(self.stats()[:3], (0, 0, 0))
        self.assertEqual(self.lib.rb_take(3, 4), 0)
        self.assertEqual((self.saved().legacy, self.saved().text), (1, '小爱同学'.encode()))
        self.assertEqual(self.stats()[-1], 0)

    def test_independent_official_item_never_borrows_local_text(self):
        self.start(); self.assertEqual(self.final('本地固定')[1].status, 4)
        self.assertLess(self.lib.rb_take(3, 4), 0)
        self.assertEqual(self.stats()[3], 0)

    def test_disabled_and_missing_marker_targets_keep_binding_bytes_and_stock(self):
        for paused in (True, False):
            with self.subTest(paused=paused):
                if paused: self.lib.wm_config(0, 0, 0, 0)
                else:
                    self.lib.wm_config(0, 1, 0, 0)
                    self.put(self.script, self.header.replace(b'# LX06-OFFICIALWAKEUP: on\n', b'')+b'exit 2\n')
                before = self.binding.read_bytes(); self.intercept(0)
                self.assertEqual(self.binding.read_bytes(), before)
                self.assertFalse(self.signal.exists())

    def test_official_switch_off_does_not_open_reader_or_preempt(self):
        self.put(self.switch, b'0\n'); self.lib.cr_config(1, 1, 0)
        self.intercept(0); self.assertEqual(self.effects()[2:4], (0, 0))
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_unavailable_or_corrupt_binding_snapshot_has_no_native_effects(self):
        for data in (b'../bad\n', b'demo.sh\x00other.sh\n', b'a'*80):
            with self.subTest(data=data):
                self.put(self.binding, data); self.intercept(0)
                self.assertEqual(self.binding.read_bytes(), data)
                self.assertFalse(self.signal.exists()); self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_allocation_failure_keeps_binding_and_stock_callback_available(self):
        before = self.binding.read_bytes()
        self.lib.rb_option(3, 1); self.intercept(0)
        self.assertEqual(self.binding.read_bytes(), before); self.assertFalse(self.signal.exists())
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.assertEqual(self.lib.rb_stat(4), 1)
        self.lib.rb_reset(); self.lib.ce_option(2, 1); self.intercept(0)
        self.assertFalse(self.signal.exists()); self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_busy_wake_lock_does_not_intercept_or_mutate_binding(self):
        before = self.binding.read_bytes()
        with self.lock.open('rb') as f:
            fcntl.flock(f, fcntl.LOCK_EX|fcntl.LOCK_NB); self.intercept(0)
        self.assertEqual(self.binding.read_bytes(), before); self.assertFalse(self.signal.exists())
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_binding_change_after_hit_refuses_delivery_and_closes_reader(self):
        self.start(); self.assertEqual(self.final('官方固定')[1].status, 1)
        self.put(self.binding, b'other.sh\n')
        self.assertLess(self.lib.rb_take(3, 4), 0); self.assertEqual(self.stats()[:4], (0, 1, 1, 0))

    def test_settings_change_after_native_is_rechecked_before_poll(self):
        self.intercept(); self.policy({'channels': {'official': {'mode': 'off'}}})
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.lib.rb_stat(1), 0); self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_old_event_cannot_select_the_new_current_binding_target(self):
        self.intercept(); self.put(self.signal, b'other.sh\n')
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.lib.rb_stat(0), 1); self.assertEqual(self.lib.rb_stat(1), 0)
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_scripts_paused_after_hit_refuse_delivery(self):
        self.start(); self.assertEqual(self.final('官方固定')[1].status, 1)
        self.lib.wm_config(0, 0, 0, 0)
        self.assertLess(self.lib.rb_take(3, 4), 0); self.assertEqual(self.stats()[3], 0)

    def test_source_and_owner_revocation_before_native_cause_stock_fallback(self):
        for event, mutation in ((8, 1), (7, 3)):
            with self.subTest(event=event):
                self.lib.rb_reset(); self.put(self.script, self.header+b'exit 2\n')
                self.lib.es_config(event, mutation, 0, 0); self.intercept(0)
                self.assertEqual(self.stats()[:4], (0, 0, 0, 0)); self.assertFalse(self.signal.exists())

    def test_source_revoked_by_asr_open_cannot_deliver_or_fall_back_direct(self):
        self.intercept(); self.lib.es_config(1, 1, 0, 0)
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.stats()[:4], (0, 1, 1, 0)); self.assertLess(self.lib.rb_take(3, 4), 0)

    def test_wrong_owner_and_epoch_do_not_consume_delivery(self):
        self.start(); self.assertEqual(self.final('官方固定')[1].status, 1)
        self.assertLess(self.lib.rb_take(30, 4), 0); self.assertLess(self.lib.rb_take(3, 40), 0)
        self.assertEqual(self.lib.rb_take(3, 4), 0)

    def test_reentry_and_cancellation_in_owner_callback(self):
        self.start(); self.lib.rb_option(0, 1)
        self.assertEqual(self.final('官方固定')[1].status, 1)
        self.assertEqual(self.lib.rb_stat(2), -1)
        self.lib.rb_option(1, 1); self.assertLess(self.lib.rb_take(3, 4), 0)
        self.assertEqual(self.stats()[3], 0)

    def test_retained_settings_and_wake_locks_are_released_on_close(self):
        self.start()
        for path in (self.lock, self.hcls.store/'.lock'):
            with path.open('rb') as f:
                with self.assertRaises(BlockingIOError): fcntl.flock(f, fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.lib.rb_release()
        for path in (self.lock, self.hcls.store/'.lock'):
            with path.open('rb') as f: fcntl.flock(f, fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_real_native_and_poll_normal_and_sanitized_runners(self):
        for runner in self.binding_runners:
            p = subprocess.run([str(runner)], capture_output=True, timeout=30,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1'})
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertIn(b'off_stock=20 pause_owner=20 fd_stable=1', p.stdout)
            self.assertIn(b'model readiness revoked after capture=20 no_native_effects=1', p.stdout)
            self.assertEqual(p.stderr, b'')
            print(runner.name+': '+p.stdout.decode().strip(), flush=True)

    def test_copied_binding_sources_are_current(self):
        for name in ('recognition-binding.inc', 'test-recognition-binding.c', 'recognition-channel-source.inc'):
            self.assertEqual((self.work/name).read_bytes(), (prior.DRAFT/name).read_bytes(), name)

    def test_fixture_macro_is_required(self):
        command = [s for s in self.command if s != '-DLX06_RECOGNITION_BINDING_FIXTURE']
        p = subprocess.run([*command, '-shared', '-fPIC', '-o', str(self.work/'forbidden-binding.so')],
                           capture_output=True, timeout=30)
        self.assertNotEqual(p.returncode, 0); self.assertIn(b'recognition binding is fixture-only', p.stderr)


if __name__ == '__main__': unittest.main()
