"""T21/T24 pinned original webd managed writers, private TMP wiring only."""
import ctypes as C
import fcntl
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import unittest

import test_ctl_helper_draft as helper_tests
sys.path.insert(0, str(helper_tests.ROOT / "kws/lx06-installer/scripts/bridge-generator"))
import owner_transaction_draft as owner_api
import form_codec_draft as form_api
import test_generator_preflight_draft as matcher_tests

DRAFT = helper_tests.DRAFT
spec = importlib.util.spec_from_file_location("web_extract", DRAFT / "extract-web-writers.py")
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)
GATE = C.CFUNCTYPE(C.c_int, C.c_void_p)
REVIEW = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_int, C.c_char_p, C.c_void_p, C.c_size_t, C.c_void_p)


class WebWriter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper_tests.CtlHelper.setUpClass()
        cls.addClassCleanup(helper_tests.CtlHelper.tearDownClass)
        cls.hcls = helper_tests.CtlHelper
        matcher_tests.GeneratorPreflight.setUpClass()
        cls.addClassCleanup(matcher_tests.GeneratorPreflight.doClassCleanups)
        cls.matcher = matcher_tests.GeneratorPreflight.owner
        cls.k4 = matcher_tests.GeneratorPreflight.k4
        cls.work = cls.hcls.work
        cls.uploads, cls.persistent, cls.metadata = [cls.work / n for n in ("uploads", "persistent", "metadata")]
        cls.webd = helper_tests.ROOT / "kws/lx06-installer/hooks/webd/webd.c"
        cls.pins = extractor.extract(cls.webd, cls.work / "web-writers.generated.h",
                                     cls.uploads, cls.persistent, cls.metadata)
        cls.wrapper = cls.work / "web-wrapper.c"
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
                               '#undef main\n#include "ctl-owner.inc"\n#include "ctl-writer.inc"\n'
                               '#include "ctl-bootstrap.inc"\n#include "web-writers.generated.h"\n'
                               '#include "ctl-web-writer.inc"\n#include "test-web-writer.c"\n')
        cls.sources = [str(cls.wrapper), *cls.hcls.sources[1:]]
        cls.library, cls.runner, cls.sanitized = [cls.work / n for n in ("web.so", "web-runner", "web-sanitized")]
        for target, extra in ((cls.library, ["-fPIC", "-shared", "-DWEB_WRITER_NO_MAIN"]),
                              (cls.runner, []), (cls.sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                                                               "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.hcls.flags, *extra, *cls.sources, "-Wl,--wrap=fsync", "-o", str(target)],
                                    capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(result.stderr)

    def setUp(self):
        for root, mode in ((self.uploads, 0o700), (self.persistent, 0o755), (self.metadata, 0o755)):
            if root.exists(): shutil.rmtree(root)  # class-owned TemporaryDirectory only
            root.mkdir(mode=mode)
        self.lib = C.CDLL(str(self.library))
        self.lib.web_writer_run.argtypes = [C.c_int, C.c_char_p, C.c_void_p, C.c_size_t,
                                            REVIEW, C.c_void_p, GATE, C.c_void_p, C.POINTER(C.c_int)]
        self.lib.web_writer_run.restype = C.c_int
        self.lib.web_writer_candidate_view.argtypes = [C.c_void_p, C.c_void_p]
        self.lib.web_writer_candidate_view.restype = C.c_int
        self.lib.web_test_fault(0)
        self.name = "managed.sh"
        self.meta = self.metadata / ".appmeta"

    def run_writer(self, operation=1, name=None, data=b"#!/bin/sh\nexit 2\n", review=None, gate=None):
        errors, seen = [], []
        def audit(scope, op, target, content, length, ctx):
            try:
                seen.append((op, target, C.string_at(content, length) if content else None))
                return review(scope) if review else 0
            except BaseException as error:
                errors.append(error)
                return 1
        def check(ctx):
            try:
                return gate()
            except BaseException as error:
                errors.append(error)
                return 1
        result = C.c_int(777)
        rc = self.lib.web_writer_run(operation, (name or self.name).encode(), data, len(data) if data else 0,
                                    REVIEW(audit), None, GATE(check) if gate else GATE(), None, C.byref(result))
        if errors: raise errors[0]
        return rc, result.value, seen

    def test_real_upload_normalizes_once_and_reaudits_exact_written_bytes_under_original_lock(self):
        content = b"#!/bin/sh\r\n# fixture\r\nexit 2\r\n"
        def review(scope):
            with (self.hcls.store / ".lock").open("rb") as lock:
                with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertFalse((self.uploads / self.name).exists())
            return 0
        rc, result, seen = self.run_writer(data=content, review=review)
        self.assertEqual((rc, result), (0, 0))
        self.assertEqual(seen, [(1, self.name.encode(), content.replace(b"\r", b""))])
        self.assertEqual((self.persistent / self.name).read_bytes(), seen[0][2])
        self.assertEqual((self.persistent / self.name).stat().st_mode & 0o777, 0o755)
        self.assertFalse((self.uploads / self.name).exists())
        self.assertTrue(self.meta.read_text().startswith(self.name + "|"))
        self.assertFalse((self.metadata / ".deploy.lock").exists())
        self.assertGreaterEqual(self.lib.web_test_active_syncs(), 7)
        self.assertEqual(self.lib.web_test_lock_errors(), 0)

    def test_elf_bytes_stay_exact_and_reupload_preserves_user_settings_record(self):
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"model":"user","opaque":"fixture_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600)
        self.addCleanup(record.unlink, missing_ok=True)
        inode = record.stat().st_ino
        for content in (b"\x7fELF\r\n\0fixture", b"#!/bin/sh\r\n# changed default\r\nexit 2\r\n"):
            self.assertEqual(self.run_writer(data=content)[:2], (0, 0))
            expected = content if content.startswith(b"\x7fELF") else content.replace(b"\r", b"")
            self.assertEqual((self.persistent / self.name).read_bytes(), expected)
            self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))

    def test_original_metadata_rmw_order_refresh_and_managed_remove(self):
        self.meta.write_text("first.sh|1\nmanaged.sh|2\nlast.sh|3\n")
        self.assertEqual(self.run_writer()[:2], (0, 0))
        self.assertEqual(self.meta.read_text().splitlines()[:2], ["first.sh|1", "last.sh|3"])
        (self.uploads / self.name).write_bytes(b"shadow")
        self.assertEqual(self.run_writer(2, data=None)[:2], (0, 0))
        self.assertEqual(self.meta.read_text(), "first.sh|1\nlast.sh|3\n")
        self.assertFalse((self.uploads / self.name).exists())
        self.assertFalse((self.persistent / self.name).exists())
        self.assertEqual(self.run_writer(2, data=None)[:2], (0, 0))

    def test_busy_settings_and_deploy_locks_refuse_without_review_or_mutation(self):
        self.assertEqual(self.run_writer()[:2], (0, 0))
        before = self.meta.read_bytes(), (self.persistent / self.name).read_bytes()
        with (self.hcls.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.run_writer(data=b"replacement"), (-1, 777, []))
        marker = self.metadata / ".deploy.lock"
        marker.write_bytes(b"other.sh\n"); marker.chmod(0o600)
        self.assertEqual(self.run_writer(), (-1, 777, []))
        self.assertEqual(marker.read_bytes(), b"other.sh\n")
        self.assertEqual((self.meta.read_bytes(), (self.persistent / self.name).read_bytes()), before)

    def test_review_rejection_and_cancellation_do_not_write_managed_candidates(self):
        self.assertEqual(self.run_writer(review=lambda scope: 1)[:2], (0, -1))
        self.assertEqual(self.run_writer(gate=lambda: 1), (-2, 777, []))
        cancelled = []
        self.assertEqual(self.run_writer(review=lambda scope: cancelled.append(1) or 0,
                                         gate=lambda: bool(cancelled))[:2], (0, -1))
        self.assertFalse(self.meta.exists())
        self.assertFalse(list(self.uploads.iterdir()))
        self.assertFalse(list(self.persistent.iterdir()))

    def test_cancellation_at_real_temp_fsync_refuses_rename_and_cleans_temporary(self):
        def gate():
            return any(p.name.startswith(".webd-") for p in self.uploads.iterdir())
        self.assertEqual(self.run_writer(gate=gate)[:2], (0, -1))
        self.assertFalse(list(self.uploads.iterdir()))
        self.assertFalse(list(self.persistent.iterdir()))
        self.assertFalse(self.meta.exists())

    def test_late_cancel_preserves_partial_deployment_and_does_not_retry(self):
        # Reject the metadata rename after the real persistent rename succeeded.
        def gate():
            return (self.persistent / self.name).exists()
        self.assertEqual(self.run_writer(gate=gate)[:2], (0, -1))
        self.assertEqual((self.persistent / self.name).read_bytes(), b"#!/bin/sh\nexit 2\n")
        self.assertTrue((self.uploads / self.name).exists())
        self.assertFalse(self.meta.exists())
        self.assertFalse(list(self.metadata.glob(".webd-*")))

    def test_final_unlink_commit_is_not_relabelled_cancelled(self):
        audited = []
        def gate():
            # This condition becomes true only after the final actual unlink.
            return bool(audited and self.meta.exists() and not (self.uploads / self.name).exists())
        self.assertEqual(self.run_writer(review=lambda scope: audited.append(1) or 0, gate=gate)[:2], (0, 0))
        self.assertTrue(gate())
        self.assertTrue((self.persistent / self.name).exists())
        self.assertFalse((self.uploads / self.name).exists())

    def test_directory_sync_errors_after_each_commit_preserve_exact_partial_state(self):
        # Original sequence: deploy 2 syncs, bootstrap 3; tmp 2, persistent 2,
        # metadata 2, tmp removal 1. Inject AFTER the real directory fsync.
        for fault, upload, persistent, metadata in ((7, True, False, False),
                                                   (9, True, True, False),
                                                   (11, True, True, True),
                                                   (12, False, True, True)):
            with self.subTest(fault=fault):
                for root in (self.uploads, self.persistent, self.metadata):
                    for file in root.iterdir(): file.unlink()
                self.lib.web_test_fault(fault)
                self.assertEqual(self.run_writer()[:2], (0, -1))
                self.assertEqual((self.uploads / self.name).exists(), upload)
                self.assertEqual((self.persistent / self.name).exists(), persistent)
                self.assertEqual(self.meta.exists(), metadata)
                self.assertEqual(self.lib.web_test_lock_errors(), 0)
                self.assertFalse((self.metadata / ".deploy.lock").exists())

    def test_actual_upload_bootstraps_missing_store_with_existing_parent(self):
        retired = self.work / "retired-settings"
        self.hcls.store.rename(retired)
        try:
            self.assertEqual(self.run_writer()[:2], (0, 0))
            self.assertEqual(self.hcls.store.stat().st_mode & 0o777, 0o700)
            self.assertEqual(sorted(p.name for p in self.hcls.store.iterdir()), [".lock"])
        finally:
            shutil.rmtree(self.hcls.store); retired.rename(self.hcls.store)

    def test_reentrant_writer_is_refused_and_does_not_release_outer_lock(self):
        def review(scope):
            self.assertEqual(self.run_writer(name="nested.sh"), (-1, 777, []))
            with (self.hcls.store / ".lock").open("rb") as lock:
                with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return 0
        self.assertEqual(self.run_writer(review=review)[:2], (0, 0))
        self.assertFalse((self.persistent / "nested.sh").exists())

    def test_path_replacement_after_audit_is_refused_without_touching_replacement(self):
        retired = self.work / "retired-uploads"
        def review(scope):
            self.uploads.rename(retired); self.uploads.mkdir(mode=0o700)
            return 0
        try:
            self.assertEqual(self.run_writer(review=review)[:2], (0, -1))
            self.assertFalse(list(self.uploads.iterdir()))
            self.assertFalse(list(retired.iterdir()))
        finally:
            self.uploads.rmdir(); retired.rename(self.uploads)

    def test_real_helper_save_and_forget_refuse_inside_review_scope(self):
        h = self.hcls("test_show_missing_store_has_no_write_or_defaults_persisted")
        h.setUp()
        self.addCleanup(h.script.unlink, missing_ok=True)
        def review(scope):
            h.invoke("save", dict(action="save", values=dict(model="new", opaque="")), rc=2)
            h.invoke("forget", rc=2)
            return 0
        self.assertEqual(self.run_writer(review=review)[:2], (0, 0))
        h.invoke("save", dict(action="save", values=dict(model="new", opaque="")))
        self.addCleanup(h.path.unlink, missing_ok=True)

    def test_existing_native_overlay_k4_and_c_matcher_consume_actual_upload_candidate(self):
        header = "# LX06-PHONE-APPS: demo\n# LX06-EXIT-DEMO: 退出\n# LX06-DEMO-CTL: 默认 => stop\n"
        record = self.hcls.store / (self.name + ".json")
        record.write_text(json.dumps({helper_tests.RESERVED: json.dumps({"LX06-DEMO-CTL": "用户说法 => stop"}),
                                      "opaque": "fixture_private_field"}))
        record.chmod(0o600)
        self.addCleanup(record.unlink, missing_ok=True)
        before = record.read_bytes()
        reports = []
        def review(scope):
            out = C.create_string_buffer(65537)
            self.assertEqual(self.lib.web_writer_candidate_view(scope, out), 0)
            public = json.loads(out.value)
            self.assertEqual(public["apps"][0]["rows"], ["用户说法 => stop"])
            self.assertNotIn(b"fixture_private_field", out.value)
            views = owner_api.candidate_views(public, self.name, self.k4, {"demo": "command"})
            report = form_api.review(views, [], self.matcher)
            reports.append(report)
            return 0 if report["saveable"] else 1
        content = ("#!/bin/sh\r\n" + header.replace("\n", "\r\n") + "exit 2\r\n").encode()
        self.assertEqual(self.run_writer(data=content, review=review)[:2], (0, 0))
        self.assertFalse(reports[-1]["runtime_authorized"])
        # Current user CTL collides with the newly uploaded exit declaration.
        changed = content.replace("退出".encode(), "用户说法".encode())
        self.assertEqual(self.run_writer(data=changed, review=review)[:2], (0, -1))
        self.assertFalse(reports[-1]["saveable"])
        self.assertEqual((self.persistent / self.name).read_bytes(), content.replace(b"\r", b""))
        self.assertEqual(record.read_bytes(), before)
        out = C.create_string_buffer(b"sentinel", 65537)
        self.assertEqual(self.lib.web_writer_candidate_view(None, out), -1)
        self.assertEqual(out.value, b"sentinel")

    def test_independent_process_upload_remove_contend_with_native_transaction_review(self):
        h = self.hcls("test_show_missing_store_has_no_write_or_defaults_persisted")
        h.setUp()
        self.addCleanup(h.script.unlink, missing_ok=True)
        self.addCleanup(h.path.unlink, missing_ok=True)
        session = owner_api.NativeTransaction(self.library, h.work, h.script.name)
        self.addCleanup(session.close)
        session.load()
        def contender(op):
            result = subprocess.run([str(self.runner), str(op), self.name, "fixture"],
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            return result.stdout.strip()
        def review(candidate):
            for op in (1, 2): self.assertEqual(contender(op), "-1 777 0")
            return True
        session.write(dict(action="ctl-save", body=dict(version=1, values={"LX06-DEMO-CTL": "测试 => stop"})), review)
        self.assertEqual(contender(1), "0 0 0")
        self.assertEqual(contender(2), "0 0 0")

    def test_each_real_fsync_failure_retains_original_outcome_and_releases_locks(self):
        # First successful run determines exact original call count.
        self.assertEqual(self.run_writer()[:2], (0, 0))
        calls = self.lib.web_test_syncs()
        self.assertGreaterEqual(calls, 12)
        for fault in range(1, calls + 1):
            self.lib.web_test_fault(fault)
            rc, value, seen = self.run_writer(data=b"new fixture")
            # deploy lock release is best effort in original production code.
            if rc == 0 and value == 0: self.assertTrue(seen)
            elif seen: self.assertEqual((rc, value), (0, -1))
            else: self.assertNotEqual(rc, 0); self.assertEqual(value, 777)
            self.assertEqual(self.lib.web_test_lock_errors(), 0)
            self.assertFalse((self.metadata / ".deploy.lock").exists())
            self.assertFalse(list(self.uploads.glob(".webd-*")))
            self.assertFalse(list(self.persistent.glob(".webd-*")))
            self.lib.web_test_fault(0)
            self.assertEqual(self.run_writer()[:2], (0, 0))  # explicit new caller attempt

    def test_twenty_cycles_no_fd_growth_and_asan_ubsan_real_mutations(self):
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            self.assertEqual(self.run_writer()[:2], (0, 0))
            self.assertEqual(self.run_writer(2, data=None)[:2], (0, 0))
            self.assertEqual(self.run_writer(gate=lambda: 1)[:2], (-2, 777))
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)
        result = subprocess.run([str(self.sanitized)], capture_output=True, text=True, timeout=30,
                                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=1",
                                     "UBSAN_OPTIONS": "halt_on_error=1"})
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertIn("20 real managed", result.stdout)

    def test_source_pins_extraction_boundary_and_fixture_guard(self):
        self.assertEqual(set(self.pins), set(extractor.FUNCTIONS))
        generated = (self.work / "web-writers.generated.h").read_text()
        self.assertNotIn("h_apps_upload(", generated)
        self.assertNotIn("h_apps_uninstall(", generated)
        self.assertIn("web_guarded_renameat(dir, tmp, dir, name)", generated)
        with self.assertRaisesRegex(ValueError, "must be new"):
            extractor.extract(self.webd, self.work / "web-writers.generated.h", self.uploads, self.persistent, self.metadata)
        altered = self.work / "altered-webd.c"
        altered.write_bytes(self.webd.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "source drift"):
            extractor.extract(altered, self.work / "unused.h", self.uploads, self.persistent, self.metadata)
        result = subprocess.run(["gcc", "-x", "c", "-c", str(DRAFT / "ctl-web-writer.inc"),
                                 "-o", str(self.work / "forbidden.o")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("web writer adapter is fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
