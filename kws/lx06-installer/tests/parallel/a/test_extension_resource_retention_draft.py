"""Possible START retains original resources after the entire owner unwinds."""
import ctypes as C
import fcntl
import os
import subprocess
import unittest

import test_extension_job_handoff_draft as prior
import test_recognition_extension_state_draft as state

exchange = prior.exchange


class ExtensionResourceRetention(prior.ExtensionJobHandoff):
    prepare_file = 'prepare-extension-resource-retention.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_RESOURCE_RETENTION_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkp_test_arm.argtypes = [C.c_int]
        cls.lib.rkp_test_value.argtypes = [C.c_int]
        cls.lib.rkp_test_identity.argtypes = [C.c_int]
        cls.lib.rkp_test_identity.restype = C.c_int64
        cls.retention_runners = []
        for suffix, flags in [('normal', []), ('sanitized', exchange.SANITIZE)]:
            runner = cls.work/('resource-retention-'+suffix)
            cls.compile([*cls.flags, *flags, '-DRKP_NATIVE', *cls.sources, '-o', str(runner)])
            cls.retention_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rkp_fixture_discard()

    def tearDown(self):
        # session_peer has already destroyed the inert peer. Disposal closes
        # duplicated FDs ONLY; the test owns explicit synthetic-file removal.
        self.lib.rkp_fixture_discard()
        for name in ('input.new', 'state.json', 'saved-state', 'saved-input', 'state-link'):
            (self.cache/name).unlink(missing_ok=True)
        super().tearDown()

    def retained(self):
        return [self.lib.rkp_test_value(i) for i in range(9)]

    def resource_stage(self, *, observe=None, **kwargs):
        # Same original input/state consumers; expected FD delta is now the
        # three explicitly owned duplicates, not a relaxed zero-leak check.
        errors, seen = [], []
        outer, inner = state.Receipt(*([77]*7)), state.Receipt(*([77]*7))
        before = len(os.listdir('/proc/self/fd'))

        @state.Observe
        def state_observer(p, ctx):
            try:
                self.assertEqual(self.lib.rxst_current(p), 0)
                seen.append(1)
                return observe(p)
            except BaseException as error:
                errors.append(error)
                return -1

        @state.prior.Observe
        def input_observer(p, ctx):
            return self.lib.rxst_consume(p, state_observer, None, C.byref(inner))

        def consume(p):
            return self.lib.rxit_consume(p, input_observer, None, C.byref(outer))

        rc, joint, _ = self.handoff(consume=consume, **kwargs)
        if errors:
            raise errors[0]
        self.assertEqual(len(os.listdir('/proc/self/fd')), before+3*self.retained()[0])
        self.assertEqual((self.lib.rxst_active(), self.lib.rxit_active()), (0, 0))
        self.assertEqual((outer.cleanup_failed, inner.cleanup_failed), (0, 0))
        return rc, joint, outer, inner, seen

    def retention_stage(self, *, mode='normal', fault=0, job_fault=0, intent_fault=0,
                        gate=None, observe=None, after=None):
        errors, seen = [], []
        receipt = exchange.prior.Receipt(*([77]*6))
        before = len(os.listdir('/proc/self/fd'))
        unchanged = self.binding.read_bytes(), (self.cache/'dynamic.json').read_bytes()
        self.assertEqual(self.lib.rkc_config(1), 0)
        self.assertEqual(self.lib.rkg_test_arm(), 0)
        self.assertEqual(self.lib.rkp_test_arm(fault), 0)
        with self.session_peer(mode) as control:
            @exchange.prior.Observe
            def observer(p, ctx):
                try:
                    seen.append(1)
                    self.assertEqual(self.lib.rxrt_current(p), 0)
                    self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 0, 0])
                    self.assertLess(self.lib.rkp_test_arm(0), 0)
                    return 0 if observe is None else observe(p, control)
                except BaseException as error:
                    errors.append(error)
                    return -1

            def launch(v):
                self.lib.rkg_io_fault(job_fault)
                self.lib.rkh_io_fault(intent_fault)
                return self.lib.rxx_consume(v, observer, None, C.byref(receipt))

            result = self.launch_stage(observe=launch, gate=gate)
            stats = self.control(control, 'stats')
            if after:
                after(control)
        self.lib.rkg_io_fault(0)
        self.lib.rkh_io_fault(0)
        if errors:
            raise errors[0]
        self.assertEqual(len(os.listdir('/proc/self/fd')), before+3*self.retained()[0])
        self.assertEqual((self.binding.read_bytes(), (self.cache/'dynamic.json').read_bytes()), unchanged)
        self.assertEqual((self.lib.rxrt_active(), self.lib.rkg_test_active()), (0, 0))
        self.assert_free()
        self.executed.append(dict(method=self.id(), stats=stats, retention=self.retained()[:6],
            actual_file_retention=True, actual_job_execution=False))
        return result[0], receipt, seen, stats

    def assert_retained_files(self, *, captured=1):
        self.assertEqual(self.retained()[:6], [1, 1, 3, captured, 1, 1])
        self.assertEqual(self.lib.rkp_test_audit(), 0)
        self.assertEqual((self.cache/'input.new').read_bytes(), self.request())
        self.assertEqual((self.cache/'state.json').read_bytes(), state.EXPECTED)
        self.assertFalse((self.cache/'input.json').exists())
        for fd, name in zip(self.retained()[6:8], ('input.new', 'state.json')):
            self.assertEqual(os.fstat(fd).st_ino, (self.cache/name).stat().st_ino)
            self.assertTrue(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
        self.assertTrue(fcntl.fcntl(self.retained()[8], fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
        self.assertLess(self.lib.rkp_test_arm(0), 0)

    def test_retention_success_outlives_original_owners_without_retiring_job(self):
        rc, r, seen, stats = self.retention_stage()
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['stops']), (0, 1, [1], 1, 0))
        self.assert_retained_files()
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.assertEqual([self.lib.rkp_test_identity(i) for i in (3, 4, 5)], [1234, 0x100000001, 61000])

    def test_retention_lost_reply_keeps_files_without_discovering_job(self):
        rc, r, seen, stats = self.retention_stage(mode='lost')
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['post']), (1, 0, [], 1, 0))
        self.assert_retained_files(captured=0)
        self.assertEqual(self.outcome()[:4], [1, 0, 0, 2])
        self.assertEqual(self.stored_version(), '0001')

    def test_retention_start_refused_by_peer_still_keeps_conservative_responsibility(self):
        rc, r, seen, stats = self.retention_stage(mode='busy-at-start')
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['post']), (1, 0, [], 1, 0))
        self.assert_retained_files(captured=0)
        self.assertEqual(self.stored_version(), '0001')

    def test_retention_association_refused_keeps_files_and_captured_job(self):
        rc, _, seen, stats = self.retention_stage(job_fault=1)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
        self.assert_retained_files()
        self.assertEqual(self.stored_version(), '0001')

    def test_retention_association_uncertain_keeps_files_and_v2(self):
        rc, _, seen, stats = self.retention_stage(job_fault=2)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
        self.assert_retained_files()
        self.assertEqual(self.stored_version(), '0002')

    def test_retention_rejected_intent_never_transfers_file_responsibility(self):
        rc, _, seen, stats = self.retention_stage(intent_fault=1)
        self.assertEqual((rc, seen, stats['starts'], self.retained()[0]), (1, [], 0, 0))
        self.clean()

    def test_retention_uncertain_intent_never_submits_or_keeps_private_files(self):
        rc, _, seen, stats = self.retention_stage(intent_fault=2)
        self.assertEqual((rc, seen, stats['starts'], self.retained()[0]), (1, [], 0, 0))
        self.clean()

    def test_retention_duplicate_or_allocation_failure_is_before_start(self):
        for fault in range(1, 5):
            with self.subTest(fault=fault):
                # Only synthetic fixture/peer reset; each attempt has a fresh
                # record. Runtime has no reset or retry entry.
                if fault != 1:
                    self.lib.rkc_fixture_discard()
                    self.lib.rkd_fixture_discard()
                    self.lib.rkg_fixture_discard()
                    self.lib.rkp_fixture_discard()
                    self.record.write_bytes(b'{}')
                    self.session.load()
                rc, _, seen, stats = self.retention_stage(fault=fault)
                self.assertEqual((rc, seen, stats['starts'], self.retained()[0]), (1, [], 0, 0))
                self.clean()

    def test_retention_explicit_cancel_ack_does_not_remove_or_retire_files(self):
        def observe(p, control):
            self.assertEqual(self.lib.rkc_cancel(), 0)
            return 0
        rc, _, _, stats = self.retention_stage(observe=observe)
        self.assertEqual((rc, stats['starts'], stats['stops']), (1, 1, 1))
        self.assert_retained_files()
        self.assertEqual(self.outcome()[:4], [1, 1, 1, 1])

    def test_retention_lost_cancel_reply_keeps_original_tuple_and_files(self):
        def observe(p, control):
            self.assertLess(self.lib.rkc_cancel(), 0)
            return 0
        rc, _, _, stats = self.retention_stage(mode='stop-lost', observe=observe)
        self.assertEqual((rc, stats['starts'], stats['stops']), (1, 1, 1))
        self.assert_retained_files()
        self.assertEqual(self.outcome()[:4], [1, 1, 1, 2])

    def test_retention_source_revocation_keeps_files_after_business_closes(self):
        def observe(p, control):
            self.state('autostart', b'off')
            self.assertLess(self.lib.rxrt_current(p), 0)
            return 0
        try:
            self.assertEqual(self.retention_stage(observe=observe)[0], 1)
            self.assert_retained_files()
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_retention_replaced_file_is_not_adopted_or_deleted_on_unwind(self):
        old = []
        def observe(p, control):
            target = self.cache/'state.json'
            old.append(target.stat().st_ino)
            target.rename(self.cache/'saved-state')
            target.write_bytes(b'foreign-state')
            target.chmod(0o600)
            return 0
        rc, _, _, _ = self.retention_stage(observe=observe)
        self.assertEqual(rc, 1)
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual((self.cache/'state.json').read_bytes(), b'foreign-state')
        self.assertEqual(os.fstat(self.retained()[7]).st_ino, old[0])
        self.assertEqual((self.cache/'saved-state').read_bytes(), state.EXPECTED)

    def test_retention_inplace_state_change_is_drift_and_preserves_responsibility(self):
        def observe(p, control):
            (self.cache/'state.json').write_bytes(b'runner-like-output')
            return 0
        self.assertEqual(self.retention_stage(observe=observe)[0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertEqual((self.cache/'state.json').read_bytes(), b'runner-like-output')

    def test_retention_input_replacement_does_not_erase_original_or_foreign_inode(self):
        old = []
        def observe(p, control):
            target = self.cache/'input.new'
            old.append(target.stat().st_ino)
            target.rename(self.cache/'saved-input')
            target.write_bytes(b'foreign-input')
            target.chmod(0o600)
            return 0
        self.assertEqual(self.retention_stage(observe=observe)[0], 1)
        self.assertLess(self.lib.rkp_test_audit(), 0)
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertEqual((self.cache/'input.new').read_bytes(), b'foreign-input')
        self.assertEqual((self.cache/'saved-input').read_bytes(), self.request())
        self.assertEqual(os.fstat(self.retained()[6]).st_ino, old[0])

    def test_retention_postcommit_deadline_failure_does_not_release_files(self):
        deadlines = []
        def gate():
            if self.lib.rkg_test_busy() and self.lib.rkg_io_count() == 2:
                deadlines.append(self.lib.rxb_value(5))
                self.lib.rxb_fault(1, 10000)
            return True
        rc, _, seen, stats = self.retention_stage(gate=gate)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
        self.assert_retained_files()
        self.assertTrue(deadlines)
        self.assertEqual(self.lib.rkp_test_identity(0), deadlines[0])
        self.assertEqual(self.lib.rxb_value(5), 0)  # Original budget owner ended.

    def test_retention_root_job_keeps_zero_uid(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        self.assertEqual(self.retention_stage()[0], 0)
        self.assert_retained_files()
        self.assertEqual(self.lib.rkp_test_identity(5), 0)

    def test_retention_explicit_fixture_disposal_only_closes_fds_and_keeps_files(self):
        self.retention_stage()
        self.assert_retained_files()
        before = {p.name: p.read_bytes() for p in self.cache.iterdir()}
        fds = self.retained()[6:9]
        count = len(os.listdir('/proc/self/fd'))
        self.lib.rkp_fixture_discard()
        self.assertEqual(len(os.listdir('/proc/self/fd')), count-3)
        for fd in fds:
            with self.assertRaises(OSError):
                os.fstat(fd)
        self.assertEqual({p.name: p.read_bytes() for p in self.cache.iterdir()}, before)

    def test_retention_native_complete_chain_normal_and_sanitized(self):
        for runner, server in zip(self.retention_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertIn('durable_job_full_phase=1 commits=20 both_locks=1 inert_jobs=1', result.stdout)
                self.assertIn('retained_owner_cycles=20 duplicated_fds=3 inert_jobs=1', result.stdout)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode,
                    retention_enabled=True, actual_job_execution=False))


def load_tests(loader, tests, pattern):
    # Parent regressions run in their own unchanged suite, not duplicated here.
    return unittest.TestSuite(ExtensionResourceRetention(name) for name in
        loader.getTestCaseNames(ExtensionResourceRetention) if name.startswith('test_retention_'))


if __name__ == '__main__':
    unittest.main()
