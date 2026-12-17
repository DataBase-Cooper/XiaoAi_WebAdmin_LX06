"""Same original input/state/job grant one directory; no runner or rollback."""
import ctypes as C
import os
import subprocess
import unittest

import test_extension_forward_state_draft as prior


class ExtensionForwardDirectory(prior.ExtensionForwardState):
    prepare_file = 'prepare-extension-forward-directory.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_FORWARD_DIRECTORY_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkw_test_publish.argtypes = cls.lib.rxrt_current.argtypes
        cls.lib.rkw_test_fault.argtypes = [C.c_int]
        cls.lib.rkw_test_value.argtypes = [C.c_int]
        cls.lib.rkw_test_trace.argtypes = [C.c_int]
        cls.directory_runners = []
        for suffix, flags in [('normal', []), ('sanitized', prior.prior.prior.exchange.SANITIZE)]:
            runner = cls.work/('forward-directory-'+suffix)
            cls.compile([*cls.flags, *flags, '-DRKP_NATIVE', '-DRKU_NATIVE', '-DRKV_NATIVE',
                '-DRKW_NATIVE', *cls.sources, '-o', str(runner)])
            cls.directory_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rkw_test_fault(0)

    def tearDown(self):
        # Synthetic fixture disposal only, AFTER the peer and every real
        # source scope have ended. The implementation never restores a UID.
        self.assertEqual(self.lib.rkw_test_value(7), 0)
        self.assertEqual(self.lib.rkw_test_value(8), 0)
        os.chown(self.cache, 0, 0)
        self.cache.chmod(0o700)
        (self.cache/'foreign').unlink(missing_ok=True)
        super().tearDown()

    def directory_publication(self):
        return [self.lib.rkw_test_value(i) for i in range(9)]

    def directory_trace(self):
        return [self.lib.rkw_test_trace(i) for i in range(self.directory_publication()[6])]

    def directory_stage(self, *, fault=0, before=None, after=None, state_fault=0,
                        gate=None, **kwargs):
        values = []
        self.lib.rkw_test_fault(fault)

        def observe(p, control, state_result):
            if before:
                before(p, control, state_result)
            value = self.lib.rkw_test_publish(p)
            values.append(value)
            if value < 0 and self.directory_publication()[0] == 1:
                self.assertLess(self.lib.rkw_test_publish(p), 0)
                self.assertLess(self.lib.rxrt_current(p), 0)
            if after:
                after(p, control, value)
            return value

        result, states, inputs = self.state_stage(fault=state_fault, after=observe, gate=gate, **kwargs)
        self.executed.append(dict(method=self.id(), directory_results=values,
            directory_publication=self.directory_publication(), directory_syscalls=self.directory_trace(),
            actual_job_execution=False))
        return result, values, states, inputs

    def assert_directory_layout(self, uid=61000, *, clean=True):
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertEqual(self.lib.rkp_test_audit(), 0 if clean else -1)
        self.assertEqual((self.cache/'input.json').read_bytes(), self.request())
        self.assertEqual((self.cache/'state.json').read_bytes(), prior.prior.prior.state.EXPECTED)
        for fd, name in zip(self.retained()[6:8], ('input.json', 'state.json')):
            stat = (self.cache/name).stat()
            self.assertEqual((stat.st_uid, stat.st_gid, stat.st_mode & 0o7777), (uid, uid, 0o600))
            self.assertEqual(os.fstat(fd).st_ino, stat.st_ino)
        stat = self.cache.stat()
        self.assertEqual((stat.st_uid, stat.st_gid, stat.st_mode & 0o7777), (uid, uid, 0o700))
        self.assertEqual(os.fstat(self.retained()[8]).st_ino, stat.st_ino)
        self.assertEqual(self.stored_version(), '0002')
        self.assertEqual(self.directory_publication()[7:], [0, 0])

    def test_directory_forward_same_original_files_three_fds_and_full_unwind(self):
        def after(p, control, value):
            self.assertEqual(value, 0)
            self.assertEqual(self.directory_publication()[7:], [1, 1])
            self.assertEqual(self.lib.rkw_test_value(9), 1)
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertLess(self.lib.rkw_test_publish(p), 0)
            self.assertEqual(self.lib.rxrt_current(p), 0)
        result, values, states, inputs = self.directory_stage(after=after)
        self.assertEqual((result[0], values, states, inputs), (0, [0], [0], [0]))
        self.assertEqual(self.directory_publication(), [1, 0, 1, 1, 0, 0, 2, 0, 0])
        self.assertEqual(self.directory_trace(), [1, 2])
        self.assert_directory_layout()

    def test_directory_forward_root_still_requires_chown_sync_and_source(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        self.assertEqual(self.directory_stage()[0][0], 0)
        self.assert_directory_layout(uid=0)
        self.assertEqual(self.directory_trace(), [1, 2])

    def test_directory_forward_before_state_does_not_consume_attempt(self):
        def before(p, control, value):
            self.assertLess(self.lib.rkw_test_publish(p), 0)
            self.assertEqual(self.directory_publication()[0], 0)
        self.assertEqual(self.state_stage(before=before)[0][0], 0)
        self.assertEqual(self.directory_trace(), [])

    def assert_state_refused(self, fault):
        result, values, _, _ = self.directory_stage(state_fault=fault)
        self.assertEqual((result[0], values, self.directory_publication()[0]), (1, [-1], 0))
        self.assertEqual(self.directory_trace(), [])
        self.assertEqual(self.cache.stat().st_uid, 0)

    def test_directory_forward_requires_durable_state(self):
        self.assert_state_refused(1)

    def test_directory_forward_uncertain_state_cannot_grant_directory(self):
        self.assert_state_refused(4)

    def test_directory_forward_chown_refusal_keeps_root_directory_no_retry(self):
        self.assertEqual(self.directory_stage(fault=1)[0][0], 1)
        self.assertEqual(self.directory_publication(), [1, 0, 0, 0, 1, 1, 1, 0, 0])
        self.assertEqual(self.cache.stat().st_uid, 0)
        self.assertEqual(self.lib.rkp_test_audit(), 0)
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])

    def test_directory_forward_lost_chown_reply_preserves_owner_without_sync(self):
        self.assertEqual(self.directory_stage(fault=2)[0][0], 1)
        self.assertEqual(self.directory_publication(), [1, 0, 0, 0, 1, 1, 1, 0, 0])
        self.assertEqual(self.directory_trace(), [1])
        self.assert_directory_layout()

    def test_directory_forward_sync_failure_is_not_durable_and_never_restores(self):
        self.assertEqual(self.directory_stage(fault=3)[0][0], 1)
        self.assertEqual(self.directory_publication(), [1, 0, 1, 0, 1, 1, 2, 0, 0])
        self.assert_directory_layout()

    def test_directory_forward_chmod_drift_is_not_a_chown_transition(self):
        self.assertEqual(self.directory_stage(fault=4)[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)
        self.assertEqual(self.directory_trace(), [1])
        self.assertEqual(self.cache.stat().st_mode & 0o7777, 0o750)

    def test_directory_forward_gid_drift_is_not_accepted_by_audit(self):
        self.assertEqual(self.directory_stage(fault=5)[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)
        self.assertEqual(self.cache.stat().st_gid, 61001)
        self.assertEqual(self.directory_trace(), [1])

    def test_directory_forward_input_drift_after_chown_preserves_files_and_owner(self):
        self.assertEqual(self.directory_stage(fault=6)[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)
        self.assertEqual((self.cache/'input.json').read_bytes(), b'!'+self.request()[1:])
        self.assertEqual(self.directory_trace(), [1])

    def test_directory_forward_state_drift_after_chown_is_not_runner_adoption(self):
        self.assertEqual(self.directory_stage(fault=7)[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)
        self.assertEqual((self.cache/'state.json').read_bytes(), b'!'+prior.prior.prior.state.EXPECTED[1:])
        self.assertEqual(self.directory_trace(), [1])

    def test_directory_forward_directory_content_change_during_chown_is_rejected(self):
        self.assertEqual(self.directory_stage(fault=8)[0][0], 1)
        self.assertEqual((self.cache/'foreign').read_bytes(), b'foreign')
        self.assertEqual(self.directory_trace(), [1])
        self.assertEqual(self.directory_publication()[3:6], [0, 1, 1])

    def test_directory_forward_preexisting_state_temp_rejected_before_chown(self):
        def before(p, control, value):
            (self.cache/'state.new').write_bytes(b'foreign')
        try:
            self.assertEqual(self.directory_stage(before=before)[0][0], 1)
            self.assertEqual(self.directory_trace(), [])
            self.assertEqual((self.cache/'state.new').read_bytes(), b'foreign')
        finally:
            (self.cache/'state.new').unlink(missing_ok=True)

    def test_directory_forward_source_revocation_after_chown_prevents_sync(self):
        def gate():
            if self.lib.rkw_test_value(1) == 1 and self.lib.rkw_test_value(6) == 1:
                self.state('autostart', b'off')
            return True
        try:
            self.assertEqual(self.directory_stage(gate=gate)[0][0], 1)
            self.assertEqual(self.directory_trace(), [1])
            self.assertEqual(self.directory_publication()[3:6], [0, 0, 1])
            self.assert_directory_layout()
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_directory_forward_budget_expiry_never_refreshes_after_chown(self):
        def gate():
            if self.lib.rkw_test_value(1) == 1 and self.lib.rkw_test_value(6) == 1:
                self.lib.rxb_fault(1, 10000)
            return True
        self.assertEqual(self.directory_stage(gate=gate)[0][0], 1)
        self.assertEqual(self.directory_trace(), [1])
        self.assert_directory_layout()

    def test_directory_forward_final_source_check_cannot_be_replaced_by_sync(self):
        def gate():
            if self.lib.rkw_test_value(1) == 1 and self.lib.rkw_test_value(6) == 2:
                self.state('autostart', b'off')
            return True
        try:
            self.assertEqual(self.directory_stage(gate=gate)[0][0], 1)
            self.assertEqual(self.directory_trace(), [1, 2])
            self.assertEqual(self.directory_publication()[3:6], [0, 0, 1])
            self.assert_directory_layout()
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_directory_forward_same_view_reentry_rejected_during_complete_gate(self):
        active, reentries = [], []
        def before(p, control, result):
            active.append(p)
        def gate():
            if active and self.lib.rkw_test_value(1) == 1:
                reentries.append(self.lib.rkw_test_publish(active[0]))
                self.assertLess(self.lib.rxrt_current(active[0]), 0)
            return True
        self.assertEqual(self.directory_stage(before=before, gate=gate)[0][0], 0)
        self.assertTrue(reentries)
        self.assertTrue(all(value < 0 for value in reentries))
        self.assert_directory_layout()

    def test_directory_forward_upstream_current_cannot_consume_first_attempt(self):
        active, reentries = [], []
        def before(p, control, result):
            active.append(p)
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertEqual(self.directory_publication()[0], 0)
        def gate():
            if active and self.directory_publication()[0] == 0:
                reentries.append(self.lib.rkw_test_publish(active[0]))
                self.assertEqual(self.directory_publication()[0], 0)
            return True
        self.assertEqual(self.directory_stage(before=before, gate=gate)[0][0], 0)
        self.assertTrue(reentries)
        self.assertTrue(all(value < 0 for value in reentries))
        self.assert_directory_layout()

    def test_directory_forward_forged_and_expired_borrows_are_inert(self):
        saved = []
        def before(p, control, result):
            saved.append(C.cast(p, C.c_void_p).value)
            forged = C.cast(C.c_void_p(1), self.lib.rkw_test_publish.argtypes[0])
            self.assertLess(self.lib.rkw_test_publish(forged), 0)
            self.assertEqual(self.directory_publication()[0], 0)
        self.assertEqual(self.directory_stage(before=before)[0][0], 0)
        stale = C.cast(C.c_void_p(saved[0]), self.lib.rkw_test_publish.argtypes[0])
        self.assertLess(self.lib.rkw_test_publish(stale), 0)
        self.assert_directory_layout()

    def test_directory_forward_replaced_directory_path_rejected_by_original_chain(self):
        moved = self.cache.with_name('saved-directory')
        def after(p, control, result):
            self.cache.rename(moved)
            self.cache.mkdir(mode=0o700)
            try:
                self.assertLess(self.lib.rxrt_current(p), 0)
            finally:
                self.cache.rmdir()
                moved.rename(self.cache)
        self.assertEqual(self.directory_stage(after=after)[0][0], 1)
        self.assert_directory_layout()

    def test_directory_forward_cancel_ack_does_not_restore_or_retire(self):
        def after(p, control, value):
            self.assertEqual(value, 0)
            self.assertEqual(self.lib.rkc_cancel(), 0)
        result, _, _, _ = self.directory_stage(after=after)
        self.assertEqual((result[0], result[3]['stops']), (1, 1))
        self.assertEqual(self.directory_publication()[3:6], [1, 0, 0])
        self.assert_directory_layout()

    def test_directory_forward_runner_atomic_output_is_still_unowned_drift(self):
        def after(p, control, value):
            self.assertEqual(value, 0)
            (self.cache/'state.json').rename(self.cache/'saved-state')
            (self.cache/'state.json').write_bytes(b'runner-like-output')
        self.assertEqual(self.directory_stage(after=after)[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)
        self.assertEqual((self.cache/'state.json').read_bytes(), b'runner-like-output')
        self.assertEqual((self.cache/'saved-state').read_bytes(), prior.prior.prior.state.EXPECTED)
        self.assertEqual(self.cache.stat().st_uid, 61000)

    def test_directory_forward_native_complete_chain_normal_and_sanitized(self):
        for runner, server in zip(self.directory_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertIn('forward_directory_cycles=20 inverse_operations=0 original_root_checks=1 fixture_uid_resets=20 inert_jobs=1', result.stdout)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode, actual_job_execution=False))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionForwardDirectory(name) for name in
        loader.getTestCaseNames(ExtensionForwardDirectory) if name.startswith('test_directory_forward_'))


if __name__ == '__main__':
    unittest.main()
