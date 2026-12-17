"""Pre-START intent handoff; persistence is an explicit trusted writer seam."""
import ctypes as C
import errno
import hashlib
import os
import subprocess

import test_extension_observation_draft as observation

Writer = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_size_t, C.c_void_p)


class ExtensionIntent(observation.ExtensionObservation):
    prepare_file = 'prepare-extension-intent.py'
    client_file = 'test-extension-intent-client.c'

    @classmethod
    def compile(cls, command):
        observation.ExtensionObservation.compile.__func__(cls,
            [*command[:1], '-DLX06_EXTENSION_INTENT_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkd_config.argtypes = [C.c_int, C.c_void_p, C.c_void_p]
        cls.lib.rkd_value.argtypes = [C.c_int]
        cls.intent_runners = []
        for suffix, extra in (('normal', []), ('sanitized', observation.retained.cancel.source.exchange.SANITIZE)):
            runner = cls.work/('intent-core-'+suffix)
            flags = [f for f in cls.flags if not f.startswith('-Wl,--wrap=')]
            cls.compile([*flags, *extra, '-DRKD_NATIVE',
                str(observation.retained.cancel.source.exchange.DRAFT/cls.client_file), '-o', str(runner)])
            cls.intent_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rkd_fixture_discard()

    def tearDown(self):
        super().tearDown()
        self.lib.rkd_fixture_discard()

    def intent(self):
        return [self.lib.rkd_value(i) for i in range(5)]

    def intent_stage(self, result=0, *, callback=None, mode='normal', after=None):
        self.assertEqual(self.lib.rkc_config(1), 0)
        calls, errors = [], []
        @Writer
        def write(ptr, size, ctx):
            try:
                self.assertIsNone(ctx)
                self.assertGreater(size, 0)
                self.assertEqual(self.intent(), [1, 1, 0, 1, 1])
                self.assertEqual(self.outcome()[:5], [1, 0, 0, 2, 0])
                used, until = self.lib.rxb_value(2), self.lib.rxb_value(5)
                calls.append(hashlib.sha256(C.string_at(ptr, size)).hexdigest())
                if callback:
                    callback(ptr, size)
                self.assertEqual((self.lib.rxb_value(2), self.lib.rxb_value(5)), (used, until))
                return result
            except BaseException as error:
                errors.append(error)
                return 2
        self.assertEqual(self.lib.rkd_config(1, C.cast(write, C.c_void_p), None), 0)
        stage = self.source_stage(mode, after=after)
        if errors:
            raise errors[0]
        self.assertEqual(len(calls), 1)
        fixed, budget, state = self.outcome(), [self.lib.rxb_value(i) for i in range(7)], self.intent()
        self.assertEqual(fixed[0], 1)
        self.assertLess(self.lib.rkd_config(0, None, None), 0)
        self.assertLess(self.lib.rxb_begin(), 0)
        self.assertLess(self.lib.rkc_config(0), 0)
        self.assertEqual((self.outcome(), [self.lib.rxb_value(i) for i in range(7)], self.intent()),
                         (fixed, budget, state))
        self.executed.append(dict(method=self.id(), intent_state=state,
                                  writer_calls=len(calls), actual_persistence=False))
        return stage, state

    def test_intent_committed_writer_precedes_only_start_and_keeps_responsibility(self):
        stage, state = self.intent_stage()
        self.assertEqual((stage[0], stage[3]['starts'], stage[3]['stops']), (0, 1, 0))
        self.assertEqual(state, [2, 1, 0, 0, 1])
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])

    def test_intent_rejected_writer_sends_zero_start_without_auto_retry(self):
        stage, state = self.intent_stage(1)
        self.assertEqual((stage[0], stage[1].start_valid, stage[2], stage[3]['starts']), (1, 0, [], 0))
        self.assertEqual(state, [3, 1, errno.ECANCELED, 0, 1])

    def test_intent_uncertain_writer_sends_zero_start_and_retains_unknown(self):
        stage, state = self.intent_stage(2)
        self.assertEqual((stage[0], stage[2], stage[3]['starts']), (1, [], 0))
        self.assertEqual(state, [4, 1, errno.EIO, 0, 1])
        self.assertEqual(self.outcome()[:4], [1, 0, 0, 2])

    def test_intent_invalid_writer_result_is_uncertain_without_start(self):
        stage, state = self.intent_stage(-1)
        self.assertEqual(stage[3]['starts'], 0)
        self.assertEqual(state, [4, 1, errno.EPROTO, 0, 1])

    def test_intent_mutated_snapshot_is_uncertain_and_never_starts(self):
        def mutate(ptr, size):
            C.cast(ptr, C.POINTER(C.c_uint32))[0] = 99
        stage, state = self.intent_stage(callback=mutate)
        self.assertEqual(stage[3]['starts'], 0)
        self.assertEqual(state, [4, 1, errno.ESTALE, 0, 1])

    def test_intent_writer_cannot_reenter_or_reset_the_original_phase(self):
        def reenter(ptr, size):
            self.assertLess(self.lib.rkd_config(0, None, None), 0)
            self.assertLess(self.lib.rkc_config(0), 0)
            self.assertLess(self.lib.rkc_cancel(), 0)
            self.assertLess(self.lib.rkn_observe(None), 0)
            self.assertLess(self.lib.rxb_begin(), 0)
            self.assertLess(self.lib.rxb_config(9999, 9999), 0)
        self.assertEqual(self.intent_stage(callback=reenter)[0][3]['starts'], 1)

    def test_intent_slow_commit_keeps_original_deadline_and_zero_start(self):
        stage, state = self.intent_stage(callback=lambda p,n: self.lib.rxb_fault(1, 10000))
        self.assertEqual((stage[0], stage[3]['starts']), (1, 0))
        self.assertEqual(state, [2, 1, errno.ETIMEDOUT, 0, 1])

    def test_intent_commit_failed_clock_never_starts(self):
        stage, state = self.intent_stage(callback=lambda p,n: self.lib.rxb_fault(2, 1))
        self.assertEqual(stage[3]['starts'], 0)
        self.assertEqual(state, [2, 1, errno.EIO, 0, 1])

    def test_intent_commit_backwards_clock_never_starts(self):
        stage, state = self.intent_stage(callback=lambda p,n: self.lib.rxb_fault(1, -10000))
        self.assertEqual(stage[3]['starts'], 0)
        self.assertEqual(state, [2, 1, errno.EIO, 0, 1])

    def test_intent_commit_does_not_adopt_changed_keeper(self):
        stage, state = self.intent_stage(callback=lambda p,n: self.lib.rks_fault(6))
        self.assertEqual((stage[0], stage[3]['starts']), (1, 0))
        self.assertEqual(state, [2, 1, 0, 0, 1])
        self.assertEqual(self.lib.rks_value(5), errno.ESTALE)

    def test_intent_commit_does_not_override_revoked_switch(self):
        stage, state = self.intent_stage(callback=lambda p,n: self.state('autostart', b'off'),
                                   after=lambda v,c: (self.runtime_policy/'autostart').unlink())
        self.assertEqual((stage[0], stage[3]['starts']), (1, 0))
        self.assertEqual(state, [2, 1, 0, 0, 1])

    def test_intent_lost_start_reply_keeps_committed_intent_without_adopting_job(self):
        stage, state = self.intent_stage(mode='lost')
        self.assertEqual((stage[0], stage[3]['starts'], stage[3]['post'], stage[3]['stops']), (1, 1, 0, 0))
        self.assertEqual(state, [2, 1, 0, 0, 1])
        self.assertEqual(self.outcome()[:4], [1, 0, 0, 2])

    def test_intent_enabled_without_responsibility_cannot_bypass_gate(self):
        @Writer
        def write(p, n, ctx):
            self.fail('writer must not run without responsibility')
            return 2
        self.assertEqual(self.lib.rkd_config(1, C.cast(write, C.c_void_p), None), 0)
        stage = self.source_stage()
        self.assertEqual((stage[0], stage[3]['starts'], stage[2]), (1, 0, []))
        self.assertEqual(self.intent(), [0, 0, 0, 0, 1])

    def test_intent_config_rejects_missing_writer_and_invalid_modes(self):
        for enabled in (-1, 1, 2):
            self.assertLess(self.lib.rkd_config(enabled, None, None), 0)
        self.assertLess(self.lib.rkd_config(0, None, C.c_void_p(1)), 0)
        self.assertEqual(self.intent(), [0]*5)

    def test_intent_core_native_normal_and_sanitized(self):
        for runner, server in zip(self.intent_runners, self.servers):
            with self.session_peer(server=server) as control:
                before = self.control(control, 'stats')
                env = dict(os.environ, LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
                proc = subprocess.run([str(runner), 'ext-'+hashlib.md5(b'target.sh').hexdigest()],
                    pass_fds=(control.fileno(),), capture_output=True, text=True, timeout=15, env=env)
                self.assertEqual((proc.returncode, proc.stderr), (0, ''), proc.stdout+proc.stderr)
                self.assertIn('cycles=16 committed_start=4 rejected=4 uncertain=4 mutated=4', proc.stdout)
                self.assertEqual(self.control(control, 'stats')['fd_delta'], before['fd_delta'])
                self.executed.append(dict(method=self.id(), runner=runner.name,
                    output=proc.stdout, stderr=proc.stderr, exit_code=proc.returncode))


if __name__ == '__main__':
    import unittest
    unittest.main()
