"""T24 settings root lifetime using actual native edits and private TMP data."""
import ctypes as C
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_selection_catalog_draft as selection_tests
import test_catalog_review_draft as catalog_tests
import test_ctl_helper_draft as helper_tests
import review_transaction_draft as review_api
from settings_draft import Invalid


class StoreRoot(unittest.TestCase):
    setUpClass = classmethod(selection_tests.SelectionCatalog.setUpClass.__func__)
    setUp = selection_tests.SelectionCatalog.setUp
    request = staticmethod(selection_tests.SelectionCatalog.request)
    new_session = selection_tests.SelectionCatalog.new_session
    acquire_external = selection_tests.SelectionCatalog.acquire_external
    save = selection_tests.SelectionCatalog.save
    peer = selection_tests.SelectionCatalog.peer

    def retire_store(self, kind="copy"):
        retired = self.h.store.with_name("settings.retired")
        self.h.store.rename(retired)
        def restore():
            if self.h.store.is_symlink():
                self.h.store.unlink()
            elif self.h.store.exists():
                shutil.rmtree(self.h.store)
            retired.rename(self.h.store)
        self.addCleanup(restore)
        if kind == "copy":
            shutil.copytree(retired, self.h.store)
        elif kind == "empty":
            self.h.store.mkdir(mode=0o700)
        elif kind == "symlink":
            self.h.store.symlink_to(retired, target_is_directory=True)
        elif kind != "absent":
            raise AssertionError(kind)
        return retired

    def test_same_byte_store_replacement_before_write_requires_explicit_reload(self):
        self.save()
        before = self.h.path.read_bytes()
        retired = self.retire_store()
        self.assertEqual(self.h.path.read_bytes(), before)
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertEqual(len(self.external), 1)  # old revision fails before audit
        self.assertEqual((retired / self.h.path.name).read_bytes(), before)
        self.assertEqual(self.h.path.read_bytes(), before)
        self.session.load()  # explicit load accepts a new safe root
        self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertEqual((retired / self.h.path.name).read_bytes(), before)
        self.assertNotEqual(self.h.path.read_bytes(), before)

    def test_empty_replacement_does_not_create_a_lock_before_refusal(self):
        self.retire_store("empty")
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        self.assertEqual(list(self.h.store.iterdir()), [])
        self.assertFalse(self.external)

    def test_symlink_settings_entry_is_never_followed_by_native_reload(self):
        retired = self.retire_store("symlink")
        with self.assertRaisesRegex(Invalid, "owner_load_refused"):
            self.session.load()
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        self.assertFalse((retired / self.h.path.name).exists())

    def test_settings_ancestor_symlink_is_refused_even_when_it_reaches_same_store(self):
        # Script/root fds survive; old settings_dir() follows intermediate
        # links. The new chain must reject even an alias to the exact old inode.
        parent = self.h.work
        retired = parent.with_name(parent.name + ".retired")
        parent.rename(retired)
        parent.symlink_to(retired, target_is_directory=True)
        def restore():
            parent.unlink()
            retired.rename(parent)
        self.addCleanup(restore)
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            with self.assertRaisesRegex(Invalid, "owner_load_refused"):
                self.session.load()
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        self.assertFalse(self.external)
        self.assertFalse(self.h.path.exists())

    def test_settings_ancestor_rename_cannot_commit_to_detached_tree(self):
        parent = self.h.work
        retired = parent.with_name(parent.name + ".retired")
        parent.rename(retired)
        self.addCleanup(retired.rename, parent)
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        self.assertFalse((retired / "settings" / self.h.path.name).exists())
        self.assertFalse(self.external)

    def test_settings_directory_mode_change_invalidates_revision(self):
        self.h.store.chmod(0o750)
        self.addCleanup(self.h.store.chmod, 0o700)
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.save()
        self.assertFalse(self.h.path.exists())
        self.assertFalse(self.external)

    def test_selected_catalog_rechecks_store_after_review_and_releases_owners(self):
        self.peer(self.uploads, "peer.sh", "对端入口")
        original = review_api.review
        retired = []
        def change(*args, **kwargs):
            report = original(*args, **kwargs)
            retired.append(self.retire_store())
            return report
        with patch.object(review_api, "review", side_effect=change):
            with self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                self.save()
        self.assertEqual(self.external[0].releases, 1)
        self.assertFalse((retired[0] / self.h.path.name).exists())
        self.assertFalse(self.h.path.exists())

    def test_target_guard_rechecks_store_after_owner_gate_without_catalog(self):
        audited = []
        def audit(_):
            audited.append(True)
            return True
        def gate():
            if audited:
                self.retire_store()
            return True
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit, gate=gate)
        self.assertFalse(self.h.path.exists())

    def test_noop_and_restore_cannot_bypass_native_store_guard(self):
        self.save()
        before = self.h.path.read_bytes()
        for request in (self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                        self.request(keys=["LX06-DEMO-CTL"])):
            with self.subTest(action=request["action"]):
                def audit(_):
                    self.h.store.chmod(0o750)
                    return True
                try:
                    with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
                        self.session.write(request, audit)
                finally:
                    self.h.store.chmod(0o700)
                self.assertEqual(self.h.path.read_bytes(), before)
                self.assertFalse(list(self.h.store.glob(".*.new")))

    def test_selected_catalog_retains_chain_and_lock_after_revision_close(self):
        held = []
        def audit(_):
            held.append(self.session.acquire_catalog())
            return True
        try:
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit)
            self.session.close()  # frees revision, catalog must own root lifetime
            self.assertTrue(held[0].current())
            catalog_tests.CatalogReview.assert_locked(self)
            self.retire_store()
            self.assertFalse(held[0].current())
            with self.assertRaisesRegex(Invalid, "catalog_changed"):
                held[0].public_views()
        finally:
            for lease in held:
                lease.release()
                lease.release()

    def test_repeated_reloads_and_failed_writes_do_not_leak_chain_fds(self):
        self.save()
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            self.session.load()
            self.save()
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)
        self.retire_store()
        for _ in range(20):
            with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
                self.save()
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)

    def test_native_sanitizer_store_changes_after_temp_fsync_refuse_atomically(self):
        runner = self.h.work / "store-root-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(helper_tests.DRAFT / "test-ctl-store-root.c"),
                        "-Wl,--wrap=fsync", "-o", str(runner)], check=True, capture_output=True)
        for mode in range(1, 5):
            result = subprocess.run([str(runner), str(self.uploads), self.h.script.name, str(mode)],
                                    capture_output=True, text=True,
                                    env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                             UBSAN_OPTIONS="halt_on_error=1"))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout + result.stderr, "")
            self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["rows"], ["go19 => stop"])
            self.h.path.unlink()
            self.assertFalse(list(self.h.store.glob(".*.new")))


if __name__ == "__main__":
    unittest.main()
