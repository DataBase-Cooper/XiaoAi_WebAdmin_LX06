"""T21/T24 extracted uninstall owner with real TMP writers and request gate.

External cleanup/keeper/wake/bind/resident are explicit synthetic hooks.
No user scripts, device operations or real HTTP handler registration.
"""
import ctypes as C
import errno
import fcntl
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import unittest

import test_web_writer_draft as writers

EVENT = C.CFUNCTYPE(None, C.c_int)


class WebUninstall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        writers.WebWriter.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location("uninstall_extract", writers.DRAFT / "extract-web-uninstall.py")
        cls.extractor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.extractor)
        cls.logs, cls.oldlogs, cls.backup = [cls.work / n for n in ("logs", "oldlogs", "backup")]
        cls.uninstall_pins = cls.extractor.extract(cls.webd, cls.work / "web-uninstall.generated.h",
                                                  cls.logs, cls.oldlogs, cls.backup)
        cls.uninstall_wrapper = cls.work / "web-uninstall-wrapper.c"
        cls.uninstall_wrapper.write_text(cls.wrapper.read_text().replace('#include "test-web-writer.c"',
            '#include "ctl-request.h"\n#include "test-web-uninstall-hooks.c"\n'
            '#include "ctl-web-uninstall.inc"\n#include "test-web-uninstall.c"\n'))
        cls.uninstall_library, cls.uninstall_runner, cls.uninstall_sanitized = [cls.work / n for n in
            ("web-uninstall.so", "web-uninstall-runner", "web-uninstall-sanitized")]
        cls.uninstall_sources = [str(cls.uninstall_wrapper), *cls.hcls.sources[1:], str(writers.DRAFT / "ctl-request.c")]
        cls.uninstall_flags = [*cls.hcls.flags, '-I' + str(cls.work),
                               '-I' + str(writers.helper_tests.ROOT / 'kws/lx06-installer/hooks/robust')]
        for target, flags in ((cls.uninstall_library, ["-fPIC", "-shared", "-DWEB_UNINSTALL_NO_MAIN"]),
                              (cls.uninstall_runner, []),
                              (cls.uninstall_sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                                  "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.uninstall_flags, *flags, *cls.uninstall_sources,
                                     "-Wl,--wrap=fsync", "-o", str(target)], capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(result.stderr)

    def setUp(self):
        self.lib = C.CDLL(str(self.uninstall_library))
        signatures = {
            "uninst_config": (None, [C.c_int] * 6), "uninst_events": (None, [EVENT]),
            "uninst_begin": (C.c_int, [C.c_int]), "uninst_cancel": (None, []),
            "uninst_run": (C.c_int, [C.c_char_p, writers.REVIEW, C.POINTER(C.c_int), C.POINTER(C.c_int)]),
            "uninst_response": (C.c_char_p, []),
        }
        for name in ("uninst_status", "uninst_syncs", "uninst_lock_errors", "uninst_active"):
            signatures[name] = (C.c_int, [])
        for name, (result, args) in signatures.items():
            getattr(self.lib, name).restype, getattr(self.lib, name).argtypes = result, args
        self.lib.uninst_events(EVENT())
        self.addCleanup(self.lib.uninst_events, EVENT())
        self.name = "uninstall.sh"
        self.record = self.hcls.store / (self.name + ".json")
        self.meta = self.metadata / ".appmeta"
        self.errors, self.events, self.reviews = [], [], []
        self.seed()
        self.configure()
        self.server, self.client = socket.socketpair()
        self.addCleanup(self.server.close); self.addCleanup(self.client.close)

    def seed(self):
        for root, mode in ((self.uploads, 0o700), (self.persistent, 0o755), (self.metadata, 0o755),
                           (self.logs, 0o755), (self.oldlogs, 0o755), (self.backup, 0o700)):
            if root.exists(): shutil.rmtree(root)  # only class-owned TemporaryDirectory
            root.mkdir(mode=mode)
        for root in (self.uploads, self.persistent):
            (root / self.name).write_bytes(b"#!/bin/sh\nexit 2\n")
            (root / self.name).chmod(0o755)
        for root in (self.logs, self.oldlogs):
            for suffix in (".log", ".log.1"):
                (root / (self.name + suffix)).write_text("synthetic")
        for suffix in ("pid", "st", "rc"):
            (self.uploads / ("." + self.name + "." + suffix)).write_text("synthetic")
        tree = self.backup / self.name / "child"
        tree.mkdir(parents=True)
        (tree / "evidence").write_text("synthetic")
        self.meta.write_text("first.sh|1\nuninstall.sh|2\nlast.sh|3\n")
        self.record.write_bytes(b'{"model":"user value","lx06_ctl_v1":"{}"}')
        self.record.chmod(0o600)

    def configure(self, ext=0, keeper=0, status=1, jobs=0, cleanup=0, fault=0):
        self.lib.uninst_config(ext, keeper, status, jobs, cleanup, fault)

    def callbacks(self, event=None, review=None):
        def notify(stage):
            try:
                self.events.append(stage)
                if event: event(stage)
            except BaseException as error:
                self.errors.append(error)
                self.lib.uninst_cancel()
        def audit(scope, op, name, data, length, ctx):
            try:
                self.reviews.append((op, name, bool(data), length))
                # Every fresh managed audit must hold the ORIGINAL lock.
                with (self.hcls.store / ".lock").open("rb") as lock:
                    with self.assertRaises(BlockingIOError):
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return review(scope) if review else 0
            except BaseException as error:
                self.errors.append(error)
                return 1
        self.event_callback, self.review_callback = EVENT(notify), writers.REVIEW(audit)
        self.lib.uninst_events(self.event_callback)

    def begin(self):
        self.assertEqual(self.lib.uninst_begin(self.server.fileno()), 0)

    def attempt(self, name=None):
        removed, sync = C.c_int(777), C.c_int(888)
        rc = self.lib.uninst_run((name or self.name).encode(), self.review_callback,
                                 C.byref(removed), C.byref(sync))
        if self.errors: raise self.errors[0]
        return rc, removed.value, sync.value

    def run_owner(self, event=None, review=None):
        self.callbacks(event, review); self.begin()
        return self.attempt()

    def response(self):
        return json.loads(self.lib.uninst_response())

    def state(self):
        return ((self.uploads / self.name).exists(), (self.persistent / self.name).exists(),
                self.record.exists(), "uninstall.sh|" in self.meta.read_text())

    def assert_released(self):
        self.assertFalse(self.lib.uninst_active())
        self.assertEqual(self.lib.uninst_lock_errors(), 0)
        self.assertFalse((self.metadata / ".deploy.lock").exists())
        with (self.hcls.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_complete_original_owner_clears_managed_state_and_preserves_other_records(self):
        other = self.hcls.store / "keep.sh.json"
        other.write_text('{"model":"other user"}'); other.chmod(0o600)
        self.addCleanup(other.unlink, missing_ok=True)
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual(self.meta.read_text(), "first.sh|1\nlast.sh|3\n")
        self.assertEqual(other.read_text(), '{"model":"other user"}')
        self.assertFalse((self.backup / self.name).exists())
        self.assertFalse(list(self.logs.iterdir())); self.assertFalse(list(self.oldlogs.iterdir()))
        self.assertEqual([e for e in self.events if e < 1000], [1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12])
        self.assertEqual(len(self.reviews), 6)  # scripts, three legacy statuses, finalize
        self.assertTrue(all(r == (2, b"uninstall.sh", False, 0) for r in self.reviews))
        self.assertTrue(self.response()["ok"])
        self.assert_released()

    def test_extension_busy_or_failure_returns_original_pending_and_keeps_settings(self):
        for error, status in ((errno.EBUSY, 200), (errno.EIO, 503)):
            with self.subTest(error=error):
                self.events.clear(); self.configure(ext=error)
                self.assertEqual(self.run_owner(), (0, 0, 0))
                self.assertEqual(self.state(), (True, True, True, True))
                self.assertEqual(self.lib.uninst_status(), status)
                self.assertEqual([e for e in self.events if e < 1000], [1])
                if error == errno.EBUSY: self.assertTrue(self.response()["pending"])
                self.assert_released()

    def test_keeper_errors_never_reach_user_cleanup_or_file_deletion(self):
        for error, status, jobs in ((errno.EBUSY, 1, 0), (errno.EIO, 1, 0),
                                    (errno.ENOENT, 0, 0), (errno.ENOENT, 1, 1)):
            with self.subTest(error=error, status=status, jobs=jobs):
                self.events.clear(); self.configure(keeper=error, status=status, jobs=jobs)
                self.assertEqual(self.run_owner(), (0, 0, 0))
                self.assertEqual(self.state(), (True, True, True, True))
                self.assertNotIn(7, self.events)
                self.assert_released()

    def test_keeper_missing_slot_requires_successful_empty_status_reread(self):
        self.configure(keeper=errno.ENOENT)
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertIn(5, self.events)
        self.assertEqual(self.state(), (False, False, False, False))
        self.assert_released()

    def test_cleanup_failure_is_original_best_effort_and_never_runs_an_actual_script(self):
        for result in (-1, 0, 1):
            with self.subTest(result=result):
                self.seed(); self.configure(cleanup=result)
                self.assertEqual(self.run_owner(), (0, 1, 0))
                self.assertEqual(self.response()["cleanup"], int(result == 1))
                if result == -1: self.assertIn("脚本清理失败", self.response()["note"])
                self.assertEqual(self.state(), (False, False, False, False))
                self.assert_released()

    def test_external_callbacks_can_take_settings_lock_and_real_helper_can_save_before_audit(self):
        def event(stage):
            if stage == 7:
                script = self.work / self.name
                script.write_text("#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# " +
                                  json.dumps(writers.helper_tests.SCHEMA) + "\n# LX06-EXTENSION-END\nexit 2\n")
                script.chmod(0o600)
                result = subprocess.run([str(self.hcls.binary), "save", str(script)],
                                        input=b'{"action":"save","values":{"model":"during cleanup","opaque":""}}', capture_output=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue(self.record.exists())
        self.assertEqual(self.run_owner(event), (0, 1, 0))
        self.assertFalse(self.record.exists())
        self.assert_released()

    def test_cancel_after_each_external_step_keeps_unfinished_metadata_and_settings(self):
        for stage in (1, 2, 3, 4, 6, 7, 8, 9):
            with self.subTest(stage=stage):
                self.seed(); self.configure(); self.events.clear()
                self.assertEqual(self.run_owner(lambda n: self.lib.uninst_cancel() if n == stage else None), (0, 0, 0))
                self.assertTrue(self.record.exists())
                self.assertIn("uninstall.sh|", self.meta.read_text())
                self.assertNotIn(10, self.events)
                self.assert_released()

    def test_fresh_review_refuses_each_managed_step_with_original_partial_state(self):
        for refuse in range(1, 7):
            with self.subTest(refuse=refuse):
                self.seed(); self.configure(); self.reviews.clear()
                self.assertEqual(self.run_owner(review=lambda scope: int(len(self.reviews) == refuse)), (0, 0, 0))
                self.assertEqual(len(self.reviews), refuse)
                self.assertEqual(self.state(), (refuse == 1, refuse <= 2, True, True))
                self.assertEqual(self.lib.uninst_status(), 503)
                self.assert_released()

    def test_busy_lock_after_external_cleanup_keeps_unfinished_record_and_releases_deploy(self):
        held = []
        def event(stage):
            if stage == 7:
                lock = (self.hcls.store / ".lock").open("rb")
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB); held.append(lock)
        try:
            self.assertEqual(self.run_owner(event), (0, 0, 0))
            self.assertEqual(self.state(), (True, True, True, True))
            self.assertFalse((self.metadata / ".deploy.lock").exists())
        finally:
            for lock in held: lock.close()
        self.assert_released()

    def test_existing_deploy_marker_is_not_adopted_even_for_same_name(self):
        marker = self.metadata / ".deploy.lock"
        for name in (self.name, "other.sh"):
            marker.write_text(name + "\n"); marker.chmod(0o600)
            self.assertEqual(self.run_owner(), (-1, 777, 888))
            self.assertEqual(marker.read_text(), name + "\n")
            self.assertEqual(self.state(), (True, True, True, True))
            self.assertFalse(self.lib.uninst_active())
        marker.unlink()

    def test_external_hook_cannot_make_fresh_owner_adopt_a_same_name_marker(self):
        marker = self.metadata / ".deploy.lock"
        def event(stage):
            if stage == 1:
                marker.write_text(self.name + "\n"); marker.chmod(0o600)
        self.assertEqual(self.run_owner(event), (0, 0, 0))
        self.assertEqual(self.lib.uninst_status(), 409)
        self.assertEqual(marker.read_text(), self.name + "\n")
        self.assertEqual(self.state(), (True, True, True, True))
        marker.unlink()
        self.assert_released()

    def test_cancellation_during_runlog_resolution_does_not_call_user_cleanup(self):
        self.assertEqual(self.run_owner(lambda n: self.lib.uninst_cancel() if n == 6 else None), (0, 0, 0))
        self.assertNotIn(7, self.events)
        self.assertEqual(self.state(), (True, True, True, True))
        self.assert_released()

    def test_pre_cancel_disconnection_invalid_name_and_consumed_request(self):
        self.callbacks(); self.begin()
        self.assertEqual(self.attempt("../bad"), (3, 777, 888))
        self.assertTrue(self.lib.uninst_active())
        self.lib.uninst_cancel()
        self.assertEqual(self.attempt(), (1, 777, 888))
        self.assertEqual(self.attempt(), (4, 777, 888))
        self.assertEqual(self.state(), (True, True, True, True))
        self.begin(); self.client.close()
        self.assertEqual(self.attempt(), (1, 777, 888))

    def test_reentrant_owner_does_not_finish_outer_request(self):
        def event(stage):
            if stage == 7:
                self.assertEqual(self.attempt(), (3, 777, 888))
                self.assertTrue(self.lib.uninst_active())
        self.assertEqual(self.run_owner(event), (0, 1, 0))
        self.assert_released()

    def test_explicit_fresh_request_rereads_and_finishes_partial_or_absent_state(self):
        self.assertEqual(self.run_owner(lambda n: self.lib.uninst_cancel() if n == 8 else None), (0, 0, 0))
        self.assertEqual(self.state(), (False, False, True, True))
        self.configure()
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(self.state(), (False, False, False, False))
        self.assert_released()
        self.configure()
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(self.state(), (False, False, False, False))
        self.assert_released()

    def test_managed_and_settings_root_replacement_after_cleanup_refuses_mutation(self):
        for root in (self.uploads, self.persistent, self.hcls.store):
            with self.subTest(root=root.name):
                self.seed(); self.configure()
                saved = root.with_name(root.name + "-saved")
                def event(stage):
                    if stage == 7:
                        root.rename(saved); root.mkdir(mode=0o700 if root != self.persistent else 0o755)
                try:
                    self.assertEqual(self.run_owner(event), (0, 0, 0))
                    self.assertEqual(self.lib.uninst_status(), 503)
                    self.assertFalse(list(root.iterdir()))
                    self.assertTrue((saved / (self.name + ".json" if root == self.hcls.store else self.name)).exists())
                finally:
                    root.rmdir(); saved.rename(root)
                self.assertEqual(self.state(), (True, True, True, True))
                self.assert_released()

    def test_original_helper_save_and_forget_are_busy_during_each_managed_audit(self):
        script = self.work / self.name
        script.write_text("#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# " +
                          json.dumps(writers.helper_tests.SCHEMA) + "\n# LX06-EXTENSION-END\nexit 2\n")
        script.chmod(0o600)
        count = []
        def review(scope):
            for command in ("save", "forget"):
                result = subprocess.run([str(self.hcls.binary), command, str(script)],
                                        input=b'{"action":"save","values":{"model":"racing"}}', capture_output=True)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(result.stderr, b"")
                count.append(command)
            return 0
        self.assertEqual(self.run_owner(review=review), (0, 1, 0))
        self.assertEqual(len(count), 12)
        self.assert_released()

    def test_recursive_tree_limit_failure_retains_settings_and_metadata(self):
        deep = self.backup / self.name
        for i in range(18): deep = deep / ("level" + str(i))
        deep.mkdir(parents=True)
        (deep / "keep").write_text("synthetic")
        self.assertEqual(self.run_owner(), (0, 0, 0))
        self.assertEqual(self.state(), (False, False, True, True))
        self.assertTrue((deep / "keep").exists())
        self.assertEqual(self.lib.uninst_status(), 503)
        self.assert_released()

    def test_tree_symlink_is_removed_without_touching_target(self):
        sentinel = self.work / "sentinel"
        sentinel.write_text("outside management tree")
        self.addCleanup(sentinel.unlink, missing_ok=True)
        (self.backup / self.name / "link").symlink_to(sentinel)
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(sentinel.read_text(), "outside management tree")
        self.assertFalse((self.backup / self.name).exists())
        self.assert_released()

    def test_late_cancel_after_final_metadata_commit_does_not_rewrite_success(self):
        def event(stage):
            if stage == 10: self.lib.uninst_cancel()
        self.assertEqual(self.run_owner(event), (0, 1, 0))
        self.assertTrue(self.response()["ok"])
        self.assertEqual(self.state(), (False, False, False, False))
        self.assert_released()

    def test_fsync_faults_report_exact_partial_states_and_settings_uncertainty(self):
        snapshots = []
        self.assertEqual(self.run_owner(lambda n: snapshots.append((n - 1000, self.state())) if n >= 1000 else None), (0, 1, 0))
        settings_sync = next(n for n, state in snapshots if state == (False, False, False, True))
        candidate_sync = next(n for n, state in snapshots if state == (False, True, True, True))
        self.seed(); self.configure(fault=candidate_sync)
        self.assertEqual(self.run_owner(), (0, 0, 0))
        self.assertEqual(self.state(), (False, True, True, True))
        self.assertEqual(self.lib.uninst_status(), 503)
        self.assert_released()
        self.seed(); self.configure(fault=settings_sync)
        self.assertEqual(self.run_owner(), (0, 1, 1))
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertTrue(self.response()["ok"])
        self.assert_released()
        self.seed(); self.configure(fault=settings_sync + 1)  # original metadata temp fsync
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(self.state(), (False, False, False, True))
        self.assertEqual(self.lib.uninst_status(), 503)
        self.assert_released()

    def test_cancel_after_settings_unlink_preserves_partial_result_for_explicit_reread(self):
        def event(stage):
            if stage >= 1000 and not self.record.exists() and "uninstall.sh|" in self.meta.read_text():
                self.lib.uninst_cancel()
        self.assertEqual(self.run_owner(event), (0, 1, 0))
        self.assertEqual(self.state(), (False, False, False, True))
        self.assertEqual(self.lib.uninst_status(), 503)
        self.assert_released()

    def test_native_cycles_and_sanitizers_do_not_leak_fds(self):
        for binary in (self.uninstall_runner, self.uninstall_sanitized):
            self.seed()
            result = subprocess.run([str(binary)], capture_output=True, text=True,
                                    env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertEqual(result.stderr, "")
            self.assertIn("20 original uninstall owners", result.stdout)

    def test_source_drift_existing_output_and_non_tmp_paths_are_rejected(self):
        with self.assertRaises(ValueError):
            self.extractor.extract(self.webd, self.work / "web-uninstall.generated.h", self.logs, self.oldlogs, self.backup)
        with self.assertRaises(ValueError):
            self.extractor.extract(self.webd, self.work / "new.h", "/var/unsafe", self.oldlogs, self.backup)
        drift = self.work / "drift.c"; drift.write_bytes(self.webd.read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            self.extractor.extract(drift, self.work / "new.h", self.logs, self.oldlogs, self.backup)
        flags = [f for f in self.uninstall_flags if not f.startswith("-DLX06_SETTINGS_DRAFT_FIXTURE")]
        result = subprocess.run([*flags, "-DWEB_UNINSTALL_NO_MAIN", "-fsyntax-only", str(self.uninstall_wrapper)],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
