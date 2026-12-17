"""Original upload marker identity in the real extracted HTTP fixture."""
import hashlib
import ctypes as C
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_web_upload_http_draft as http
import test_web_upload_draft as upload


class WebUploadMarker(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = True
    setUpClass = classmethod(http.WebUploadHttp.setUpClass.__func__)
    values = http.WebUploadHttp.values
    multipart = http.WebUploadHttp.multipart
    wire = http.WebUploadHttp.wire
    attach = http.WebUploadHttp.attach
    audit = http.WebUploadHttp.audit
    attempt = http.WebUploadHttp.attempt
    decode = http.WebUploadHttp.decode

    def setUp(self):
        http.WebUploadHttp.setUp(self)
        self.lib.um_faults.argtypes = [C.c_int, C.c_int]; self.lib.um_faults.restype = None
        self.lib.um_faults(0, 0)
        for path in (self.work / "moved-meta", self.logs):
            if path.exists(): shutil.rmtree(path)
        alias = self.work / "marker-alias"
        if alias.exists(): alias.unlink()
        self.marker = self.metadata / ".deploy.lock"

    def receive_all(self, client):
        self.close_remaining(); client.settimeout(1)
        chunks = []
        while True:
            chunk = client.recv(65536)
            if not chunk: break
            chunks.append(chunk)
        self.assertFalse(self.errors)
        self.assertEqual(self.values(13, 14, 15, 16, 17, 18, 19, 23, 25, 26),
                         (0, -1, 0, 0, 0, 0, 0, 0, 0, 0))
        if (self.hcls.store / ".lock").exists():
            with (self.hcls.store / ".lock").open("rb") as lock:
                http.fcntl.flock(lock, http.fcntl.LOCK_EX | http.fcntl.LOCK_NB)
        return b"".join(chunks)

    def event(self, action):
        def invoke(stage):
            try: action(stage)
            except BaseException as error: self.errors.append(error)
        self.callback = upload.EVENT(invoke); self.lib.uh_set_event(self.callback)

    def replace(self, kind):
        if kind == "rewrite": self.marker.write_bytes(b"other.sh\n")
        elif kind == "mode": self.marker.chmod(0o644)
        elif kind == "hardlink": os.link(self.marker, self.work / "marker-alias")
        elif kind == "symlink":
            self.marker.unlink(); self.marker.symlink_to(self.work / "marker-target")
        elif kind == "same-holder":
            old = self.metadata / ".original-marker"
            self.marker.rename(old); self.marker.write_bytes((self.name + "\n").encode()); self.marker.chmod(0o600)
        elif kind == "root":
            self.metadata.rename(self.work / "moved-meta"); self.metadata.mkdir(mode=0o755)
            self.marker.write_bytes((self.name + "\n").encode()); self.marker.chmod(0o600)
        else: raise AssertionError(kind)

    def baseline(self):
        self.decode(self.attempt(), 200)
        self.assertEqual(self.values(3, 4, 5, 6, 27), (0, 0, 0, 1, 0))
        self.assertFalse(self.marker.exists())
        return self.values(8)[0]

    def test_original_prepare_save_and_release_with_missing_metadata_root(self):
        self.metadata.rmdir(); self.uploads.rmdir(); self.persistent.rmdir()
        reply = self.decode(self.attempt(half_close=True, fragments=[12, 37]), 200)
        self.assertTrue(reply["fixture_saved"]); self.assertFalse(reply["run_executed"])
        self.assertEqual(self.values(27), (0,)); self.assertFalse(self.marker.exists())

    def test_unknown_existing_marker_even_same_holder_is_not_adopted(self):
        self.marker.write_bytes((self.name + "\n").encode()); self.marker.chmod(0o600)
        before = self.marker.stat()
        self.decode(self.attempt(), 503)
        self.assertEqual(self.values(4, 5, 6, 27), (-1, 777, 0, 0))
        self.assertEqual(self.marker.stat().st_ino, before.st_ino)
        self.assertFalse((self.persistent / self.name).exists())

    def test_capture_fd_exhaustion_preserves_unknown_created_marker_and_refuses_write(self):
        self.lib.um_faults(1, 0); self.decode(self.attempt(), 503)
        self.assertEqual(self.values(4, 5, 6, 27), (-1, 777, 0, 1))
        self.assertEqual(self.marker.read_bytes(), b"")
        self.assertFalse((self.persistent / self.name).exists())

    def test_release_unlink_failure_does_not_turn_final_commit_into_retryable_failure(self):
        self.lib.um_faults(0, 1); self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
        self.assertEqual(self.values(4, 5, 27), (0, 0, 1)); self.assertTrue(self.marker.exists())
        self.lib.uh_init(); self.lib.um_faults(0, 0); inode = self.marker.stat().st_ino
        self.decode(self.attempt(), 503); self.assertEqual(self.marker.stat().st_ino, inode)

    def test_failed_take_and_failed_cleanup_preserve_owned_node_and_original_error(self):
        self.lib.um_faults(0, 1); self.lib.uh_config(0, 0, 1, 0)
        self.decode(self.attempt(), 503)
        self.assertEqual(self.values(4, 5, 6, 27), (-1, 777, 0, 1)); self.assertTrue(self.marker.exists())

    def test_every_marker_mutation_during_review_preserves_unknown_node_and_refuses_commit(self):
        for kind in ("same-holder", "rewrite", "mode", "hardlink", "symlink", "root"):
            with self.subTest(kind=kind):
                self.setUp(); self.event(lambda stage: self.replace(kind) if stage == 20 else None)
                self.decode(self.attempt(), 503)
                self.assertEqual(self.values(3, 4, 5, 6, 27), (0, 0, -1, 1, 1))
                self.assertTrue(self.marker.is_symlink() or self.marker.exists())
                self.assertFalse((self.persistent / self.name).exists()); self.assertFalse(self.meta.exists())
                if kind == "root": self.assertTrue((self.work / "moved-meta" / ".deploy.lock").exists())

    def test_marker_replaced_during_initial_file_or_directory_sync_never_reaches_review(self):
        for stage in (101, 102):
            with self.subTest(stage=stage):
                self.setUp(); self.event(lambda current: self.replace("same-holder") if current == stage else None)
                self.decode(self.attempt(), 503)
                self.assertEqual(self.values(4, 5, 6, 27), (-2, 777, 0, 1))
                self.assertTrue(self.marker.exists()); self.assertFalse((self.persistent / self.name).exists())

    def test_take_sync_failure_does_not_unlink_replacement(self):
        for fault in (1, 2):
            with self.subTest(fault=fault):
                self.setUp(); self.lib.uh_config(0, 0, fault, 0)
                self.event(lambda current: self.replace("same-holder") if current == 100 + fault else None)
                self.decode(self.attempt(), 503)
                self.assertEqual(self.values(4, 5, 6, 27), (-1, 777, 0, 1)); self.assertTrue(self.marker.exists())

    def test_final_commit_then_marker_replacement_keeps_success_but_reports_cleanup_refusal(self):
        total = self.baseline()
        for kind in ("same-holder", "rewrite", "mode", "hardlink", "root"):
            with self.subTest(kind=kind):
                self.setUp(); self.event(lambda stage: self.replace(kind) if stage == 100 + total - 1 else None)
                self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
                self.assertEqual(self.values(4, 5, 27), (0, 0, 1)); self.assertTrue(self.marker.exists())
                self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))

    def test_explicit_new_request_refuses_marker_left_after_success(self):
        total = self.baseline(); self.setUp()
        self.event(lambda stage: self.replace("same-holder") if stage == 100 + total - 1 else None)
        self.decode(self.attempt(), 200); inode = self.marker.stat().st_ino
        self.lib.uh_init(); self.decode(self.attempt(), 503)
        self.assertEqual(self.values(4, 5, 6), (-1, 777, 0)); self.assertEqual(self.marker.stat().st_ino, inode)

    def test_cancellation_at_each_sync_cleans_only_owned_marker_and_keeps_partial_result(self):
        total = self.baseline()
        for stage in range(101, 100 + total):
            for action in (1, 2, 3, 4, 5):
                with self.subTest(stage=stage, action=action):
                    self.setUp(); self.lib.uh_config(stage, action, 0, 0)
                    raw = self.attempt()
                    self.assertEqual(self.values(27), (0,)); self.assertFalse(self.marker.exists())
                    self.assertEqual(raw.count(b"HTTP/1.1 "), 1)

    def test_every_original_fsync_failure_preserves_original_layered_results_and_releases_marker(self):
        total = self.baseline()
        for fault in range(1, total + 1):
            with self.subTest(fault=fault):
                self.setUp(); self.lib.uh_config(0, 0, fault, 0); raw = self.attempt()
                self.assertEqual(self.values(27), (0,)); self.assertFalse(self.marker.exists())
                if fault == total: self.assertTrue(self.decode(raw, 200)["fixture_saved"])
                else: self.assertFalse(self.decode(raw, 503)["ok"])

    def test_replacement_after_each_sync_preserves_exact_partial_candidate_and_metadata_state(self):
        total = self.baseline()
        for sync in range(1, total):
            with self.subTest(sync=sync):
                self.setUp(); frozen = []
                def state():
                    return tuple(path.read_bytes() if path.exists() else None for path in
                        (self.uploads / self.name, self.persistent / self.name, self.meta))
                def change(stage):
                    if stage == 100 + sync:
                        frozen.append(state()); self.replace("same-holder")
                self.event(change); raw = self.attempt()
                self.assertEqual(len(frozen), 1); self.assertEqual(state(), frozen[0])
                self.assertEqual(self.values(27), (1,)); self.assertTrue(self.marker.exists())
                self.assertEqual(raw.count(b"HTTP/1.1 "), 1)

    def test_metadata_root_replacement_before_marker_create_is_not_adopted(self):
        def change(stage):
            # This dependency runs after the marker anchor opens but before
            # original deployment creation. Never rebase to its replacement.
            if stage == 14 and self.values(26)[0] and not self.marker.exists():
                self.metadata.rename(self.work / "moved-meta"); self.metadata.mkdir(mode=0o755)
        self.event(change); self.decode(self.attempt(), 503)
        self.assertEqual(self.values(4, 5, 6), (-1, 777, 0))
        self.assertFalse(self.marker.exists()); self.assertFalse((self.work / "moved-meta" / ".deploy.lock").exists())

    def test_fixture_guard_rejects_unmarked_compilation_and_conflicting_extract_options(self):
        result = subprocess.run(["gcc", "-x", "c", "-fsyntax-only", "-"],
            input='#include "' + str(http.writers.DRAFT / "ctl-web-upload-marker.inc") + '"\n',
            capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn("fixture-only", result.stderr)
        with self.assertRaises(ValueError):
            http.writers.extractor.extract(self.webd, self.work / "bad-options.h", self.uploads,
                self.persistent, self.metadata, uninstall_paths=True, upload_marker=True)
        self.assertFalse((self.work / "bad-options.h").exists())

    def test_preflight_auth_and_busy_refusals_never_create_marker_scope(self):
        self.decode(self.attempt(cookie=b"webd=wrong"), 401)
        self.assertEqual(self.values(26, 27), (0, 0)); self.assertFalse(self.marker.exists())
        self.lib.uh_init(); self.lib.uh_preflight_config(1, 0, 0, 0, 65536, 65536)
        self.decode(self.attempt(), 409); self.assertEqual(self.values(26, 27), (0, 0))

    def test_shared_bodies_are_pinned_and_extraction_refuses_drift_or_existing_output(self):
        module = self.marker_module
        for filename, digest in module.PINS.items():
            self.assertEqual(hashlib.sha256((http.writers.DRAFT / filename).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), digest)
        self.assertEqual(len(self.shared_marker_pins), 7)
        output = self.work / "web-upload-marker.generated.h"
        with self.assertRaises(ValueError): module.extract(output)
        with self.assertRaises(ValueError): module.extract(Path("/var/marker.h"))
        private = self.work / "source-copy"; private.mkdir()
        for filename in module.PINS: shutil.copyfile(http.writers.DRAFT / filename, private / filename)
        with (private / next(iter(module.PINS))).open("ab") as stream: stream.write(b"\n")
        with self.assertRaises(ValueError): module.extract(self.work / "bad-marker.h", sources=private)
        self.assertFalse((self.work / "bad-marker.h").exists())

    def test_native_and_sanitized_marker_identity_and_http_lifecycle_matrix(self):
        for target in (self.runner, self.sanitized):
            result = subprocess.run([str(target)], capture_output=True, text=True,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("marker rounds=20", result.stdout); self.assertFalse(result.stderr)


if __name__ == "__main__": unittest.main()
