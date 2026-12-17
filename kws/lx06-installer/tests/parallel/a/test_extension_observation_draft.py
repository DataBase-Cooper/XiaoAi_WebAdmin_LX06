"""Natural same-phase STATUS retains responsibility without requesting STOP."""
import ctypes as C
import errno
import hashlib
import os
import subprocess

import test_extension_retained_draft as retained


class ExtensionObservation(retained.ExtensionRetained):
    prepare_file = 'prepare-extension-observation.py'
    client_file = 'test-extension-observation-client.c'

    @classmethod
    def compile(cls, command):
        retained.ExtensionRetained.compile.__func__(cls,
            [*command[:1], '-DLX06_EXTENSION_OBSERVATION_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkn_observe.argtypes = [retained.cancel.source.exchange.prior.Observe._argtypes_[0]]
        cls.natural_runners = []
        for suffix, extra in (('normal', []), ('sanitized', retained.cancel.source.exchange.SANITIZE)):
            runner = cls.work/('natural-core-'+suffix)
            core_flags = [f for f in cls.flags if not f.startswith('-Wl,--wrap=')]
            cls.compile([*core_flags, *extra, '-DRKN_NATIVE',
                         str(retained.cancel.source.exchange.DRAFT/cls.client_file), '-o', str(runner)])
            symbols = subprocess.run(['nm', '-u', str(runner)], capture_output=True, text=True, check=True)
            forbidden = {'fork', 'execve', 'kill', 'setuid', 'setresuid', 'setgid', 'setresgid', 'waitid'}
            assert not forbidden.intersection(line.split()[-1].split('@')[0]
                                             for line in symbols.stdout.splitlines())
            cls.natural_runners.append(runner)

    def natural(self, mode='normal', *, before=None, after=None, root=False):
        self.assertEqual(self.lib.rkc_config(1), 0)
        if root:
            self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
            self.session.load()
        seen = []
        def observe(p, control):
            fixed = self.outcome()
            self.control(control, 'mode:'+mode)
            if before:
                before(p, control)
            used, until = self.lib.rxb_value(2), self.lib.rxb_value(5)
            rc = self.lib.rkn_observe(p)
            values = self.observation()
            self.assertLessEqual(self.lib.rxb_value(2)-used, 1)
            self.assertEqual(self.lib.rxb_value(5), until)
            self.assertEqual(self.outcome(), fixed)
            if after:
                after(p, control, rc, values)
            seen.append((rc, values))
            return 0
        result = self.source_stage(observe=observe)
        fixed, budget = self.outcome(), [self.lib.rxb_value(i) for i in range(7)]
        self.assertEqual(fixed[:3], [1, 1, 0])
        self.assertLess(self.lib.rxb_begin(), 0)
        self.assertLess(self.lib.rxb_config(99999, 99999), 0)
        self.assertLess(self.lib.rkc_config(0), 0)
        self.assertEqual([self.lib.rxb_value(i) for i in range(7)], budget)
        self.assertEqual(self.outcome(), fixed)
        self.assertEqual((result[3]['starts'], result[3]['stops']), (1, 0))
        return result, seen[0]

    def closed(self, p, control, rc, values):
        self.assertNotEqual(rc, 1)
        used = self.lib.rxb_value(2)
        self.control(control, 'mode:normal')
        self.assertLess(self.lib.rkn_observe(p), 0)
        self.assertLess(self.lib.rxrt_current(p), 0)
        self.assertLess(self.lib.rkc_cancel(), 0)
        self.assertLess(self.lib.rko_observe(), 0)  # No stop attempt to observe.
        self.assertEqual(self.lib.rxb_value(2), used)
        self.assertEqual(self.observation(), values)

    def test_live_exact_job_uses_one_status_without_closing_phase(self):
        def after(p, control, rc, values):
            self.assertEqual(self.lib.rxrt_phase(), 2)
            self.assertEqual(self.lib.rxrt_current(p), 0)
        result, item = self.natural(after=after)
        self.assertEqual((result[0], item), (0, (1, [1, 1, 1, 0, 0])))

    def test_natural_root_job_preserves_zero_uid(self):
        result, item = self.natural(root=True)
        self.assertEqual((result[0], item[0], self.outcome()[9]), (0, 1, 0))

    def test_natural_absence_closes_borrow_never_completes_or_revives(self):
        result, item = self.natural('missing', after=self.closed)
        self.assertEqual((result[0], item), (1, (2, [2, 2, 1, 0, 0])))

    def test_natural_replacement_identity_is_unknown(self):
        for mode in ('pid-change', 'ticks-change', 'uid-change', 'zero-pid', 'zero-ticks'):
            with self.subTest(mode=mode):
                self.lib.rkc_fixture_discard()
                self.session.load()
                result, (rc, values) = self.natural(mode, after=self.closed)
                self.assertEqual(result[0], 1)
                self.assertLess(rc, 0)
                self.assertEqual(values, [3, 0, 1, errno.ESTALE, 0])

    def test_natural_invalid_envelope_never_becomes_absence(self):
        for mode in ('duplicate', 'status-safe'):
            with self.subTest(mode=mode):
                self.lib.rkc_fixture_discard()
                self.session.load()
                _, (rc, values) = self.natural(mode, after=self.closed)
                self.assertLess(rc, 0)
                self.assertEqual(values, [3, 0, 1, errno.EPROTO, 0])

    def test_natural_lost_reply_preserves_last_confirmed_table(self):
        def before(p, control):
            self.control(control, 'mode:normal')
            self.assertEqual(self.lib.rkn_observe(p), 1)
            self.control(control, 'mode:status-lost')
        _, (rc, values) = self.natural(before=before, after=self.closed)
        self.assertLess(rc, 0)
        self.assertEqual(values[:3], [3, 1, 2])
        self.assertNotEqual(values[3], 0)

    def test_natural_expired_budget_has_zero_observation_packet(self):
        counts = []
        def before(p, control):
            counts.append(self.control(control, 'stats')['statuses'])
            self.lib.rxb_fault(1, 10000)
        result, (rc, values) = self.natural(before=before, after=self.closed)
        self.assertLess(rc, 0)
        self.assertEqual(values, [3, 0, 1, errno.ETIMEDOUT, 0])
        self.assertEqual(result[3]['statuses'], counts[0])

    def test_natural_failed_clock_has_zero_observation_packet(self):
        _, (rc, values) = self.natural(before=lambda p,c: self.lib.rxb_fault(2, 1),
                                       after=self.closed)
        self.assertLess(rc, 0)
        self.assertEqual(values, [3, 0, 1, errno.EIO, 0])

    def test_natural_backwards_clock_is_sticky_without_new_budget(self):
        _, (rc, values) = self.natural(before=lambda p,c: self.lib.rxb_fault(1, -10000),
                                       after=self.closed)
        self.assertLess(rc, 0)
        self.assertEqual(values, [3, 0, 1, errno.EIO, 0])

    def test_natural_rpc_limit_bounds_explicit_polling(self):
        self.assertEqual(self.lib.rxb_config(5000, 128), 0)
        def before(p, control):
            while self.lib.rkn_observe(p) == 1:
                pass
        _, (rc, values) = self.natural(before=before, after=self.closed)
        self.assertLess(rc, 0)
        self.assertEqual(values[:2], [3, 1])
        self.assertEqual(values[3:], [errno.E2BIG, 0])
        self.assertEqual(self.lib.rxb_value(2), 128)

    def test_natural_borrowed_identity_mutation_closes_before_status(self):
        seen = []
        def before(p, control):
            seen.append((p.contents.job.contents.pid, self.control(control, 'stats')['statuses']))
            p.contents.job.contents.pid += 1
        def after(p, control, rc, values):
            p.contents.job.contents.pid = seen[0][0]
            self.closed(p, control, rc, values)
        result, (rc, values) = self.natural(before=before, after=after)
        self.assertLess(rc, 0)
        self.assertEqual(values, [3, 0, 0, errno.ESTALE, 0])
        self.assertEqual(result[3]['statuses'], seen[0][1])

    def test_natural_revoked_original_scope_closes_before_status(self):
        seen = []
        def before(p, control):
            seen.append(self.control(control, 'stats')['statuses'])
            self.state('autostart', b'off')
        def after(p, control, rc, values):
            (self.runtime_policy/'autostart').unlink()
            self.closed(p, control, rc, values)
        result, (rc, values) = self.natural(before=before, after=after)
        self.assertLess(rc, 0)
        self.assertEqual(values, [3, 0, 0, errno.ESTALE, 0])
        self.assertEqual(result[3]['statuses'], seen[0])

    def test_natural_revoked_keeper_ticks_does_not_refresh_source(self):
        _, (rc, values) = self.natural(before=lambda p,c: self.lib.rks_fault(6),
                                       after=self.closed)
        self.assertLess(rc, 0)
        self.assertEqual(values, [3, 0, 1, errno.ESTALE, 0])

    def test_natural_wrong_view_rejects_without_damaging_live_owner(self):
        def before(p, control):
            used = self.lib.rxb_value(2)
            self.assertLess(self.lib.rkn_observe(None), 0)
            fake = C.cast(C.c_void_p(1), type(p))
            self.assertLess(self.lib.rkn_observe(fake), 0)
            self.assertEqual(self.lib.rxb_value(2), used)
            self.assertEqual(self.observation(), [0]*5)
        self.assertEqual(self.natural(before=before)[0][0], 0)

    def test_natural_no_owner_or_uncertain_start_does_not_lookup(self):
        self.assertLess(self.lib.rkn_observe(None), 0)
        self.assertEqual(self.lib.rkc_config(1), 0)
        result = self.source_stage('lost')
        used = self.lib.rxb_value(2)
        self.assertLess(self.lib.rkn_observe(None), 0)
        self.assertEqual(self.lib.rxb_value(2), used)
        self.assertEqual(self.observation(), [0]*5)
        self.assertEqual((result[3]['starts'], result[3]['post']), (1, 0))

    def test_natural_stale_view_after_unwind_has_no_rpc(self):
        saved = []
        self.natural(after=lambda p,c,rc,v: saved.append(p))
        fixed, values, used = self.outcome(), self.observation(), self.lib.rxb_value(2)
        self.assertLess(self.lib.rkn_observe(saved[0]), 0)
        self.assertEqual((self.outcome(), self.observation(), self.lib.rxb_value(2)),
                         (fixed, values, used))

    def test_natural_present_then_same_owner_cancel_uses_existing_record(self):
        self.assertEqual(self.lib.rkc_config(1), 0)
        def observe(p, control):
            self.assertEqual(self.lib.rkn_observe(p), 1)
            self.assertEqual(self.lib.rkc_cancel(), 0)
            used = self.lib.rxb_value(2)
            self.assertLess(self.lib.rkn_observe(p), 0)
            self.assertEqual(self.lib.rxb_value(2), used)
            self.assertEqual(self.lib.rko_observe(), 1)
            self.assertEqual(self.observation(), [1, 1, 2, 0, 0])
            return 0
        result = self.source_stage(observe=observe)
        self.assertEqual((result[0], result[3]['starts'], result[3]['stops']), (1, 1, 1))
        self.assertEqual(self.outcome()[:4], [1, 1, 1, 1])

    def test_natural_replacement_keeper_pid_has_zero_send_and_no_adoption(self):
        def before(p, control):
            # Real listener recreation under another actual peer PID.
            with retained.cancel.source.instance.Peer(self.socket) as replacement:
                reads, used = self.lib.rks_value(4), self.lib.rxb_value(2)
                self.assertLess(self.lib.rkn_observe(p), 0)
                self.assertEqual(replacement.requests, [])
                self.assertEqual(self.lib.rks_value(4), reads)
                self.assertEqual(self.lib.rxb_value(2), used+1)
        _, (rc, values) = self.natural(before=before, after=self.closed)
        self.assertLess(rc, 0)
        self.assertEqual(values, [3, 0, 1, errno.ESTALE, 0])

    def test_natural_core_native_normal_and_sanitized(self):
        for runner, server in zip(self.natural_runners, self.servers):
            with self.session_peer(server=server) as control:
                before = self.control(control, 'stats')
                env = dict(os.environ, LX06_SESSION_CONTROL_FD=str(control.fileno()),
                           ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
                proc = subprocess.run([str(runner), 'ext-'+hashlib.md5(b'target.sh').hexdigest()],
                    pass_fds=(control.fileno(),), capture_output=True, text=True, timeout=15, env=env)
                self.assertEqual((proc.returncode, proc.stderr), (0, ''), proc.stdout+proc.stderr)
                self.assertIn('cycles=16 absent=8 changed_identity=8 stop_packets=0', proc.stdout)
                self.assertEqual(self.control(control, 'stats')['fd_delta'], before['fd_delta'])
                self.executed.append(dict(method=self.id(), runner=runner.name,
                    output=proc.stdout, stderr=proc.stderr, exit_code=proc.returncode))


if __name__ == '__main__':
    import unittest
    unittest.main()
