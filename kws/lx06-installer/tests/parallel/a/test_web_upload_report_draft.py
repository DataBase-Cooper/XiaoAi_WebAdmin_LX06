"""Original upload syscall outcomes -> private result display; never runs scripts."""
import ctypes as C
import errno
import os
import subprocess
import unittest

import test_web_upload_postrun_draft as postrun
import test_web_upload_http_draft as http

TAKE, TMP, PERSIST, META, REMOVE, RELEASE = range(6)


class WebUploadReport(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = ADMISSION_STAGE = BACKUP_STAGE = POSTRUN_STAGE = REPORT_STAGE = True
    BACKUP_NESTED = True
    setUpClass = classmethod(http.WebUploadHttp.setUpClass.__func__)
    values = http.WebUploadHttp.values
    multipart = http.WebUploadHttp.multipart
    wire = http.WebUploadHttp.wire
    attach = http.WebUploadHttp.attach
    audit = http.WebUploadHttp.audit
    attempt = http.WebUploadHttp.attempt
    decode = http.WebUploadHttp.decode
    receive_all = postrun.WebUploadPostrun.receive_all
    event = postrun.WebUploadPostrun.event
    pv = postrun.WebUploadPostrun.pv
    old_file = postrun.WebUploadPostrun.old_file

    def setUp(self):
        postrun.WebUploadPostrun.setUp(self)
        for name, args, result in (("ur_init", [], None), ("ur_fault", [C.c_int], None),
                                  ("ur_value", [C.c_int, C.c_int], C.c_long)):
            getattr(self.lib, name).argtypes = args; getattr(self.lib, name).restype = result
        self.lib.ur_init()
        self.lib.ur_run_error.argtypes = []; self.lib.ur_run_error.restype = C.c_char_p

    def step(self, phase, *keys):
        return tuple(self.lib.ur_value(phase, key) for key in keys)

    def report(self, status=200, **kwargs):
        reply = self.decode(self.attempt(**kwargs), status)
        self.assertTrue(reply["fixture_only"])
        self.assertFalse(reply["run_executed"])
        self.assertEqual(self.step(-1, 0, 1), (1, 0))
        self.assertEqual(self.pv(13, 14, 19), (0, 0, 0))
        return reply

    def sync_fault(self, phase, parent=False):
        seen = []
        def inject(stage):
            if stage < 101 or self.step(-1, 4) != (phase,) or seen: return
            # Atomic file sync precedes rename; parent sync follows it. For
            # remove/release there is only a parent sync in the original.
            published = bool(self.step_live_published())
            if phase in (TMP, PERSIST, META) and published != parent: return
            if phase == TAKE and bool(self.lib.ur_value(-1, 6)) != parent: return
            seen.append(stage)
            self.lib.uh_config(0, 0, stage - 100, 0)
        self.event(inject)
        return seen

    def step_live_published(self):
        return self.lib.ur_value(-1, 5)

    def test_complete_save_observes_original_order_without_run(self):
        reply = self.report(fragments=[13, 65], half_close=True)
        self.assertTrue(reply["fixture_saved"]); self.assertTrue(reply["managed_changed"])
        self.assertEqual((reply["sync_uncertain"], reply["cleanup_needs_check"], reply["needs_reread"],
                          reply["run_state"]), (False, False, False, 0))
        for phase in (TMP, PERSIST, META):
            self.assertEqual(self.step(phase, 0, 1, 2, 4, 7, 8, 9, 10), (1, 1, 0, 1, 1, 1, 0, 0))
        for phase in (REMOVE, RELEASE):
            self.assertEqual(self.step(phase, 5, 8, 9), (1, 1, 0))
        self.assertEqual(reply["message"], "保存已完成")

    def test_each_atomic_file_sync_failure_does_not_claim_that_phase_was_published(self):
        for phase in (TMP, PERSIST, META):
            with self.subTest(phase=phase):
                self.setUp(); self.old_file(); before = self.old.read_bytes()
                seen = self.sync_fault(phase)
                reply = self.report(503, target=b"/api/apps?run=1")
                self.assertTrue(seen); self.assertFalse(reply["fixture_saved"])
                self.assertEqual(self.step(phase, 4, 7, 9), (0, 0, errno.EIO))
                self.assertEqual(reply["managed_changed"], phase != TMP)
                self.assertFalse(reply["sync_uncertain"])
                if phase != META: self.assertEqual(self.old.read_bytes(), before)
                self.assertEqual(self.pv(7, 11), (0, 0))

    def test_each_parent_sync_failure_retains_actual_published_phase_and_original_failure(self):
        for phase in (TMP, PERSIST, META, REMOVE):
            with self.subTest(phase=phase):
                self.setUp(); seen = self.sync_fault(phase, True)
                reply = self.report(503, target=b"/api/apps?run=1")
                self.assertTrue(seen); self.assertFalse(reply["fixture_saved"])
                self.assertTrue(reply["managed_changed"]); self.assertTrue(reply["sync_uncertain"])
                self.assertTrue(reply["needs_reread"])
                self.assertIn("已发生文件变更", reply["message"])
                self.assertEqual(self.step(phase, 8, 9), (0, errno.EIO))
                self.assertEqual(self.step(phase, 5 if phase == REMOVE else 4), (1,))
                self.assertEqual(self.values(3, 4, 5), (0, 0, -1))
                self.assertEqual(self.pv(7, 11), (0, 0))

    def test_marker_release_best_effort_sync_failure_preserves_save_success(self):
        seen = self.sync_fault(RELEASE, True)
        reply = self.report(target=b"/api/apps?run=1")
        self.assertTrue(seen); self.assertTrue(reply["fixture_saved"])
        self.assertFalse(reply["sync_uncertain"]); self.assertTrue(reply["cleanup_needs_check"])
        self.assertEqual(self.step(RELEASE, 5, 8, 9), (1, 0, errno.EIO))
        self.assertEqual(self.values(3, 4, 5), (0, 0, 0))
        self.assertFalse(self.marker.exists())

    def test_failed_marker_take_cleanup_is_not_described_as_durable(self):
        for parent in (False, True):
            with self.subTest(parent=parent):
                self.setUp(); seen = self.sync_fault(TAKE, parent)
                reply = self.report(503)
                self.assertTrue(seen); self.assertFalse(reply["fixture_saved"])
                self.assertFalse(reply["managed_changed"]); self.assertTrue(reply["cleanup_needs_check"])
                self.assertEqual(self.step(TAKE, 2, 5, 8, 9), (-1, 1, 0, errno.EIO))
                self.assertFalse(self.marker.exists())

    def test_marker_unlink_failure_keeps_saved_file_and_unknown_marker_for_explicit_review(self):
        self.lib.um_faults(0, 1)
        reply = self.report()
        self.assertTrue(reply["fixture_saved"]); self.assertTrue(reply["cleanup_needs_check"])
        self.assertEqual(self.step(RELEASE, 5, 8), (0, 1))
        self.assertEqual(self.step(-1, 3), (1,)); self.assertTrue(self.marker.exists())
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))

    def test_marker_identity_refusal_is_reported_even_when_release_syscall_never_runs(self):
        changed = []
        def replace(stage):
            if stage >= 101 and not changed and self.step(-1, 4) == (REMOVE,):
                self.marker.rename(self.metadata / "held-marker")
                self.marker.write_bytes(b"synthetic-other.sh\n"); self.marker.chmod(0o600); changed.append(stage)
        self.event(replace)
        reply = self.report()
        self.assertTrue(changed); self.assertTrue(reply["fixture_saved"])
        self.assertTrue(reply["cleanup_needs_check"]); self.assertEqual(self.step(RELEASE, 0, 5), (0, 0))
        self.assertEqual(self.marker.read_bytes(), b"synthetic-other.sh\n")

    def test_tmp_target_cleanup_error_does_not_claim_unlink_happened(self):
        self.lib.ur_fault(1); reply = self.report(503)
        self.assertFalse(reply["fixture_saved"]); self.assertTrue(reply["managed_changed"])
        self.assertFalse(reply["sync_uncertain"]); self.assertEqual(self.step(REMOVE, 5, 8, 3), (0, 0, errno.EIO))
        self.assertTrue((self.uploads / self.name).exists())

    def test_scratch_cleanup_failure_is_visible_and_not_a_target_commit(self):
        self.lib.ur_fault(2); seen = self.sync_fault(TMP)
        reply = self.report(503)
        self.assertTrue(seen); self.assertFalse(reply["managed_changed"])
        self.assertTrue(reply["cleanup_needs_check"])
        self.assertEqual(self.step(TMP, 4, 10), (0, errno.EIO))
        self.assertTrue(list(self.uploads.glob(".webd-*")))

    def test_preexisting_identical_candidate_is_not_evidence_of_this_request_committing(self):
        self.old.write_bytes(self.content.replace(b"\r", b"")); self.old.chmod(0o755)
        inode = self.old.stat().st_ino
        reply = self.report(503, review=lambda scope: 1)
        self.assertFalse(reply["managed_changed"]); self.assertTrue(reply["needs_reread"])
        self.assertEqual(self.old.stat().st_ino, inode)
        self.assertEqual(self.step(TMP, 0), (0,))

    def test_cancellation_deadline_or_dependency_before_mutation_keeps_no_publication(self):
        for action in (1, 2, 3, 4, 5):
            with self.subTest(action=action):
                self.setUp(); self.lib.uh_config(20, action, 0, 0)
                reply = self.report(503, target=b"/api/apps?run=1")
                self.assertFalse(reply["fixture_saved"]); self.assertFalse(reply["managed_changed"])
                self.assertEqual(self.pv(7, 11), (0, 0))
                self.assertEqual(self.step(TMP, 0), (0,))

    def test_report_state_is_scoped_to_request_and_preflight_keeps_original_diagnostic(self):
        self.lib.um_faults(0, 1); self.report(); self.marker.unlink()
        self.lib.ur_init(); self.lib.uh_preflight_config(1, 0, 0, 0, 65536, 65536)
        reply = self.decode(self.attempt(), 409)
        self.assertFalse(reply["ok"]); self.assertEqual(self.step(-1, 0, 1), (0, 0))
        self.lib.ur_init(); reply = self.report()
        self.assertFalse(reply["cleanup_needs_check"]); self.assertFalse(reply["needs_reread"])

    def test_synthetic_pid_remains_observed_after_cancel_or_resident_failure(self):
        for kind in ("cancel", "resident"):
            with self.subTest(kind=kind):
                self.setUp()
                if kind == "cancel": self.lib.uh_config(406, 3, 0, 0)
                else: self.lib.up_config(1, 0, 0, 4321, -1)
                reply = self.report(target=b"/api/apps?run=1&profile=resident")
                self.assertTrue(reply["fixture_saved"]); self.assertEqual(reply["run_state"], 5)
                self.assertEqual(reply["synthetic_pid_observed"], 4321)
                # Stage406 is INSIDE the resident callback. Its invocation
                # happened even though its final gate refused registration.
                self.assertEqual(reply["resident_attempted"], 1)
                self.assertEqual(reply["resident_result"], -1)
                self.assertEqual(bool(reply["run_refused"]), kind == "cancel")

    def test_saved_and_optional_run_failure_refusal_or_disable_are_separate(self):
        for kind, state in (("keeper", 4), ("refusal", 2), ("disabled", 3)):
            with self.subTest(kind=kind):
                self.setUp(); self.lib.up_config(0 if kind == "disabled" else 1,
                                              int(kind == "refusal"), 0, 0 if kind == "keeper" else 4321, 0)
                reply = self.report(target=b"/api/apps?run=1")
                self.assertTrue(reply["fixture_saved"]); self.assertEqual(reply["run_state"], state)
                self.assertFalse(reply["needs_reread"])
                if kind == "keeper":
                    self.assertEqual(reply["run_status"], 503)
                    self.assertEqual(self.lib.ur_run_error(), self.lib.up_error())

    def test_response_error_or_retirement_never_retries_write_or_run(self):
        for fault, retire in ((errno.EPIPE, 0), (errno.EAGAIN, 0), (0, 1), (0, 2)):
            with self.subTest(fault=fault, retire=retire):
                self.setUp(); self.lib.uh_send_config(fault, 1, 7 if retire else 0, retire)
                raw = self.attempt(target=b"/api/apps?run=1")
                if fault: self.assertEqual(raw, b"")
                else: self.decode(raw, 200)
                self.assertEqual(self.step(-1, 0, 1), (1, 0))
                self.assertEqual(self.pv(7, 9, 11), (1, 1, 1))
                self.assertEqual(self.step(PERSIST, 4), (1,))

    def test_user_record_bytes_and_inode_unchanged_under_partial_publication(self):
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"opaque":"synthetic_user_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        self.sync_fault(PERSIST, True); self.report(503)
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))

    def test_native_and_sanitized_real_sync_and_cleanup_matrix(self):
        for binary in (self.runner, self.sanitized):
            result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=100,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("upload report rounds=20", result.stdout); self.assertIn("fd_stable=1", result.stdout)
            self.assertFalse(result.stderr)
            print(result.stdout.strip())

    def test_default_extraction_is_identical_and_report_keeps_original_function_pins(self):
        import test_web_writer_draft as writers
        first = self.work / "report-default-first.h"
        second = self.work / "report-default-second.h"
        pins = writers.extractor.extract(self.webd, first, self.uploads, self.persistent,
                                        self.metadata, upload_marker=True)
        pins2 = writers.extractor.extract(self.webd, second, self.uploads, self.persistent,
                                         self.metadata, upload_marker=True, upload_report=False)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.assertEqual(pins, pins2); self.assertEqual(pins, self.marker_pins)
        self.assertNotIn(b"upload_report_", first.read_bytes())
        with self.assertRaises(ValueError):
            writers.extractor.extract(self.webd, self.work / "bad-report.h", self.uploads,
                                      self.persistent, self.metadata, upload_report=True)
        self.assertFalse((self.work / "bad-report.h").exists())

    def test_report_and_summary_require_fixture_macro(self):
        for name in ("ctl-web-upload-report.inc", "ctl-web-upload-summary.inc"):
            result = subprocess.run(["gcc", "-x", "c", "-fsyntax-only", "-"],
                input='#include "' + str(postrun.http.writers.DRAFT / name) + '"\n', capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0); self.assertIn("fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
