"""Original input may lose its name once; its FD, bytes and source persist."""
import ctypes as C
import os
import subprocess
import unittest

import test_extension_output_namespace_draft as prior


class ExtensionInputConsumption(prior.ExtensionOutputNamespace):
    prepare_file = 'prepare-extension-input-consumption.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_INPUT_CONSUMPTION_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rky_test_grant.argtypes = cls.lib.rxrt_current.argtypes
        cls.lib.rky_test_value.argtypes = [C.c_int]
        cls.consumption_runners = []
        for suffix, flags in [('normal', []), ('sanitized', prior.prior.prior.prior.prior.exchange.SANITIZE)]:
            runner = cls.work/('input-consumption-'+suffix)
            cls.compile([*cls.flags, *flags, '-DRKP_NATIVE', '-DRKU_NATIVE', '-DRKV_NATIVE',
                '-DRKW_NATIVE', '-DRKX_NATIVE', '-DRKY_NATIVE', *cls.sources, '-o', str(runner)])
            cls.consumption_runners.append(runner)

    def consumption(self):
        return [self.lib.rky_test_value(i) for i in range(4)]

    def consumption_stage(self, *, before=None, after=None, gate=None, **kwargs):
        values = []
        def observe(p, control, value):
            if before:
                before(p, control, value)
            values.append(self.lib.rky_test_grant(p))
            if after:
                after(p, control, values[-1])
            return values[-1]
        result = self.namespace_stage(after=observe, gate=gate, **kwargs)
        self.executed.append(dict(method=self.id(), consumption_results=values,
            consumption=self.consumption(), execution_receipt=False, actual_job_execution=False))
        return result, values

    def assert_consumed(self, *, clean=True, removed=True):
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertEqual(self.lib.rkp_test_audit(), 0 if clean else -1)
        self.assertEqual(os.fstat(self.retained()[6]).st_nlink, 0 if removed else 1)
        self.assertEqual(os.pread(self.retained()[6], 9000, 0), self.request())
        self.assertEqual(self.stored_version(), '0002')

    def remove_input(self):
        (self.cache/'input.json').unlink()

    def test_consumption_once_preserves_original_fd_bytes_job_deadline(self):
        identities = []
        def before(p, control, value):
            self.assertEqual(value, 0)
            identities.append((os.fstat(self.retained()[6]).st_ino, self.lib.rkp_test_identity(0)))
        def after(p, control, value):
            self.assertEqual((value, self.consumption()), (0, [1, 0, 1, 0]))
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertLess(self.lib.rky_test_grant(p), 0)
            self.remove_input()
            self.write()
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertEqual((os.fstat(self.retained()[6]).st_ino, self.lib.rkp_test_identity(0)), identities[0])
            self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.assertEqual(self.consumption_stage(before=before, after=after)[0][0][0][0], 0)
        self.assert_consumed()
        self.assertFalse((self.cache/'input.json').exists())

    def test_consumption_requires_output_grant_without_consuming_attempt(self):
        def after(p, control, value):
            self.assertLess(self.lib.rky_test_grant(p), 0)
            self.assertEqual(self.consumption(), [0, 0, 0, 0])
        self.assertEqual(self.directory_stage(after=after)[0][0], 0)

    def test_consumption_unused_permission_is_not_an_execution_receipt(self):
        def after(p, control, value):
            self.assertEqual((value, self.consumption()), (0, [1, 0, 1, 0]))
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 0)
        self.assert_consumed(removed=False)

    def test_consumption_complete_8192_byte_request_is_not_truncated(self):
        original = self.request
        raw = original()
        raw += b' '*(8192-len(raw))
        self.request = lambda **kwargs: original(**kwargs) if kwargs else raw
        def after(p, control, value):
            self.assertEqual(value, 0)
            self.assertEqual(self.lib.rky_test_value(4), 8192)
            self.assertEqual(self.lib.rky_test_value(6), 8192)
            self.remove_input()
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertEqual(os.pread(self.retained()[6], 8193, 0), raw)
            self.executed.append(dict(method=self.id(), original_request_bytes=8192,
                retained_owner_bytes=self.lib.rky_test_value(5), extra_fixed_input_bytes=8192,
                complete_arm_resource_budget_proven=False))
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 0)
        self.assert_consumed()

    def test_consumption_early_unlink_is_not_inferred_permission(self):
        def before(p, control, value):
            self.remove_input()
        self.assertEqual(self.consumption_stage(before=before)[1], [-1])
        self.assertEqual(self.consumption(), [1, 0, 0, 1])
        self.assert_consumed(clean=False)

    def test_consumption_original_bytes_still_checked_after_unlink(self):
        def after(p, control, value):
            self.remove_input()
            os.pwrite(self.retained()[6], b'!', 0)
            self.assertLess(self.lib.rxrt_current(p), 0)
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)

    def test_consumption_original_gid_still_checked(self):
        def after(p, control, value):
            self.remove_input()
            os.fchown(self.retained()[6], 61000, 61001)
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(clean=False)

    def test_consumption_original_mode_still_checked(self):
        def after(p, control, value):
            self.remove_input()
            os.fchmod(self.retained()[6], 0o640)
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(clean=False)

    def test_consumption_hardlink_does_not_disguise_removal(self):
        def after(p, control, value):
            os.link(self.cache/'input.json', self.cache/'saved-input')
            self.remove_input()
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(clean=False, removed=False)

    def test_consumption_new_regular_input_is_drift_not_next_request(self):
        def after(p, control, value):
            self.remove_input()
            (self.cache/'input.json').write_bytes(self.request())
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(clean=False)
        self.assertNotEqual(os.fstat(self.retained()[6]).st_ino, (self.cache/'input.json').stat().st_ino)

    def test_consumption_new_symlink_rejected_without_following(self):
        def after(p, control, value):
            self.remove_input()
            (self.cache/'input.json').symlink_to('missing-target')
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(clean=False)
        self.assertTrue((self.cache/'input.json').is_symlink())

    def test_consumption_new_fifo_rejected_without_opening(self):
        def after(p, control, value):
            self.remove_input()
            os.mkfifo(self.cache/'input.json', 0o600)
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(clean=False)

    def test_consumption_foreign_input_temp_still_rejected(self):
        def after(p, control, value):
            self.remove_input()
            (self.cache/'input.new').write_bytes(b'foreign')
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed()
        self.assertEqual((self.cache/'input.new').read_bytes(), b'foreign')

    def test_consumption_source_revocation_after_grant_is_irreversible(self):
        def gate():
            if self.lib.rky_test_value(2) == 1:
                self.state('autostart', b'off')
            return True
        try:
            result, values = self.consumption_stage(gate=gate)
            self.assertEqual((result[0][0][0], values, self.consumption()), (1, [-1], [1, 0, 1, 1]))
            self.assert_consumed(removed=False)
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_consumption_deadline_not_reset_by_grant(self):
        def gate():
            if self.lib.rky_test_value(2) == 1:
                self.lib.rxb_fault(1, 10000)
            return True
        result, values = self.consumption_stage(gate=gate)
        self.assertEqual((result[0][0][0], values, self.consumption()), (1, [-1], [1, 0, 1, 1]))
        self.assert_consumed(removed=False)

    def test_consumption_reentry_during_original_checks_is_inert(self):
        active, attempts = [], []
        def before(p, control, value):
            active.append(p)
        def gate():
            if active:
                attempts.append(self.lib.rky_test_grant(active[0]))
            return True
        self.assertEqual(self.consumption_stage(before=before, gate=gate)[0][0][0][0], 0)
        self.assertTrue(attempts)
        self.assertTrue(all(value < 0 for value in attempts))
        self.assertEqual(self.consumption(), [1, 0, 1, 0])

    def test_consumption_forged_and_expired_view_is_inert(self):
        saved = []
        def before(p, control, value):
            saved.append(C.cast(p, C.c_void_p).value)
            forged = C.cast(C.c_void_p(1), self.lib.rky_test_grant.argtypes[0])
            self.assertLess(self.lib.rky_test_grant(forged), 0)
            self.assertEqual(self.consumption()[0], 0)
        self.assertEqual(self.consumption_stage(before=before)[0][0][0][0], 0)
        stale = C.cast(C.c_void_p(saved[0]), self.lib.rky_test_grant.argtypes[0])
        self.assertLess(self.lib.rky_test_grant(stale), 0)
        self.assertEqual(self.consumption(), [1, 0, 1, 0])

    def test_consumption_directory_owner_change_still_revokes_source(self):
        def after(p, control, value):
            self.remove_input()
            os.chown(self.cache, 61000, 61001)
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(clean=False)

    def test_consumption_cancel_ack_does_not_retire_consumed_input(self):
        def after(p, control, value):
            self.remove_input()
            self.assertEqual(self.lib.rkc_cancel(), 0)
        result, _ = self.consumption_stage(after=after)
        self.assertEqual((result[0][0][0], result[0][0][3]['stops']), (1, 1))
        self.assert_consumed()

    def test_consumption_root_job_still_requires_explicit_grant(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        def after(p, control, value):
            self.assertEqual(value, 0)
            self.remove_input()
            self.assertEqual(self.lib.rxrt_current(p), 0)
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 0)
        self.assert_consumed()

    def test_consumption_native_same_job_uid_reads_unlinked_original(self):
        for runner, server in zip(self.consumption_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertEqual(result.stdout.count('input_consumption_cycles=1'), 20)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode, actual_job_execution=False))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionInputConsumption(name) for name in
        loader.getTestCaseNames(ExtensionInputConsumption) if name.startswith('test_consumption_'))


if __name__ == '__main__':
    unittest.main()
