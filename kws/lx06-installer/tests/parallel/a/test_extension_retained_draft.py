"""Retain fixed responsibility after cancellation; bounded STATUS, no retirement."""
import ctypes as C
import errno
import hashlib
import os
import subprocess

import test_extension_cancel_draft as cancel


class ExtensionRetained(cancel.ExtensionCancel):
    prepare_file = 'prepare-extension-retained.py'
    client_file = 'test-extension-retained-client.c'

    @classmethod
    def compile(cls, command):
        cancel.ExtensionCancel.compile.__func__(cls,
            [*command[:1], '-DLX06_EXTENSION_RETAINED_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rko_value.argtypes = [C.c_int]

    def observation(self):
        v = [self.lib.rko_value(i) for i in range(5)]
        self.executed.append(dict(method=self.id(), retained_observation=dict(zip(
            ('state', 'last_confirmed_table_observation', 'calls', 'error', 'busy'), v))))
        return v

    def watch(self, mode='normal', *, before=None, after=None, stop_mode='normal', root=False):
        self.assertEqual(self.lib.rkc_config(1), 0)
        if root:
            self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
            self.session.load()
        seen = []
        def observer(p, control):
            self.control(control, 'mode:'+stop_mode)
            stop = self.lib.rkc_cancel()
            fixed = self.outcome()
            self.control(control, 'mode:'+mode)
            if before:
                before(p, control)
            used = self.lib.rxb_value(2)
            deadline = self.lib.rxb_value(5)
            rc = self.lib.rko_observe()
            values = self.observation()
            self.assertLessEqual(self.lib.rxb_value(2)-used, 1)
            self.assertEqual(self.lib.rxb_value(5), deadline)
            self.assertEqual(self.outcome(), fixed)
            if after:
                after(p, control, values)
            seen.append((stop, rc, values))
            return 0
        result = self.source_stage(observe=observer)
        self.assertNotEqual(result[0], 0)  # Closed business borrow stays closed.
        budget = [self.lib.rxb_value(i) for i in range(7)]
        self.assertLess(self.lib.rxb_begin(), 0)
        self.assertLess(self.lib.rxb_config(99999, 99999), 0)
        self.assertEqual([self.lib.rxb_value(i) for i in range(7)], budget)
        self.assertLess(self.lib.rkc_config(0), 0)
        self.assertEqual(self.outcome()[0:3], [1, 1, 1])
        return result, seen[0]

    def test_observe_exact_job_remains_pending_not_stopped(self):
        result, (stop, rc, v) = self.watch()
        self.assertEqual((stop, rc, v), (0, 1, [1, 1, 1, 0, 0]))
        self.assertEqual((result[3]['starts'], result[3]['stops']), (1, 1))

    def test_observe_original_root_job_requires_same_zero_uid(self):
        _, (_, rc, v) = self.watch(root=True)
        self.assertEqual((rc, v, self.outcome()[9]), (1, [1, 1, 1, 0, 0], 0))

    def test_absence_is_retained_and_cannot_reappear_or_retire(self):
        def after(p, control, v):
            used = self.lib.rxb_value(2)
            self.control(control, 'mode:normal')
            self.assertLess(self.lib.rko_observe(), 0)
            self.assertEqual(self.lib.rxb_value(2), used)
            self.assertEqual(self.observation(), v)
        _, (_, rc, v) = self.watch('missing', after=after)
        self.assertEqual((rc, v), (2, [2, 2, 1, 0, 0]))

    def test_changed_job_pid_is_unknown_without_stop_retry(self):
        result, (_, rc, v) = self.watch('pid-change')
        self.assertLess(rc, 0)
        self.assertEqual(v, [3, 0, 1, errno.ESTALE, 0])
        self.assertEqual(result[3]['stops'], 1)

    def test_changed_high_ticks_is_unknown_and_keeps_original(self):
        _, (_, rc, v) = self.watch('ticks-change')
        self.assertLess(rc, 0)
        self.assertEqual(v, [3, 0, 1, errno.ESTALE, 0])
        self.assertEqual(self.outcome()[8], 0x100000001)

    def test_changed_uid_is_unknown_and_keeps_original(self):
        _, (_, rc, v) = self.watch('uid-change')
        self.assertLess(rc, 0)
        self.assertEqual(v, [3, 0, 1, errno.ESTALE, 0])
        self.assertEqual(self.outcome()[9], 61000)

    def test_safe_mode_is_unknown_not_absence_or_completion(self):
        _, (_, rc, v) = self.watch('status-safe')
        self.assertLess(rc, 0)
        self.assertEqual(v, [3, 0, 1, errno.EPROTO, 0])

    def test_duplicate_original_envelope_refuses_observation(self):
        _, (_, rc, v) = self.watch('duplicate')
        self.assertLess(rc, 0)
        self.assertEqual(v, [3, 0, 1, errno.EPROTO, 0])

    def test_original_selector_rejects_zero_pid_and_zero_ticks(self):
        for mode in ('zero-pid', 'zero-ticks'):
            with self.subTest(mode=mode):
                self.lib.rkc_fixture_discard()
                self.session.load()
                _, (_, rc, v) = self.watch(mode)
                self.assertLess(rc, 0)
                self.assertEqual(v, [3, 0, 1, errno.ESTALE, 0])

    def test_lost_status_reply_sticks_and_preserves_last_confirmed(self):
        def before(p, control):
            self.control(control, 'mode:normal')
            self.assertEqual(self.lib.rko_observe(), 1)
            self.control(control, 'mode:status-lost')
        def after(p, control, v):
            used = self.lib.rxb_value(2)
            self.control(control, 'mode:normal')
            self.assertLess(self.lib.rko_observe(), 0)
            self.assertEqual(self.lib.rxb_value(2), used)
            self.assertEqual(self.observation(), v)
        _, (_, rc, v) = self.watch(before=before, after=after)
        self.assertLess(rc, 0)
        self.assertEqual(v[:3], [3, 1, 2])
        self.assertNotEqual(v[3], 0)

    def test_lost_stop_reply_cannot_refresh_source_or_budget(self):
        result, (stop, rc, v) = self.watch(stop_mode='stop-lost')
        self.assertLess(stop, 0)
        self.assertLess(rc, 0)
        self.assertEqual(v[:3], [3, 0, 1])
        self.assertEqual(result[3]['stops'], 1)

    def test_original_deadline_expires_without_observation_packet(self):
        before_counts = []
        def before(p, control):
            before_counts.append(self.control(control, 'stats')['statuses'])
            self.lib.rxb_fault(1, 10000)
        result, (_, rc, v) = self.watch(before=before)
        self.assertLess(rc, 0)
        self.assertEqual(v, [3, 0, 1, errno.ETIMEDOUT, 0])
        self.assertEqual(result[3]['statuses'], before_counts[0])

    def test_failed_or_backwards_clock_never_starts_cleanup_budget(self):
        for kind, value in ((1, -10000), (2, 1)):
            with self.subTest(kind=kind):
                self.lib.rkc_fixture_discard()
                self.session.load()
                counts = []
                def before(p, control):
                    counts.append(self.control(control, 'stats')['statuses'])
                    self.lib.rxb_fault(kind, value)
                result, (_, rc, v) = self.watch(before=before)
                self.assertLess(rc, 0)
                self.assertEqual(v, [3, 0, 1, errno.EIO, 0])
                self.assertEqual(result[3]['statuses'], counts[0])
                self.lib.rkc_fixture_discard()
                self.assertEqual(self.lib.rxb_config(2000, 1024), 0)

    def test_rpc_cap_bounds_explicit_polling_without_busy_loop(self):
        def before(p, control):
            while self.lib.rko_observe() == 1:
                pass
        self.assertEqual(self.lib.rxb_config(5000, 128), 0)
        result, (_, rc, v) = self.watch(before=before)
        self.assertLess(rc, 0)
        self.assertEqual(v[:2], [3, 1])
        self.assertEqual(v[3:], [errno.E2BIG, 0])
        self.assertEqual(self.lib.rxb_value(2), 128)
        self.assertEqual(result[3]['starts'], 1)

    def test_keeper_ticks_revoked_before_observation_is_unknown(self):
        _, (_, rc, v) = self.watch(before=lambda p,c: self.lib.rks_fault(6))
        self.assertLess(rc, 0)
        self.assertEqual(v, [3, 0, 1, errno.ESTALE, 0])

    def test_real_replacement_pid_sends_zero_and_never_adopts_new_proc(self):
        def after(p, control, v):
            used = self.control(control, 'stats')['statuses']
            reads = self.lib.rks_value(4)
            with cancel.source.instance.Peer(self.socket) as replacement:
                self.assertLess(self.lib.rko_observe(), 0)
            self.assertEqual(replacement.requests, [])
            self.assertEqual(self.lib.rks_value(4), reads)
            self.assertEqual(self.control(control, 'stats')['statuses'], used)
            self.assertEqual(self.observation(), [3, 1, 2, errno.ESTALE, 0])
        self.watch(after=after)

    def test_pending_start_without_same_call_job_never_looks_up_name(self):
        self.assertEqual(self.lib.rkc_config(1), 0)
        result = self.source_stage('lost')
        used = self.lib.rxb_value(2)
        self.assertLess(self.lib.rko_observe(), 0)
        self.assertEqual(self.observation(), [3, 0, 0, errno.ENODATA, 0])
        self.assertEqual(self.lib.rxb_value(2), used)
        self.assertEqual((result[3]['starts'], result[3]['post']), (1, 0))

    def test_no_pending_or_unclosed_business_cannot_observe(self):
        self.assertLess(self.lib.rko_observe(), 0)
        self.assertEqual(self.observation(), [0]*5)
        self.assertEqual(self.lib.rkc_config(1), 0)
        def observe(p, control):
            used = self.lib.rxb_value(2)
            self.assertLess(self.lib.rko_observe(), 0)
            self.assertEqual(self.lib.rxb_value(2), used)
            self.assertEqual(self.observation(), [0]*5)
            return 0
        self.assertEqual(self.source_stage(observe=observe)[0], 0)

    def test_after_unwind_retains_identity_but_cannot_open_new_status_budget(self):
        self.watch()
        fixed = self.outcome()
        used = self.lib.rxb_value(2)
        self.assertLess(self.lib.rko_observe(), 0)
        self.assertEqual(self.observation(), [3, 1, 1, errno.EACCES, 0])
        self.assertEqual(self.outcome(), fixed)
        self.assertEqual(self.lib.rxb_value(2), used)

    def test_cancel_core_native_normal_and_sanitized(self):
        # This overrides the parent's core runner check; inherited whole-owner
        # runners still exercise the full resource chain with cancellation off.
        for runner, server in zip(self.cancel_runners, self.servers):
            with self.session_peer(server=server) as control:
                before = self.control(control, 'stats')
                env = dict(os.environ, LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
                p = subprocess.run([str(runner), 'ext-'+hashlib.md5(b'target.sh').hexdigest()],
                    pass_fds=(control.fileno(),), capture_output=True, text=True, timeout=15, env=env)
                self.assertEqual(p.returncode, 0, p.stdout+p.stderr)
                self.assertEqual(p.stderr, '')
                self.assertIn('cycles=16 absent=8 changed_identity=8', p.stdout)
                self.assertEqual(self.control(control, 'stats')['fd_delta'], before['fd_delta'])
                self.executed.append(dict(method=self.id(), runner=runner.name,
                    output=p.stdout, stderr=p.stderr, exit_code=p.returncode))


if __name__ == '__main__':
    import unittest
    unittest.main()
