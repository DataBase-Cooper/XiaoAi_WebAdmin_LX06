"""A-06 original poll: intact mailbox read/claim before one start attempt."""
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_publication_draft as previous

DRAFT = previous.DRAFT


class RecognitionConsumption(unittest.TestCase):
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
        cls.caller_header.unlink()
        cls.consumption_pins = cls.caller_extractor.extract(cls.webd, cls.native,
            Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h',
            cls.caller_header, cls.signal, bound=True, recognition=True,
            publication=True, consumption=True)
        for name in ('recognition-mailbox.inc', 'test-recognition-consumption.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        text = cls.wrapper.read_text().replace('#include "test-recognition-publication.c"',
            '#define __wrap_close rm_prior_close\n#include "test-recognition-publication.c"\n#undef __wrap_close')
        text = text.replace('#include "test-wake-review.c"',
            '#define __wrap_read rm_prior_read\n#include "test-wake-review.c"\n#undef __wrap_read')
        cls.wrapper.write_text(text+'\n#include "test-recognition-consumption.c"\n')
        cls.command += ['-DLX06_RECOGNITION_CONSUMPTION_FIXTURE', '-Wl,--wrap=read',
                        '-Wl,--wrap=fstat', '-Wl,--wrap=lstat', '-Wl,--wrap=unlink']
        old = cls.lib
        cls.consumption_runners = []
        for name, flags in (('recognition-consumption.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('recognition-consumption-runner', ['-DREC_CONSUMPTION_RUNNER']),
                ('recognition-consumption-sanitized', ['-DREC_CONSUMPTION_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            p = subprocess.run([*cls.command, *flags, '-o', str(cls.work/name)], capture_output=True, timeout=60)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.consumption_runners.append(cls.work/name)
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.rm_config.argtypes = [C.c_int]
        cls.lib.rm_stat.argtypes = [C.c_int]
        cls.lib.rm_probe.argtypes = [C.c_void_p, C.c_size_t]

    def setUp(self):
        self.lib.rm_config(0)
        previous.RecognitionPublication.setUp(self)
        self.replaced = Path(str(self.signal)+'.replaced')
        self.replaced.unlink(missing_ok=True)

    def tearDown(self):
        self.lib.rm_config(0)
        previous.RecognitionPublication.tearDown(self)

    def event_snapshot(self):
        return self.signal.read_bytes(), self.signal.stat().st_ino

    def no_start(self):
        self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.assertEqual((self.lib.rb_stat(1), self.lib.rb_stat(3)), (0, 0))
        self.assert_free()

    def deliver(self):
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertFalse(self.signal.exists())
        self.assertEqual(self.final('官方 A B，C！')[1].status, 1)
        self.assertEqual(self.lib.rb_take(3, 4), 0)
        self.assertEqual(self.lib.rb_take(3, 4), -1)
        self.assertEqual(self.saved().match.vars[0].value, 'A B，C'.encode())
        self.lib.rb_release()
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.stats()[3], 1)

    def test_read_close_stat_and_claim_faults_preserve_event_for_next_poll(self):
        for fault in range(1, 10):
            with self.subTest(fault=fault):
                self.lib.rb_reset(); self.lib.rm_config(0); self.intercept()
                before = self.event_snapshot(); self.lib.rm_config(fault)
                self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
                self.assertEqual(self.event_snapshot(), before)
                self.assertEqual(self.lib.rm_stat(2), 1)
                self.lib.rm_config(0); self.deliver()

    def test_busy_locks_leave_event_untouched_then_allow_one_delivery(self):
        self.intercept(); before = self.event_snapshot()
        for path in (self.lock, self.hcls.store/'.lock'):
            with self.subTest(path=path), path.open('rb') as f:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                expected = -1 if path.name == '.lock' else 0
                self.assertEqual(self.lib.rb_run(1, 1), expected)
                self.assertEqual(self.event_snapshot(), before)
                self.assertEqual(self.lib.rm_stat(0), 0)
            self.no_start()
        self.deliver()

    def test_replaced_event_is_not_removed_or_delivered_as_old_event(self):
        self.intercept(); old = self.event_snapshot(); self.lib.rm_config(10)
        self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
        self.assertEqual(self.replaced.read_bytes(), old[0])
        self.assertEqual(self.signal.read_bytes(), b'new.sh\n')
        self.assertNotEqual(self.signal.stat().st_ino, old[1])
        self.assertEqual(self.lib.rm_stat(3), 0)

    def test_in_place_change_during_read_is_not_removed_or_started(self):
        self.intercept(); self.lib.rm_config(11)
        self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
        self.assertEqual(self.signal.read_bytes(), b'changed.sh\n')
        self.assertEqual(self.lib.rm_stat(3), 0)

    def test_malformed_or_truncated_events_never_select_current_binding(self):
        for raw in (b'', b'\n', b'demo.sh', b'demo.sh\r\n', b'demo.sh\0\n',
                    b'demo.sh\nextra\n', b'demo.sh\n'+b'x'*60, b'../demo.sh\n',
                    b'.hidden\n', b'demo/sh\n', b'demo sh\n', '示例.sh\n'.encode(),
                    b'x'*65+b'\n'):
            with self.subTest(raw=raw):
                self.put(self.signal, raw); before = self.event_snapshot()
                self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
                self.assertEqual(self.event_snapshot(), before)

    def test_symlink_fifo_directory_and_hardlink_refuse_without_block_or_delete(self):
        peer = self.work/'consumption-peer'; self.put(peer, b'demo.sh\n')
        for kind in ('symlink', 'fifo', 'directory', 'hardlink'):
            with self.subTest(kind=kind):
                if kind == 'symlink': self.signal.symlink_to(peer)
                elif kind == 'fifo': os.mkfifo(self.signal)
                elif kind == 'directory': self.signal.mkdir()
                else: os.link(peer, self.signal)
                before = self.signal.lstat().st_ino
                self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
                self.assertEqual(self.signal.lstat().st_ino, before)
                self.assertEqual(peer.read_bytes(), b'demo.sh\n')
                if kind == 'directory': self.signal.rmdir()
                else: self.signal.unlink()

    def test_transport_probe_exact_64_byte_name_and_output_capacity(self):
        for n in (1, 63, 64):
            with self.subTest(length=n):
                raw = b'x'*n+b'\n'; self.put(self.signal, raw)
                out = C.create_string_buffer(b'?'*80)
                self.assertEqual(self.lib.rm_probe(out, n), -1)
                self.assertEqual(out.raw, b'?'*80+b'\0')
                self.assertEqual(self.signal.read_bytes(), raw)
                self.assertEqual(self.lib.rm_probe(out, n+1), 0)
                self.assertEqual(out.raw[:n+1], b'x'*n+b'\0')
                self.assertEqual(out.raw[n+1:], b'?'*(79-n)+b'\0')
                self.assertFalse(self.signal.exists())

    def test_transport_failure_never_exposes_partial_output(self):
        for fault in range(1, 10):
            with self.subTest(fault=fault):
                self.put(self.signal, b'demo.sh\n'); self.lib.rm_config(fault)
                out = C.create_string_buffer(b'?'*80)
                self.assertEqual(self.lib.rm_probe(out, len(out)), -1)
                self.assertEqual(out.raw, b'?'*80+b'\0')
                self.assertEqual(self.signal.read_bytes(), b'demo.sh\n')

    def test_direct_claim_still_zero_reader_zero_matcher_single_take(self):
        self.policy({'channels': {'local': {'mode': 'off'}}})
        self.start(); self.assertFalse(self.signal.exists())
        self.assertEqual(self.stats()[:3], (0, 0, 0))
        self.assertEqual(self.lib.rb_take(3, 4), 0); self.assertEqual(self.lib.rb_take(3, 4), -1)
        self.assertEqual((self.saved().source, self.saved().text), (b'official', '小爱同学'.encode()))

    def test_claimed_event_does_not_retarget_changed_binding(self):
        self.intercept(); self.put(self.binding, b'other.sh\n')
        self.put(self.persistent/'other.sh', self.header+b'exit 2\n')
        self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
        self.assertFalse(self.signal.exists())

    def test_claimed_event_with_revoked_official_item_is_terminal(self):
        self.intercept(); self.policy({'channels': {'official': {'mode': 'off'}}})
        self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
        self.assertFalse(self.signal.exists())
        self.policy({}); self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()

    def test_start_attempt_failure_closes_reader_and_never_replays_or_directs(self):
        self.intercept(); self.lib.es_config(1, 1, 0, 0)
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertFalse(self.signal.exists())
        self.assertEqual(self.stats()[:4], (0, 1, 1, 0))
        self.assertLess(self.lib.rb_take(3, 4), 0)
        self.lib.rb_release()
        self.assertEqual(self.lib.rb_run(1, 1), 0)
        self.assertEqual(self.stats()[:4], (0, 1, 1, 0))
        self.assertEqual(self.effects()[:2], (0, 0))

    def test_previous_poll_deletes_failed_read_and_accepts_nul_prefix(self):
        saved = self.caller_header.read_bytes()
        try:
            self.caller_header.unlink()
            self.caller_extractor.extract(self.webd, self.native,
                Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h',
                self.caller_header, self.signal, bound=True, recognition=True, publication=True)
            # Keep the transport unit probe linkable, but the old poll has no
            # call to it. The original destructive read block is unchanged.
            with self.caller_header.open('a') as out:
                out.write('\n#include "recognition-mailbox.inc"\n')
            binary = self.work/'consumption-before.so'
            p = subprocess.run([*self.command, '-shared', '-fPIC', '-Wl,-z,defs', '-o', str(binary)],
                               capture_output=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
        finally:
            self.caller_header.write_bytes(saved)
        old = C.CDLL(str(binary)); old.rb_run.argtypes = [C.c_int, C.c_uint]
        old.rb_reset(); old.wm_config(0, 1, 0, 0); old.cr_config(0, 0, 0); old.rp_config(0)
        self.put(self.signal, b'demo.sh\n'); old.rm_config(1)
        self.assertEqual(old.rb_run(1, 1), 0)
        self.assertFalse(self.signal.exists()); self.assertEqual(old.es_stat(1), 0)
        old.rb_release(); old.rb_reset(); old.rm_config(0)
        self.put(self.signal, b'demo.sh\0junk\n')
        self.assertEqual(old.rb_run(1, 1), 0)
        self.assertFalse(self.signal.exists()); self.assertEqual(old.es_stat(1), 1)
        old.rb_release()
        for raw, fault in ((b'demo.sh\n', 1), (b'demo.sh\0junk\n', 0)):
            self.put(self.signal, raw); self.lib.rm_config(fault)
            self.assertEqual(self.lib.rb_run(1, 1), 0); self.no_start()
            self.assertEqual(self.signal.read_bytes(), raw)

    def test_normal_and_sanitized_runners(self):
        for runner in self.consumption_runners:
            p = subprocess.run([str(runner)], capture_output=True, timeout=40,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1'})
            self.assertEqual(p.returncode, 0, p.stderr.decode()); self.assertEqual(p.stderr, b'')
            self.assertIn(b'read_claim_refusal=180 retry_delivery=180 no_replay=180 fd_stable=1', p.stdout)
            print(runner.name+': '+p.stdout.decode().strip(), flush=True)

    def test_variant_guards_source_pins_and_copied_bytes(self):
        official = Path(__file__).resolve().parents[3]/'hooks/xiaoai/official-bind.h'
        with self.assertRaisesRegex(ValueError, 'requires publication'):
            self.caller_extractor.extract(self.webd, self.native, official,
                self.work/'bad-consumption.h', self.signal, bound=True, recognition=True, consumption=True)
        changed = self.work/'consumption-drift.c'; changed.write_bytes(self.webd.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError, 'caller drift'):
            self.caller_extractor.extract(changed, self.native, official,
                self.work/'drift-consumption.h', self.signal, bound=True, recognition=True,
                publication=True, consumption=True)
        cmd = [s for s in self.command if s != '-DLX06_RECOGNITION_CONSUMPTION_FIXTURE']
        p = subprocess.run([*cmd, '-shared', '-fPIC', '-o', str(self.work/'forbidden-consumption.so')],
                           capture_output=True, timeout=60)
        self.assertNotEqual(p.returncode, 0); self.assertIn(b'recognition consumption is fixture-only', p.stderr)
        for name in ('recognition-mailbox.inc', 'test-recognition-consumption.c'):
            self.assertEqual((self.work/name).read_bytes(), (DRAFT/name).read_bytes(), name)
        print('consumption block SHA256: '+json.dumps(self.consumption_pins, sort_keys=True), flush=True)
        print('mailbox SHA256: '+hashlib.sha256((DRAFT/'recognition-mailbox.inc').read_bytes()).hexdigest(), flush=True)


if __name__ == '__main__': unittest.main()
