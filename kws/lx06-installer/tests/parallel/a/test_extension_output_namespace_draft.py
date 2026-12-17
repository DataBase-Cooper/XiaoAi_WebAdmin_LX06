"""Explicit namespace transfer retains the original inode, never new output."""
import ctypes as C
import json
import os
import subprocess
import unittest

import test_extension_forward_directory_draft as prior


class ExtensionOutputNamespace(prior.ExtensionForwardDirectory):
    prepare_file = 'prepare-extension-output-namespace.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_OUTPUT_NAMESPACE_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkx_test_grant.argtypes = cls.lib.rxrt_current.argtypes
        cls.lib.rkx_test_value.argtypes = [C.c_int]
        cls.lib.rkx_test_write.argtypes = [C.c_int, C.c_int, C.c_char_p]
        cls.namespace_runners = []
        for suffix, flags in [('normal', []), ('sanitized', prior.prior.prior.prior.exchange.SANITIZE)]:
            runner = cls.work/('output-namespace-'+suffix)
            cls.compile([*cls.flags, *flags, '-DRKP_NATIVE', '-DRKU_NATIVE', '-DRKV_NATIVE',
                '-DRKW_NATIVE', '-DRKX_NATIVE', *cls.sources, '-o', str(runner)])
            cls.namespace_runners.append(runner)

    def transfer(self):
        return [self.lib.rkx_test_value(i) for i in range(4)]

    def namespace_stage(self, *, before=None, after=None, gate=None, **kwargs):
        values = []
        def observe(p, control, value):
            if before:
                before(p, control, value)
            values.append(self.lib.rkx_test_grant(p))
            if after:
                after(p, control, values[-1])
            return values[-1]
        result = self.directory_stage(after=observe, gate=gate, **kwargs)
        self.executed.append(dict(method=self.id(), namespace_result=values, namespace=self.transfer(),
            output_inode_adopted=False, actual_job_execution=False))
        return result, values

    def assert_original(self, *, clean=True, unlinked=False):
        self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 1, 1])
        self.assertEqual(self.lib.rkp_test_audit(), 0 if clean else -1)
        self.assertEqual(os.fstat(self.retained()[7]).st_nlink, 0 if unlinked else 1)
        self.assertEqual(os.pread(self.retained()[7], 9000, 0), prior.prior.prior.prior.state.EXPECTED)
        self.assertEqual((self.cache/'input.json').read_bytes(), self.request())
        self.assertEqual(self.stored_version(), '0002')

    def write(self, event=b'{"message":"synthetic output"}', running=0, exitcode=0):
        self.assertEqual(self.lib.rkx_test_write(running, exitcode, event), 0)

    def test_namespace_one_way_same_owner_no_inode_or_budget_replacement(self):
        deadlines, inodes = [], []
        def before(p, control, value):
            self.assertEqual(value, 0)
            deadlines.append(self.lib.rkp_test_identity(0))
            inodes.append(os.fstat(self.retained()[7]).st_ino)
        def after(p, control, value):
            self.assertEqual(value, 0)
            self.assertEqual(self.transfer(), [1, 0, 1, 0])
            self.assertLess(self.lib.rkx_test_grant(p), 0)
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.write()
            self.assertEqual(self.lib.rxrt_current(p), 0)
            self.assertEqual(self.lib.rkp_test_identity(0), deadlines[0])
        result, values = self.namespace_stage(before=before, after=after)
        self.assertEqual((result[0][0], values), (0, [0]))
        self.assert_original(unlinked=True)
        self.assertEqual(os.fstat(self.retained()[7]).st_ino, inodes[0])
        self.assertNotEqual((self.cache/'state.json').stat().st_ino, inodes[0])

    def test_namespace_missing_directory_grant_does_not_consume(self):
        def before(p, control, value):
            self.assertLess(self.lib.rkx_test_grant(p), 0)
            self.assertEqual(self.transfer(), [0, 0, 0, 0])
        self.assertEqual(self.state_stage(after=before)[0][0], 0)

    def test_namespace_failed_directory_cannot_transfer(self):
        result, values = self.namespace_stage(fault=3)
        self.assertEqual((result[0][0], values, self.transfer()), (1, [-1], [0, 0, 0, 0]))
        self.assert_original()

    def test_namespace_existing_state_temp_rejects_before_grant(self):
        def before(p, control, value):
            (self.cache/'state.new').write_bytes(b'foreign')
        try:
            result, values = self.namespace_stage(before=before)
            self.assertEqual((result[0][0], values, self.transfer()), (1, [-1], [1, 0, 0, 1]))
            self.assertEqual((self.cache/'state.new').read_bytes(), b'foreign')
        finally:
            (self.cache/'state.new').unlink(missing_ok=True)

    def test_namespace_replacement_before_transfer_is_never_adopted(self):
        def before(p, control, value):
            self.write()
        result, values = self.namespace_stage(before=before)
        self.assertEqual((result[0][0], values, self.transfer()), (1, [-1], [1, 0, 0, 1]))
        self.assert_original(clean=False, unlinked=True)

    def test_namespace_grant_does_not_parse_or_trust_terminal_or_invalid_output(self):
        def after(p, control, value):
            self.assertEqual(value, 0)
            for event, running, code in ((b'{"message":"synthetic"}', 0, 0),
                                         (b'{"message":"failure"}', 0, 65),
                                         (b'not-json', 1, 0)):
                self.write(event, running, code)
                self.assertEqual(self.lib.rxrt_current(p), 0)
                self.assertEqual(self.transfer(), [1, 0, 1, 0])
                self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        result, _ = self.namespace_stage(after=after)
        self.assertEqual(result[0][0], 0)
        self.assert_original(unlinked=True)
        self.assertIn(b'not-json', (self.cache/'state.json').read_bytes())

    def test_namespace_preserves_original_bytes_after_output_replacement(self):
        def after(p, control, value):
            self.write()
            os.pwrite(self.retained()[7], b'!', 0)
            self.assertLess(self.lib.rxrt_current(p), 0)
        result, _ = self.namespace_stage(after=after)
        self.assertEqual(result[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)
        self.assertEqual(os.pread(self.retained()[7], 1, 0), b'!')
        self.assertEqual(json.loads((self.cache/'state.json').read_bytes())['exit'], 0)

    def test_namespace_original_hardlink_is_still_rejected(self):
        def after(p, control, value):
            os.link(self.cache/'state.json', self.cache/'state-link')
        result, _ = self.namespace_stage(after=after)
        self.assertEqual(result[0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)

    def test_namespace_original_gid_change_rejected(self):
        def after(p, control, value):
            os.fchown(self.retained()[7], 61000, 61001)
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)

    def test_namespace_directory_chmod_still_revokes_original_source(self):
        def after(p, control, value):
            self.write()
            self.cache.chmod(0o750)
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)

    def test_namespace_input_change_still_revokes_original_source(self):
        def after(p, control, value):
            self.write()
            (self.cache/'input.json').write_bytes(b'foreign')
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 1)
        self.assertEqual(self.lib.rkp_test_audit(), -1)

    def test_namespace_replacement_symlink_is_never_opened_or_adopted(self):
        def after(p, control, value):
            (self.cache/'state.json').unlink()
            (self.cache/'state.json').symlink_to('unreadable-missing-target')
            self.assertEqual(self.lib.rxrt_current(p), 0)
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 0)
        self.assert_original(unlinked=True)
        self.assertTrue((self.cache/'state.json').is_symlink())

    def test_namespace_replacement_fifo_is_never_opened_or_adopted(self):
        def after(p, control, value):
            (self.cache/'state.json').unlink()
            os.mkfifo(self.cache/'state.json', 0o600)
            self.assertEqual(self.lib.rxrt_current(p), 0)
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 0)
        self.assert_original(unlinked=True)

    def test_namespace_directory_path_replacement_still_revokes_original_chain(self):
        def after(p, control, value):
            self.write()
            moved = self.work/'namespace-moved-cache'
            self.cache.rename(moved)
            self.cache.mkdir(mode=0o700)
            try:
                self.assertLess(self.lib.rxrt_current(p), 0)
            finally:
                self.cache.rmdir()
                moved.rename(self.cache)
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 1)
        self.assert_original(unlinked=True)

    def test_namespace_source_revocation_after_grant_does_not_reverse_it(self):
        def gate():
            if self.lib.rkx_test_value(2) == 1:
                self.state('autostart', b'off')
            return True
        try:
            result, values = self.namespace_stage(gate=gate)
            self.assertEqual((result[0][0], values, self.transfer()), (1, [-1], [1, 0, 1, 1]))
            self.assert_original()
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_namespace_expiry_after_grant_keeps_original_deadline_and_responsibility(self):
        def gate():
            if self.lib.rkx_test_value(2) == 1:
                self.lib.rxb_fault(1, 10000)
            return True
        result, values = self.namespace_stage(gate=gate)
        self.assertEqual((result[0][0], values, self.transfer()), (1, [-1], [1, 0, 1, 1]))
        self.assert_original()

    def test_namespace_reentry_during_source_checks_is_inert(self):
        active, reentries = [], []
        def before(p, control, value):
            active.append(p)
        def gate():
            if active:
                reentries.append(self.lib.rkx_test_grant(active[0]))
            return True
        result, _ = self.namespace_stage(before=before, gate=gate)
        self.assertEqual(result[0][0], 0)
        self.assertTrue(reentries)
        self.assertTrue(all(value < 0 for value in reentries))
        self.assertEqual(self.transfer(), [1, 0, 1, 0])

    def test_namespace_forged_expired_and_duplicate_views_cannot_transfer(self):
        saved = []
        def before(p, control, value):
            saved.append(C.cast(p, C.c_void_p).value)
            forged = C.cast(C.c_void_p(1), self.lib.rkx_test_grant.argtypes[0])
            self.assertLess(self.lib.rkx_test_grant(forged), 0)
            self.assertEqual(self.transfer()[0], 0)
        result, _ = self.namespace_stage(before=before)
        self.assertEqual(result[0][0], 0)
        stale = C.cast(C.c_void_p(saved[0]), self.lib.rkx_test_grant.argtypes[0])
        self.assertLess(self.lib.rkx_test_grant(stale), 0)
        self.assertEqual(self.transfer(), [1, 0, 1, 0])

    def test_namespace_cancel_ack_after_output_does_not_retire_or_unlink(self):
        def after(p, control, value):
            self.write()
            self.assertEqual(self.lib.rkc_cancel(), 0)
        result, _ = self.namespace_stage(after=after)
        self.assertEqual((result[0][0], result[0][3]['stops']), (1, 1))
        self.assert_original(unlinked=True)
        self.assertTrue((self.cache/'state.json').exists())

    def test_namespace_root_job_still_uses_complete_grant(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        def after(p, control, value):
            self.write()
            self.assertEqual(self.lib.rxrt_current(p), 0)
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 0)
        self.assert_original(unlinked=True)

    def test_namespace_native_original_writer_as_job_uid_and_full_unwind(self):
        for runner, server in zip(self.namespace_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertEqual(result.stdout.count('output_namespace_cycles=1'), 20)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode, actual_job_execution=False))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionOutputNamespace(name) for name in
        loader.getTestCaseNames(ExtensionOutputNamespace) if name.startswith('test_namespace_'))


if __name__ == '__main__':
    unittest.main()
