"""T21/T24 original-lock participant and real independent-process contention."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest
from unittest.mock import patch

import test_selection_catalog_draft as selection_tests
import test_ctl_helper_draft as helper_tests
import review_transaction_draft as review_api
from settings_draft import Invalid

DRAFT = helper_tests.DRAFT
MUTATION = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)
GATE = C.CFUNCTYPE(C.c_int, C.c_void_p)


class WriterCoordination(unittest.TestCase):
    new_session = selection_tests.SelectionCatalog.new_session
    acquire_external = selection_tests.SelectionCatalog.acquire_external
    request = staticmethod(selection_tests.SelectionCatalog.request)

    @classmethod
    def setUpClass(cls):
        selection_tests.SelectionCatalog.setUpClass.__func__(cls)
        cls.wrapper.write_text(cls.wrapper.read_text() + '#include "ctl-writer.inc"\n')
        result = subprocess.run([*cls.hcls.flags, "-fPIC", "-shared", *cls.sources,
                                 "-o", str(cls.library)], capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)
        cls.legacy = cls.hcls.work / "original-helper"
        legacy_wrapper = cls.hcls.work / "original-helper.c"
        legacy_wrapper.write_text('#pragma GCC diagnostic ignored "-Wmisleading-indentation"\n'
                                  '#include "' + str(helper_tests.ORIGINAL) + '"\n')
        subprocess.run([*cls.hcls.flags, str(legacy_wrapper), "-o", str(cls.legacy)],
                       check=True, capture_output=True)
        cls.runner = cls.hcls.work / "writer-runner"
        cls.sanitized = cls.hcls.work / "writer-sanitized"
        for target, extra in ((cls.runner, []), (cls.sanitized,
                               ["-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                                "-fno-pie", "-no-pie"])):
            subprocess.run([*cls.hcls.flags, *extra, *cls.sources, str(DRAFT / "test-ctl-writer.c"),
                            "-Wl,--wrap=renameat", "-o", str(target)], check=True, capture_output=True)

    def setUp(self):
        selection_tests.SelectionCatalog.setUp(self)
        self.lib = C.CDLL(str(self.library))
        self.lib.ctl_writer_run.argtypes = [MUTATION, C.c_void_p, GATE, C.c_void_p, C.POINTER(C.c_int)]
        self.lib.ctl_writer_run.restype = C.c_int
        for name in ("current", "store", "lock"):
            fn = getattr(self.lib, "ctl_writer_" + name)
            fn.argtypes, fn.restype = [C.c_void_p], C.c_int
        self.peer_record = self.h.store / "peer.sh.json"
        self.addCleanup(self.peer_record.unlink, missing_ok=True)

    def run_writer(self, mutation=lambda scope: 0, gate=None):
        errors = []
        def call(fn, *args):
            try:
                return fn(*args)
            except BaseException as e:
                errors.append(e)
                return -777
        callback = MUTATION(lambda scope, ctx: call(mutation, scope))
        control = GATE() if gate is None else GATE(lambda ctx: call(gate))
        result = C.c_int(123)
        rc = self.lib.ctl_writer_run(callback, None, control, None, C.byref(result))
        if errors:
            raise errors[0]
        return rc, result.value

    def prepare(self, operation):
        peer = self.uploads / "peer.sh"
        peer.write_text("#!/bin/sh\n# LX06-LOCAL-CHANNEL: 独立入口\nexit 2\n")
        peer.chmod(0o600)
        directory = self.metadata if operation == "metadata" else self.uploads
        stage = directory / "staged"
        stage.write_text("peer.sh|1\n" if operation == "metadata" else "#!/bin/sh\nexit 3\n")
        stage.chmod(0o600)

    def child(self, operation, rc, runner=None):
        result = subprocess.run([str(runner or self.runner), "writer", str(self.base), operation],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, rc, result.stderr)
        self.assertEqual(result.stdout + result.stderr, "")

    def legacy_call(self, action, rc, payload=None):
        result = subprocess.run([str(self.legacy), action, str(self.h.script)],
                                input=json.dumps(payload or {}).encode(), capture_output=True, timeout=10)
        self.assertEqual(result.returncode, rc, (result.stdout + result.stderr).decode())
        self.assertNotIn(b"fixture_opaque", result.stdout)

    def test_original_helper_save_forget_and_draft_save_restore_share_writer_lock(self):
        self.legacy_call("save", 0, dict(action="save", values=dict(model="legacy", opaque="")))
        self.h.save({"LX06-DEMO-CTL": "保留 => stop"})
        before = self.h.path.read_bytes()
        def mutate(scope):
            self.assertEqual(self.lib.ctl_writer_current(scope), 0)
            self.legacy_call("save", 2, dict(action="save", values=dict(model="competing", opaque="")))
            self.legacy_call("forget", 2)
            self.h.save({"LX06-DEMO-CTL": "竞争 => stop"}, rc=2)
            self.h.restore(["LX06-DEMO-CTL"], rc=2)
            self.assertEqual(self.h.path.read_bytes(), before)
            return 0
        self.assertEqual(self.run_writer(mutate), (0, 0))
        self.h.invoke("save", dict(action="save", values=dict(model="after-release", opaque="")))
        self.assertEqual(self.h.stored()["model"], "after-release")
        self.assertEqual(json.loads(self.h.stored()[helper_tests.RESERVED])["LX06-DEMO-CTL"], "保留 => stop")
        self.h.save({"LX06-DEMO-CTL": "后来 => stop"})
        self.legacy_call("forget", 0)
        self.assertFalse(self.h.path.exists())
        self.legacy_call("save", 0, dict(action="save", values=dict(model="legacy-after", opaque="")))

    def test_actual_review_blocks_all_four_independent_writer_operations(self):
        original = review_api.review
        for operation in ("upload", "delete", "metadata", "record"):
            with self.subTest(operation=operation):
                self.prepare(operation)
                def reviewed(*args, **kwargs):
                    report = original(*args, **kwargs)
                    self.child(operation, 75)
                    return report
                with patch.object(review_api, "review", side_effect=reviewed):
                    self.reviewed.write(self.request({"LX06-DEMO-CTL": operation + " => stop"}), self.provider)
                self.assertEqual(self.external[-1].releases, 1)
                self.child(operation, 0)
                self.new_session()

    def test_exact_final_guard_to_rename_window_and_retained_catalog_sanitized(self):
        for operation in ("upload", "delete", "metadata", "record"):
            with self.subTest(operation=operation):
                self.prepare(operation)
                result = subprocess.run([str(self.sanitized), "parent", str(self.base), operation, self.h.script.name],
                                        capture_output=True, text=True, timeout=30,
                                        env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                                 UBSAN_OPTIONS="halt_on_error=1"))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout + result.stderr, "")
                self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["rows"], ["go19 => stop"])
                self.assertFalse(list(self.h.store.glob(".*.new")))
                self.h.path.unlink()

    def test_gate_refusal_before_acquire_or_after_lock_never_invokes_mutation(self):
        for refuse_at in (1, 2):
            calls, mutations = [], []
            def gate():
                calls.append(1)
                return int(len(calls) == refuse_at)
            self.assertEqual(self.run_writer(lambda scope: mutations.append(scope) or 0, gate), (-2, 123))
            self.assertEqual(len(calls), refuse_at)
            self.assertEqual(mutations, [])
        self.assertEqual(self.run_writer(), (0, 0))

    def test_callback_results_and_post_commit_cancellation_are_unchanged(self):
        for returned in (0, 1, -1, -3, 127):
            calls, cancelled = [], []
            def gate():
                calls.append(1)
                return int(bool(cancelled))
            def mutate(scope):
                self.assertGreaterEqual(self.lib.ctl_writer_store(scope), 0)
                self.assertGreaterEqual(self.lib.ctl_writer_lock(scope), 0)
                # A simulated committed callback result may no longer be
                # reinterpreted as "not committed" by a post-return gate.
                cancelled.append(1)
                return returned
            self.assertEqual(self.run_writer(mutate, gate), (0, returned))
            self.assertEqual(len(calls), 2)

    def test_nested_participant_refuses_without_unlocking_outer_scope(self):
        self.prepare("upload")
        def mutate(scope):
            self.assertEqual(self.run_writer(), (-1, 123))
            self.child("upload", 75)
            self.assertEqual(self.lib.ctl_writer_current(scope), 0)
            return 0
        self.assertEqual(self.run_writer(mutate), (0, 0))
        self.child("upload", 0)

    def test_writer_lock_blocks_actual_native_review_without_acquiring_external_lease(self):
        self.h.save({"LX06-DEMO-CTL": "原值 => stop"})
        before = self.h.path.read_bytes()
        def mutate(scope):
            with self.assertRaisesRegex(Invalid, "owner_write_refused"):
                self.reviewed.write(self.request({"LX06-DEMO-CTL": "竞争 => stop"}), self.provider)
            self.assertFalse(self.external)
            self.assertEqual(self.h.path.read_bytes(), before)
            self.assertEqual(self.lib.ctl_writer_current(scope), 0)
            return 0
        self.assertEqual(self.run_writer(mutate), (0, 0))
        self.reviewed.write(self.request({"LX06-DEMO-CTL": "释放后 => stop"}), self.provider)
        self.assertEqual(self.external[-1].releases, 1)

    def test_scope_detects_replaced_lock_before_a_later_callback_step(self):
        lock, retired = self.h.store / ".lock", self.h.store / ".retired-lock"
        def mutate(scope):
            self.assertEqual(self.lib.ctl_writer_current(scope), 0)
            lock.rename(retired); lock.write_bytes(b"replacement"); lock.chmod(0o600)
            self.assertEqual(self.lib.ctl_writer_current(scope), -1)
            self.assertEqual(self.lib.ctl_writer_store(scope), -1)
            self.assertEqual(self.lib.ctl_writer_lock(scope), -1)
            return -8  # Callback refuses further work; no automatic rollback.
        try:
            self.assertEqual(self.run_writer(mutate), (0, -8))
            self.assertEqual(lock.read_bytes(), b"replacement")
        finally:
            lock.unlink(); retired.rename(lock)

    def test_unsafe_lock_nodes_refuse_without_mutation_and_cleanup_ownership(self):
        lock = self.h.store / ".lock"
        saved = self.h.store / ".saved-lock"
        lock.rename(saved)
        for kind in ("symlink", "hardlink", "fifo", "directory", "writable"):
            with self.subTest(kind=kind):
                if kind == "symlink": lock.symlink_to(saved)
                elif kind == "hardlink": os.link(saved, lock)
                elif kind == "fifo": os.mkfifo(lock, 0o600)
                elif kind == "directory": lock.mkdir()
                else: lock.write_bytes(b"sentinel"); lock.chmod(0o666)
                called = []
                try:
                    self.assertEqual(self.run_writer(lambda scope: called.append(scope) or 0), (-1, 123))
                    self.assertFalse(called)
                finally:
                    lock.rmdir() if kind == "directory" else lock.unlink()
        saved.rename(lock)
        self.assertEqual(self.run_writer(), (0, 0))

    def test_gate_lock_replacement_refuses_and_does_not_unlink_replacement(self):
        lock, retired = self.h.store / ".lock", self.h.store / ".retired-lock"
        calls = []
        def gate():
            calls.append(1)
            if len(calls) == 2:
                lock.rename(retired); lock.write_bytes(b"new lock"); lock.chmod(0o600)
            return 0
        try:
            self.assertEqual(self.run_writer(gate=gate), (-1, 123))
            self.assertEqual(lock.read_bytes(), b"new lock")
        finally:
            lock.unlink(); retired.rename(lock)
        self.assertEqual(self.run_writer(), (0, 0))

    def test_gate_replaced_store_root_refuses_without_touching_new_store(self):
        moved = self.h.store.with_name("retired-settings")
        calls = []
        def gate():
            calls.append(1)
            if len(calls) == 2:
                self.h.store.rename(moved); self.h.store.mkdir(mode=0o700)
            return 0
        try:
            self.assertEqual(self.run_writer(gate=gate), (-1, 123))
            self.assertEqual(list(self.h.store.iterdir()), [])
        finally:
            self.h.store.rmdir(); moved.rename(self.h.store)

    def test_missing_or_untrusted_store_is_not_created_or_given_a_lock(self):
        moved = self.h.store.with_name("retired-settings")
        self.h.store.rename(moved)
        try:
            self.assertEqual(self.run_writer(), (-1, 123))
            self.assertFalse(self.h.store.exists())
            self.h.store.mkdir(mode=0o755)
            self.assertEqual(self.run_writer(), (-1, 123))
            self.assertFalse((self.h.store / ".lock").exists())
        finally:
            if self.h.store.exists(): self.h.store.rmdir()
            moved.rename(self.h.store)

    def test_repeated_success_busy_and_cancellation_have_no_fd_growth(self):
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            self.assertEqual(self.run_writer(), (0, 0))
            self.assertEqual(self.run_writer(gate=lambda: 1), (-2, 123))
            with (self.h.store / ".lock").open("rb") as locked:
                fcntl.flock(locked, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.assertEqual(self.run_writer(), (-1, 123))
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)

    def test_null_arguments_and_non_fixture_compile_are_rejected(self):
        self.assertEqual(self.lib.ctl_writer_run(MUTATION(), None, GATE(), None, None), -1)
        for name in ("current", "store", "lock"):
            self.assertEqual(getattr(self.lib, "ctl_writer_" + name)(None), -1)
        result = subprocess.run(["gcc", "-x", "c", "-c", str(DRAFT / "ctl-writer.inc"),
                                 "-o", str(self.h.work / "forbidden-writer.o")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("writer participant is fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
