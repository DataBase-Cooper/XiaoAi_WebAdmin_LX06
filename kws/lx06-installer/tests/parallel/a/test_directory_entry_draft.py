"""T24 immediate directory-entry identity, actual native owner and catalog.

Only synthetic private TMP trees; no production handler, devices or network.
"""
import ctypes as C
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_catalog_review_draft as catalog_tests
import test_ctl_owner_draft as native_tests
import test_ctl_helper_draft as helper_tests
import review_transaction_draft as review_api
from owner_transaction_draft import NativeTransaction
from settings_draft import Invalid


class DirectoryEntryReview(unittest.TestCase):
    setUpClass = classmethod(native_tests.CtlOwner.setUpClass.__func__)
    setUp = catalog_tests.CatalogReview.setUp
    request = staticmethod(native_tests.CtlOwner.request)
    acquire_external = catalog_tests.CatalogReview.acquire_external
    assert_locked = catalog_tests.CatalogReview.assert_locked
    assert_clean = catalog_tests.CatalogReview.assert_clean
    peer = catalog_tests.CatalogReview.peer
    save = catalog_tests.CatalogReview.save

    def replace_entry(self, kind):
        retired = self.uploads.with_name(self.uploads.name + ".retired")
        self.uploads.rename(retired)
        if kind == "same_bytes":
            shutil.copytree(retired, self.uploads)
        elif kind == "symlink":
            self.uploads.symlink_to(retired, target_is_directory=True)
        elif kind != "absent":
            raise AssertionError(kind)
        return retired

    def test_replaced_directory_requires_new_session_even_with_identical_files(self):
        self.peer()
        self.replace_entry("same_bytes")
        with self.assertRaisesRegex(Invalid, "owner_load_refused"):
            self.session.load()
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        self.assertFalse(self.external)  # fails before any owner callback
        self.assert_clean()
        self.session.close()
        self.session = NativeTransaction(self.library, self.uploads, self.h.script.name)
        self.addCleanup(self.session.close)
        self.session.load()
        self.provider.native = self.reviewed.native = self.session
        self.save()
        self.assertTrue(self.h.path.exists())

    def test_missing_named_entry_refuses_before_audit(self):
        self.replace_entry("absent")
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        self.assertFalse(self.external)
        self.assert_clean()

    def test_symlink_replacement_is_not_followed_by_old_or_new_session(self):
        self.replace_entry("symlink")
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            with self.assertRaisesRegex(Invalid, "owner_directory") as cm:
                NativeTransaction(self.library, self.uploads, self.h.script.name)
            self.assertNotIn(str(self.uploads), str(cm.exception))
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)
        self.assert_clean()

    def test_catalog_rechecks_entry_after_review_and_releases_all_leases(self):
        self.peer()
        original = review_api.review
        def change(*args, **kwargs):
            report = original(*args, **kwargs)
            self.replace_entry("same_bytes")
            return report
        with patch.object(review_api, "review", side_effect=change):
            with self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                self.save()
        self.assertEqual(len(self.external), 1)
        self.assert_clean()

    def test_native_target_guard_covers_callers_without_catalog_provider(self):
        def audit(_):
            self.replace_entry("same_bytes")
            return True
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit)
        self.assert_clean()

    def test_native_guard_checks_again_after_owner_gate_callback(self):
        audited = []
        def audit(_):
            audited.append(True)
            return True
        def gate():
            if audited:
                self.replace_entry("same_bytes")
            return True
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit, gate=gate)
        self.assert_clean()

    def test_noop_and_restore_do_not_bypass_entry_checks(self):
        self.save()
        before, inode = self.h.path.read_bytes(), self.h.path.stat().st_ino
        for request in (self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                        self.request(keys=["LX06-DEMO-CTL"])):
            with self.subTest(action=request["action"]):
                def audit(_):
                    self.replace_entry("absent")
                    return True
                with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
                    self.session.write(request, audit)
                retired = self.uploads.with_name(self.uploads.name + ".retired")
                retired.rename(self.uploads)
                self.assertEqual(self.h.path.stat().st_ino, inode)
                self.assert_clean(before)

    def test_catalog_retains_anchor_and_original_lock_until_explicit_release(self):
        self.peer()
        held = []
        def audit(_):
            held.append(self.session.acquire_catalog())
            return True
        try:
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit)
            self.session.close()
            self.assertTrue(held[0].current())
            self.assert_locked()
            self.replace_entry("absent")
            self.assertFalse(held[0].current())
            with self.assertRaisesRegex(Invalid, "catalog_changed"):
                held[0].public_views()
        finally:
            for lease in held:
                lease.release()
                lease.release()
        self.assert_clean(self.h.path.read_bytes())

    def test_native_anchored_arguments_refuse_atomically_and_old_abi_still_works(self):
        lib = self.session.lib
        for parent, entry in ((-1, self.session.entry), (self.session.parent, None),
                              (self.session.parent, b".."), (self.session.parent, b"a/b"),
                              (self.session.parent, b"x" * 256), (self.session.parent, b"missing")):
            out, revision = C.create_string_buffer(b"x" * 8193), C.c_void_p()
            self.assertNotEqual(lib.ctl_owner_load_at(self.session.dir, parent, entry,
                                                     self.session.name, C.byref(revision), out), 0)
            self.assertEqual(out.raw[:8193], b"x" * 8193)
            self.assertFalse(revision)
        out, revision = C.create_string_buffer(8193), C.c_void_p()
        self.assertEqual(lib.ctl_owner_load(self.session.dir, self.session.name, C.byref(revision), out), 0)
        lib.ctl_owner_release(revision)

    def test_repeated_anchored_session_lifetimes_do_not_leak_parent_fds(self):
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            session = NativeTransaction(self.library, self.uploads, self.h.script.name)
            try:
                session.load()
            finally:
                session.close()
                session.close()
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)

    def test_native_sanitizer_refuses_entry_changes_after_temp_fsync(self):
        runner = self.h.work / "entry-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(helper_tests.DRAFT / "test-ctl-catalog.c"),
                        "-Wl,--wrap=fsync", "-o", str(runner)], check=True, capture_output=True)
        for mode in range(5, 8):
            self.peer()
            result = subprocess.run([str(runner), str(self.uploads), self.h.script.name, str(mode)],
                                    capture_output=True, text=True,
                                    env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                             UBSAN_OPTIONS="halt_on_error=1"))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout + result.stderr, "")
            if mode == 6:
                self.uploads.rmdir()  # deliberately empty synthetic replacement
            elif mode == 7:
                self.uploads.unlink()  # synthetic symlink, never recurse/follow
            retired = Path(str(self.uploads) + ".retired")
            retired.rename(self.uploads)
            self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["rows"], ["go19 => stop"])
            self.h.path.unlink()
            self.assert_clean()


if __name__ == "__main__":
    unittest.main()
