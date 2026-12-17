"""A-06 complete original native callback after the scoped binding attempt."""
import ctypes as C
import errno
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_publication_draft as previous

DRAFT = previous.DRAFT


class RecognitionNative(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send', 'snapshot_files',
                  'assert_free', 'effects', 'run_caller', 'fixture', 'poll', 'take', 'policy', 'stats',
                  'saved', 'final', 'intercept', 'start'):
        locals()[_name] = previous.RecognitionPublication.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        previous.RecognitionPublication.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('native_forward_extract', DRAFT/'extract-native-forward.py')
        cls.extractor = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.extractor)
        cls.forward_header = cls.work/'native-forward.generated.h'
        cls.forward_pin = cls.extractor.extract(cls.native, cls.forward_header)
        for name in ('recognition-native.inc', 'test-recognition-native.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-native.c"\n')
        cls.command += ['-DLX06_RECOGNITION_NATIVE_FIXTURE', '-pthread']
        old = cls.lib; cls.native_runners = []
        for name, flags in (('recognition-native.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('recognition-native-runner', ['-DREC_NATIVE_RUNNER']),
                ('recognition-native-sanitized', ['-DREC_NATIVE_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            p = subprocess.run([*cls.command, *flags, '-o', str(cls.work/name)], capture_output=True, timeout=60)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.native_runners.append(cls.work/name)
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.rn_forward.argtypes = [C.c_uint, C.c_int]
        cls.lib.rn_forward_angle.argtypes = [C.c_uint, C.c_float, C.c_int]
        cls.lib.rn_callback_angle.restype = C.c_float
        cls.lib.rn_option.argtypes = [C.c_int, C.c_int]
        cls.native_outputs = []
        if os.environ.get('LX06_NATIVE_REPORT'):
            def report():
                names = ('recognition-native.inc', 'test-recognition-native.c',
                         'native-forward.generated.h', cls.caller_header.name,
                         cls.wrapper.name, 'recognition-native.so',
                         'recognition-native-runner', 'recognition-native-sanitized')
                payload = {'forward_function_sha256': cls.forward_pin,
                    'private_build_sha256': {name: hashlib.sha256((cls.work/name).read_bytes()).hexdigest()
                                             for name in names},
                    'actually_executed_native_runners': cls.native_outputs}
                Path(os.environ['LX06_NATIVE_REPORT']).write_text(json.dumps(payload, indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        previous.RecognitionPublication.setUp(self); self.lib.rn_reset()
        self.put(self.hcls.store/'.lock', b'')

    def tearDown(self):
        previous.RecognitionPublication.tearDown(self)

    def invoke_native(self, event=1, outgoing=errno.EDOM):
        self.assertEqual(self.lib.rn_forward(event, errno.EDOM), outgoing)

    def native_stats(self):
        return tuple(self.lib.rn_stat(i) for i in range(14))

    def stock(self, calls=1):
        s = self.native_stats()
        self.assertEqual(s[:6], (calls, 1, errno.EDOM, 1, 1, 1))
        self.assertEqual(s[6:10], (0, 1, 0, 1))
        self.assertEqual(s[12], 0)
        self.assertEqual(self.effects()[2:4], (1, 0))
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0)); self.assert_free()

    def test_complete_forward_accepts_binding_then_polls_one_original_delivery(self):
        self.invoke_native(); self.assertEqual(self.native_stats()[:2], (1, 0))
        self.assertEqual(self.native_stats()[10:13], (1, 1, 1))
        self.assertEqual(self.signal.read_bytes(), b'demo.sh\n')
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0)); self.assert_free()
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.final('官方新内容')[1].status, 1)
        self.assertEqual(self.lib.rb_take(3, 4), 0); self.assertLess(self.lib.rb_take(3, 4), 0)
        self.assertEqual(self.saved().match.vars[0].value, '新内容'.encode())

    def test_publication_faults_run_actual_stock_callback_after_releasing_locks(self):
        for fault in range(1, 6):
            with self.subTest(fault=fault):
                self.lib.rb_reset(); self.lib.rn_reset(); self.lib.cr_config(0, 0, 0)
                self.lib.rp_config(fault); self.lib.wm_config(0, 1, int(fault == 5), 0)
                self.invoke_native(outgoing=errno.ERANGE); self.stock()
                self.assertFalse(self.signal.exists()); self.assertFalse(self.temporary.exists())

    def test_truthy_diagnostics_never_suppress_original_callback(self):
        for mode, diagnostic in ((1, -7), (2, 2)):
            with self.subTest(mode=mode):
                self.lib.rn_reset(); self.lib.cr_config(0, 0, 0); self.lib.rn_option(0, mode)
                self.invoke_native(outgoing=errno.ERANGE); self.stock()
                self.assertEqual(self.native_stats()[10:13], (1, diagnostic, 0))
                self.assertFalse(self.signal.exists())

    def test_settings_and_wake_contention_leave_stock_callback_and_existing_event(self):
        self.put(self.signal, b'prior.sh\n'); original = self.signal.read_bytes(), self.signal.stat().st_ino
        for index, path in ((4, self.hcls.store/'.lock'), (5, self.lock)):
            with self.subTest(path=path), path.open('rb') as f:
                self.lib.rn_reset(); self.lib.cr_config(0, 0, 0)
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.invoke_native(outgoing=errno.ERANGE)
                s = self.native_stats(); self.assertEqual(s[:4], (0, 1, errno.EDOM, 1))
                self.assertEqual(s[index], 0); self.assertEqual(s[10:13], (0, -1, 0))
                self.assertEqual((self.signal.read_bytes(), self.signal.stat().st_ino), original)
                self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.assert_free()

    def test_invalid_source_returns_boolean_zero_without_claiming_acceptance(self):
        self.lib.rn_option(0, 4); self.invoke_native(outgoing=errno.ERANGE); self.stock(calls=0)
        self.assertEqual(self.native_stats()[10:13], (0, -1, 0))
        for kind in (0, 1):
            self.assertEqual(self.lib.rn_adapter_probe(kind), 0)
            self.assertEqual(self.native_stats()[10:13], (0, -1, 0))

    def test_disabled_or_empty_official_item_returns_to_actual_stock_callback(self):
        for mode in ('off', 'empty'):
            with self.subTest(mode=mode):
                self.lib.rn_reset(); self.lib.cr_config(0, 0, 0)
                if mode == 'off': self.policy({'channels': {'official': {'mode': 'off'}}})
                else:
                    self.put(self.record, b'{}')
                    self.put(self.script, self.header.replace('官方固定,(官方 OR 官用){query}'.encode(), b'')+b'exit 2\n')
                self.invoke_native(outgoing=errno.ERANGE); self.stock(); self.assertFalse(self.signal.exists())

    def test_missing_target_retains_original_official_callback(self):
        self.put(self.binding, b'missing.sh\n'); self.invoke_native(outgoing=errno.ERANGE); self.stock()
        self.assertEqual(self.binding.read_bytes(), b'missing.sh\n')

    def test_official_kws_disabled_does_not_capture_preempt_or_call_stock(self):
        self.put(self.switch, b'0\n'); self.lib.cr_config(1, 1, 0)
        self.invoke_native(); self.assertEqual(self.native_stats()[:2], (0, 0))
        self.assertEqual(self.effects()[2:4], (0, 0)); self.assertFalse(self.signal.exists())
        self.assertEqual(self.effects()[5], 0)
        self.lib.cr_config(1, 1, 0); self.lib.rn_option(1, 2); self.invoke_native()
        self.assertEqual(self.effects()[5], 1)  # preserve original local-source exception

    def test_suspect_wakes_keep_original_idle_and_busy_routing(self):
        for event in (0x101, 0x201):
            with self.subTest(event=event):
                self.lib.rn_reset(); self.lib.cr_config(0, 0, 0)
                self.invoke_native(event, errno.ERANGE)
                self.assertEqual(self.native_stats()[:4], (0, 1, errno.EDOM, 1))
                self.assertEqual(self.native_stats()[9], event)
                self.assertEqual(self.effects()[2:4], (0, 0))
                self.lib.rn_reset(); self.lib.cr_config(1, 0, 0); self.invoke_native(event)
                self.assertEqual(self.native_stats()[:2], (0, 0))
                self.assertEqual(self.effects()[2:4], (0, 0)); self.assertFalse(self.signal.exists())

    def test_stock_callback_preserves_context_event_float_and_entry_errno(self):
        self.assertEqual(self.lib.rn_forward_angle(2, C.c_float(12.5), errno.EDOM), errno.ERANGE)
        self.assertEqual(self.native_stats()[:4], (0, 1, errno.EDOM, 1))
        self.assertEqual(self.native_stats()[9], 2)
        self.assertEqual(self.lib.rn_callback_angle(), 12.5)

    def test_failed_publication_uses_original_busy_deferral_without_stock_call(self):
        self.lib.rp_config(1); self.lib.cr_config(1, 0, 0); self.lib.rn_option(2, 17)
        self.invoke_native(); self.assertEqual(self.native_stats()[:2], (1, 0))
        self.assertEqual(self.native_stats()[6:9], (1, 0, 0))
        self.assertEqual(self.effects()[2:4], (1, 1)); self.assertFalse(self.signal.exists())
        self.lib.rn_reset(); self.lib.cr_config(1, 1, 0); self.lib.rn_option(2, 17)
        self.invoke_native(); self.assertEqual(self.native_stats()[8], 17)
        self.assertEqual(self.effects()[2:4], (0, 1))  # coalesced original pending

    def test_successful_binding_preempts_without_arming_stock_replay(self):
        self.lib.cr_config(1, 0, 0); self.invoke_native()
        self.assertEqual(self.effects()[2:4], (1, 1))
        self.assertEqual(self.native_stats()[6], 0); self.assertEqual(self.native_stats()[1], 0)
        self.assertEqual(self.signal.read_bytes(), b'demo.sh\n')

    def test_release_close_error_does_not_forward_after_successful_publication(self):
        self.lib.wm_config(0, 1, 0, 1); self.invoke_native()
        self.assertEqual(self.native_stats()[10:13], (1, 1, 1))
        self.assertEqual(self.native_stats()[1], 0); self.assertEqual(self.signal.read_bytes(), b'demo.sh\n')
        self.assertEqual(self.lib.rn_stat(14), 0)  # actual fault hook was consumed
        self.assert_free()

    def test_reentrant_binding_attempt_is_boolean_zero_and_outer_accepts_once(self):
        self.lib.rn_option(0, 3); self.invoke_native()
        self.assertEqual(self.native_stats()[13], 0)
        self.assertEqual(self.native_stats()[:2], (1, 0))
        self.assertEqual(self.effects()[2:4], (1, 0)); self.assert_free()

    def test_whole_function_source_exact_and_drift_refused(self):
        body = self.extractor.callers.readers.audit.function(self.native.read_text(), 'forward_wake')
        self.assertTrue(self.forward_header.read_text().endswith(body+'\n'))
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), self.forward_pin)
        changed = self.work/'native-drift.c'; changed.write_bytes(self.native.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError, 'drift'):
            self.extractor.extract(changed, self.work/'must-not-write.h')
        self.assertFalse((self.work/'must-not-write.h').exists())
        with self.assertRaisesRegex(ValueError, 'new private TMP'):
            self.extractor.extract(self.native, self.forward_header)

    def test_copied_source_and_fixture_exact_and_guarded(self):
        for name in ('recognition-native.inc', 'test-recognition-native.c'):
            self.assertEqual((self.work/name).read_bytes(), (DRAFT/name).read_bytes())
        cmd = [arg for arg in self.command if arg != '-DLX06_RECOGNITION_NATIVE_FIXTURE']
        p = subprocess.run([*cmd, '-shared', '-fPIC', '-o', str(self.work/'forbidden-native.so')],
                           capture_output=True, timeout=60)
        self.assertNotEqual(p.returncode, 0); self.assertIn(b'recognition native is fixture-only', p.stderr)

    def test_native_and_sanitized_drivers_actually_execute(self):
        for runner in self.native_runners:
            p = subprocess.run([str(runner)], capture_output=True, timeout=40,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1'})
            self.assertEqual(p.returncode, 0, p.stderr.decode()); self.assertEqual(p.stderr, b'')
            self.assertIn(b'native rounds=20 accepted=20 fallback=40 unlocked_stock=40 single_sink=20', p.stdout)
            self.native_outputs.append({'runner': runner.name, 'exit': p.returncode,
                                        'stdout': p.stdout.decode().strip(), 'stderr': p.stderr.decode()})
            print(runner.name+': '+p.stdout.decode().strip(), flush=True)


if __name__ == '__main__': unittest.main()
