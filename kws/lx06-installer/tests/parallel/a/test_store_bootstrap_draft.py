"""T21 first-store preparation; original lock, private host paths, no devices."""
import ctypes as C
import fcntl
import json
import os
import shutil
import subprocess
import sys
import unittest

import test_ctl_helper_draft as helper_tests

ROOT, DRAFT = helper_tests.ROOT, helper_tests.DRAFT
sys.path.insert(0, str(ROOT / "kws/lx06-installer/scripts/bridge-generator"))
import owner_transaction_draft as owner_api

GATE = C.CFUNCTYPE(C.c_int, C.c_void_p)
MUTATION = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)


class StoreBootstrap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper_tests.CtlHelper.setUpClass()
        cls.addClassCleanup(helper_tests.CtlHelper.tearDownClass)
        cls.hcls = helper_tests.CtlHelper
        cls.wrapper = cls.hcls.work / "bootstrap-wrapper.c"
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
                               '#undef main\n#include "ctl-owner.inc"\n#include "ctl-writer.inc"\n'
                               '#include "ctl-bootstrap.inc"\n')
        cls.sources = [str(cls.wrapper), *cls.hcls.sources[1:], str(DRAFT / "test-ctl-bootstrap.c")]
        cls.library = cls.hcls.work / "bootstrap.so"
        cls.runner = cls.hcls.work / "bootstrap-runner"
        cls.sanitized = cls.hcls.work / "bootstrap-sanitized"
        for target, extra in ((cls.library, ["-fPIC", "-shared", "-DCTL_BOOTSTRAP_NO_MAIN"]),
                              (cls.runner, []), (cls.sanitized,
                               ["-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                                "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.hcls.flags, *extra, *cls.sources,
                                     "-Wl,--wrap=fsync", "-o", str(target)], capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(result.stderr)

    def setUp(self):
        self.store = self.hcls.store
        self.remove_store()
        self.addCleanup(self.remove_store)
        self.lib = C.CDLL(str(self.library))
        self.lib.ctl_store_prepare.argtypes, self.lib.ctl_store_prepare.restype = [GATE, C.c_void_p], C.c_int
        self.lib.bootstrap_test_fault.argtypes = [C.c_int]
        self.lib.bootstrap_test_sync_types.restype = C.c_char_p
        self.lib.ctl_writer_run.argtypes = [MUTATION, C.c_void_p, GATE, C.c_void_p, C.POINTER(C.c_int)]
        self.lib.ctl_writer_run.restype = C.c_int
        self.lib.bootstrap_test_fault(0)

    def remove_store(self):
        # This is the test class's own compile-time TemporaryDirectory leaf.
        assert self.store.parent == self.hcls.work and self.store.name == "settings"
        if self.store.is_symlink() or (self.store.exists() and not self.store.is_dir()):
            self.store.unlink()
        elif self.store.exists():
            self.store.chmod(0o700)
            shutil.rmtree(self.store)

    def prepare(self, gate=None):
        errors = []
        def invoke(ctx):
            try:
                return gate()
            except BaseException as e:
                errors.append(e)
                return 1
        callback = GATE(invoke) if gate else GATE()
        rc = self.lib.ctl_store_prepare(callback, None)
        if errors:
            raise errors[0]
        return rc

    def writer(self):
        seen = []
        callback = MUTATION(lambda scope, ctx: seen.append(bool(scope)) or 0)
        result = C.c_int(777)
        rc = self.lib.ctl_writer_run(callback, None, GATE(), None, C.byref(result))
        return rc, result.value, seen

    def test_explicit_initialization_enables_original_writer_and_native_owner_save(self):
        self.assertEqual(self.writer(), (-1, 777, []))
        self.assertFalse(self.store.exists())
        self.assertEqual(self.prepare(), 0)
        self.assertEqual(self.store.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.store / ".lock").stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.lib.bootstrap_test_sync_types(), b"fdd")
        self.assertEqual(self.writer(), (0, 0, [True]))
        h = self.hcls("test_show_missing_store_has_no_write_or_defaults_persisted")
        h.setUp()
        self.addCleanup(h.script.unlink, missing_ok=True)
        session = owner_api.NativeTransaction(self.library, h.work, h.script.name)
        self.addCleanup(session.close)
        session.load()
        shown = session.write(dict(action="ctl-save", body=dict(version=1, values={
            "LX06-DEMO-CTL": "首次保存 => stop"})), lambda candidate: True)
        self.assertEqual(h.app(shown)["rows"], ["首次保存 => stop"])
        self.assertEqual(json.loads(h.stored()[helper_tests.RESERVED])["LX06-DEMO-CTL"], "首次保存 => stop")

    def test_repeat_preserves_existing_records_modes_inodes_and_original_lock(self):
        self.assertEqual(self.prepare(), 0)
        record = self.store / "existing.sh.json"
        record.write_bytes(b'{"model":"user"}')
        record.chmod(0o600)
        before = [(p.stat().st_ino, p.stat().st_mode, p.read_bytes() if p.is_file() else None)
                  for p in (self.store, self.store / ".lock", record)]
        for _ in range(20):
            self.assertEqual(self.prepare(), 0)
        after = [(p.stat().st_ino, p.stat().st_mode, p.read_bytes() if p.is_file() else None)
                 for p in (self.store, self.store / ".lock", record)]
        self.assertEqual(before, after)

    def test_read_only_owner_load_and_missing_writer_do_not_initialize(self):
        h = self.hcls("test_show_missing_store_has_no_write_or_defaults_persisted")
        h.setUp()
        self.addCleanup(h.script.unlink, missing_ok=True)
        session = owner_api.NativeTransaction(self.library, h.work, h.script.name)
        self.addCleanup(session.close)
        with self.assertRaisesRegex(ValueError, "owner_load_refused"):
            session.load()
        self.assertEqual(self.writer(), (-1, 777, []))
        self.assertFalse(self.store.exists())

    def test_gate_cancellation_at_each_stage_leaves_only_shared_empty_nodes(self):
        for stage in range(1, 6):
            with self.subTest(stage=stage):
                self.remove_store()
                calls = []
                def gate():
                    calls.append(1)
                    return int(len(calls) == stage)
                self.assertEqual(self.prepare(gate), -2)
                self.assertEqual(len(calls), stage)
                if stage <= 2:
                    self.assertFalse(self.store.exists())
                else:
                    self.assertEqual(sorted(p.name for p in self.store.iterdir()), [".lock"] if stage >= 4 else [])
                self.assertEqual(self.prepare(), 0)  # explicit new owner attempt

    def test_each_fsync_failure_is_uncertain_and_retains_shared_nodes(self):
        for call in range(1, 4):
            with self.subTest(call=call):
                self.remove_store()
                self.lib.bootstrap_test_fault(call)
                self.assertEqual(self.prepare(), 1)
                self.assertEqual(self.lib.bootstrap_test_sync_count(), call)
                inode = (self.store / ".lock").stat().st_ino
                self.assertEqual(sorted(p.name for p in self.store.iterdir()), [".lock"])
                self.lib.bootstrap_test_fault(0)
                self.assertEqual(self.prepare(), 0)
                self.assertEqual((self.store / ".lock").stat().st_ino, inode)

    def test_original_lock_busy_refuses_then_allows_after_release(self):
        self.assertEqual(self.prepare(), 0)
        with (self.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.prepare(), -1)
            self.assertEqual(self.lib.bootstrap_test_sync_count(), 3)  # only first prepare synced
            with self.assertRaises(BlockingIOError):
                with (self.store / ".lock").open("rb") as other:
                    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertEqual(self.prepare(), 0)

    def test_unsafe_leaf_and_lock_types_are_not_repaired_or_removed(self):
        target = self.hcls.work / "foreign"
        target.mkdir(mode=0o700)
        self.addCleanup(shutil.rmtree, target)
        for kind in ("symlink", "file", "fifo", "mode"):
            with self.subTest(leaf=kind):
                self.remove_store()
                if kind == "symlink": self.store.symlink_to(target)
                elif kind == "file": self.store.write_text("untouched")
                elif kind == "fifo": os.mkfifo(self.store, 0o600)
                else: self.store.mkdir(mode=0o755)
                inode = self.store.lstat().st_ino
                self.assertEqual(self.prepare(), -1)
                self.assertEqual(self.store.lstat().st_ino, inode)
                self.assertEqual(list(target.iterdir()), [])
        self.remove_store()
        self.store.mkdir(mode=0o700)
        lock = self.store / ".lock"
        for kind in ("symlink", "directory", "fifo", "mode", "hardlink"):
            with self.subTest(lock=kind):
                if kind == "symlink": lock.symlink_to(target / "absent")
                elif kind == "directory": lock.mkdir()
                elif kind == "fifo": os.mkfifo(lock, 0o600)
                elif kind == "hardlink":
                    original = target / "original"
                    original.touch(mode=0o600)
                    os.link(original, lock)
                else:
                    lock.touch(mode=0o644)
                inode = lock.lstat().st_ino
                self.assertEqual(self.prepare(), -1)
                self.assertEqual(lock.lstat().st_ino, inode)
                if lock.is_dir(): lock.rmdir()
                else: lock.unlink()

    def test_missing_parent_is_not_created_and_symlink_parent_is_refused(self):
        parent = self.hcls.work
        retired = parent.with_name(parent.name + ".retired")
        parent.rename(retired)
        try:
            self.assertEqual(self.prepare(), -1)
            self.assertFalse(parent.exists())
            parent.symlink_to(retired)
            try:
                self.assertEqual(self.prepare(), -1)
                self.assertFalse((retired / "settings").exists())
            finally:
                parent.unlink()
        finally:
            retired.rename(parent)

    def test_parent_replacement_during_gate_refuses_before_mkdir(self):
        parent = self.hcls.work
        retired = parent.with_name(parent.name + ".retired")
        calls = []
        def gate():
            calls.append(1)
            if len(calls) == 2:
                parent.rename(retired)
                parent.symlink_to(retired)
            return 0
        try:
            self.assertEqual(self.prepare(gate), -1)
            self.assertFalse((retired / "settings").exists())
        finally:
            if parent.is_symlink(): parent.unlink()
            if retired.exists(): retired.rename(parent)

    def test_leaf_replacement_after_creation_never_initializes_the_replacement(self):
        retired = self.store.with_name("settings-retired")
        for symlink in (False, True):
            with self.subTest(symlink=symlink):
                self.remove_store()
                calls = []
                def gate():
                    calls.append(1)
                    if len(calls) == 3:
                        self.store.rename(retired)
                        if symlink: self.store.symlink_to(retired)
                        else: self.store.mkdir(mode=0o700)
                    return 0
                try:
                    self.assertEqual(self.prepare(gate), -1)
                    self.assertEqual(list(retired.iterdir()), [])
                    self.assertEqual(list(self.store.iterdir()), [])
                finally:
                    self.remove_store()
                    retired.rename(self.store)

    def test_lock_replacement_before_and_after_sync_refuses_and_releases_old_fd(self):
        for stage in (4, 5):
            with self.subTest(stage=stage):
                self.remove_store()
                calls = []
                lock, retired = self.store / ".lock", self.store / ".old-lock"
                def gate():
                    calls.append(1)
                    if len(calls) == stage:
                        lock.rename(retired)
                        lock.touch(mode=0o600)
                    return 0
                self.assertEqual(self.prepare(gate), -1)
                self.assertNotEqual(lock.stat().st_ino, retired.stat().st_ino)
                with retired.open("rb") as old:
                    fcntl.flock(old, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_restrictive_umask_does_not_trigger_permission_repair(self):
        previous = os.umask(0o777)
        try:
            self.assertEqual(self.prepare(), -1)
        finally:
            os.umask(previous)
        self.assertEqual(self.store.stat().st_mode & 0o777, 0)
        self.assertEqual(list(self.store.iterdir()), [])

    def test_concurrent_first_initializers_share_one_leaf_and_lock(self):
        for _ in range(5):
            self.remove_store()
            children = [subprocess.Popen([str(self.runner), "once"], stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(8)]
            try:
                for child in children:
                    child.stdin.write(b"x"); child.stdin.flush()
                results = [(*child.communicate(timeout=10), child.returncode) for child in children]
                self.assertTrue(any(rc == 0 for _, _, rc in results))
                self.assertTrue(all(rc in (0, 75) and out == err == b"" for out, err, rc in results), results)
                self.assertEqual(sorted(p.name for p in self.store.iterdir()), [".lock"])
                self.assertEqual(self.prepare(), 0)
            finally:
                for child in children:
                    if child.poll() is None: child.kill()
                    child.communicate(timeout=10)

    def test_native_lifecycle_faults_and_fd_release_under_sanitizers(self):
        result = subprocess.run([str(self.sanitized), "lifecycle"], capture_output=True, text=True, timeout=20,
                                env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                         UBSAN_OPTIONS="halt_on_error=1"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, "")

    def test_bootstrap_requires_fixture_macro(self):
        result = subprocess.run(["gcc", "-x", "c", "-fsyntax-only", "-"],
                                input='#include "' + str(DRAFT / "ctl-bootstrap.inc") + '"\n',
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fixture-only", result.stderr)
