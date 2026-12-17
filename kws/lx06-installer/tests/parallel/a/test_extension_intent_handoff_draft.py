"""Real settings intent writer in the same offline phase; inert keeper jobs."""
import ctypes as C
import json
import os
import subprocess

import test_extension_intent_draft as prior


class ExtensionIntentHandoff(prior.ExtensionIntent):
    prepare_file = 'prepare-extension-intent-handoff.py'

    @classmethod
    def compile(cls, command):
        draft = prior.observation.retained.cancel.source.exchange.DRAFT
        command = [str(draft/'test-extension-intent-handoff-io.c')
                   if p == str(draft/'test-recognition-extension-state-io.c') else p for p in command]
        super().compile([*command[:1], '-DLX06_EXTENSION_INTENT_HANDOFF_FIXTURE',
                         '-DLX06_EXTENSION_INTENT_STORE_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkh_io_fault.argtypes = [C.c_int]
        cls.handoff_runners = []
        for name, flags in [('normal', []), ('sanitized', prior.observation.retained.cancel.source.exchange.SANITIZE)]:
            runner = cls.work/('intent-handoff-'+name)
            cls.compile([*cls.flags, *flags, '-DRKH_NATIVE', *cls.sources, '-o', str(runner)])
            cls.handoff_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rkh_io_fault(0)

    def persist_stage(self, *, mode='normal', fault=0, before=None, observe=None, gate=None):
        errors, seen = [], []
        exchange = prior.observation.retained.cancel.source.exchange
        receipt = exchange.prior.Receipt(*([77]*6))
        fd_count = len(os.listdir('/proc/self/fd'))
        binding, cache = self.binding.read_bytes(), (self.cache/'dynamic.json').read_bytes()
        self.assertEqual(self.lib.rkc_config(1), 0)
        self.assertEqual(self.lib.rkh_test_arm(), 0)
        with self.session_peer(mode) as control:
            @exchange.prior.Observe
            def observer(p, ctx):
                try:
                    seen.append(1)
                    self.assertEqual(self.lib.rkh_test_loaded(), 1)
                    self.assertEqual(self.lib.rxrt_current(p), 0)
                    return 0 if observe is None else observe(p, control)
                except BaseException as error:
                    errors.append(error)
                    return -1

            def launch(v):
                if before:
                    before()
                self.lib.rkh_io_fault(fault)
                return self.lib.rxx_consume(v, observer, None, C.byref(receipt))

            result = self.launch_stage(observe=launch, gate=gate)
            stats = self.control(control, 'stats')
            syncs = self.lib.rkh_io_count()
        self.lib.rkh_io_fault(0)
        if errors:
            raise errors[0]
        self.assertEqual(self.lib.rkh_test_active(), 0)
        self.assertEqual(len(os.listdir('/proc/self/fd')), fd_count)
        self.assertEqual((self.binding.read_bytes(), (self.cache/'dynamic.json').read_bytes()), (binding, cache))
        self.clean()
        self.executed.append(dict(method=self.id(), stats=stats, actual_settings_persistence=True,
            actual_job_execution=False, state=self.intent(), settings_sync_calls=syncs))
        return result[0], receipt, seen, stats, syncs

    def test_handoff_durable_candidate_advances_exact_loaded_owner_before_start(self):
        self.record.write_bytes(b' { "opaque" : "synthetic_\\u0061", "removed":"keep" } \n')
        self.record.chmod(0o600)
        self.session.load()
        old = self.record.read_bytes()
        rc, r, seen, stats, syncs = self.persist_stage()
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], syncs), (0, 1, [1], 1, 2))
        after = json.loads(self.record.read_bytes())
        self.assertTrue(self.record.read_bytes().startswith(old[:old.rindex(b'}')]))
        self.assertEqual({k:v for k,v in after.items() if k != 'lx06_extension_intent_v1'}, json.loads(old))
        self.assertTrue(after['lx06_extension_intent_v1'].startswith('4c5845490001'))
        self.assertEqual(self.intent(), [2, 1, 0, 0, 1])
        self.assertEqual(self.outcome()[:2], [1, 1])
        self.assertLess(self.lib.rkh_test_arm(), 0)

    def test_handoff_file_fsync_failure_keeps_exact_old_record_and_zero_start(self):
        old = self.visible()
        rc, r, seen, stats, syncs = self.persist_stage(fault=1)
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], syncs), (1, 0, [], 0, 1))
        self.assertEqual(self.visible(), old)
        self.assertEqual(self.intent()[0], 3)
        self.assertEqual(self.outcome()[:2], [1, 0])

    def test_handoff_directory_fsync_uncertain_never_adopts_or_starts(self):
        rc, r, seen, stats, syncs = self.persist_stage(fault=2)
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], syncs), (1, 0, [], 0, 2))
        self.assertIn('lx06_extension_intent_v1', json.loads(self.record.read_bytes()))
        self.assertEqual(self.intent()[0], 4)
        self.assertEqual(self.outcome()[:2], [1, 0])

    def test_handoff_postcommit_foreign_record_is_not_adopted(self):
        rc, r, seen, stats, _ = self.persist_stage(fault=3)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 0))
        self.assertEqual(self.record.read_bytes(), b'{"model":"foreign"}')
        self.assertEqual(self.intent()[0], 4)

    def test_handoff_postcommit_lock_replacement_is_not_adopted(self):
        try:
            rc, r, seen, stats, _ = self.persist_stage(fault=4)
            self.assertEqual((rc, seen, stats['starts']), (1, [], 0))
            self.assertEqual(self.intent()[0], 4)
        finally:
            lock = self.store/'.lock'
            old = self.store/'.rkh-old-lock'
            if old.exists():
                lock.unlink()
                old.rename(lock)

    def test_handoff_existing_intent_even_same_bytes_is_not_replayed(self):
        self.assertEqual(self.persist_stage()[3]['starts'], 1)
        old = self.record.read_bytes()
        # Only destroy/reset the inert peer fixture; persistent bytes survive.
        self.lib.rkc_fixture_discard()
        self.lib.rkd_fixture_discard()
        self.session.load()
        rc, _, seen, stats, syncs = self.persist_stage()
        self.assertEqual((rc, seen, stats['starts'], syncs), (1, [], 0, 0))
        self.assertEqual(self.record.read_bytes(), old)

    def test_handoff_lost_start_receipt_preserves_disk_intent_without_status_adoption(self):
        rc, r, seen, stats, _ = self.persist_stage(mode='lost')
        self.assertEqual((rc, r.start_valid, seen, stats['starts'], stats['post'], stats['stops']),
                         (1, 0, [], 1, 0, 0))
        self.assertEqual(self.intent()[0], 2)
        self.assertEqual(self.outcome()[:2], [1, 0])
        self.assertIn('lx06_extension_intent_v1', json.loads(self.record.read_bytes()))

    def test_handoff_original_guard_rejects_revoked_source_before_commit(self):
        old = self.visible()
        def gate():
            if self.lib.rkh_test_busy():
                self.state('autostart', b'off')
            return True
        try:
            rc, _, seen, stats, syncs = self.persist_stage(gate=gate)
            self.assertEqual((rc, seen, stats['starts'], syncs), (1, [], 0, 0))
            self.assertEqual(self.visible(), old)
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_handoff_guard_callback_cannot_reenter_reset_or_start_a_second_owner(self):
        calls = []
        def gate():
            if self.lib.rkh_test_busy():
                calls.append(1)
                self.assertLess(self.lib.rkh_test_arm(), 0)
                self.assertLess(self.lib.rkc_cancel(), 0)
                self.assertLess(self.lib.rkn_observe(None), 0)
                self.assertLess(self.lib.rxb_begin(), 0)
            return True
        self.assertEqual(self.persist_stage(gate=gate)[3]['starts'], 1)
        self.assertGreater(len(calls), 0)

    def test_handoff_postcommit_guard_expiration_has_no_new_budget_or_start(self):
        def gate():
            if self.lib.rkh_test_busy() and self.lib.rkh_io_count() == 2:
                self.lib.rxb_fault(1, 10000)
            return True
        rc, _, seen, stats, _ = self.persist_stage(gate=gate)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 0))
        self.assertIn('lx06_extension_intent_v1', json.loads(self.record.read_bytes()))

    def test_handoff_postcommit_switch_revocation_keeps_intent_but_zero_start(self):
        def gate():
            if self.lib.rkh_test_busy() and self.lib.rkh_io_count() == 2:
                self.state('autostart', b'off')
            return True
        try:
            rc, _, seen, stats, _ = self.persist_stage(gate=gate)
            self.assertEqual((rc, seen, stats['starts']), (1, [], 0))
            self.assertIn('lx06_extension_intent_v1', json.loads(self.record.read_bytes()))
            self.assertEqual(self.intent()[0], 4)
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_handoff_postcommit_keeper_change_cannot_become_a_new_source(self):
        def gate():
            if self.lib.rkh_test_busy() and self.lib.rkh_io_count() == 2:
                self.lib.rks_fault(6)
            return True
        rc, _, seen, stats, _ = self.persist_stage(gate=gate)
        self.assertEqual((rc, seen, stats['starts']), (1, [], 0))
        self.assertIn('lx06_extension_intent_v1', json.loads(self.record.read_bytes()))
        self.assertEqual(self.intent()[0], 4)

    def test_handoff_complete_native_owner_with_real_store_normal_and_sanitized(self):
        for runner, server in zip(self.handoff_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()), ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',
                    UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertIn('durable_intent_full_phase=1 commits=20 both_locks=1 inert_jobs=1', result.stdout)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode, actual_settings_persistence=True,
                    actual_job_execution=False))


if __name__ == '__main__':
    import unittest
    unittest.main()
