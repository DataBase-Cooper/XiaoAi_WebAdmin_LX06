"""T21/T24 original metadata preparation, retained paths through HTTP commit."""
import ctypes as C
import errno
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_web_upload_admission_draft as admission
import test_web_upload_http_draft as http


class WebUploadBackup(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = ADMISSION_STAGE = BACKUP_STAGE = True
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
    legacy_marker = admission.WebUploadAdmission.legacy_marker

    def setUp(self):
        # Only class-owned private TMP nodes; restore names moved by a prior
        # subtest before resetting the original fixture.
        for name in ("backup", "moved-backup", "backup-parent", "moved-parent", "outside-backup"):
            path = self.work / name
            if path.is_symlink() or path.is_file(): path.unlink()
            elif path.exists(): shutil.rmtree(path)
        admission.WebUploadAdmission.setUp(self)
        self.lib.ub_faults.argtypes = [C.c_int, C.c_int]; self.lib.ub_faults.restype = None
        self.lib.ub_value.argtypes = [C.c_int]; self.lib.ub_value.restype = C.c_long
        self.lib.ub_probe_foreign_fd.argtypes = [C.c_int]; self.lib.ub_probe_foreign_fd.restype = C.c_int
        self.lib.ub_faults(0, 0)

    def existing(self, root_mode=0o700, leaf_mode=0o700):
        self.legacy.mkdir(parents=True, mode=leaf_mode)
        self.backup.chmod(root_mode); self.legacy.chmod(leaf_mode)

    def denied(self, reviews=0):
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.values(3, 4, 5, 6), (0, 0, -1, reviews))
        self.assertFalse(self.marker.exists()); self.assertFalse(self.meta.exists())
        self.assertEqual(self.lib.ub_value(0), 0)
        self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_original_missing_root_and_leaf_creation_and_fragmented_http(self):
        self.assertTrue(self.decode(self.attempt(half_close=True, fragments=[11, 59]), 200)["fixture_saved"])
        self.assertEqual(self.av(0, 2), (0, 2)); self.assertEqual(self.lib.ub_value(0), 0)
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.legacy.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.old.read_bytes(), self.content.replace(b"\r", b""))

    def test_original_mode_normalization_updates_only_own_expected_modes(self):
        self.existing(0o755, 0o750); self.old_file()
        root_inode, leaf_inode = self.backup.stat().st_ino, self.legacy.stat().st_ino
        self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
        self.assertEqual((self.backup.stat().st_ino, self.legacy.stat().st_ino), (root_inode, leaf_inode))
        self.assertEqual((self.backup.stat().st_mode & 0o777, self.legacy.stat().st_mode & 0o777), (0o700, 0o700))
        self.assertEqual(self.av(0, 1, 2), (2, 0, 2))

    def test_independent_backup_ancestor_replacement_is_rejected_at_each_owner_boundary(self):
        for point in (301, 313, 322, 20, "rpc"):
            with self.subTest(point=point):
                self.setUp(); self.old_file(); self.existing(); changed = []
                def replace():
                    self.backup.parent.rename(self.work / "moved-parent")
                    self.existing(); changed.append(1)
                if point == "rpc":
                    def rpc(call):
                        if call == 2: replace()
                    self.rpc = admission.upload.EVENT(rpc); self.lib.ua_set_rpc_event(self.rpc)
                else:
                    def change(stage):
                        if stage == point and not changed: replace()
                    self.event(change)
                self.denied(reviews=1 if point in (20, "rpc") else 0)
                self.assertEqual(changed, [1])
                self.assertEqual((self.work / "moved-parent/backup" / self.name).stat().st_mode & 0o777, 0o700)

    def test_existing_unsafe_backup_nodes_are_refused_without_chmod_or_keeper(self):
        for level in ("root", "leaf"):
            for kind in ("symlink", "file", "writable"):
                with self.subTest(level=level, kind=kind):
                    self.setUp(); self.old_file(); self.existing()
                    target = self.backup if level == "root" else self.legacy
                    if kind == "writable": target.chmod(0o777)
                    else:
                        shutil.rmtree(target)
                        if kind == "file": target.write_bytes(b"synthetic node\n")
                        else:
                            outside = self.work / "outside-backup"; outside.mkdir(mode=0o700)
                            target.symlink_to(outside, target_is_directory=True)
                    self.denied(); self.assertEqual(self.av(0), (0,)); self.assertEqual(self.lib.ub_value(2), 0)
                    if kind == "writable": self.assertEqual(target.stat().st_mode & 0o777, 0o777)

    def test_path_refusal_retains_user_settings_bytes_and_inode(self):
        self.old_file(); self.existing()
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"opaque":"synthetic_saved_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        def review(scope): self.change("leaf"); return 0
        self.assertFalse(self.decode(self.attempt(review=review), 503)["ok"])
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))
        self.assertEqual(self.old.read_bytes(), b"old candidate\n")

    def test_reentrant_dispatch_is_rejected_without_poisoning_original_request(self):
        for stage in (301, 313, 322, 330):
            with self.subTest(stage=stage):
                self.setUp(); self.old_file(); self.lib.uh_config(stage, 7, 0, 0)
                self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
                self.assertGreater(self.values(24)[0], 0); self.assertEqual(self.lib.ub_value(0), 0)

    def test_backup_scope_releases_before_result_sink_and_borrowed_response(self):
        self.existing(); observed = []
        def observe(stage):
            if stage == 30:
                observed.append(self.lib.ub_value(0))
                self.assertEqual(self.values(16, 17, 26), (0, 1, 0))
        self.event(observe)
        self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
        self.assertEqual(observed, [0])

    def test_foreign_borrowed_fd_cannot_mutate_or_inspect_metadata(self):
        self.existing(); outside = self.work / "outside-backup"; outside.mkdir(mode=0o755)
        fd = os.open(outside, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        self.addCleanup(os.close, fd)
        def review(scope):
            self.assertEqual(self.lib.ub_probe_foreign_fd(fd), 6)
            self.assertEqual(outside.stat().st_mode & 0o777, 0o755)
            self.assertFalse(list(outside.iterdir()))
            return 0
        self.assertTrue(self.decode(self.attempt(review=review), 200)["fixture_saved"])

    def test_every_preparation_boundary_consumes_close_reset_cancel_deadline_dependency(self):
        for stage in (301, 310, 311, 312, 313, 320, 321, 322, 323, 330):
            for action in range(1, 6):
                with self.subTest(stage=stage, action=action):
                    self.setUp(); self.old_file(); self.lib.uh_config(stage, action, 0, 0)
                    self.denied(); self.assertGreater(self.values(24)[0], 0)
                    self.assertEqual(self.av(0), (0,))

    def change(self, kind):
        if kind == "root":
            self.backup.rename(self.work / "moved-backup"); self.existing()
        elif kind == "root-mode": self.backup.chmod(0o755)
        elif kind == "leaf":
            self.legacy.rename(self.backup / "moved-leaf"); self.legacy.mkdir(mode=0o700)
        elif kind == "leaf-mode": self.legacy.chmod(0o755)
        elif kind == "symlink":
            self.legacy.rename(self.backup / "moved-leaf")
            self.legacy.symlink_to(self.backup / "moved-leaf", target_is_directory=True)
        else: raise AssertionError(kind)

    def test_root_and_leaf_changes_at_real_parent_fsync_prevent_chmod_and_keeper(self):
        for kind in ("root", "root-mode", "leaf", "leaf-mode", "symlink"):
            with self.subTest(kind=kind):
                self.setUp(); self.old_file(); self.existing(); selected = []
                def change(stage):
                    if stage >= 100 and stage < 200 and self.av(2) == (1,) and not selected:
                        selected.append(stage); self.change(kind)
                self.event(change); self.denied(); self.assertEqual(len(selected), 1)
                self.assertEqual(self.av(0), (0,))
                self.assertEqual(self.lib.ub_value(2), 1)  # root chmod only

    def test_review_changes_are_not_rebased_by_second_original_admission(self):
        for kind in ("root", "root-mode", "leaf", "leaf-mode", "symlink"):
            with self.subTest(kind=kind):
                self.setUp(); self.old_file(); self.existing()
                def review(scope): self.change(kind); return 0
                self.assertFalse(self.decode(self.attempt(review=review), 503)["ok"])
                self.assertEqual(self.av(0, 2), (1, 1))
                self.assertEqual(self.old.read_bytes(), b"old candidate\n")
                self.assertEqual(self.lib.ub_value(0), 0)

    def test_original_keeper_dependency_path_change_refuses_commit(self):
        for kind in ("root", "leaf", "leaf-mode"):
            with self.subTest(kind=kind):
                self.setUp(); self.old_file(); self.existing()
                def rpc(call):
                    if call == 2: self.change(kind)
                self.rpc = admission.upload.EVENT(rpc); self.lib.ua_set_rpc_event(self.rpc)
                self.denied(reviews=1); self.assertEqual(self.av(0, 2), (2, 2))

    def test_late_metadata_change_preserves_exact_original_partial_commit(self):
        self.old_file(); self.existing(); selected = []
        def change(stage):
            if 100 <= stage < 200 and (self.uploads / self.name).exists() and not selected:
                selected.append(stage); self.change("leaf")
        self.event(change)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(len(selected), 1)
        self.assertEqual((self.uploads / self.name).read_bytes(), self.content.replace(b"\r", b""))
        self.assertEqual(self.old.read_bytes(), b"old candidate\n")
        self.assertFalse(self.meta.exists()); self.assertEqual(self.lib.ub_value(0), 0)

    def test_final_commit_then_metadata_change_keeps_original_success(self):
        self.existing(); stages = []
        self.event(lambda stage: stages.append(stage))
        self.decode(self.attempt(), 200)
        # The final managed fsync precedes marker-release synchronization.
        syncs = [s for s in stages if 100 <= s < 200]
        final = syncs[-2]
        self.setUp(); self.existing(); hit = []
        def change(stage):
            if stage == final: hit.append(stage); self.change("leaf")
        self.event(change)
        self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
        self.assertEqual(hit, [final]); self.assertEqual(self.lib.ub_value(0), 0)

    def test_original_legacy_markers_still_deny_and_never_execute(self):
        for name in ("deploy.sh", "before.txt"):
            with self.subTest(name=name):
                self.setUp(); self.old_file(); self.legacy_marker(name)
                self.denied(); self.assertEqual(self.av(0, 3, 6), (0, 409, errno.EPROTONOSUPPORT))

    def test_original_mkdir_and_fchmod_errors_preserve_candidate_and_release_scope(self):
        for kind, at in ((1, 1), (1, 2), (2, 1), (2, 2)):
            with self.subTest(kind=kind, at=at):
                self.setUp(); self.old_file(); self.lib.ub_faults(kind, at)
                # Original app_meta_dir maps a leaf fchmod failure to EPERM.
                self.denied(); self.assertEqual(self.av(6), (errno.EPERM if (kind, at) == (2, 2) else errno.EIO,))
                self.lib.ub_faults(0, 0); self.lib.ua_init()
                self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])

    def test_auth_and_preflight_failures_do_not_create_backup_or_consume_scope(self):
        self.decode(self.attempt(cookie=b"webd=wrong"), 401)
        self.assertFalse(self.backup.exists()); self.assertEqual(self.lib.ub_value(0), 0)
        self.lib.uh_preflight_config(1, 0, 0, 0, 65536, 65536)
        self.decode(self.attempt(), 409); self.assertFalse(self.backup.exists())

    def test_shared_anchor_and_source_drift_rejected_before_output(self):
        module = self.modules["extract-web-upload-backup"]
        self.assertEqual(set(self.extracted["extract-web-upload-backup"]), {"app_trusted_dir", "upload_directory_anchor"})
        source = self.work / "bad-anchor"; source.write_bytes(b"bad")
        output = self.work / "bad-backup.h"
        with self.assertRaisesRegex(ValueError, "anchor drift"):
            module.extract(self.webd, output, anchor_source=source)
        self.assertFalse(output.exists())
        bad = self.work / "bad-webd"; bad.write_bytes(self.webd.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "webd drift"): module.extract(bad, output)
        with self.assertRaises(ValueError): module.extract(self.webd, Path("/var/backup.h"))
        with self.assertRaises(ValueError): module.extract(self.webd, self.work / "web-upload-backup.generated.h")

    def test_fixture_macro_is_required(self):
        result = subprocess.run([arg for arg in self.command if arg != "-DLX06_SETTINGS_DRAFT_FIXTURE=1"] +
                                ["-o", str(self.work / "no-backup-fixture")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn("fixture-only", result.stderr)

    def test_native_sanitized_original_and_backup_matrices_release_all_fds(self):
        for target in (self.runner, self.sanitized):
            result = subprocess.run([str(target)], capture_output=True, text=True,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("admission rounds=20 cases=160 fd_stable=1", result.stdout)
            self.assertIn("backup rounds=20 cases=1120 fd_stable=1", result.stdout)
            self.assertFalse(result.stderr)


if __name__ == "__main__": unittest.main()
