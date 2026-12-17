"""T21/T24 original uninstall observations, actual HTTP and private TMP only."""
import ctypes as C
import errno
import hashlib
import importlib.util
import os
import shutil
import subprocess
import unittest

import test_web_guarded_response_draft as guarded
import test_web_uninstall_draft as original

TAKE, TMP, PERSIST, LOG, OLDLOG, STATUS, TREE, SETTINGS, META, RELEASE, CLEANUP = range(11)
ENTER, RETURN, FAILED, ERROR, REMOVED, ABSENT, PUBLISHED, FILE_SYNC, PARENT_SYNC, SYNC_ERROR, SCRATCH_ERROR = range(11)


class WebUninstallReport(unittest.TestCase):
    guard_paths = True

    @classmethod
    def setUpClass(cls):
        guarded.WebGuardedResponse.setUpClass.__func__(cls)
        header = cls.work / 'web-writers.generated.h'
        cls.default_writers = header.read_text()
        header.unlink()
        cls.report_writer_pins = original.writers.extractor.extract(cls.webd, header,
            cls.uploads, cls.persistent, cls.metadata, uninstall_paths=True, uninstall_report=True)
        header = cls.work / 'web-uninstall.generated.h'
        cls.default_uninstall = header.read_text()
        header.unlink()
        cls.report_uninstall_pins = cls.extractor.extract(cls.webd, header,
            cls.logs, cls.oldlogs, cls.backup, uninstall_paths=True, uninstall_report=True)
        wrapper = cls.work / 'delete-report-wrapper.c'
        prior = cls.work / 'response-wrapper.c'
        wrapper.write_text('#define LX06_UNINSTALL_REPORT_FIXTURE 1\n'
            + prior.read_text().replace('#include "test-web-guarded-response.c"',
                '#define main report_unused_guarded_main\n#include "test-web-guarded-response.c"\n#undef main') +
            '\n#include "test-web-uninstall-report.c"\n')
        cls.report_command = [str(wrapper) if p == str(prior) else p for p in cls.command]
        cls.report_library, cls.report_runner, cls.report_sanitized = [cls.work / n for n in
            ('delete-report.so', 'delete-report-runner', 'delete-report-sanitized')]
        for target, extra in ((cls.report_library, ['-shared', '-fPIC', '-DWEB_UNINSTALL_REPORT_NO_MAIN']),
                              (cls.report_runner, []), (cls.report_sanitized,
                              ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.report_command, *extra, '-o', str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        prior_lib = cls.lib
        cls.original_lib = prior_lib
        cls.lib = C.CDLL(str(cls.report_library))
        for name, fn in prior_lib.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.delete_report_value.argtypes = [C.c_int, C.c_int]
        cls.lib.delete_report_value.restype = C.c_int
        cls.lib.uc_first_init()
        cls.addClassCleanup(cls.lib.response_init)

    setUp = guarded.WebGuardedResponse.setUp
    seed = guarded.WebGuardedResponse.seed
    state = guarded.WebGuardedResponse.state
    value = guarded.WebGuardedResponse.value
    wire = guarded.WebGuardedResponse.wire
    decode = guarded.WebGuardedResponse.decode
    attempt = guarded.WebGuardedResponse.attempt
    attach = guarded.WebGuardedResponse.attach
    event = guarded.WebGuardedResponse.event
    assert_released = guarded.WebGuardedResponse.assert_released

    def report(self, phase=-1, field=0):
        self.assertFalse(self.callback_errors)
        return self.lib.delete_report_value(phase, field)

    def fresh(self, fault=0):
        self.lib.response_init(); self.seed(); self.lib.guarded_config(0)
        self.callback = original.EVENT(lambda stage: None)
        self.lib.uninst_config(0, 0, 1, 0, 0, fault)

    def test_original_success_and_exact_actual_deletes_are_separate_from_sync_proof(self):
        body = self.decode(self.attempt(half_close=True), 200)
        self.assertEqual(body['cleanup'], 0)
        self.assertEqual([self.report(field=i) for i in range(5)], [1, 1, 1, 0, 1])
        self.assertEqual(self.state(), (False, False, False, False))
        for phase, removed in ((TMP, 1), (PERSIST, 1), (LOG, 2), (OLDLOG, 2),
                               (STATUS, 3), (TREE, 3), (SETTINGS, 1), (RELEASE, 1)):
            self.assertEqual(self.report(phase, REMOVED), removed)
        self.assertEqual(self.report(META, PUBLISHED), 1)
        self.assertEqual(self.report(META, FILE_SYNC), 1)
        self.assertEqual(self.report(META, PARENT_SYNC), 1)
        self.assertEqual(self.report(field=10), 0)
        self.assertNotIn('fixture', body)

    def test_defaults_still_extract_identical_bytes_and_source_pins(self):
        writer = self.work / 'default-delete-writers.h'
        owner = self.work / 'default-delete-owner.h'
        self.assertEqual(original.writers.extractor.extract(self.webd, writer,
            self.uploads, self.persistent, self.metadata, uninstall_paths=True), self.report_writer_pins)
        self.assertEqual(self.extractor.extract(self.webd, owner, self.logs, self.oldlogs,
            self.backup, uninstall_paths=True), self.report_uninstall_pins)
        self.assertEqual(writer.read_text(), self.default_writers)
        self.assertEqual(owner.read_text(), self.default_uninstall)

    def test_shared_upload_marker_bytes_match_before_uninstall_observation(self):
        path = original.writers.DRAFT / 'extract-web-upload-marker.py'
        spec = importlib.util.spec_from_file_location('report_shared_marker', path)
        extractor = importlib.util.module_from_spec(spec); spec.loader.exec_module(extractor)
        # Generated headers at 73a6ae0 contain no TMP literals. Pin output,
        # while source function pins correctly include the new observer block.
        for report, expected in ((False, '1da5488a7886a841e209315e21ecc533fcaffeb8581d89b1dedb4e757175aa56'),
                                 (True, '771c4606ffe81036d0b8dab78af265df82c46fa5fe2d01a8f0953bf48d706a3d')):
            output = self.work / ('shared-upload-' + str(report) + '.h')
            extractor.extract(output, upload_report=report)
            raw = output.read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), expected)
            self.assertNotIn(b'LX06_UNINSTALL_REPORT_FIXTURE', raw)

    def test_observation_preserves_original_response_bytes_and_fsync_count(self):
        reporting = self.lib
        try:
            for ext, cleanup, fault in ((0, 0, 0), (0, -1, 0),
                                         (errno.EBUSY, 0, 0), (0, 0, 6)):
                outcomes = []
                for library in (self.original_lib, reporting):
                    self.lib = library; self.fresh()
                    self.lib.uninst_config(ext, 0, 1, 0, cleanup, fault)
                    outcomes.append((self.attempt(), self.lib.uninst_syncs(), self.state()))
                self.assertEqual(outcomes[0], outcomes[1])
        finally:
            self.lib = reporting

    def test_every_original_fsync_failure_has_phase_or_explicit_preparation_failure(self):
        self.attempt(); maximum = self.lib.uninst_syncs()
        phases = set()
        for at in range(1, maximum + 1):
            with self.subTest(at=at):
                self.fresh(at); raw = self.attempt()
                body = self.decode(raw, int(raw.split(b' ')[1]))
                failures = [p for p in range(11) if self.report(p, SYNC_ERROR)]
                if at <= 3:
                    self.assertEqual(self.report(field=5), 0)
                    self.assertEqual(self.report(field=6), -1)
                    self.assertEqual(failures, [])
                else:
                    self.assertEqual(len(failures), 1)
                    phase = failures[0]; phases.add(phase)
                    self.assertEqual(self.report(phase, SYNC_ERROR), errno.EIO)
                    self.assertEqual(self.report(field=2), 1)
                    if phase in (SETTINGS, RELEASE):
                        self.assertTrue(body['ok']); self.assertEqual(self.report(field=0), 1)
                    else:
                        self.assertFalse(body['ok']); self.assertEqual(self.report(field=0), 0)
        self.assertEqual(phases, {TAKE, TMP, PERSIST, LOG, OLDLOG, STATUS, TREE, SETTINGS, META, RELEASE})

    def test_parent_sync_failure_keeps_actual_script_deletion_and_original_error(self):
        self.fresh(6)
        self.assertFalse(self.decode(self.attempt(), 503)['ok'])
        self.assertEqual(self.report(TMP, REMOVED), 1)
        self.assertEqual(self.report(TMP, SYNC_ERROR), errno.EIO)
        self.assertEqual(self.state(), (False, True, True, True))
        self.assertEqual([self.report(field=i) for i in (0, 1, 2, 4)], [0, 1, 1, 1])

    def test_settings_best_effort_failure_does_not_hide_real_forget_or_upgrade_durability(self):
        self.attempt(); maximum = self.lib.uninst_syncs()
        for at in range(1, maximum + 1):
            self.fresh(at); raw = self.attempt()
            if self.report(SETTINGS, SYNC_ERROR):
                self.assertTrue(self.decode(raw, 200)['ok'])
                self.assertEqual(self.report(SETTINGS, REMOVED), 1)
                self.assertEqual(self.report(SETTINGS, FAILED), 0)
                self.assertEqual(self.report(field=0), 1)
                self.assertFalse(self.record.exists())
                break
        else: self.fail('original settings best-effort sync was not observed')

    def test_release_best_effort_failure_preserves_success_and_warns(self):
        self.attempt(); last = self.lib.uninst_syncs(); self.fresh(last)
        self.assertTrue(self.decode(self.attempt(), 200)['ok'])
        self.assertEqual(self.report(RELEASE, REMOVED), 1)
        self.assertEqual(self.report(RELEASE, SYNC_ERROR), errno.EIO)
        self.assertEqual([self.report(field=i) for i in (0, 3, 4)], [1, 1, 1])

    def test_marker_replacement_on_release_is_retained_with_original_success(self):
        self.lib.guarded_config(2)
        self.assertTrue(self.decode(self.attempt(), 200)['ok'])
        self.assertEqual([self.report(field=i) for i in (0, 3, 7)], [1, 1, 1])
        self.assertEqual(self.report(RELEASE, ENTER), 0)
        self.assertEqual((self.metadata / '.deploy.lock').read_text(), self.name + '\n')

    def test_take_failure_with_replacement_does_not_count_unknown_marker_as_removed(self):
        self.lib.guarded_config(1); self.lib.uninst_config(0, 0, 1, 0, 0, 4)
        self.assertFalse(self.decode(self.attempt(), 409)['ok'])
        self.assertEqual(self.report(TAKE, REMOVED), 0)
        self.assertEqual(self.report(TAKE, FAILED), 1)
        self.assertEqual([self.report(field=i) for i in (0, 1, 3, 7)], [0, 0, 1, 1])
        self.assertTrue((self.metadata / '.deploy.lock').exists())

    def test_external_pending_has_no_managed_deletion_and_stays_incomplete(self):
        self.lib.uninst_config(errno.EBUSY, 0, 1, 0, 0, 0)
        self.assertTrue(self.decode(self.attempt(), 200)['pending'])
        self.assertEqual([self.report(field=i) for i in (0, 1, 4, 5)], [0, 0, 1, 1])
        self.assertEqual(sum(self.report(p, ENTER) for p in range(11)), 0)
        self.assertEqual(self.state(), (True, True, True, True))

    def test_declared_cleanup_failure_is_warning_with_no_change_to_owner_result(self):
        self.lib.uninst_config(0, 0, 1, 0, -1, 0)
        self.assertTrue(self.decode(self.attempt(), 200)['ok'])
        self.assertEqual([self.report(field=i) for i in (0, 3, 8, 9)], [1, 1, 1, -1])
        self.assertEqual(self.report(CLEANUP, FAILED), 1)

    def test_cancel_after_first_delete_records_partial_change_without_replay(self):
        self.lib.uc_config(8, 1, 0)
        self.assertFalse(self.decode(self.attempt(), 503)['ok'])
        self.assertEqual(self.state(), (False, False, True, True))
        self.assertEqual([self.report(field=i) for i in (0, 1, 4)], [0, 1, 1])
        self.assertEqual(self.report(SETTINGS, ENTER), 0)
        self.assertEqual(self.lib.response_value(0), 1)

    def test_cancel_after_final_commit_keeps_original_complete_report(self):
        self.lib.uc_config(10, 1, 0)
        self.assertTrue(self.decode(self.attempt(), 200)['ok'])
        self.assertEqual(self.report(field=0), 1)
        self.assertEqual(self.report(SETTINGS, REMOVED), 1)
        self.assertEqual(self.report(META, PUBLISHED), 1)

    def test_denied_next_http_request_cannot_expose_previous_report(self):
        self.attempt(); self.assertEqual(self.report(field=0), 1)
        self.assertFalse(self.decode(self.attempt(cookie=b'webd=wrong'), 401)['ok'])
        self.assertEqual(self.report(), -999)
        self.assertEqual(self.report(TMP, REMOVED), -999)

    def test_new_owner_pending_does_not_reuse_previous_success_or_cleanup_warning(self):
        self.lib.uninst_config(0, 0, 1, 0, -1, 0); self.attempt()
        self.assertEqual(self.report(field=3), 1)
        self.lib.uninst_config(errno.EBUSY, 0, 1, 0, 0, 0)
        self.assertTrue(self.decode(self.attempt(), 200)['pending'])
        self.assertEqual([self.report(field=i) for i in (0, 1, 2, 3, 8)], [0, 0, 0, 0, 0])

    def test_expired_next_request_cannot_reuse_previous_complete_report(self):
        self.attempt(); self.assertEqual(self.report(field=0), 1)
        self.lib.guarded_expire()
        self.assertFalse(self.decode(self.attempt(), 503)['ok'])
        self.assertEqual([self.report(field=i) for i in (0, 1, 2, 3, 4, 5, 10)],
                         [0, 0, 0, 0, 1, 0, 0])
        self.assertEqual(sum(self.report(p, ENTER) for p in range(11)), 0)

    def test_retained_marker_blocks_next_owner_without_reusing_release_refusal(self):
        self.lib.guarded_config(2); self.attempt()
        marker = self.metadata / '.deploy.lock'; retained = marker.stat().st_ino
        self.assertEqual(self.report(field=7), 1)
        self.assertFalse(self.decode(self.attempt(), 503)['ok'])
        self.assertEqual([self.report(field=i) for i in (0, 1, 2, 3, 4, 5, 7)],
                         [0, 0, 0, 0, 1, 0, 0])
        self.assertEqual(marker.stat().st_ino, retained)

    def test_cleanup_success_and_undeclared_are_original_results_without_extra_io(self):
        for result in (0, 1):
            self.fresh(); self.lib.uninst_config(0, 0, 1, 0, result, 0)
            self.assertEqual(self.decode(self.attempt(), 200)['cleanup'], result)
            self.assertEqual([self.report(field=i) for i in (0, 3, 8, 9)], [1, 0, 1, result])
            self.assertEqual(self.report(CLEANUP, ENTER), 1)
            self.assertEqual(self.report(CLEANUP, RETURN), 1)
            self.assertEqual(self.report(CLEANUP, FAILED), 0)

    def test_keeper_pending_or_failure_does_not_invent_managed_cleanup(self):
        for keeper_error in (errno.EBUSY, errno.EIO):
            self.fresh(); self.lib.uninst_config(0, keeper_error, 1, 0, 0, 0)
            body = self.decode(self.attempt(), 200 if keeper_error == errno.EBUSY else 503)
            if keeper_error == errno.EBUSY: self.assertTrue(body['pending'])
            else: self.assertFalse(body['ok'])
            self.assertEqual([self.report(field=i) for i in (0, 1, 4, 5, 8)], [0, 0, 1, 1, 0])
            self.assertEqual(self.report(TAKE, ENTER), 1)
            self.assertEqual(self.report(RELEASE, REMOVED), 1)
            self.assertEqual(self.report(TMP, ENTER), 0)
            self.assertEqual(self.state(), (True,) * 4)

    def test_absent_managed_files_are_not_counted_as_this_requests_deletions(self):
        (self.uploads / self.name).unlink(); (self.persistent / self.name).unlink(); self.record.unlink()
        self.assertTrue(self.decode(self.attempt(), 200)['ok'])
        for phase in (TMP, PERSIST, SETTINGS):
            self.assertEqual(self.report(phase, REMOVED), 0)
            self.assertEqual(self.report(phase, ABSENT), 1)

    def test_missing_optional_tree_has_no_invented_removal_or_sync_receipt(self):
        shutil.rmtree(self.backup); shutil.rmtree(self.logs); shutil.rmtree(self.oldlogs)
        self.assertTrue(self.decode(self.attempt(), 200)['ok'])
        for phase in (TREE, LOG, OLDLOG): self.assertEqual(self.report(phase, REMOVED), 0)
        self.assertEqual(self.report(TREE, PARENT_SYNC), 0)
        self.assertEqual(self.report(field=2), 0)

    def test_response_loss_keeps_report_and_never_repeats_delete(self):
        for error, at in ((errno.EAGAIN, 1), (errno.EPIPE, 2)):
            self.fresh(); self.lib.response_config(error, at, 0, 0)
            raw = self.attempt()
            if at == 1: self.assertEqual(raw, b'')
            self.assertEqual(self.report(field=0), 1)
            self.assertEqual(self.report(SETTINGS, REMOVED), 1)
            self.assertEqual(self.lib.response_value(0), 1)
            self.assertEqual(self.state(), (False, False, False, False))

    def test_send_close_reset_and_short_eintr_keep_final_trace_and_free_scope(self):
        for error, limit, retire in ((errno.EINTR, 7, 0), (0, 11, 1), (0, 13, 2)):
            self.fresh(); self.lib.response_config(error, 1 if error else 0, limit, retire)
            self.assertTrue(self.decode(self.attempt(), 200)['ok'])
            self.assertEqual(self.report(field=0), 1)
            self.assertEqual(self.report(field=10), 0)

    def test_unrelated_user_record_bytes_and_inode_survive_partial_failure(self):
        other = self.hcls.store / 'keep-delete-report.sh.json'
        other.write_bytes(b'{"model":"other fixture value"}'); other.chmod(0o600)
        before = other.stat(); self.addCleanup(other.unlink, missing_ok=True)
        self.fresh(6); self.attempt()
        self.assertEqual(other.read_bytes(), b'{"model":"other fixture value"}')
        self.assertEqual(other.stat().st_ino, before.st_ino)

    def test_real_log_unlink_error_retains_unknown_directory_and_partial_deletion(self):
        target = self.logs / (self.name + '.log')
        target.unlink(); target.mkdir(); (target / 'keep').write_text('synthetic replacement')
        self.assertFalse(self.decode(self.attempt(), 503)['ok'])
        self.assertEqual(self.report(LOG, REMOVED), 0)
        self.assertEqual(self.report(LOG, FAILED), 1)
        self.assertEqual(self.report(LOG, ERROR), errno.EISDIR)
        self.assertEqual((target / 'keep').read_text(), 'synthetic replacement')
        self.assertEqual(self.state(), (False, False, True, True))

    def test_real_metadata_scratch_cleanup_error_is_not_silently_successful(self):
        fired = []
        def replace(stage):
            if stage < 1000 or fired: return
            scratch = list(self.metadata.glob('.webd-*'))
            if scratch:
                path = scratch[0]; path.unlink(); path.mkdir()
                (path / 'keep').write_text('unknown scratch node'); fired.append(path)
        self.event(replace)
        self.assertFalse(self.decode(self.attempt(), 503)['ok'])
        self.assertEqual(len(fired), 1)
        self.assertEqual(self.report(META, PUBLISHED), 0)
        self.assertEqual(self.report(META, SCRATCH_ERROR), errno.EISDIR)
        self.assertEqual(self.report(META, FAILED), 1)
        self.assertEqual(self.report(field=3), 1)
        self.assertEqual((fired[0] / 'keep').read_text(), 'unknown scratch node')
        self.assertEqual(self.state(), (False, False, False, True))

    def test_unlink_settings_failure_does_not_invent_forget_or_metadata_commit(self):
        self.record.unlink(); self.record.mkdir()
        (self.record / 'keep').write_text('unknown settings node')
        self.assertFalse(self.decode(self.attempt(), 503)['ok'])
        self.assertEqual(self.report(SETTINGS, REMOVED), 0)
        self.assertEqual(self.report(SETTINGS, FAILED), 1)
        self.assertEqual(self.report(SETTINGS, ERROR), errno.EISDIR)
        self.assertEqual(self.report(META, ENTER), 0)
        self.assertEqual((self.record / 'keep').read_text(), 'unknown settings node')
        # Restore only this test-owned synthetic node for following seeds.
        shutil.rmtree(self.record)

    def test_native_original_socket_matrix_and_sanitizers(self):
        for runner in (self.report_runner, self.report_sanitized):
            self.seed()
            result = subprocess.run([str(runner)], capture_output=True, text=True, timeout=90,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1', 'UBSAN_OPTIONS': 'halt_on_error=1'})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('uninstall report rounds=20', result.stdout)
            self.assertIn('fd_stable=1', result.stdout); self.assertEqual(result.stderr, '')

    def test_report_requires_path_guards_and_fixture_macro(self):
        with self.assertRaises(ValueError):
            original.writers.extractor.extract(self.webd, self.work / 'forbidden-report.h',
                self.uploads, self.persistent, self.metadata, uninstall_report=True)
        with self.assertRaises(ValueError):
            self.extractor.extract(self.webd, self.work / 'forbidden-delete.h', self.logs,
                self.oldlogs, self.backup, uninstall_report=True)
        result = subprocess.run(['cc', '-x', 'c', '-fsyntax-only', '-'], input=
            '#include "' + str(original.writers.DRAFT / 'ctl-web-uninstall-report.inc') + '"\n',
            capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn('fixture-only', result.stderr)


if __name__ == '__main__': unittest.main()
