"""A-06: actual extracted signal publication precedes native interception."""
import ctypes as C
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import unittest

import test_recognition_binding_draft as previous

DRAFT = previous.prior.DRAFT


class RecognitionPublication(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send', 'snapshot_files',
                  'assert_free', 'effects', 'run_caller', 'fixture', 'poll', 'take', 'policy', 'stats',
                  'saved', 'final', 'intercept', 'start'):
        locals()[_name] = previous.RecognitionBinding.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        previous.RecognitionBinding.setUpClass.__func__(cls)
        cls.caller_header.unlink()
        cls.publication_pins = cls.caller_extractor.extract(cls.webd, cls.native,
            Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h',
            cls.caller_header, cls.signal, bound=True, recognition=True, publication=True)
        cls.temporary = Path(str(cls.signal)+'.tmp')
        name = 'test-recognition-publication.c'
        (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        text = cls.wrapper.read_text()
        text = text.replace('#include "test-wake-writers.c"',
            '#define __wrap_close rp_prior_close\n#include "test-wake-writers.c"\n#undef __wrap_close')
        cls.wrapper.write_text(text+'\n#include "test-recognition-publication.c"\n')
        cls.command += ['-DLX06_RECOGNITION_PUBLICATION_FIXTURE', '-Wl,--wrap=write']
        old = cls.lib
        cls.publication_runners = []
        for name, flags in (('recognition-publication.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('recognition-publication-runner', ['-DREC_PUBLICATION_RUNNER']),
                ('recognition-publication-sanitized', ['-DREC_PUBLICATION_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            p = subprocess.run([*cls.command, *flags, '-o', str(cls.work/name)], capture_output=True, timeout=60)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.publication_runners.append(cls.work/name)
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.rp_config.argtypes = [C.c_int]
        cls.lib.rp_stat.argtypes = [C.c_int]

    def setUp(self):
        previous.RecognitionBinding.setUp(self)
        self.temporary.unlink(missing_ok=True)
        self.put(self.record, b'{}')
        self.lib.rp_config(0)

    def tearDown(self):
        previous.RecognitionBinding.tearDown(self)

    def no_effects(self):
        # A diagnostic log is allowed; binding, session and callback state are not.
        self.assertEqual(self.effects()[:4], (0, 0, 0, 0))
        self.assertEqual(self.effects()[5:], (1, 1))
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.assertEqual(self.lib.rp_stat(2), 0)
        self.assertEqual(self.lib.rb_stat(3), 0)
        self.assert_free()
        with (self.hcls.store/'.lock').open('rb') as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_signal_success_is_complete_private_and_precedes_preemption(self):
        self.lib.cr_config(1, 1, 0); self.intercept()
        self.assertEqual(self.signal.read_bytes(), b'demo.sh\n')
        self.assertEqual(stat.S_IMODE(self.signal.stat().st_mode), 0o600)
        self.assertFalse(self.temporary.exists())
        self.assertEqual(self.effects()[2:4], (1, 1))
        self.assertEqual(self.effects()[5], 0)
        self.assertEqual(tuple(self.lib.rp_stat(i) for i in range(3)), (1, 1, 0))
        self.lib.cr_config(0, 0, 0)
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.final('官方 A B，C！')[1].status, 1)
        self.assertEqual(self.lib.rb_take(3, 4), 0)
        self.assertEqual(self.lib.rb_take(3, 4), -1)
        self.assertEqual(self.saved().match.vars[0].value, 'A B，C'.encode())

    def test_syscall_failures_leave_native_stock_path_and_clean_only_own_tmp(self):
        for fault in range(1, 6):
            with self.subTest(fault=fault):
                self.lib.rb_reset(); self.lib.rp_config(fault)
                self.lib.wm_config(0, 1, int(fault == 5), 0); self.lib.cr_config(1, 1, 0)
                before = (self.binding.read_bytes(), self.binding.stat().st_ino, self.record.read_bytes())
                self.intercept(0); self.no_effects()
                self.assertFalse(self.signal.exists()); self.assertFalse(self.temporary.exists())
                self.assertEqual(tuple(self.lib.rp_stat(i) for i in range(2)), (1, 1))
                self.assertEqual((self.binding.read_bytes(), self.binding.stat().st_ino,
                                  self.record.read_bytes()), before)

    def test_failed_replacement_preserves_already_pending_event(self):
        self.put(self.signal, b'prior.sh\n')
        before = self.signal.read_bytes(), self.signal.stat().st_ino
        self.lib.wm_config(0, 1, 1, 0); self.lib.cr_config(1, 1, 0)
        self.intercept(0); self.no_effects()
        self.assertEqual((self.signal.read_bytes(), self.signal.stat().st_ino), before)
        self.assertFalse(self.temporary.exists())

    def test_existing_temporary_regular_file_and_hardlink_are_never_truncated(self):
        peer = self.work/'publication-peer'
        for hardlink in (False, True):
            with self.subTest(hardlink=hardlink):
                self.temporary.unlink(missing_ok=True); peer.unlink(missing_ok=True)
                self.put(peer, b'private placeholder unchanged\n')
                if hardlink: os.link(peer, self.temporary)
                else: self.put(self.temporary, b'stale temporary unchanged\n')
                before = self.temporary.read_bytes(), self.temporary.stat().st_ino
                self.lib.cr_config(1, 1, 0); self.intercept(0); self.no_effects()
                self.assertEqual((self.temporary.read_bytes(), self.temporary.stat().st_ino), before)
                self.assertEqual(peer.read_bytes(), b'private placeholder unchanged\n')
                self.assertFalse(self.signal.exists()); self.assertEqual(self.lib.rp_stat(0), 0)

    def test_symlink_directory_and_fifo_temporary_refuse_without_following_or_wait(self):
        peer = self.work/'publication-target'; self.put(peer, b'keep\n')
        for kind in ('symlink', 'directory', 'fifo'):
            with self.subTest(kind=kind):
                if kind == 'symlink': self.temporary.symlink_to(peer)
                elif kind == 'directory': self.temporary.mkdir()
                else: os.mkfifo(self.temporary)
                before = self.temporary.lstat().st_ino
                self.lib.cr_config(1, 1, 0); self.intercept(0); self.no_effects()
                self.assertEqual(self.temporary.lstat().st_ino, before)
                self.assertEqual(peer.read_bytes(), b'keep\n'); self.assertFalse(self.signal.exists())
                if kind == 'directory': self.temporary.rmdir()
                else: self.temporary.unlink()

    def test_unpublishable_destination_directory_preserves_stock_and_directory(self):
        self.signal.mkdir(); self.put(self.signal/'sentinel', b'keep\n')
        self.lib.cr_config(1, 1, 0); self.intercept(0); self.no_effects()
        self.assertEqual((self.signal/'sentinel').read_bytes(), b'keep\n')
        self.assertFalse(self.temporary.exists())
        (self.signal/'sentinel').unlink(); self.signal.rmdir()

    def test_invalid_effective_item_never_attempts_signal(self):
        self.policy({'channels': {'official': {'mode': 'off'}}})
        self.lib.cr_config(1, 1, 0); self.intercept(0); self.no_effects()
        self.assertEqual(self.lib.rp_stat(0), 0); self.assertFalse(self.temporary.exists())

    def test_settings_and_wake_busy_do_not_publish_or_consume_pending_event(self):
        self.put(self.signal, b'demo.sh\n')
        before = self.signal.read_bytes(), self.signal.stat().st_ino
        for path in (self.lock, self.hcls.store/'.lock'):
            with self.subTest(path=path), path.open('rb') as f:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                # The current fixture ABI distinguishes settings acquisition
                # refusal (-1) from a native unarmed decision (0).
                expected = -1 if path.name == '.lock' else 0
                self.assertEqual(self.lib.rb_run(2, 1), expected)
                self.assertEqual(self.lib.rb_run(1, 1), expected)
            self.no_effects()
            self.assertEqual((self.signal.read_bytes(), self.signal.stat().st_ino), before)
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertFalse(self.signal.exists()); self.assertEqual(self.stats()[1], 1)

    def test_direct_publication_still_has_zero_reader_and_exactly_one_take(self):
        self.policy({'channels': {'local': {'mode': 'off'}}})
        self.start(); self.assertEqual(self.stats()[:3], (0, 0, 0))
        self.assertEqual(self.lib.rb_take(3, 4), 0); self.assertEqual(self.lib.rb_take(3, 4), -1)
        self.assertEqual(self.saved().text, '小爱同学'.encode())

    def test_suspect_event_never_publishes(self):
        for event in (0, 0x101, 0x201, 2):
            with self.subTest(event=event):
                self.lib.cr_config(1, 1, 0)
                self.assertEqual(self.lib.rb_run(2, event), 0); self.no_effects()
                self.assertEqual(self.lib.rp_stat(0), 0); self.assertFalse(self.signal.exists())

    def test_normal_and_sanitized_native_and_poll_runners(self):
        for runner in self.publication_runners:
            p = subprocess.run([str(runner)], capture_output=True, timeout=30,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1'})
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertIn(b'success=20 syscall_refusal=100 signal_before_effects=1 fd_stable=1', p.stdout)
            self.assertEqual(p.stderr, b'')
            print(runner.name+': '+p.stdout.decode().strip(), flush=True)

    def test_extraction_is_opt_in_and_rejects_wrong_variant_and_source_drift(self):
        official = Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h'
        with self.assertRaisesRegex(ValueError, 'requires recognition'):
            self.caller_extractor.extract(self.webd, self.native, official,
                self.work/'bad-variant.h', self.signal, publication=True)
        changed = self.work/'changed-native.c'; changed.write_bytes(self.native.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError, 'caller drift'):
            self.caller_extractor.extract(self.webd, changed, official,
                self.work/'bad-source.h', self.signal, bound=True, recognition=True, publication=True)
        original = self.work/'without-publication.h'
        self.caller_extractor.extract(self.webd, self.native, official, original, self.signal,
                                      bound=True, recognition=True)
        body = original.read_text()
        self.assertLess(body.index('    record_wake('), body.index('    if (lx06_official_bind_signal_at('))
        self.assertIn('O_TRUNC | O_CLOEXEC | O_NOFOLLOW, 0644', body)
        self.assertNotIn('recognition publication is fixture-only', body)

    def test_previous_native_suppresses_stock_even_when_publication_fails(self):
        saved = self.caller_header.read_bytes()
        try:
            self.caller_header.unlink()
            self.caller_extractor.extract(self.webd, self.native,
                Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h',
                self.caller_header, self.signal, bound=True, recognition=True)
            binary = self.work/'publication-before.so'
            p = subprocess.run([*self.command, '-shared', '-fPIC', '-Wl,-z,defs', '-o', str(binary)],
                               capture_output=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
        finally:
            self.caller_header.write_bytes(saved)
        old = C.CDLL(str(binary))
        old.rb_run.argtypes = [C.c_int, C.c_uint]
        old.rb_reset(); old.wm_config(0, 1, 0, 0); old.cr_config(1, 1, 0); old.rp_config(1)
        self.assertEqual(old.rb_run(2, 1), 1)
        self.assertEqual((old.cr_value(2), old.cr_value(3), old.cr_value(5)), (1, 1, 0))
        self.assertGreater(old.rp_stat(2), 0)
        self.assertFalse(self.signal.exists()); old.rb_release()
        self.lib.cr_config(1, 1, 0); self.lib.rp_config(1)
        self.intercept(0); self.no_effects()

    def test_fixture_macro_and_current_copied_sources(self):
        command = [s for s in self.command if s != '-DLX06_RECOGNITION_PUBLICATION_FIXTURE']
        p = subprocess.run([*command, '-shared', '-fPIC', '-o', str(self.work/'forbidden-publication.so')],
                           capture_output=True, timeout=60)
        self.assertNotEqual(p.returncode, 0); self.assertIn(b'recognition publication is fixture-only', p.stderr)
        for name in ('test-recognition-publication.c', 'test-recognition-binding.c', 'recognition-binding.inc'):
            self.assertEqual((self.work/name).read_bytes(), (DRAFT/name).read_bytes(), name)
        print('publication block SHA256: '+json.dumps(self.publication_pins, sort_keys=True), flush=True)


if __name__ == '__main__': unittest.main()
