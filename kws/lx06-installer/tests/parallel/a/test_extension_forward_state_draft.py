"""Initial-state ownership follows the same durable input; directory private."""
import ctypes as C
import os
import subprocess
import unittest

import test_extension_forward_input_draft as prior


class ExtensionForwardState(prior.ExtensionForwardInput):
    prepare_file = 'prepare-extension-forward-state.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_FORWARD_STATE_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkv_test_publish.argtypes = cls.lib.rxrt_current.argtypes
        cls.lib.rkv_test_fault.argtypes = [C.c_int]
        cls.lib.rkv_test_value.argtypes = [C.c_int]
        cls.lib.rkv_test_trace.argtypes = [C.c_int]
        cls.state_runners = []
        for suffix, flags in [('normal', []), ('sanitized', prior.prior.exchange.SANITIZE)]:
            runner = cls.work/('forward-state-'+suffix)
            cls.compile([*cls.flags, *flags, '-DRKP_NATIVE', '-DRKU_NATIVE', '-DRKV_NATIVE',
                *cls.sources, '-o', str(runner)])
            cls.state_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rkv_test_fault(0)

    def state_publication(self):
        return [self.lib.rkv_test_value(i) for i in range(7)]

    def state_trace(self):
        return [self.lib.rkv_test_trace(i) for i in range(self.state_publication()[6])]

    def state_stage(self, *, fault=0, before=None, after=None, input_fault=0, gate=None, **kwargs):
        values = []
        self.lib.rkv_test_fault(fault)

        def observe(p, control, result):
            if before:
                before(p, control, result)
            value = self.lib.rkv_test_publish(p)
            values.append(value)
            if value < 0 and self.state_publication()[0] == 1:
                self.assertLess(self.lib.rkv_test_publish(p), 0)
                self.assertLess(self.lib.rxrt_current(p), 0)
            if after:
                after(p, control, value)
            return value

        # The parent observer returns input's result; the closed original
        # phase independently rejects a failed state handoff on unwind.
        result, inputs = self.forward_stage(fault=input_fault, after=observe, gate=gate, **kwargs)
        self.executed.append(dict(method=self.id(), state_results=values,
            state_publication=self.state_publication(), state_syscalls=self.state_trace(),
            actual_job_execution=False))
        return result, values, inputs

    def assert_state_layout(self, uid=61000, *, clean=True):
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertEqual(self.lib.rkp_test_audit(), 0 if clean else -1)
        self.assertEqual((self.cache/'input.json').read_bytes(), self.request())
        self.assertEqual((self.cache/'input.json').stat().st_uid, uid)
        self.assertEqual((self.cache/'state.json').read_bytes(), prior.prior.state.EXPECTED)
        stat = (self.cache/'state.json').stat()
        self.assertEqual((stat.st_uid, stat.st_gid, stat.st_mode & 0o7777), (uid, uid, 0o600))
        self.assertEqual(os.fstat(self.retained()[7]).st_ino, stat.st_ino)
        self.assertEqual((self.cache.stat().st_uid, self.cache.stat().st_gid,
            self.cache.stat().st_mode & 0o7777), (0, 0, 0o700))
        self.assertEqual(self.stored_version(), '0002')

    def test_state_forward_same_original_job_bytes_and_three_fds_after_unwind(self):
        def after(p, control, value):
            self.assertEqual(value, 0)
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertLess(self.lib.rkv_test_publish(p), 0)
            self.assertEqual(self.lib.rxrt_current(p), 0)
        result, values, inputs = self.state_stage(after=after)
        self.assertEqual((result[0], inputs, values), (0, [0], [0]))
        self.assertEqual(self.state_publication(), [1, 0, 1, 1, 0, 0, 3])
        self.assertEqual(self.state_trace(), [1, 2, 3])
        self.assert_state_layout()

    def test_state_forward_root_still_performs_chown_and_both_syncs(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        self.assertEqual(self.state_stage()[0][0], 0)
        self.assert_state_layout(uid=0)
        self.assertEqual(self.state_trace(), [1, 2, 3])

    def assert_input_refused(self, fault):
        result, values, _ = self.state_stage(input_fault=fault)
        self.assertEqual((result[0], values, self.state_publication()[0]), (1, [-1], 0))
        self.assertEqual(self.state_trace(), [])
        self.assertEqual((self.cache/'state.json').stat().st_uid, 0)

    def test_state_forward_requires_durable_input(self):
        self.assert_input_refused(1)

    def test_state_forward_refuses_uncertain_input(self):
        self.assert_input_refused(6)

    def test_state_forward_before_input_does_not_consume_state_attempt(self):
        def before(p, control):
            self.assertLess(self.lib.rkv_test_publish(p), 0)
            self.assertEqual(self.state_publication()[0], 0)
        self.assertEqual(self.forward_stage(before=before)[0][0], 0)
        self.assertEqual(self.state_trace(), [])

    def test_state_forward_chown_refusal_keeps_root_state_and_no_retry(self):
        result, values, _ = self.state_stage(fault=1)
        self.assertEqual((result[0], values), (1, [-1]))
        self.assertEqual(self.state_publication(), [1, 0, 0, 0, 1, 1, 1])
        self.assertEqual((self.cache/'state.json').stat().st_uid, 0)
        self.assertEqual(self.lib.rkp_test_audit(), 0)
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])

    def test_state_forward_lost_chown_reply_records_uid_without_sync_or_inverse(self):
        self.assertEqual(self.state_stage(fault=2)[0][0], 1)
        self.assertEqual(self.state_publication(), [1, 0, 0, 0, 1, 1, 1])
        self.assertEqual(self.state_trace(), [1])
        self.assert_state_layout()

    def test_state_forward_file_sync_failure_keeps_new_uid_and_original_bytes(self):
        self.assertEqual(self.state_stage(fault=3)[0][0], 1)
        self.assertEqual(self.state_publication(), [1, 0, 1, 0, 1, 1, 2])
        self.assertEqual(self.state_trace(), [1, 2])
        self.assert_state_layout()

    def test_state_forward_directory_sync_unknown_does_not_roll_back_or_retire(self):
        self.assertEqual(self.state_stage(fault=4)[0][0], 1)
        self.assertEqual(self.state_publication(), [1, 0, 1, 0, 1, 1, 3])
        self.assertEqual(self.state_trace(), [1, 2, 3])
        self.assert_state_layout()

    def test_state_forward_content_drift_during_chown_is_not_adopted(self):
        self.assertEqual(self.state_stage(fault=5)[0][0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual((self.cache/'state.json').read_bytes(), b'!'+prior.prior.state.EXPECTED[1:])
        self.assertEqual(self.state_trace(), [1])

    def test_state_forward_foreign_path_preserves_held_original_and_foreign_node(self):
        self.assertEqual(self.state_stage(fault=6)[0][0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual((self.cache/'state.json').read_bytes(), b'foreign')
        self.assertEqual((self.cache/'state.json').stat().st_uid, 0)
        self.assertEqual((self.cache/'saved-state').read_bytes(), prior.prior.state.EXPECTED)
        self.assertEqual(os.fstat(self.retained()[7]).st_ino, (self.cache/'saved-state').stat().st_ino)

    def assert_chown_drift(self, fault):
        self.assertEqual(self.state_stage(fault=fault)[0][0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual(self.state_trace(), [1])

    def test_state_forward_mode_change_is_not_a_chown_transition(self):
        self.assert_chown_drift(7)

    def test_state_forward_gid_change_is_not_a_chown_transition(self):
        self.assert_chown_drift(8)

    def test_state_forward_preexisting_temp_is_preserved_zero_syscalls(self):
        def before(p, control, result):
            (self.cache/'state.new').write_bytes(b'foreign')
        try:
            self.assertEqual(self.state_stage(before=before)[0][0], 1)
            self.assertEqual(self.state_trace(), [])
            self.assertEqual((self.cache/'state.new').read_bytes(), b'foreign')
            self.assertEqual((self.cache/'state.json').stat().st_uid, 0)
        finally:
            (self.cache/'state.new').unlink(missing_ok=True)

    def test_state_forward_source_revocation_after_chown_preserves_changed_owner(self):
        def gate():
            if self.lib.rkv_test_value(1) == 1 and self.lib.rkv_test_value(6) == 1:
                self.state('autostart', b'off')
            return True
        try:
            self.assertEqual(self.state_stage(gate=gate)[0][0], 1)
            self.assertEqual(self.state_trace(), [1])
            self.assertEqual(self.state_publication()[3:6], [0, 0, 1])
            self.assert_state_layout()
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_state_forward_original_budget_expiry_after_sync_prevents_directory_sync(self):
        def gate():
            if self.lib.rkv_test_value(1) == 1 and self.lib.rkv_test_value(6) == 2:
                self.lib.rxb_fault(1, 10000)
            return True
        self.assertEqual(self.state_stage(gate=gate)[0][0], 1)
        self.assertEqual(self.state_trace(), [1, 2])
        self.assert_state_layout()

    def test_state_forward_final_source_check_cannot_be_replaced_by_sync_success(self):
        def gate():
            if self.lib.rkv_test_value(1) == 1 and self.lib.rkv_test_value(6) == 3:
                self.state('autostart', b'off')
            return True
        try:
            self.assertEqual(self.state_stage(gate=gate)[0][0], 1)
            self.assertEqual(self.state_trace(), [1, 2, 3])
            self.assertEqual(self.state_publication()[3:6], [0, 0, 1])
            self.assert_state_layout()
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_state_forward_same_view_reentry_is_rejected_inside_complete_source_gate(self):
        active, reentries = [], []
        def before(p, control, result):
            active.append(p)
        def gate():
            if active and self.lib.rkv_test_value(1) == 1:
                reentries.append(self.lib.rkv_test_publish(active[0]))
                self.assertLess(self.lib.rxrt_current(active[0]), 0)
            return True
        self.assertEqual(self.state_stage(before=before, gate=gate)[0][0], 0)
        self.assertTrue(reentries)
        self.assertTrue(all(value < 0 for value in reentries))
        self.assert_state_layout()

    def test_state_forward_call_during_upstream_current_does_not_consume_attempt(self):
        active, reentries = [], []
        def before(p, control, result):
            active.append(p)
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertEqual(self.state_publication()[0], 0)
        def gate():
            if active and self.state_publication()[0] == 0:
                reentries.append(self.lib.rkv_test_publish(active[0]))
                self.assertEqual(self.state_publication()[0], 0)
            return True
        self.assertEqual(self.state_stage(before=before, gate=gate)[0][0], 0)
        self.assertTrue(reentries)
        self.assertTrue(all(value < 0 for value in reentries))
        self.assert_state_layout()

    def test_state_forward_forged_and_expired_borrows_cannot_touch_owner(self):
        saved = []
        def before(p, control, result):
            saved.append(C.cast(p, C.c_void_p).value)
            forged = C.cast(C.c_void_p(1), self.lib.rkv_test_publish.argtypes[0])
            self.assertLess(self.lib.rkv_test_publish(forged), 0)
            self.assertEqual(self.state_publication()[0], 0)
        self.assertEqual(self.state_stage(before=before)[0][0], 0)
        stale = C.cast(C.c_void_p(saved[0]), self.lib.rkv_test_publish.argtypes[0])
        self.assertLess(self.lib.rkv_test_publish(stale), 0)
        self.assert_state_layout()

    def test_state_forward_cancel_ack_is_not_retirement_or_permission_to_restore_uid(self):
        def after(p, control, value):
            self.assertEqual(value, 0)
            self.assertEqual(self.lib.rkc_cancel(), 0)
        result, _, _ = self.state_stage(after=after)
        self.assertEqual((result[0], result[3]['stops']), (1, 1))
        self.assertEqual(self.state_publication()[3:6], [1, 0, 0])
        self.assert_state_layout()

    def test_state_forward_runner_like_atomic_replacement_remains_drift(self):
        def after(p, control, value):
            self.assertEqual(value, 0)
            (self.cache/'state.json').rename(self.cache/'saved-state')
            (self.cache/'state.json').write_bytes(b'runner-like-output')
        self.assertEqual(self.state_stage(after=after)[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)
        self.assertEqual((self.cache/'state.json').read_bytes(), b'runner-like-output')
        self.assertEqual((self.cache/'saved-state').read_bytes(), prior.prior.state.EXPECTED)
        self.assertEqual(self.state_publication()[3:6], [1, 0, 0])

    def test_state_forward_native_complete_chain_normal_and_sanitized(self):
        for runner, server in zip(self.state_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertIn('forward_state_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1', result.stdout)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode, actual_job_execution=False))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionForwardState(name) for name in
        loader.getTestCaseNames(ExtensionForwardState) if name.startswith('test_state_forward_'))


if __name__ == '__main__':
    unittest.main()
