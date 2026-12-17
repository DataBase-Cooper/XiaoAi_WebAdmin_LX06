"""T21/T24 opt-in original upload directory preparation plus request/writer."""
import ctypes as C
import importlib.util
import os
import shutil
import subprocess
import unittest

import test_web_upload_draft as upload
import test_web_writer_draft as writers


class WebUploadDirectories(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        writers.WebWriter.setUpClass.__func__(cls)
        cls.logs = cls.work / "aux" / "logs"
        cls.modules, cls.pins = {}, {}
        for name, output, args in (
            ("extract-web-upload", "web-upload.generated.h", ()),
            ("extract-web-upload-directories", "web-upload-directories.generated.h", (cls.logs,)),
        ):
            spec = importlib.util.spec_from_file_location(name, writers.DRAFT / (name + ".py"))
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            cls.modules[name] = module
            cls.pins[name] = module.extract(cls.webd, cls.work / output, *args)
        cls.wrapper = cls.work / "upload-directories-wrapper.c"
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
            '#undef main\n#define LX06_UPLOAD_DIRECTORIES_FIXTURE 1\n'
            '#include "ctl-owner.inc"\n#include "ctl-writer.inc"\n#include "ctl-bootstrap.inc"\n'
            '#include "web-writers.generated.h"\n#include "ctl-web-writer.inc"\n'
            '#include "ctl-request.h"\n#include "ctl-web-request.inc"\n'
            '#include "ctl-web-upload-directories.inc"\n#include "ctl-web-upload.inc"\n'
            '#include "test-web-upload-directories.c"\n')
        cls.command = [*cls.hcls.flags, "-I" + str(cls.work), str(cls.wrapper), *cls.hcls.sources[1:],
                       str(writers.DRAFT / "ctl-request.c"), "-Wl,--wrap=fsync,--wrap=mkdirat,--wrap=fchmod"]
        cls.library, cls.runner, cls.sanitized = [cls.work / n for n in ("directories.so", "directories-runner", "directories-sanitized")]
        for target, extra in ((cls.library, ["-shared", "-fPIC", "-DWEB_UPLOAD_DIRECTORIES_NO_MAIN"]),
            (cls.runner, []), (cls.sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
             "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.command, *extra, "-o", str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        cls.lib = C.CDLL(str(cls.library))
        for name, args, restype in (("up_reset", [], C.c_int), ("up_close", [], None),
            ("up_run", [C.c_char_p, C.c_void_p, C.c_size_t, C.c_char_p, writers.REVIEW, C.c_void_p], C.c_int),
            ("up_value", [C.c_int], C.c_long), ("up_config", [C.c_int] * 4 + [C.c_long] * 2, None),
            ("up_inject", [C.c_int] * 5, None), ("up_event", [upload.EVENT], None),
            ("up_reenter", [], C.c_int), ("ud_active", [], C.c_int), ("ud_faults", [C.c_int, C.c_int], None)):
            getattr(cls.lib, name).argtypes, getattr(cls.lib, name).restype = args, restype
        cls.addClassCleanup(cls.lib.up_close)

    values = upload.WebUpload.values
    multipart = upload.WebUpload.multipart
    run_upload = upload.WebUpload.run_upload
    fresh = upload.WebUpload.fresh
    released = upload.WebUpload.released

    def setUp(self):
        self.lib.up_close()
        for child in list(self.work.iterdir()):
            if child.is_dir() and child.name in ("aux", "moved", "outside"):
                shutil.rmtree(child)
        upload.WebUpload.setUp(self)
        self.lib.ud_faults(0, 0)

    def event(self, callback):
        def invoke(stage):
            try: callback(stage)
            except BaseException as error: self.errors.append(error)
        self.callback = upload.EVENT(invoke); self.lib.up_event(self.callback)

    def no_managed_write(self):
        self.assertEqual(self.values(1, 2, 3, 5, 8, 16), (0, -3, 777, 0, 0, 0))
        self.assertEqual(self.lib.ud_active(), 0)
        self.assertFalse(self.meta.exists())
        self.assertFalse((self.metadata / ".deploy.lock").exists())
        for root in (self.uploads, self.persistent):
            if root.is_dir(): self.assertFalse(list(root.iterdir()))

    def test_missing_roots_and_nested_log_parents_are_prepared_by_original_stage(self):
        self.uploads.rmdir(); self.persistent.rmdir(); self.metadata.rmdir()
        self.assertEqual(self.run_upload(query=b"run=1&profile=resident"), 0)
        self.assertEqual(self.values(1, 2, 3, 9), (0, 0, 0, 1))
        for path, mode in ((self.uploads, 0o700), (self.persistent, 0o755), (self.logs, 0o755)):
            self.assertEqual(path.stat().st_mode & 0o777, mode)
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))
        self.assertFalse(list(self.logs.iterdir())); self.released()

    def test_existing_safe_directory_modes_are_normalized_by_original_fchmod(self):
        self.uploads.chmod(0o755); self.persistent.chmod(0o700)
        self.logs.mkdir(parents=True, mode=0o700)
        self.assertEqual(self.run_upload(), 0)
        self.assertEqual(tuple(p.stat().st_mode & 0o777 for p in (self.uploads, self.persistent, self.logs)),
                         (0o700, 0o755, 0o755))
        self.released()

    def test_preflight_rejection_does_not_create_directories_or_start_request(self):
        self.uploads.rmdir(); self.persistent.rmdir()
        self.assertEqual(self.run_upload(body=b"bad multipart"), -1)
        self.assertEqual(self.values(0, 1, 2, 3, 8), (400, 777, 777, 777, 1))
        self.assertFalse(self.uploads.exists()); self.assertFalse(self.persistent.exists()); self.assertFalse(self.logs.exists())

    def test_cancel_deadline_and_disconnect_at_each_original_directory_boundary(self):
        for stage in (201, 202, 203, 220, 221, 222, 230, 231, 232):
            for action in (1, 2, 3):
                with self.subTest(stage=stage, action=action):
                    self.setUp(); self.lib.up_inject(stage, action, 0, 0, 0)
                    self.assertEqual(self.run_upload(), 0); self.no_managed_write()

    def test_cancel_before_each_mkdir_leaves_only_completed_preparation(self):
        for stage in (210, 211, 212):
            with self.subTest(stage=stage):
                self.setUp(); self.uploads.rmdir(); self.persistent.rmdir()
                self.lib.up_inject(stage, 1, 0, 0, 0)
                self.assertEqual(self.run_upload(), 0); self.no_managed_write()
                self.assertEqual(self.uploads.exists(), stage > 210)
                self.assertEqual(self.persistent.exists(), stage > 211)
                self.assertFalse(self.logs.exists())

    def test_existing_leaf_replaced_after_preparation_is_rejected(self):
        for stage, root in ((230, self.uploads), (231, self.persistent)):
            with self.subTest(stage=stage):
                self.setUp()
                def change(current):
                    if current == stage:
                        root.rename(self.work / "moved"); root.mkdir(mode=0o700 if root == self.uploads else 0o755)
                self.event(change); self.assertEqual(self.run_upload(), 0); self.no_managed_write()
                self.assertFalse(list((self.work / "moved").iterdir()))

    def test_mode_change_after_preparation_is_not_rebased(self):
        self.event(lambda stage: self.uploads.chmod(0o755) if stage == 230 else None)
        self.assertEqual(self.run_upload(), 0); self.no_managed_write()
        self.assertEqual(self.uploads.stat().st_mode & 0o777, 0o755)

    def test_new_log_root_replaced_after_creation_is_rejected(self):
        def change(stage):
            if stage == 232:
                self.logs.rename(self.work / "moved"); self.logs.mkdir(mode=0o755)
        self.event(change); self.assertEqual(self.run_upload(), 0); self.no_managed_write()
        self.assertFalse(list(self.logs.iterdir())); self.assertFalse(list((self.work / "moved").iterdir()))

    def test_new_log_ancestor_replaced_before_fchmod_is_rejected(self):
        def change(stage):
            if stage == 222:
                self.logs.parent.rename(self.work / "moved")
                self.logs.mkdir(parents=True, mode=0o755)
        self.event(change); self.assertEqual(self.run_upload(), 0); self.no_managed_write()
        self.assertFalse(list(self.logs.iterdir()))

    def test_symlink_file_or_writable_preexisting_root_is_refused(self):
        for kind in ("symlink", "file", "writable"):
            with self.subTest(kind=kind):
                self.setUp(); self.persistent.rmdir()
                outside = self.work / "outside"; outside.mkdir(mode=0o755)
                if kind == "symlink": self.persistent.symlink_to(outside, target_is_directory=True)
                elif kind == "file": self.persistent.write_bytes(b"synthetic")
                else: self.persistent.mkdir(mode=0o777); self.persistent.chmod(0o777)
                self.assertEqual(self.run_upload(), 0); self.no_managed_write()
                self.assertFalse(list(outside.iterdir()))
                if kind == "symlink": self.persistent.unlink()
                if kind == "file": self.persistent.unlink()

    def test_log_symlink_ancestor_never_creates_external_directory(self):
        outside = self.work / "outside"; outside.mkdir(mode=0o755)
        self.logs.parent.symlink_to(outside, target_is_directory=True)
        self.assertEqual(self.run_upload(), 0); self.no_managed_write()
        self.assertFalse(list(outside.iterdir())); self.logs.parent.unlink()

    def test_dependency_cancellation_before_preparation_changes_no_modes(self):
        self.uploads.chmod(0o755); self.lib.up_inject(0, 0, 1, 0, 0)
        self.assertEqual(self.run_upload(), 0); self.no_managed_write()
        self.assertEqual(self.uploads.stat().st_mode & 0o777, 0o755); self.assertFalse(self.logs.exists())

    def test_required_locked_review_still_runs_once_and_can_refuse(self):
        self.assertEqual(self.run_upload(review=lambda scope: 1), 0)
        self.assertEqual(self.values(1, 2, 3, 5), (0, 0, -1, 1)); self.released()
        self.assertFalse((self.persistent / self.name).exists()); self.assertTrue(self.logs.is_dir())

    def test_prepared_log_identity_is_rechecked_during_locked_review(self):
        def review(scope):
            self.logs.rename(self.work / "moved"); self.logs.mkdir(mode=0o755)
            return 0
        self.assertEqual(self.run_upload(review=review), 0)
        self.assertEqual(self.values(1, 2, 3, 5), (0, 0, -1, 1)); self.released()
        self.assertFalse((self.persistent / self.name).exists())

    def test_reentry_cannot_replace_active_scope_or_consume_outer_request(self):
        seen = []
        def check(stage):
            if 200 < stage < 240: seen.append(self.lib.up_reenter())
        self.event(check); self.assertEqual(self.run_upload(), 0)
        self.assertTrue(seen); self.assertEqual(set(seen), {0}); self.released()

    def test_every_original_fsync_fault_releases_scope_and_next_request_recovers(self):
        self.assertEqual(self.run_upload(), 0); total = self.values(6)[0]
        for fault in range(1, total + 1):
            with self.subTest(fault=fault):
                self.setUp(); self.lib.up_inject(0, 0, 0, 0, fault)
                self.assertEqual(self.run_upload(), 0)
                self.assertEqual(self.values(7, 8, 16), (0, 0, 0)); self.assertEqual(self.lib.ud_active(), 0)
                self.assertFalse((self.metadata / ".deploy.lock").exists())
                self.fresh(); self.assertEqual(self.run_upload(), 0); self.released()

    def test_real_mkdir_and_fchmod_errors_stop_preparation_without_managed_write(self):
        for operation in ("mkdir", "fchmod"):
            for index in (1, 2, 3):
                with self.subTest(operation=operation, index=index):
                    self.setUp()
                    if operation == "mkdir":
                        self.uploads.rmdir(); self.persistent.rmdir(); self.lib.ud_faults(index, 0)
                    else: self.lib.ud_faults(0, index)
                    self.assertEqual(self.run_upload(), 0); self.no_managed_write()
                    self.lib.ud_faults(0, 0); self.fresh()
                    self.assertEqual(self.run_upload(), 0); self.released()

    def test_native_and_sanitized_matrix(self):
        for binary in (self.runner, self.sanitized):
            result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=60,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("stable fds", result.stdout)

    def test_extractor_rejects_drift_reuse_and_nonprivate_outputs(self):
        extractor = self.modules["extract-web-upload-directories"]
        with self.assertRaises(ValueError): extractor.extract(self.webd, self.wrapper, self.logs)
        with self.assertRaises(ValueError): extractor.extract(self.webd, self.work / "no.h", "/data/no")
        with self.assertRaises(ValueError): extractor.extract(self.webd, "/var/tmp/no.h", self.logs)
        source = self.work / "changed.c"; source.write_bytes(self.webd.read_bytes() + b"\n")
        with self.assertRaises(ValueError): extractor.extract(source, self.work / "no.h", self.logs)

    def test_fixture_macro_required(self):
        result = subprocess.run([*self.command, "-ULX06_SETTINGS_DRAFT_FIXTURE", "-o", str(self.work / "no-fixture")],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn("fixture-only", result.stderr)


if __name__ == "__main__": unittest.main()
