"""Same original capture -> durable v2 -> exact source adoption; inert jobs."""
import ctypes as C
import json
import os
import subprocess

import test_extension_intent_handoff_draft as prior

exchange = prior.prior.observation.retained.cancel.source.exchange


class ExtensionJobHandoff(prior.ExtensionIntentHandoff):
    prepare_file = 'prepare-extension-job-handoff.py'

    @classmethod
    def compile(cls, command):
        command = [str(exchange.DRAFT/'test-extension-job-handoff-io.c')
                   if p in (str(exchange.DRAFT/'test-recognition-extension-state-io.c'),
                            str(exchange.DRAFT/'test-extension-intent-handoff-io.c')) else p
                   for p in command]
        super().compile([*command[:1], '-DLX06_EXTENSION_JOB_HANDOFF_FIXTURE',
                         '-DLX06_EXTENSION_JOB_STORE_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkg_io_fault.argtypes = [C.c_int]
        cls.lib.rkg_test_value.argtypes = [C.c_int]
        cls.job_runners = []
        for name, flags in [('normal', []), ('sanitized', exchange.SANITIZE)]:
            runner = cls.work/('job-handoff-'+name)
            cls.compile([*cls.flags, *flags, '-DRKG_NATIVE', *cls.sources, '-o', str(runner)])
            cls.job_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rkg_fixture_discard()
        self.lib.rkg_io_fault(0)

    def tearDown(self):
        super().tearDown()
        self.lib.rkg_fixture_discard()

    def association(self):
        return [self.lib.rkg_test_value(i) for i in range(5)]

    def job_stage(self, *, mode='normal', fault=0, gate=None, observe=None):
        errors, seen = [], []
        receipt = exchange.prior.Receipt(*([77]*6))
        fd_count = len(os.listdir('/proc/self/fd'))
        binding, cache = self.binding.read_bytes(), (self.cache/'dynamic.json').read_bytes()
        self.assertEqual(self.lib.rkc_config(1), 0)
        self.assertEqual(self.lib.rkg_test_arm(), 0)
        with self.session_peer(mode) as control:
            @exchange.prior.Observe
            def observer(p, ctx):
                try:
                    seen.append(1)
                    self.assertEqual(self.association(), [2, 1, 0, 0, 1])
                    self.assertEqual(self.lib.rkh_test_loaded(), 1)
                    self.assertEqual(self.lib.rxrt_current(p), 0)
                    return 0 if observe is None else observe(p, control)
                except BaseException as error:
                    errors.append(error)
                    return -1

            def launch(v):
                self.lib.rkg_io_fault(fault)
                return self.lib.rxx_consume(v, observer, None, C.byref(receipt))

            result = self.launch_stage(observe=launch, gate=gate)
            stats = self.control(control, 'stats')
            syncs = self.lib.rkg_io_count()
        self.lib.rkg_io_fault(0)
        if errors:
            raise errors[0]
        self.assertEqual((self.lib.rkg_test_active(), self.lib.rkg_test_busy()), (0, 0))
        self.assertEqual(len(os.listdir('/proc/self/fd')), fd_count)
        self.assertEqual((self.binding.read_bytes(), (self.cache/'dynamic.json').read_bytes()), (binding, cache))
        self.clean()
        self.executed.append(dict(method=self.id(), stats=stats, state=self.association(),
            actual_intent_and_job_persistence=True, actual_job_execution=False,
            association_sync_calls=syncs))
        return result[0], receipt, seen, stats, syncs

    def stored_version(self):
        return json.loads(self.record.read_bytes())['lx06_extension_intent_v1'][8:12]

    def test_job_handoff_durable_same_capture_advances_loaded_owner(self):
        self.record.write_bytes(b' { "opaque" : "synthetic_\\u0061", "removed":"keep" } \n')
        self.record.chmod(0o600)
        self.session.load()
        old = self.record.read_bytes()
        rc, r, seen, stats, syncs = self.job_stage()
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], syncs), (0, 1, [1], 1, 2))
        self.assertEqual(self.stored_version(), '0002')
        self.assertTrue(self.record.read_bytes().startswith(old[:old.rindex(b'}')]))
        values = json.loads(self.record.read_bytes())
        self.assertEqual({k:v for k,v in values.items() if k != 'lx06_extension_intent_v1'}, json.loads(old))
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.assertLess(self.lib.rkg_test_arm(), 0)

    def test_job_handoff_file_fsync_refusal_retains_v1_and_same_job_pending(self):
        rc, r, seen, stats, syncs = self.job_stage(fault=1)
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['stops'], syncs), (1, 1, [], 1, 0, 1))
        self.assertEqual(self.stored_version(), '0001')
        self.assertEqual(self.association()[:2], [3, 1])
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.assertLess(self.lib.rkg_test_arm(), 0)

    def test_job_handoff_root_job_retains_original_zero_uid(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        rc, r, seen, stats, syncs = self.job_stage()
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], syncs), (0, 1, [1], 1, 2))
        self.assertEqual(self.stored_version(), '0002')
        self.assertEqual(self.outcome()[9], 0)

    def test_job_handoff_adopted_version_preserves_original_explicit_cancel(self):
        def observe(p, control):
            self.assertEqual(self.lib.rkc_cancel(), 0)
            return 0
        rc, r, seen, stats, syncs = self.job_stage(observe=observe)
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['stops'], syncs), (1, 1, [1], 1, 1, 2))
        self.assertEqual(self.stored_version(), '0002')
        self.assertEqual(self.outcome()[:4], [1, 1, 1, 1])

    def test_job_handoff_directory_fsync_unknown_keeps_v2_but_closes_business(self):
        rc, r, seen, stats, syncs = self.job_stage(fault=2)
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['stops'], syncs), (1, 1, [], 1, 0, 2))
        self.assertEqual(self.stored_version(), '0002')
        self.assertEqual(self.association()[:2], [4, 1])
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])

    def test_job_handoff_postcommit_foreign_record_cannot_be_adopted(self):
        rc, _, seen, stats, _ = self.job_stage(fault=3)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
        self.assertEqual(self.record.read_bytes(), b'{"model":"foreign"}')
        self.assertEqual(self.association()[:2], [4, 1])
        self.assertEqual(self.outcome()[:2], [1, 1])

    def test_job_handoff_postcommit_lock_change_cannot_be_adopted(self):
        try:
            rc, _, seen, stats, _ = self.job_stage(fault=4)
            self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
            self.assertEqual(self.association()[:2], [4, 1])
        finally:
            old = self.store/'.rkg-old-lock'
            if old.exists():
                (self.store/'.lock').unlink()
                old.rename(self.store/'.lock')

    def test_job_handoff_lost_reply_never_calls_association_or_discovers_job(self):
        rc, r, seen, stats, syncs = self.job_stage(mode='lost')
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['post'], syncs), (1, 0, [], 1, 0, 0))
        self.assertEqual(self.association(), [0, 0, 0, 0, 1])
        self.assertEqual(self.stored_version(), '0001')
        self.assertEqual(self.outcome()[:4], [1, 0, 0, 2])

    def test_job_handoff_fresh_status_cannot_replace_original_capture(self):
        rc, r, seen, stats, syncs = self.job_stage(mode='ticks-change')
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['stops'], syncs), (1, 1, [], 1, 0, 0))
        self.assertEqual(self.stored_version(), '0001')
        self.assertEqual(self.association()[:2], [3, 1])
        self.assertEqual(self.outcome()[7:9], [1234, 0x100000001])

    def test_job_handoff_guard_reentry_cannot_cancel_observe_rearm_or_reset_budget(self):
        calls = []
        def gate():
            if self.lib.rkg_test_busy():
                calls.append(1)
                self.assertEqual(self.lib.rkg_test_reentry(), 0)
                self.assertLess(self.lib.rkg_test_arm(), 0)
                self.assertLess(self.lib.rkc_cancel(), 0)
                self.assertLess(self.lib.rkn_observe(None), 0)
                self.assertLess(self.lib.rxb_begin(), 0)
            return True
        self.assertEqual(self.job_stage(gate=gate)[3]['starts'], 1)
        self.assertGreater(len(calls), 0)

    def test_job_handoff_revoked_before_commit_retains_original_v1(self):
        def gate():
            if self.lib.rkg_test_busy():
                self.state('autostart', b'off')
            return True
        try:
            rc, _, seen, stats, syncs = self.job_stage(gate=gate)
            self.assertEqual((rc, seen, stats['starts'], syncs), (1, [], 1, 0))
            self.assertEqual(self.stored_version(), '0001')
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_job_handoff_postcommit_revocation_keeps_v2_without_business(self):
        def gate():
            if self.lib.rkg_test_busy() and self.lib.rkg_io_count() == 2:
                self.state('autostart', b'off')
            return True
        try:
            rc, _, seen, stats, _ = self.job_stage(gate=gate)
            self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
            self.assertEqual(self.stored_version(), '0002')
            self.assertEqual(self.association()[:2], [4, 1])
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_job_handoff_postcommit_expiration_does_not_renew_deadline(self):
        def gate():
            if self.lib.rkg_test_busy() and self.lib.rkg_io_count() == 2:
                self.lib.rxb_fault(1, 10000)
            return True
        rc, _, seen, stats, _ = self.job_stage(gate=gate)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
        self.assertEqual(self.stored_version(), '0002')
        self.assertEqual(self.association()[:2], [4, 1])

    def test_job_handoff_postcommit_clock_failure_keeps_v2_without_business(self):
        def gate():
            if self.lib.rkg_test_busy() and self.lib.rkg_io_count() == 2:
                self.lib.rxb_fault(2, 1)
            return True
        rc, _, seen, stats, _ = self.job_stage(gate=gate)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
        self.assertEqual(self.stored_version(), '0002')
        self.assertEqual(self.association()[:2], [4, 1])

    def test_job_handoff_full_v1_record_cannot_exceed_8192_on_association(self):
        self.record.write_text('{"opaque":""}')
        self.record.chmod(0o600)
        self.session.load()
        self.assertEqual(self.job_stage()[0], 0)
        # v2 adds exactly 34 binary bytes / 68 hex characters over original v1.
        overhead_v1 = len(self.record.read_bytes()) - len(b'{"opaque":""}') - 68
        self.lib.rkc_fixture_discard()
        self.lib.rkd_fixture_discard()
        self.lib.rkg_fixture_discard()
        padding = 8192 - overhead_v1 - len(b'{"opaque":""}')
        self.assertGreater(padding, 0)
        self.record.write_text('{"opaque":"'+'x'*padding+'"}')
        self.session.load()
        rc, r, seen, stats, syncs = self.job_stage()
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], syncs), (1, 1, [], 1, 0))
        self.assertEqual(len(self.record.read_bytes()), 8192)
        self.assertEqual(self.stored_version(), '0001')
        self.assertEqual(self.association()[:2], [3, 1])
        self.assertEqual(self.outcome()[:2], [1, 1])

    def test_job_handoff_postcommit_keeper_change_retains_old_responsibility(self):
        def gate():
            if self.lib.rkg_test_busy() and self.lib.rkg_io_count() == 2:
                self.lib.rks_fault(6)
            return True
        rc, _, seen, stats, _ = self.job_stage(gate=gate)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 1))
        self.assertEqual(self.association()[:2], [4, 1])
        self.assertEqual(self.outcome()[:2], [1, 1])

    def test_job_handoff_durable_record_cannot_be_replayed_by_a_new_call(self):
        self.assertEqual(self.job_stage()[3]['starts'], 1)
        old = self.record.read_bytes()
        self.lib.rkc_fixture_discard()
        self.lib.rkd_fixture_discard()
        self.lib.rkg_fixture_discard()
        self.session.load()
        rc, _, seen, stats, syncs = self.job_stage()
        self.assertEqual((rc, seen, stats['starts'], syncs), (1, [], 0, 0))
        self.assertEqual(self.record.read_bytes(), old)

    def test_job_handoff_unknown_record_cannot_be_replayed_after_reload(self):
        self.assertEqual(self.job_stage(fault=2)[0], 1)
        old = self.record.read_bytes()
        self.lib.rkc_fixture_discard()
        self.lib.rkd_fixture_discard()
        self.lib.rkg_fixture_discard()
        self.session.load()
        rc, _, seen, stats, syncs = self.job_stage()
        self.assertEqual((rc, seen, stats['starts'], syncs), (1, [], 0, 0))
        self.assertEqual(self.record.read_bytes(), old)

    def test_job_handoff_complete_native_chain_normal_and_sanitized(self):
        for runner, server in zip(self.job_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()), ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',
                    UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertIn('durable_job_full_phase=1 commits=20 both_locks=1 inert_jobs=1', result.stdout)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode,
                    actual_intent_and_job_persistence=True, actual_job_execution=False))


if __name__ == '__main__':
    import unittest
    unittest.main()
