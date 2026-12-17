"""T21/T24 original upload admission under original locks, synthetic RPC."""
import ctypes as C
import errno
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_web_upload_http_draft as http
import test_web_upload_marker_draft as marker
import test_web_upload_draft as upload


class WebUploadAdmission(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = ADMISSION_STAGE = True
    setUpClass = classmethod(http.WebUploadHttp.setUpClass.__func__)
    values = http.WebUploadHttp.values
    multipart = http.WebUploadHttp.multipart
    wire = http.WebUploadHttp.wire
    attach = http.WebUploadHttp.attach
    audit = http.WebUploadHttp.audit
    attempt = http.WebUploadHttp.attempt
    decode = http.WebUploadHttp.decode
    receive_all = marker.WebUploadMarker.receive_all
    event = marker.WebUploadMarker.event

    def setUp(self):
        marker.WebUploadMarker.setUp(self)
        self.lib.ua_init.argtypes = []; self.lib.ua_init.restype = None
        self.lib.ua_config.argtypes = [C.c_int, C.c_int]; self.lib.ua_config.restype = None
        self.lib.ua_value.argtypes = [C.c_int]; self.lib.ua_value.restype = C.c_long
        self.lib.ua_set_rpc_event.argtypes = [upload.EVENT]; self.lib.ua_set_rpc_event.restype = None
        self.lib.ua_init()
        if self.backup.exists(): shutil.rmtree(self.backup)
        self.old = self.persistent / self.name
        self.legacy = self.backup / self.name

    def av(self, *keys):
        return tuple(self.lib.ua_value(k) for k in keys)

    def old_file(self):
        self.old.write_bytes(b"old candidate\n"); self.old.chmod(0o755)

    def legacy_marker(self, name="deploy.sh"):
        self.legacy.mkdir(parents=True, mode=0o700, exist_ok=True)
        self.backup.chmod(0o700); self.legacy.chmod(0o700)
        (self.legacy / name).write_bytes(b"synthetic legacy marker\n")

    def denied(self, **kwargs):
        previous_meta = self.meta.read_bytes() if self.meta.exists() else None
        result = self.decode(self.attempt(**kwargs), 503)
        self.assertFalse(result["ok"])
        self.assertEqual(self.values(3, 4, 5), (0, 0, -1))
        self.assertFalse(list(self.uploads.iterdir()))
        self.assertEqual(self.meta.read_bytes() if self.meta.exists() else None, previous_meta)
        self.assertFalse(self.marker.exists())

    def test_new_candidate_preserves_original_no_existing_file_keeper_short_circuit(self):
        self.lib.ua_config(0, 1)
        self.assertTrue(self.decode(self.attempt(target=b"/api/apps?run=1&profile=resident"), 200)["fixture_saved"])
        self.assertEqual(self.av(0, 1, 2, 3), (0, 0, 2, 0))
        self.assertEqual(self.values(6, 20), (1, 1))
        self.assertTrue(self.legacy.is_dir())
        self.assertEqual(self.old.read_bytes(), self.content.replace(b"\r", b""))

    def test_existing_candidate_requires_two_forced_status_reads_under_both_locks(self):
        self.old_file()
        def review(scope):
            self.assertEqual(self.av(0, 1, 2), (1, 0, 1))
            self.assertEqual(self.marker.read_bytes(), b"upload.sh\n")
            return 0
        self.assertTrue(self.decode(self.attempt(review=review), 200)["fixture_saved"])
        self.assertEqual(self.av(0, 1, 2, 4, 5), (2, 0, 2, 1, 1))

    def test_admitted_reupload_reviews_native_effective_view_and_preserves_record(self):
        self.old_file()
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"opaque":"synthetic_private_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        def review(scope):
            self.assertEqual(self.av(0, 2), (1, 1))
            view = C.create_string_buffer(16385)
            self.assertEqual(self.lib.web_writer_candidate_view(scope, view), 0)
            self.assertNotIn(b"synthetic_private_value", view.value)
            self.assertEqual(http.json.loads(view.value)["status"], "offline_unverified")
            return 0
        body = self.multipart(content=("#!/bin/sh\n" + http.writers.helper_tests.HEADER).encode())
        self.assertTrue(self.decode(self.attempt(body=body, review=review), 200)["fixture_saved"])
        self.assertEqual(self.av(0, 1, 2), (2, 0, 2))
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))

    def test_marker_replaced_inside_original_keeper_read_is_not_released_or_committed(self):
        self.old_file()
        def rpc(call):
            if call == 1: marker.WebUploadMarker.replace(self, "same-holder")
        self.rpc = upload.EVENT(rpc); self.lib.ua_set_rpc_event(self.rpc)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.av(0, 1, 2), (1, 0, 1))
        self.assertEqual(self.values(5, 6, 27), (-1, 0, 1))
        self.assertEqual(self.old.read_bytes(), b"old candidate\n")
        self.assertEqual(self.marker.read_bytes(), b"upload.sh\n")

    def test_cancel_at_original_legacy_sync_prevents_subsequent_keeper_rpc(self):
        self.old_file(); injected = []
        def inject(stage):
            if stage >= 100 and self.av(2) == (1,) and not injected:
                injected.append(stage); self.lib.uh_config(stage, 3, 0, 0)
        self.event(inject); self.denied()
        self.assertEqual(len(injected), 1)
        self.assertEqual(self.av(0, 1, 2), (0, 0, 1))
        self.assertEqual(self.values(6, 9), (0, 1))
        self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_unavailable_keeper_and_matching_zero_member_job_refuse_before_review(self):
        for available, running in ((0, 0), (1, 1)):
            with self.subTest(available=available, running=running):
                self.setUp(); self.old_file(); self.lib.ua_config(available, running)
                self.denied(); self.assertEqual(self.values(6), (0,))
                self.assertEqual(self.av(0, 1, 2, 3), (1, 0, 1, 409))
                self.assertEqual(self.av(6), (errno.EBUSY,))
                self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_other_job_does_not_block_original_name_exact_check(self):
        self.old_file(); self.lib.ua_config(1, 2)
        self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
        self.assertEqual(self.av(0, 1, 2), (2, 0, 2))

    def test_original_deploy_before_markers_including_symlink_are_not_executed(self):
        for name in ("deploy.sh", "before.txt", "dangling"):
            with self.subTest(name=name):
                self.setUp(); self.old_file()
                if name == "dangling":
                    self.legacy_marker(); (self.legacy / "deploy.sh").unlink()
                    (self.legacy / "deploy.sh").symlink_to(self.work / "absent-legacy-target")
                else: self.legacy_marker(name)
                self.denied(); self.assertEqual(self.av(0, 1, 2, 3), (0, 0, 1, 409))
                self.assertEqual(self.av(6), (errno.EPROTONOSUPPORT,))
                self.assertEqual(self.values(6), (0,)); self.assertEqual(self.old.read_bytes(), b"old candidate\n")
                # Early legacy result must never be treated as an owned fd.
                os.fstat(0); os.fstat(1); os.fstat(2)

    def test_required_review_still_rejects_and_no_post_admission_is_run(self):
        self.old_file(); self.denied(review=lambda scope: 1)
        self.assertEqual(self.av(0, 2), (1, 1)); self.assertEqual(self.values(6), (1,))

    def test_recheck_detects_keeper_start_or_unavailability_after_required_review(self):
        for available, running in ((1, 1), (0, 0)):
            with self.subTest(available=available, running=running):
                self.setUp(); self.old_file()
                def review(scope): self.lib.ua_config(available, running); return 0
                self.denied(review=review)
                self.assertEqual(self.av(0, 1, 2, 3), (2, 0, 2, 409))
                self.assertEqual(self.values(6), (1,)); self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_recheck_detects_legacy_appearing_during_required_review(self):
        self.old_file()
        def review(scope): self.legacy_marker("before.txt"); return 0
        self.denied(review=review); self.assertEqual(self.av(0, 2, 3), (1, 2, 409))
        self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_recheck_requires_keeper_when_review_creates_first_persistent_candidate(self):
        self.lib.ua_config(0, 0)
        def review(scope): self.old_file(); return 0
        self.denied(review=review); self.assertEqual(self.av(0, 2, 3), (1, 2, 409))

    def test_failed_force_does_not_reuse_last_success_across_requests(self):
        self.old_file(); self.decode(self.attempt(), 200)
        previous = self.old.read_bytes()
        # Deliberately do NOT reset cache. Original force=1 must bypass it.
        self.lib.uh_init()
        self.lib.ua_config(0, 0)
        self.denied(); self.assertEqual(self.av(0, 1, 2, 3, 4, 5), (3, 0, 3, 409, 0, 1))
        self.assertEqual(self.old.read_bytes(), previous)

    def test_cancellation_close_reset_deadline_and_dependency_change_inside_rpc(self):
        for action in range(1, 8):
            with self.subTest(action=action):
                self.setUp(); self.old_file()
                def rpc(call):
                    if call == 1: self.lib.uh_config(14, action, 0, 0)
                self.rpc = upload.EVENT(rpc); self.lib.ua_set_rpc_event(self.rpc)
                # Existing dependency stage 14 runs after returning original RPC.
                if action == 6:
                    # Real peer shutdown has no response; validate cleanup.
                    self.attempt()
                else: self.denied() if action != 7 else self.decode(self.attempt(), 200)
                self.assertEqual(self.av(1), (0,)); self.assertFalse(self.marker.exists())
                if action != 7: self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_legacy_metadata_bad_root_or_app_symlink_refuses_without_candidate_write(self):
        for kind in ("root-link", "app-link", "file", "writable"):
            with self.subTest(kind=kind):
                self.setUp(); self.old_file()
                if kind == "root-link": self.backup.symlink_to(self.persistent, target_is_directory=True)
                elif kind == "file": self.backup.write_bytes(b"not a directory")
                else:
                    self.backup.mkdir(mode=0o700)
                    if kind == "app-link": self.legacy.symlink_to(self.persistent, target_is_directory=True)
                    else: self.legacy.mkdir(mode=0o777); self.legacy.chmod(0o777)
                self.denied(); self.assertEqual(self.av(0, 2, 3), (0, 1, 500))
                self.assertEqual(self.old.read_bytes(), b"old candidate\n")
                if self.backup.is_symlink() or self.backup.is_file(): self.backup.unlink()

    def test_real_legacy_directory_sync_failure_leaves_only_preparation_nodes(self):
        self.old_file()
        # Select the actual first fsync INSIDE original admission rather than
        # assuming a count for marker/bootstrap (both synchronize directories).
        selected = []
        def inject(stage):
            if stage >= 100 and self.av(2) == (1,) and not selected:
                selected.append(stage - 100); self.lib.uh_config(0, 0, stage - 100, 0)
        self.event(inject)
        self.denied(); self.assertEqual(self.av(0, 2, 3), (0, 1, 500))
        self.assertEqual(len(selected), 1)
        self.assertEqual(self.av(6), (errno.EIO,))
        self.assertTrue(self.legacy.is_dir()); self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_original_runrc_pid_and_runid_metadata_do_not_replace_keeper_authority(self):
        for rc in (b"0\n", b"2\n", b"bad\n", b"0\x00\n"):
            with self.subTest(rc=rc):
                self.setUp(); self.old_file(); self.legacy.mkdir(parents=True, mode=0o700)
                self.backup.chmod(0o700)
                for name, data in ((".runrc", rc), ("runid", b"synthetic-id\n"), (".pid", b"123\n")):
                    path = self.legacy / name; path.write_bytes(data); path.chmod(0o600)
                self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
                self.assertEqual(self.av(0, 1, 2), (2, 0, 2))

    def test_keeper_declaration_drift_is_rejected_before_output_is_written(self):
        source = self.work / "source" / "hooks/webd/webd.c"
        source.parent.mkdir(parents=True)
        source.write_bytes(self.webd.read_bytes())
        keeper = source.parents[1] / "robust/keeper_client.h"
        keeper.parent.mkdir()
        keeper.write_bytes((self.webd.parents[1] / "robust/keeper_client.h").read_bytes() + b"\n")
        output = self.work / "drift-output.h"
        with self.assertRaisesRegex(ValueError, "keeper declaration drift"):
            self.modules["extract-web-upload-admission"].extract(source, output, self.backup)
        self.assertFalse(output.exists())

    def test_auth_and_preflight_rejection_do_not_enter_admission(self):
        self.decode(self.attempt(cookie=b"webd=wrong"), 401); self.assertEqual(self.av(0, 2), (0, 0))
        self.assertFalse(self.backup.exists())
        self.lib.uh_preflight_config(1, 0, 0, 0, 65536, 65536)
        self.decode(self.attempt(), 409); self.assertEqual(self.av(0, 2), (0, 0))

    def test_extractor_pins_source_and_keeper_and_refuses_unsafe_or_existing_output(self):
        module = self.modules["extract-web-upload-admission"]
        self.assertEqual(len(self.extracted["extract-web-upload-admission"]), 9)
        keeper = self.webd.parents[1] / "robust/keeper_client.h"
        self.assertEqual(hashlib.sha256(keeper.read_bytes().replace(b"\r\n", b"\n")).hexdigest(), module.KEEPER_SHA)
        with self.assertRaises(ValueError): module.extract(self.webd, self.work / "web-upload-admission.generated.h", self.backup)
        with self.assertRaises(ValueError): module.extract(self.webd, Path("/var/admission.h"), self.backup)
        bad = self.work / "bad-webd"; bad.write_bytes(self.webd.read_bytes() + b"\n")
        with self.assertRaises(ValueError): module.extract(bad, self.work / "bad-output.h", self.backup)

    def test_fixture_macro_is_required(self):
        result = subprocess.run([arg for arg in self.command if arg != "-DLX06_SETTINGS_DRAFT_FIXTURE=1"] +
                                ["-o", str(self.work / "no-fixture")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn("fixture-only", result.stderr)

    def test_native_and_sanitized_admission_http_and_fd_matrix(self):
        for target in (self.runner, self.sanitized):
            result = subprocess.run([str(target)], capture_output=True, text=True,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("admission rounds=20 cases=160 fd_stable=1", result.stdout)
            self.assertFalse(result.stderr)


if __name__ == "__main__": unittest.main()
