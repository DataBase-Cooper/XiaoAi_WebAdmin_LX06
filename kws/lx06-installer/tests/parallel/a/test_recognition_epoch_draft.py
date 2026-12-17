"""A-06 same-target successor: reject callbacks tagged with an old identity."""
import ctypes as C
import os
import subprocess
import unittest

import test_recognition_channel_draft as previous
from test_expression_source_draft import Delivery
from test_expression_window_draft import Outcome

DRAFT = previous.DRAFT


class RecognitionEpoch(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send', 'snapshot_files',
                  'assert_free', 'effects', 'run_caller', 'fixture', 'poll', 'take', 'policy', 'stats'):
        locals()[_name] = previous.RecognitionChannel.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        previous.RecognitionChannel.setUpClass.__func__(cls)
        name = 'test-recognition-epoch.c'
        (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-epoch.c"\n')
        old = cls.lib
        cls.epoch_runners = []
        for name, flags in (('recognition-epoch.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('recognition-epoch-runner', ['-DREC_EPOCH_RUNNER']),
                ('recognition-epoch-sanitized', ['-DREC_EPOCH_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            p = subprocess.run([*cls.command, *flags, '-o', str(cls.work/name)],
                               capture_output=True, timeout=60)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.epoch_runners.append(cls.work/name)
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.re_prepare.argtypes = [C.c_char_p, C.c_char_p, C.c_uint64]
        cls.lib.re_feed.argtypes = [C.c_uint64]*3
        cls.lib.re_poll.argtypes = [C.c_uint64, C.c_uint64, C.c_char_p, C.c_uint64, C.POINTER(Outcome)]
        cls.lib.re_poll_legacy.argtypes = [C.c_char_p, C.POINTER(Outcome)]
        for name in ('re_cancel', 're_prompt', 're_take'):
            getattr(cls.lib, name).argtypes = [C.c_uint64]*2
        cls.lib.re_saved_copy.argtypes = [C.POINTER(Delivery)]

    def setUp(self):
        self.lib.re_reset()
        previous.RecognitionChannel.setUp(self)
        self.put(self.record, b'{}')

    def tearDown(self):
        self.lib.re_release()
        previous.RecognitionChannel.tearDown(self)

    def prepare(self, epoch=4, source='official', expected=0):
        self.assertEqual(self.lib.re_prepare(os.fsencode(self.persistent), source.encode(), epoch), expected)

    def result(self, text, epoch=5, owner=3, now=10, legacy=False):
        out = Outcome(); C.memset(C.byref(out), 0x5a, C.sizeof(out))
        raw = text.encode() if text is not None else None
        rc = (self.lib.re_poll_legacy(raw, C.byref(out)) if legacy else
              self.lib.re_poll(owner, epoch, raw, now, C.byref(out)))
        return rc, out

    def calls(self):
        return tuple(self.lib.re_stat(i) for i in range(4)), self.stats()

    def successor(self):
        self.prepare(); self.prepare(5)
        self.assertEqual(self.stats()[:3], (1, 2, 1))

    def deliver(self, text='官用新内容', epoch=5, now=10):
        rc, out = self.result(text, epoch, now=now)
        self.assertEqual((rc, out.status), (1, 1))
        self.assertEqual(self.lib.re_take(3, epoch), 0)
        self.assertLess(self.lib.re_take(3, epoch), 0)
        saved = Delivery(); self.lib.re_saved_copy(C.byref(saved))
        self.assertEqual((saved.owner, saved.epoch, saved.script, saved.source),
                         (3, epoch, b'demo.sh', b'official'))
        return saved

    def test_stale_final_keeps_output_and_successor_window_unchanged(self):
        self.successor(); before = self.calls()
        rc, out = self.result('官用旧内容', epoch=4, now=2**64-1)
        self.assertLess(rc, 0)
        self.assertEqual(bytes(out), b'Z'*C.sizeof(out)); self.assertEqual(self.calls(), before)
        self.assertEqual(self.deliver().match.vars[0].value, '新内容'.encode())

    def test_stale_feed_and_cancel_do_not_touch_or_timeout_successor(self):
        self.successor(); before = self.calls()
        self.assertLess(self.lib.re_feed(3, 4, 2**64-1), 0)
        self.assertLess(self.lib.re_cancel(3, 4), 0)
        self.assertEqual(self.calls(), before); self.deliver()

    def test_zero_wrong_owner_and_future_identity_are_inert(self):
        self.successor()
        for owner, epoch in ((0, 5), (3, 0), (4, 5), (3, 6), (2**64-1, 2**64-1)):
            with self.subTest(owner=owner, epoch=epoch):
                before = self.calls()
                self.assertLess(self.lib.re_feed(owner, epoch, 2**64-1), 0)
                rc, out = self.result('官用错误身份', epoch, owner, 2**64-1)
                self.assertLess(rc, 0); self.assertEqual(bytes(out), b'Z'*C.sizeof(out))
                self.assertLess(self.lib.re_cancel(owner, epoch), 0)
                self.assertEqual(self.calls(), before)
        self.deliver()

    def test_current_feed_cancel_and_owner_revocation_still_use_original_guards(self):
        self.prepare()
        self.assertEqual(self.lib.re_feed(3, 4, 10), 0)
        self.assertEqual(self.lib.re_stat(0), 1)
        self.lib.re_option(2)
        rc, out = self.result('官用已撤销', epoch=4)
        self.assertEqual((rc, out.status), (1, 6))
        self.assertLess(self.lib.re_take(3, 4), 0)
        self.assertEqual(self.stats()[0], 0)

    def test_current_cancel_prevents_final_and_sink(self):
        self.successor(); self.assertEqual(self.lib.re_cancel(3, 5), 0)
        self.assertEqual(self.result('官用取消后')[1].status, 6)
        self.assertLess(self.lib.re_take(3, 5), 0); self.assertEqual(self.stats()[3], 0)

    def test_old_ready_delivery_is_discarded_before_same_target_successor(self):
        self.prepare(); self.assertEqual(self.result('官用旧结果', epoch=4)[1].status, 1)
        self.prepare(5); self.assertLess(self.lib.re_take(3, 4), 0)
        self.assertLess(self.lib.re_take(3, 5), 0)
        self.assertEqual(self.deliver().match.vars[0].value, '新内容'.encode())
        self.assertEqual(self.stats()[3], 1)

    def test_late_prompt_completion_cannot_reopen_successor(self):
        self.successor(); rc, out = self.result('官方')
        self.assertEqual((rc, out.pending, self.stats()[0]), (0, 1, 0))
        before = self.calls(); self.assertLess(self.lib.re_prompt(3, 4), 0)
        self.assertEqual(self.calls(), before)
        self.assertEqual(self.lib.re_prompt(3, 5), 0)
        self.assertEqual(self.stats()[0], 1)
        self.deliver(now=21)

    def test_direct_successor_has_zero_readers_and_one_identity_bound_delivery(self):
        self.policy({'channels': {'local': {'mode': 'off'}}})
        self.prepare(); self.prepare(5)
        self.assertEqual(self.stats()[:3], (0, 0, 0))
        self.assertLess(self.lib.re_take(3, 4), 0)
        self.assertLess(self.lib.re_cancel(3, 4), 0)
        self.assertEqual(self.lib.re_take(3, 5), 0)
        self.assertLess(self.lib.re_take(3, 5), 0)
        saved = Delivery(); self.lib.re_saved_copy(C.byref(saved))
        self.assertEqual((saved.epoch, saved.legacy, self.stats()[3], self.stats()[-1]), (5, 1, 1, 0))

    def test_current_source_change_cancels_without_matching_or_delivery(self):
        self.successor(); self.put(self.script, self.header+b'# replacement\nexit 2\n')
        self.assertEqual(self.result('官用新内容')[1].status, 6)
        self.assertLess(self.lib.re_take(3, 5), 0)
        self.assertEqual((self.stats()[0], self.stats()[3], self.stats()[-1]), (0, 0, 0))

    def test_reentrant_current_poll_is_refused_by_existing_busy_guard(self):
        self.successor(); self.lib.re_option(1); self.deliver()
        self.assertLess(self.lib.re_stat(4), 0)

    def test_existing_unscoped_poll_demonstrates_stale_text_can_hit_successor(self):
        self.successor(); rc, out = self.result('官用旧回调内容', legacy=True)
        self.assertEqual((rc, out.status), (1, 1))
        self.assertEqual(self.lib.re_take(3, 5), 0)
        saved = Delivery(); self.lib.re_saved_copy(C.byref(saved))
        self.assertEqual((saved.epoch, saved.match.vars[0].value), (5, '旧回调内容'.encode()))

    def test_null_slot_and_invalid_successor_do_not_publish_output(self):
        rc, out = self.result('官用空对象')
        self.assertLess(rc, 0); self.assertEqual(bytes(out), b'Z'*C.sizeof(out))
        self.assertLess(self.lib.re_feed(3, 5, 10), 0); self.assertLess(self.lib.re_cancel(3, 5), 0)
        self.prepare(); before = self.calls()
        self.prepare(0, expected=-1); self.prepare(4, expected=-1)
        self.assertEqual(self.calls(), before)
        self.deliver(epoch=4)

    def test_failed_successor_leaves_predecessor_retired_without_direct_fallback(self):
        self.prepare(); self.assertEqual(self.result('官用旧结果', epoch=4)[1].status, 1)
        self.assertEqual(self.lib.re_prepare(os.fsencode(self.work/'missing-directory'), b'official', 5), -1)
        self.assertEqual((self.lib.re_stat(5), self.stats()[0], self.stats()[3]), (0, 0, 0))
        self.assertLess(self.lib.re_take(3, 4), 0); self.assertLess(self.lib.re_take(3, 5), 0)
        self.assert_free(); self.prepare(6); self.deliver(epoch=6)

    def test_copied_source_and_fixture_are_exact_and_guarded(self):
        for name in ('recognition-channel-source.inc', 'test-recognition-epoch.c'):
            self.assertEqual((self.work/name).read_bytes(), (DRAFT/name).read_bytes())
        cmd = [arg for arg in self.command if arg != '-DLX06_RECOGNITION_CHANNEL_FIXTURE']
        p = subprocess.run([*cmd, '-shared', '-fPIC', '-o', str(self.work/'forbidden-epoch.so')],
                           capture_output=True, timeout=60)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(b'recognition channel is fixture-only', p.stderr)

    def test_native_and_sanitized_drivers_actually_execute(self):
        for runner in self.epoch_runners:
            p = subprocess.run([str(runner)], capture_output=True, timeout=40,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1'})
            self.assertEqual(p.returncode, 0, p.stderr.decode()); self.assertEqual(p.stderr, b'')
            self.assertIn(b'epoch rounds=20 replaced=20 stale_callbacks=100 successor_sink=20', p.stdout)
            print(runner.name+': '+p.stdout.decode().strip(), flush=True)


if __name__ == '__main__': unittest.main()
