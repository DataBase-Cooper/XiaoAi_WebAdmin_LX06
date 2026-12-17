"""Original optional-run policy after a committed isolated HTTP upload.

External lease/execution/resident callbacks are synthetic, never device work.
"""
import ctypes as C
import errno
import os
import socket
import subprocess
import unittest

import test_web_upload_admission_draft as admission
import test_web_upload_backup_draft as backup
import test_web_upload_http_draft as http


class WebUploadPostrun(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = ADMISSION_STAGE = BACKUP_STAGE = POSTRUN_STAGE = True
    BACKUP_NESTED = True
    setUpClass = classmethod(http.WebUploadHttp.setUpClass.__func__)
    values = http.WebUploadHttp.values
    multipart = http.WebUploadHttp.multipart
    wire = http.WebUploadHttp.wire
    attach = http.WebUploadHttp.attach
    audit = http.WebUploadHttp.audit
    attempt = http.WebUploadHttp.attempt
    decode = http.WebUploadHttp.decode
    receive_all = admission.WebUploadAdmission.receive_all
    event = admission.WebUploadAdmission.event
    av = admission.WebUploadAdmission.av
    old_file = admission.WebUploadAdmission.old_file

    def setUp(self):
        backup.WebUploadBackup.setUp(self)
        self.lib.up_init.argtypes = []; self.lib.up_init.restype = None
        self.lib.up_config.argtypes = [C.c_int, C.c_int, C.c_int, C.c_long, C.c_int]
        self.lib.up_config.restype = None
        self.lib.up_value.argtypes = [C.c_int]; self.lib.up_value.restype = C.c_long
        self.lib.up_error.argtypes = []; self.lib.up_error.restype = C.c_char_p
        self.lib.up_invalid.argtypes = []; self.lib.up_invalid.restype = C.c_int
        self.lib.up_missing_proof.argtypes = [C.c_int]; self.lib.up_missing_proof.restype = None
        self.lib.up_swap_fd.argtypes = [C.c_int]; self.lib.up_swap_fd.restype = C.c_int
        self.lib.up_mutate_observation.argtypes = [C.c_int]; self.lib.up_mutate_observation.restype = None
        self.lib.up_early_probe.argtypes = []; self.lib.up_early_probe.restype = C.c_int
        self.lib.up_init()

    def pv(self, *keys):
        return tuple(self.lib.up_value(key) for key in keys)

    def saved(self, **kwargs):
        result = self.decode(self.attempt(**kwargs), 200)
        self.assertTrue(result["fixture_saved"])
        self.assertEqual(self.values(3, 4, 5), (0, 0, 0))
        self.assertEqual(self.pv(13, 14, 16, 17), (0, 0, -1, 0))
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))
        return result

    def test_original_optional_run_outside_locks_with_fragmented_half_closed_request(self):
        self.saved(target=b"/api/apps?run=1&profile=resident", fragments=[7, 49], half_close=True)
        self.assertEqual(self.pv(0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12),
                         (0, 4321, 0, 0, 1 << 16, 1, 0, 1, 1, 1, 1, 1))

    def test_upload_without_run_never_acquires_or_consults_runtime_owner(self):
        self.saved(target=b"/api/apps?profile=resident")
        self.assertEqual(self.pv(0, 1, 2, 7, 8, 9, 10, 11, 12), (0, 0, 0, 0, 0, 0, 0, 0, 0))

    def test_scripts_disabled_or_allowed_error_preserves_committed_save(self):
        for allowed in (0, -1):
            with self.subTest(allowed=allowed):
                self.setUp(); self.lib.up_config(allowed, 0, 0, 4321, 0)
                self.saved(target=b"/api/apps?run=1&profile=resident")
                self.assertEqual(self.pv(1, 7, 9, 11, 12), (0, 1, 1, 0, 0))
                self.assertEqual(self.pv(2), (5 if allowed < 0 else 0,))

    def test_failed_acquire_and_stale_current_have_distinct_release_ownership(self):
        for acquire_fail, stale in ((1, 0), (0, 1)):
            with self.subTest(acquire_fail=acquire_fail):
                self.setUp(); self.lib.up_config(1, acquire_fail, stale, 4321, 0)
                self.saved(target=b"/api/apps?run=1")
                self.assertEqual(self.pv(1, 2, 7, 9, 11), (0, 5, 1, 0 if acquire_fail else 1, 0))

    def test_original_root_install_and_root_run_markers_and_query_behavior(self):
        for marker, query_root in ((b"# LX06-RUN: root\r\n", False), (b"# LX06-INSTALL: root\r\n", False),
                                   (b"", True), (b"", False)):
            with self.subTest(marker=marker, query_root=query_root):
                self.setUp(); self.content = b"#!/bin/sh\r\n" + marker + b"exit 2\r\n"
                self.saved(target=b"/api/apps?run=1" + (b"&isroot=1" if query_root else b""))
                self.assertEqual(self.pv(11, 12), (1, 0))
                # Original preflight also accepts isroot=1 shorthand.
                self.assertEqual(self.pv(15), (8 if marker or query_root else 0,))

    def test_original_keeper_failure_records_original_diagnostic_without_removing_script(self):
        for pid in (0, -1):
            with self.subTest(pid=pid):
                self.setUp(); self.lib.up_config(1, 0, 0, pid, 0)
                self.saved(target=b"/api/apps?run=1&profile=resident")
                self.assertEqual(self.pv(1, 3, 7, 9, 11, 12), (pid, 503, 1, 1, 1, 0))
                self.assertIn("keeper启动失败".encode(), self.lib.up_error())
                self.assertIn("禁止root兼容回退".encode(), self.lib.up_error())

    def test_resident_best_effort_failure_keeps_observed_pid_and_save(self):
        self.lib.up_config(1, 0, 0, 4321, -1)
        self.saved(target=b"/api/apps?run=1&profile=resident")
        self.assertEqual(self.pv(1, 2, 3, 5, 6, 11, 12), (4321, 0, 0, 1, -1, 1, 1))

    def test_each_external_boundary_observes_cancel_close_reset_deadline_dependency_disconnect(self):
        for stage in range(401, 408):
            for action in range(1, 7):
                with self.subTest(stage=stage, action=action):
                    self.setUp(); self.lib.uh_config(stage, action, 0, 0)
                    raw = self.attempt(target=b"/api/apps?run=1&profile=resident")
                    if action != 6: self.assertTrue(self.decode(raw, 200)["fixture_saved"])
                    self.assertEqual(self.values(3, 4, 5), (0, 0, 0))
                    self.assertGreater(self.values(24)[0], 0)
                    self.assertNotEqual(self.pv(2), (0,))
                    self.assertEqual(self.pv(13, 14, 17), (0, 0, 0))
                    self.assertEqual(self.pv(7), self.pv(9))
                    self.assertEqual(self.pv(11, 12), (0 if stage < 406 else 1, 0))
                    self.assertEqual(self.pv(1), (-1 if stage in (404, 405) else 0 if stage < 404 else 4321,))

    def test_pending_retirement_expired_deadline_or_lost_dependency_before_continuation(self):
        for action in (1, 2, 4, 5):
            with self.subTest(action=action):
                self.setUp(); self.lib.uh_config(30, action, 0, 0)
                self.saved(target=b"/api/apps?run=1")
                self.assertNotEqual(self.pv(2), (0,)); self.assertEqual(self.pv(7, 11), (0, 0))

    def test_file_identity_change_during_owner_callback_prevents_execution(self):
        for stage in (402, 403, 404, 405, 406, 407):
            with self.subTest(stage=stage):
                self.setUp(); changed = []
                def change(point):
                    if point == stage and not changed:
                        current = self.persistent / self.name
                        current.rename(self.persistent / "held-old")
                        current.write_bytes(b"synthetic changed candidate\n"); current.chmod(0o755)
                        changed.append(1)
                self.event(change)
                self.decode(self.attempt(target=b"/api/apps?run=1&profile=resident"), 200)
                self.assertEqual(changed, [1]); self.assertEqual(self.pv(2, 12, 13, 14), (5, 0, 0, 0))
                self.assertEqual(self.pv(11), (0 if stage < 406 else 1,))
                self.assertEqual((self.persistent / "held-old").read_bytes(), self.content.replace(b"\r", b""))

    def test_replacement_after_commit_before_acquire_cannot_become_a_new_credential(self):
        for stage in (30, 401):
            with self.subTest(stage=stage):
                self.setUp(); changed = []
                def change(point):
                    if point == stage and not changed:
                        current = self.persistent / self.name
                        current.rename(self.persistent / "saved-original")
                        current.write_bytes(b"synthetic replacement\n"); current.chmod(0o755)
                        changed.append(1)
                self.event(change)
                self.decode(self.attempt(target=b"/api/apps?run=1"), 200)
                self.assertEqual(changed, [1]); self.assertEqual(self.pv(2, 7, 9, 11, 14), (5, 1, 0, 0, 0))
                self.assertEqual(self.values(3, 4, 5), (0, 0, 0))
                self.assertEqual((self.persistent / "saved-original").read_bytes(), self.content.replace(b"\r", b""))

    def test_public_commit_observation_is_not_the_continuation_credential(self):
        self.lib.up_missing_proof(1)
        self.saved(target=b"/api/apps?run=1")
        self.assertEqual(self.pv(1, 2, 7, 9, 11), (4321, 0, 1, 1, 1))

    def test_actual_missing_commit_proof_still_denies_only_optional_execution(self):
        self.lib.up_mutate_observation(8)  # falsely claim a valid public proof
        linked = []
        def link_at_final_sync(stage):
            current = self.persistent / self.name
            if stage >= 101 and current.exists() and not (self.uploads / self.name).exists() and not linked:
                os.link(current, self.persistent / "synthetic-held-link")
                linked.append(stage)
        self.event(link_at_final_sync)
        self.saved(target=b"/api/apps?run=1")
        self.assertEqual(len(linked), 1)
        self.assertEqual(self.pv(1, 2, 7, 9, 11, 19), (0, 5, 0, 0, 0, 0))

    def test_mutating_public_result_cannot_escalate_no_run_or_root_resident_flags(self):
        for kind in range(1, 8):
            for run in (False, True):
                with self.subTest(kind=kind, run=run):
                    self.setUp(); self.lib.up_mutate_observation(kind)
                    self.saved(target=b"/api/apps?run=1" if run else b"/api/apps")
                    self.assertEqual(self.pv(1, 2, 7, 9, 11, 12, 15, 19),
                                     (4321 if run else 0, 0, int(run), int(run), int(run), 0, 0, 0))

    def test_forging_success_after_partial_save_cannot_authorize_execution(self):
        self.old_file(); self.lib.up_mutate_observation(4)
        faults = []
        def fail_after_tmp_commit(stage):
            if stage >= 101 and (self.uploads / self.name).exists() and not faults:
                self.lib.uh_config(0, 0, stage - 100, 0)
                faults.append(stage)
        self.event(fail_after_tmp_commit)
        self.decode(self.attempt(target=b"/api/apps?run=1"), 503)
        self.assertEqual(len(faults), 1)
        self.assertEqual((self.uploads / self.name).read_bytes(), self.content.replace(b"\r", b""))
        self.assertEqual(self.pv(0, 1, 7, 9, 11, 19), (-1, 777, 0, 0, 0, 0))

    def test_receipt_unavailable_during_preflight_review_and_request_dependency(self):
        probes = []
        def probe(stage):
            if stage in (10, 11, 12, 13, 14, 20):
                probes.append(self.lib.up_early_probe())
        self.event(probe)
        self.saved(target=b"/api/apps?run=1")
        self.assertGreater(len(probes), 5); self.assertTrue(all(probes))
        self.assertEqual(self.pv(11, 19), (1, 0))

    def test_new_borrow_does_not_reuse_previous_run_receipt(self):
        self.saved(target=b"/api/apps?run=1")
        self.lib.uh_init()  # new actual HTTP connection, keep synthetic executor counters
        self.lib.up_mutate_observation(1)
        self.saved(target=b"/api/apps")
        self.assertEqual(self.pv(1, 7, 9, 11, 19), (0, 1, 1, 1, 0))

    def test_reused_descriptor_cannot_authorize_a_new_socket_after_commit(self):
        server, client = socket.socketpair()
        self.addCleanup(server.close); self.addCleanup(client.close)
        changed = []
        def replace(stage):
            if stage == 30:
                changed.append(self.lib.up_swap_fd(server.fileno()))
        self.event(replace)
        self.assertEqual(self.attempt(target=b"/api/apps?run=1"), b"")
        self.assertEqual(changed, [0]); self.assertEqual(self.pv(1, 2, 7, 11, 14), (0, 1, 0, 0, 0))
        server.close(); client.settimeout(1)
        raw = bytearray()
        while True:
            part = client.recv(4096)
            if not part: break
            raw.extend(part)
        self.assertTrue(self.decode(bytes(raw), 200)["fixture_saved"])
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))

    def test_reentry_at_each_external_boundary_cannot_launch_a_second_upload(self):
        for stage in range(401, 409):
            with self.subTest(stage=stage):
                self.setUp(); self.lib.uh_config(stage, 7, 0, 0)
                self.saved(target=b"/api/apps?run=1&profile=resident")
                self.assertGreater(self.values(24)[0], 0)
                self.assertEqual(self.pv(1, 7, 9, 11, 12), (4321, 1, 1, 1, 1))

    def test_failed_preflight_admission_review_or_partial_save_never_invokes_executor(self):
        for kind in ("multipart", "keeper", "review", "sync"):
            with self.subTest(kind=kind):
                self.setUp(); self.old_file()
                if kind == "keeper": self.lib.ua_config(0, 0)
                if kind == "sync": self.lib.uh_config(0, 0, 1, 0)
                raw = self.attempt(target=b"/api/apps?run=1", body=b"bad" if kind == "multipart" else None,
                                   review=(lambda scope: 1) if kind == "review" else None)
                self.decode(raw, 400 if kind == "multipart" else 503)
                self.assertEqual(self.pv(7, 9, 11, 12, 13, 14), (0, 0, 0, 0, 0, 0))

    def test_response_send_failure_does_not_retry_run_or_erase_saved_result(self):
        for fault in (errno.EAGAIN, errno.EPIPE):
            with self.subTest(fault=fault):
                self.setUp(); self.lib.uh_send_config(fault, 1, 0, 0)
                self.assertEqual(self.attempt(target=b"/api/apps?run=1"), b"")
                self.assertEqual(self.pv(1, 7, 9, 11), (4321, 1, 1, 1))
                self.assertEqual(self.values(3, 4, 5, 10), (0, 0, 0, 1))

    def test_candidate_and_user_record_are_retained_when_continuation_refuses(self):
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"opaque":"synthetic_user_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        self.lib.up_config(1, 1, 0, 4321, 0)
        self.saved(target=b"/api/apps?run=1")
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))

    def test_invalid_outside_borrow_leaves_result_untouched_and_next_request_works(self):
        self.assertEqual(self.lib.up_invalid(), 1)
        self.saved(target=b"/api/apps?run=1")
        self.assertEqual(self.pv(18, 11, 19), (2, 1, 0))  # copied request/outcome rejected without consuming receipt
        self.assertEqual(self.lib.up_invalid(), 1)

    def test_postrun_extraction_is_pinned_private_and_contains_no_executor(self):
        module = self.modules["extract-web-upload-postrun"]
        generated = (self.work / "web-upload-postrun.generated.h").read_text()
        self.assertIn("upload_post_run(call, name, runflags)", generated)
        self.assertNotIn("run_app_profile(", generated)
        self.assertNotIn("resident_sync(", generated)
        self.assertIn("APP_RUN_ROOT | APP_INSTALL_ROOT", generated)
        with self.assertRaises(ValueError): module.extract(self.webd, self.work / "web-upload-postrun.generated.h")
        with self.assertRaises(ValueError): module.extract(self.webd, "/var/forbidden-postrun.h")
        drift = self.work / "postrun-drift.c"; drift.write_text(self.webd.read_text() + "\n/* drift */\n")
        with self.assertRaises(ValueError): module.extract(drift, self.work / "drift-output.h")

    def test_native_and_sanitized_continuation_matrix(self):
        for binary in (self.runner, self.sanitized):
            result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=100,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("postrun rounds=20 cases=980 fd_stable=1", result.stdout)
            self.assertIn("receipt rounds=20 cases=320 fd_stable=1", result.stdout)
            self.assertFalse(result.stderr)

    test_fixture_macro_required = http.WebUploadHttp.test_fixture_macro_required


if __name__ == "__main__":
    unittest.main()
