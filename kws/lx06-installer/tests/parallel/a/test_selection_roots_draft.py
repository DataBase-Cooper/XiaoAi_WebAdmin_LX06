"""T24 absolute script/metadata ancestry in real native transactions."""
import ctypes as C
import os
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_selection_catalog_draft as selection_tests
import test_catalog_review_draft as catalog_tests
import test_ctl_helper_draft as helper_tests
import review_transaction_draft as review_api
import selection_catalog_draft as api
from settings_draft import Invalid


class SelectionRoots(unittest.TestCase):
    setUpClass = classmethod(selection_tests.SelectionCatalog.setUpClass.__func__)
    setUp = selection_tests.SelectionCatalog.setUp
    request = staticmethod(selection_tests.SelectionCatalog.request)
    new_session = selection_tests.SelectionCatalog.new_session
    acquire_external = selection_tests.SelectionCatalog.acquire_external
    save = selection_tests.SelectionCatalog.save

    def move_root(self, name):
        root = getattr(self, name)
        parent = self.base / (name + "-parent")
        parent.mkdir(mode=0o700)
        moved = parent / root.name
        root.rename(moved)
        setattr(self, name, moved)
        if name == "metadata":
            self.meta = moved / ".appmeta"
        return parent

    def retire(self, parent, replacement="symlink"):
        retired = parent.with_name(parent.name + ".retired")
        parent.rename(retired)
        def restore():
            if not retired.exists():
                return
            if parent.is_symlink():
                parent.unlink()
            elif parent.exists():
                shutil.rmtree(parent)
            retired.rename(parent)
        self.addCleanup(restore)
        if replacement == "symlink":
            parent.symlink_to(retired, target_is_directory=True)
        elif replacement == "copy":
            shutil.copytree(retired, parent)
        elif replacement == "empty":
            parent.mkdir(mode=0o700)
        elif replacement != "absent":
            raise AssertionError(replacement)
        return retired

    def test_nested_independent_roots_keep_original_save_and_reload_semantics(self):
        for name in ("persistent", "uploads", "metadata"):
            self.move_root(name)
        self.h.script = self.uploads / self.h.script.name
        self.new_session()
        self.save()
        self.session.load()
        self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["timeout"], "end")

    def test_initial_intermediate_symlinks_refuse_without_fd_growth_for_all_roots(self):
        for name in ("persistent", "uploads", "metadata"):
            with self.subTest(root=name):
                parent = self.move_root(name)
                retired = self.retire(parent)
                before = len(os.listdir("/proc/self/fd"))
                for _ in range(20):
                    with self.assertRaisesRegex(Invalid, "selection_open_refused"):
                        api.SelectedTransaction(self.library, self.persistent, self.uploads,
                                                self.metadata, self.h.script.name)
                self.assertEqual(len(os.listdir("/proc/self/fd")), before)
                parent.unlink()
                retired.rename(parent)

    def test_unsafe_ancestor_mode_refuses_constructor_without_fd_growth(self):
        parent = self.move_root("metadata")
        parent.chmod(0o777)
        self.addCleanup(parent.chmod, 0o700)
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            with self.assertRaisesRegex(Invalid, "selection_open_refused"):
                api.SelectedTransaction(self.library, self.persistent, self.uploads,
                                        self.metadata, self.h.script.name)
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)

    def test_detached_selected_ancestor_refuses_before_audit_or_write_and_reload(self):
        self.save()
        before = self.h.path.read_bytes()
        self.external.clear()
        self.retire(self.base)
        for _ in range(20):
            with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
                self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        with self.assertRaisesRegex(Invalid, "owner_load_refused"):
            self.session.load()
        self.assertFalse(self.external)
        self.assertEqual(self.h.path.read_bytes(), before)

    def test_metadata_only_ancestor_change_after_review_releases_external_lease(self):
        parent = self.move_root("metadata")
        self.new_session()
        original = review_api.review
        def change(*args, **kwargs):
            report = original(*args, **kwargs)
            self.retire(parent, "copy")  # same metadata bytes, new ancestor inode
            return report
        with patch.object(review_api, "review", side_effect=change):
            with self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                self.save()
        self.assertEqual(self.external[0].releases, 1)
        self.assertFalse(self.h.path.exists())

    def test_absent_persistent_root_still_pins_its_parent_ancestors(self):
        parent = self.move_root("persistent")
        self.persistent.rmdir()
        self.new_session()
        original = review_api.review
        def change(*args, **kwargs):
            report = original(*args, **kwargs)
            self.retire(parent, "empty")
            return report
        with patch.object(review_api, "review", side_effect=change):
            with self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                self.save()
        self.assertEqual(self.external[0].releases, 1)
        self.assertFalse(self.h.path.exists())

    def test_target_native_guard_rechecks_ancestor_after_owner_gate_without_catalog(self):
        audited = []
        def audit(_):
            audited.append(True)
            return True
        def gate():
            if audited:
                self.retire(self.base, "empty")
            return True
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit, gate=gate)
        self.assertFalse(self.h.path.exists())

    def test_noop_and_restore_recheck_target_ancestry_without_catalog(self):
        self.save()
        before = self.h.path.read_bytes()
        for request in (self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                        self.request(keys=["LX06-DEMO-CTL"])):
            with self.subTest(action=request["action"]):
                def audit(_):
                    self.base.chmod(0o750)
                    return True
                try:
                    with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
                        self.session.write(request, audit)
                finally:
                    self.base.chmod(0o700)
                self.assertEqual(self.h.path.read_bytes(), before)

    def test_catalog_retains_all_ancestor_chains_and_original_lock_after_form_close(self):
        parent = self.move_root("metadata")
        self.new_session()
        held = []
        def audit(_):
            held.append(self.session.acquire_catalog())
            return True
        try:
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit)
            self.session.close()
            self.assertTrue(held[0].current())
            catalog_tests.CatalogReview.assert_locked(self)
            self.retire(parent)
            self.assertFalse(held[0].current())
            with self.assertRaisesRegex(Invalid, "catalog_changed"):
                held[0].public_views()
        finally:
            for lease in held:
                lease.release()
                lease.release()

    def test_native_path_walk_validates_inputs_and_keeps_fds_on_partial_failures(self):
        lib = self.session.root_lib
        before = len(os.listdir("/proc/self/fd"))
        paths = (None, b"", b"relative", b"/tmp//bad", b"/tmp/../bad", b"/tmp/./bad",
                 os.fsencode(self.base) + b"/", b"/" + b"a" * 4096,
                 os.fsencode(self.base) + b"/" + b"x" * 256,
                 os.fsencode(self.metadata))  # wrong fd for otherwise safe path
        for _ in range(20):
            for path in paths:
                self.assertFalse(lib.ctl_path_root_open(path, self.session.dir))
        root_fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        try:
            handle = lib.ctl_path_root_open(b"/", root_fd)
            self.assertTrue(handle)
            lib.ctl_path_root_release(handle)
        finally:
            os.close(root_fd)
        lib.ctl_path_root_release(None)
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)

    def test_native_sanitizer_ancestor_faults_after_real_temp_fsync(self):
        runner = self.h.work / "selection-roots-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(helper_tests.DRAFT / "test-ctl-selection-roots.c"),
                        "-Wl,--wrap=fsync", "-o", str(runner)], check=True, capture_output=True)
        # Native runner uses a separate metadata parent, independent of target.
        self.move_root("metadata")
        for mode in range(1, 9):
            result = subprocess.run([str(runner), str(self.base), self.h.script.name, str(mode)],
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
