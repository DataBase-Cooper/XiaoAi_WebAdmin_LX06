"""Irreversible input-only transition; directory/state stay root private."""
import ctypes as C
import os
import subprocess
import unittest

import test_extension_resource_retention_draft as prior


class ExtensionForwardInput(prior.ExtensionResourceRetention):
    prepare_file = 'prepare-extension-forward-input.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_FORWARD_INPUT_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rku_test_publish.argtypes = cls.lib.rxrt_current.argtypes
        cls.lib.rku_test_fault.argtypes = [C.c_int]
        cls.lib.rku_test_value.argtypes = [C.c_int]
        cls.lib.rku_test_trace.argtypes = [C.c_int]
        cls.forward_runners = []
        for suffix, flags in [('normal', []), ('sanitized', prior.exchange.SANITIZE)]:
            runner = cls.work/('forward-input-'+suffix)
            cls.compile([*cls.flags, *flags, '-DRKP_NATIVE', '-DRKU_NATIVE', *cls.sources, '-o', str(runner)])
            cls.forward_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rku_test_fault(0)

    def tearDown(self):
        (self.cache/'input.json').unlink(missing_ok=True)
        super().tearDown()

    def publication(self):
        return [self.lib.rku_test_value(i) for i in range(8)]

    def trace(self):
        return [self.lib.rku_test_trace(i) for i in range(self.publication()[7])]

    def forward_stage(self, *, fault=0, before=None, after=None, gate=None, mode='normal', **kwargs):
        values = []
        self.lib.rku_test_fault(fault)

        def observe(p, control):
            if before:
                before(p, control)
            result = self.lib.rku_test_publish(p)
            values.append(result)
            if after:
                after(p, control, result)
            return result

        result = self.retention_stage(mode=mode, gate=gate, observe=observe, **kwargs)
        self.executed.append(dict(method=self.id(), forward_results=values,
            publication=self.publication(), syscall_trace=self.trace(), actual_job_execution=False))
        return result, values

    def assert_layout(self, name, uid=61000, *, clean=True):
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertEqual(self.lib.rkp_test_audit(), 0 if clean else -1)
        self.assertEqual((self.cache/name).read_bytes(), self.request())
        self.assertEqual((self.cache/name).stat().st_uid, uid)
        self.assertEqual((self.cache/name).stat().st_gid, uid)
        self.assertEqual((self.cache/name).stat().st_mode & 0o7777, 0o600)
        self.assertEqual(os.fstat(self.retained()[6]).st_ino, (self.cache/name).stat().st_ino)
        self.assertEqual((self.cache/'state.json').read_bytes(), prior.state.EXPECTED)
        self.assertEqual((self.cache/'state.json').stat().st_uid, 0)
        self.assertEqual((self.cache.stat().st_uid, self.cache.stat().st_mode & 0o7777), (0, 0o700))

    def test_forward_same_job_original_bytes_no_inverse_after_complete_unwind(self):
        def after(p, control, result):
            self.assertEqual(result, 0)
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertEqual(self.lib.rkh_test_loaded(), 1)
            self.assertLess(self.lib.rku_test_publish(p), 0)
            self.assertEqual(self.lib.rxrt_current(p), 0)
        result, values = self.forward_stage(after=after)
        self.assertEqual((result[0], values), (0, [0]))
        self.assertEqual(self.publication(), [1, 0, 1, 1, 1, 0, 0, 4])
        self.assertEqual(self.trace(), [1, 2, 3, 4])
        self.assert_layout('input.json')
        self.assertFalse((self.cache/'input.new').exists())
        self.assertEqual(self.stored_version(), '0002')

    def test_forward_root_job_still_requires_real_chown_and_both_syncs(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        self.assertEqual(self.forward_stage()[0][0], 0)
        self.assert_layout('input.json', uid=0)
        self.assertEqual(self.trace(), [1, 2, 3, 4])

    def test_forward_chown_refusal_keeps_original_input_and_responsibility(self):
        self.assertEqual(self.forward_stage(fault=1)[0][0], 1)
        self.assert_layout('input.new', uid=0)
        self.assertEqual(self.publication(), [1, 0, 0, 0, 0, 1, 1, 1])

    def test_forward_lost_chown_reply_records_exact_change_without_rename_or_retry(self):
        self.assertEqual(self.forward_stage(fault=2)[0][0], 1)
        self.assert_layout('input.new')
        self.assertEqual(self.trace(), [1])
        self.assertEqual(self.publication()[4:7], [0, 1, 1])

    def test_forward_file_sync_failure_does_not_restore_uid(self):
        self.assertEqual(self.forward_stage(fault=3)[0][0], 1)
        self.assert_layout('input.new')
        self.assertEqual(self.trace(), [1, 2])
        self.assertEqual(self.publication()[4:7], [0, 1, 1])

    def test_forward_rename_refusal_keeps_changed_uid_without_deleting_input(self):
        self.assertEqual(self.forward_stage(fault=4)[0][0], 1)
        self.assert_layout('input.new')
        self.assertEqual(self.trace(), [1, 2, 3])
        self.assertFalse((self.cache/'input.json').exists())

    def test_forward_lost_rename_reply_keeps_proven_landing_without_claiming_durable(self):
        self.assertEqual(self.forward_stage(fault=5)[0][0], 1)
        self.assert_layout('input.json')
        self.assertEqual(self.publication(), [1, 0, 1, 1, 0, 1, 1, 3])
        self.assertFalse((self.cache/'input.new').exists())

    def test_forward_directory_sync_unknown_never_rolls_back_landing(self):
        self.assertEqual(self.forward_stage(fault=6)[0][0], 1)
        self.assert_layout('input.json')
        self.assertEqual(self.publication(), [1, 0, 1, 1, 0, 1, 1, 4])

    def test_forward_foreign_landing_is_not_adopted_deleted_or_reowned(self):
        self.assertEqual(self.forward_stage(fault=7)[0][0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual((self.cache/'input.json').read_bytes(), b'foreign')
        self.assertEqual((self.cache/'input.json').stat().st_uid, 0)
        self.assertEqual((self.cache/'saved-input').read_bytes(), self.request())
        self.assertEqual(os.fstat(self.retained()[6]).st_ino, (self.cache/'saved-input').stat().st_ino)
        self.assertEqual(self.publication()[4:7], [0, 1, 1])

    def test_forward_inplace_content_change_during_chown_is_drift_without_adoption(self):
        self.assertEqual(self.forward_stage(fault=8)[0][0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual((self.cache/'input.new').read_bytes(), b'!'+self.request()[1:])
        self.assertEqual(self.trace(), [1])

    def test_forward_preexisting_destination_is_preserved_zero_forward_syscalls(self):
        def before(p, control):
            target = self.cache/'input.json'
            target.write_bytes(b'foreign')
            target.chmod(0o600)
        self.assertEqual(self.forward_stage(before=before)[0][0], 1)
        self.assertEqual((self.cache/'input.json').read_bytes(), b'foreign')
        self.assert_layout('input.new', uid=0)
        self.assertEqual(self.trace(), [])

    def test_forward_source_revoked_after_chown_stops_before_sync_without_inverse(self):
        def gate():
            if self.lib.rku_test_value(1) == 1 and self.lib.rku_test_value(7) == 1:
                self.state('autostart', b'off')
            return True
        try:
            self.assertEqual(self.forward_stage(gate=gate)[0][0], 1)
            self.assert_layout('input.new')
            self.assertEqual(self.trace(), [1])
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_forward_original_deadline_expired_after_rename_does_not_gain_new_budget(self):
        def gate():
            if self.lib.rku_test_value(1) == 1 and self.lib.rku_test_value(7) == 3:
                self.lib.rxb_fault(1, 10000)
            return True
        self.assertEqual(self.forward_stage(gate=gate)[0][0], 1)
        self.assert_layout('input.json')
        self.assertEqual(self.trace(), [1, 2, 3])
        self.assertEqual(self.publication()[4], 0)

    def test_forward_source_loss_after_directory_sync_keeps_landing_without_business_success(self):
        def gate():
            if self.lib.rku_test_value(1) == 1 and self.lib.rku_test_value(7) == 4:
                self.state('autostart', b'off')
            return True
        try:
            self.assertEqual(self.forward_stage(gate=gate)[0][0], 1)
            self.assert_layout('input.json')
            self.assertEqual(self.trace(), [1, 2, 3, 4])
            self.assertEqual(self.publication()[4:7], [0, 0, 1])
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_forward_cancel_ack_after_publication_does_not_unpublish_or_retire(self):
        def after(p, control, result):
            self.assertEqual(result, 0)
            self.assertEqual(self.lib.rkc_cancel(), 0)
        result, _ = self.forward_stage(after=after)
        self.assertEqual((result[0], result[3]['stops']), (1, 1))
        self.assert_layout('input.json')
        self.assertEqual(self.publication()[4:7], [1, 0, 0])
        self.assertEqual(self.stored_version(), '0002')

    def test_forward_runner_like_state_replacement_is_not_adopted_by_input_transition(self):
        def after(p, control, result):
            target = self.cache/'state.json'
            target.rename(self.cache/'saved-state')
            target.write_bytes(b'runner-like-state')
            target.chmod(0o600)
        self.assertEqual(self.forward_stage(after=after)[0][0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual((self.cache/'state.json').read_bytes(), b'runner-like-state')
        self.assertEqual((self.cache/'saved-state').read_bytes(), prior.state.EXPECTED)
        self.assertEqual((self.cache/'input.json').read_bytes(), self.request())

    def test_forward_lost_start_or_association_uncertainty_never_reaches_publication(self):
        for mode, fault in [('lost', 0), ('normal', 2)]:
            with self.subTest(mode=mode):
                if mode == 'normal':
                    self.lib.rkc_fixture_discard()
                    self.lib.rkd_fixture_discard()
                    self.lib.rkg_fixture_discard()
                    self.lib.rkp_fixture_discard()
                    for name in ('input.new', 'state.json'):
                        (self.cache/name).unlink()
                    self.record.write_bytes(b'{}')
                    self.session.load()
                result, values = self.forward_stage(mode=mode, job_fault=fault)
                self.assertEqual((result[0], values, self.publication()[0]), (1, [], 0))
                self.assertEqual(self.trace(), [])

    def test_forward_same_view_reentry_is_closed_during_original_gate(self):
        actual = []
        reentries = []
        def before(p, control):
            actual.append(p)
        def gate():
            if actual and self.lib.rku_test_value(1) == 1:
                reentries.append(self.lib.rku_test_publish(actual[0]))
                self.assertLess(self.lib.rxrt_current(actual[0]), 0)
            return True
        self.assertEqual(self.forward_stage(before=before, gate=gate)[0][0], 0)
        self.assertTrue(reentries)
        self.assertTrue(all(v < 0 for v in reentries))
        self.assert_layout('input.json')

    def test_forward_stale_or_forged_view_rejected_without_dereference(self):
        actual = []
        def before(p, control):
            actual.append(C.cast(p, C.c_void_p).value)
            forged = C.cast(C.c_void_p(1), self.lib.rku_test_publish.argtypes[0])
            self.assertLess(self.lib.rku_test_publish(forged), 0)
            self.assertEqual(self.publication()[0], 0)
        self.assertEqual(self.forward_stage(before=before)[0][0], 0)
        stale = C.cast(C.c_void_p(actual[0]), self.lib.rku_test_publish.argtypes[0])
        self.assertLess(self.lib.rku_test_publish(stale), 0)
        self.assertEqual(self.trace(), [1, 2, 3, 4])

    def test_forward_native_complete_chain_normal_and_sanitized(self):
        for runner, server in zip(self.forward_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertIn('forward_input_cycles=20 inverse_operations=0 directory_root_private=1 inert_jobs=1', result.stdout)
                self.executed.append(dict(method=self.id(), runner=runner.name,
                    stdout=result.stdout, stderr=result.stderr, exit_code=result.returncode,
                    input_publication=True, actual_job_execution=False))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionForwardInput(name) for name in
        loader.getTestCaseNames(ExtensionForwardInput) if name.startswith('test_forward_'))


if __name__ == '__main__':
    unittest.main()
