"""T21/T24 existing C request gate consuming actual pinned webd writers."""
import ctypes as C
import fcntl
import json
import os
import shutil
import socket
import subprocess
import unittest

import test_web_writer_draft as writers


class WebRequest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        writers.WebWriter.setUpClass.__func__(cls)
        cls.request_wrapper = cls.work / "web-request-wrapper.c"
        text = cls.wrapper.read_text().replace('#include "test-web-writer.c"',
            '#include "ctl-request.h"\n#include "ctl-web-request.inc"\n#include "test-web-request.c"')
        cls.request_wrapper.write_text(text)
        cls.request_library, cls.request_runner, cls.request_sanitized = [cls.work / n for n in
            ("web-request.so", "web-request-runner", "web-request-sanitized")]
        sources = [str(cls.request_wrapper), *cls.hcls.sources[1:], str(writers.DRAFT / "ctl-request.c")]
        for target, flags in ((cls.request_library, ["-fPIC", "-shared", "-DWEB_REQUEST_NO_MAIN"]),
                              (cls.request_runner, []),
                              (cls.request_sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                                  "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.hcls.flags, *flags, *sources, "-Wl,--wrap=fsync", "-o", str(target)],
                                    capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)

    def setUp(self):
        for root, mode in ((self.uploads, 0o700), (self.persistent, 0o755), (self.metadata, 0o755)):
            if root.exists(): shutil.rmtree(root)  # class-owned TemporaryDirectory only
            root.mkdir(mode=mode)
        self.lib = C.CDLL(str(self.request_library))
        pointer = C.c_void_p
        integer = C.POINTER(C.c_int)
        calls = {
            "wr_new": (pointer, []), "wr_drop": (None, [pointer]),
            "wr_begin": (C.c_int, [pointer, C.c_int, C.c_int]),
            "wr_time": (None, [pointer, C.c_long, C.c_long]),
            "wr_config": (None, [pointer, *([C.c_int] * 6)]),
            "wr_run": (C.c_int, [pointer, C.c_int, C.c_int, C.c_char_p, pointer, C.c_size_t,
                                writers.REVIEW, pointer, integer, integer]),
            "wr_direct": (C.c_int, [pointer, C.c_int, C.c_char_p, pointer, C.c_size_t, integer, integer]),
            "wr_cancel": (None, [pointer]),
            "wr_reason": (C.c_int, [pointer, C.c_int]),
            "wr_active_slot": (C.c_int, [pointer, C.c_int]),
            "wr_observed": (C.c_int, [pointer]), "wr_locks": (C.c_int, [pointer]),
            "wr_calls": (C.c_int, [pointer]),
        }
        for name, (result, args) in calls.items():
            getattr(self.lib, name).restype, getattr(self.lib, name).argtypes = result, args
        self.server, self.client = self.pair()
        self.replacement, self.replacement_peer = self.pair()
        self.fixture = self.new_fixture()
        self.name = "request.sh"
        self.content = b"#!/bin/sh\r\n# synthetic request\r\nexit 2\r\n"
        self.meta = self.metadata / ".appmeta"

    def pair(self):
        result = socket.socketpair()
        for sock in result: self.addCleanup(sock.close)
        return result

    def new_fixture(self):
        result = self.lib.wr_new()
        self.assertTrue(result)
        self.addCleanup(self.lib.wr_drop, result)
        return result

    def begin(self, index=0, fixture=None):
        self.assertEqual(self.lib.wr_begin(fixture or self.fixture, index, self.server.fileno()), 0)

    def configure(self, at=0, action=0, review_action=0, fault=0):
        self.lib.wr_config(self.fixture, at, action, review_action, fault,
                           self.client.fileno(), self.replacement.fileno())

    def run_request(self, operation=1, data=None, index=0, review=None):
        errors, seen = [], []
        if data is None and operation == 1: data = self.content
        def audit(scope, op, name, content, length, ctx):
            try:
                seen.append((op, name, C.string_at(content, length) if content else None))
                return review(scope) if review else 0
            except BaseException as error:
                errors.append(error)
                return 1
        status, managed = C.c_int(777), C.c_int(888)
        rc = self.lib.wr_run(self.fixture, index, operation, self.name.encode(), data, len(data) if data else 0,
                             writers.REVIEW(audit), None, C.byref(status), C.byref(managed))
        if errors: raise errors[0]
        return rc, status.value, managed.value, seen

    def state(self):
        return ((self.uploads / self.name).exists(), (self.persistent / self.name).exists(), self.meta.exists())

    def assert_released(self):
        self.assertFalse((self.metadata / ".deploy.lock").exists())
        self.assertEqual(self.lib.wr_locks(self.fixture), 0)
        for root in (self.uploads, self.persistent, self.metadata):
            self.assertFalse(list(root.glob(".webd-*")))
        with (self.hcls.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def reset_paths(self):
        for root in (self.uploads, self.persistent, self.metadata):
            for path in root.iterdir(): path.unlink()

    def test_real_upload_borrows_socket_and_consumes_single_request(self):
        self.client.sendall(b"unconsumed request")
        before = fcntl.fcntl(self.server, fcntl.F_GETFL)
        self.begin()
        rc, status, result, seen = self.run_request()
        self.assertEqual((rc, status, result), (0, 0, 0))
        self.assertEqual(seen, [(1, self.name.encode(), self.content.replace(b"\r", b""))])
        self.assertEqual((self.persistent / self.name).read_bytes(), seen[0][2])
        self.assertEqual(self.run_request()[:3], (4, 777, 888))
        self.assertEqual(self.lib.wr_active_slot(self.fixture, 0), 0)
        self.assertEqual(self.server.recv(18), b"unconsumed request")
        self.server.sendall(b"response"); self.assertEqual(self.client.recv(8), b"response")
        self.assertEqual(fcntl.fcntl(self.server, fcntl.F_GETFL), before)
        self.assert_released()

    def test_pre_cancel_expiry_and_disconnect_do_not_enter_writer(self):
        for mode, reason in ((1, 1), (2, 2), (3, 1)):
            with self.subTest(mode=mode):
                self.fixture = self.new_fixture(); self.server, self.client = self.pair()
                self.begin()
                if mode == 1: self.lib.wr_cancel(self.fixture)
                if mode == 2: self.lib.wr_time(self.fixture, 10, 0)
                if mode == 3: self.client.close()
                self.assertEqual(self.run_request(), (reason, 777, 888, []))
                self.assertEqual(self.run_request()[:3], (4, 777, 888))
                self.assertEqual(self.state(), (False, False, False))
                self.assertEqual(self.lib.wr_calls(self.fixture), 0)
                self.assertFalse((self.metadata / ".deploy.lock").exists())

    def test_write_half_close_still_uploads_and_returns_response(self):
        self.client.shutdown(socket.SHUT_WR)
        self.begin()
        self.assertEqual(self.run_request()[:3], (0, 0, 0))
        self.server.sendall(b"saved"); self.assertEqual(self.client.recv(5), b"saved")
        self.assert_released()

    def test_review_cancel_expiry_disconnect_or_early_finish_refuses_commit(self):
        for action in (1, 2, 3, 6, 7, 8, 9):
            with self.subTest(action=action):
                self.fixture = self.new_fixture(); self.server, self.client = self.pair()
                self.configure(review_action=action); self.begin()
                self.assertEqual(self.run_request()[:3], (0, 0, -1))
                self.assertEqual(self.lib.wr_observed(self.fixture), 1)
                self.assertEqual(self.state(), (False, False, False))
                self.assert_released()

    def test_real_fsync_request_faults_preserve_each_partial_upload_state(self):
        for at, expected in ((6, (False, False, False)), (8, (True, False, False)),
                             (10, (True, True, False)), (11, (True, True, True))):
            for action in range(1, 10):
                with self.subTest(at=at, action=action):
                    self.reset_paths(); self.fixture = self.new_fixture()
                    self.server, self.client = self.pair()
                    self.configure(at=at, action=action); self.begin()
                    self.assertEqual(self.run_request()[:3], (0, 0, -1))
                    self.assertEqual(self.lib.wr_observed(self.fixture), 1)
                    self.assertEqual(self.state(), expected)
                    self.assert_released()

    def test_final_commit_cancellation_does_not_change_original_success(self):
        for action in range(1, 10):
            with self.subTest(action=action):
                self.reset_paths(); self.fixture = self.new_fixture(); self.server, self.client = self.pair()
                self.configure(at=12, action=action); self.begin()
                self.assertEqual(self.run_request()[:3], (0, 0, 0))
                self.assertEqual(self.lib.wr_observed(self.fixture), 1)
                self.assertEqual(self.state(), (False, True, True))
                self.assert_released()

    def test_directory_fsync_failure_and_cancel_preserve_committed_bytes_and_error(self):
        for at, expected in ((7, (True, False, False)), (9, (True, True, False)),
                             (11, (True, True, True)), (12, (False, True, True))):
            with self.subTest(at=at):
                self.reset_paths(); self.fixture = self.new_fixture()
                self.configure(at=at, action=1, fault=at); self.begin()
                self.assertEqual(self.run_request()[:3], (0, 0, -1))
                self.assertEqual(self.state(), expected)
                self.assert_released()

    def test_managed_remove_cancellation_preserves_original_order_and_partial_state(self):
        for at, expected in ((6, (False, True, True)), (7, (False, False, True)),
                             (8, (False, False, True)), (9, (False, False, True))):
            with self.subTest(at=at):
                self.reset_paths(); self.fixture = self.new_fixture()
                (self.uploads / self.name).write_bytes(b"temporary candidate")
                (self.persistent / self.name).write_bytes(b"persisted candidate")
                self.meta.write_text(self.name + "|1\nother.sh|2\n")
                self.configure(at=at, action=1); self.begin()
                self.assertEqual(self.run_request(operation=2)[:3], (0, 0, 0 if at == 9 else -1))
                self.assertEqual(self.lib.wr_observed(self.fixture), 1)
                self.assertEqual(self.state(), expected)
                expected_meta = "other.sh|2\n" if at == 9 else self.name + "|1\nother.sh|2\n"
                self.assertEqual(self.meta.read_text(), expected_meta)
                self.assert_released()

    def test_slot_replacement_retires_old_request_without_finishing_new(self):
        self.configure(review_action=5); self.begin()
        self.assertEqual(self.run_request()[:3], (0, 0, -1))
        self.assertEqual(self.lib.wr_active_slot(self.fixture, 1), 1)
        self.configure()
        self.assertEqual(self.run_request(index=1)[:3], (0, 0, 0))
        self.assert_released()

    def test_repeated_running_attempt_cannot_finish_or_cancel_its_owner(self):
        def review(scope):
            status, managed = C.c_int(777), C.c_int(888)
            rc = self.lib.wr_direct(self.fixture, 1, self.name.encode(), self.content, len(self.content),
                                    C.byref(status), C.byref(managed))
            self.assertEqual((rc, status.value, managed.value), (4, 777, 888))
            self.assertEqual(self.lib.wr_active_slot(self.fixture, 0), 1)
            return 0
        self.begin()
        self.assertEqual(self.run_request(review=review)[:3], (0, 0, 0))
        self.assert_released()

    def test_busy_original_lock_preserves_result_and_consumes_attempt(self):
        self.begin()
        lock_path = self.hcls.store / ".lock"
        lock_path.touch(mode=0o600, exist_ok=True)
        with lock_path.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.run_request(), (0, -1, 888, []))
        self.assertEqual(self.run_request()[:3], (4, 777, 888))
        self.assertEqual(self.state(), (False, False, False))
        self.assert_released()

    def test_request_review_consumes_current_native_view_and_existing_matcher(self):
        self.lib.web_writer_candidate_view.argtypes = [C.c_void_p, C.c_void_p]
        self.lib.web_writer_candidate_view.restype = C.c_int
        record = self.hcls.store / (self.name + ".json")
        raw = json.dumps({writers.helper_tests.RESERVED: json.dumps({"LX06-DEMO-CTL": "用户说法 => stop"}),
                          "opaque": "synthetic_private_setting"}).encode()
        record.write_bytes(raw); record.chmod(0o600)
        self.addCleanup(record.unlink, missing_ok=True)
        reports = []
        def review(scope):
            out = C.create_string_buffer(65537)
            self.assertEqual(self.lib.web_writer_candidate_view(scope, out), 0)
            self.assertNotIn(b"synthetic_private_setting", out.value)
            views = writers.owner_api.candidate_views(json.loads(out.value), self.name, self.k4, {"demo": "command"})
            report = writers.form_api.review(views, [], self.matcher)
            reports.append(report)
            return 0 if report["saveable"] else 1
        content = ("#!/bin/sh\n# LX06-PHONE-APPS: demo\n# LX06-EXIT-DEMO: 退出\n"
                   "# LX06-DEMO-CTL: 默认 => stop\nexit 2\n").encode()
        self.begin(); self.assertEqual(self.run_request(data=content, review=review)[:3], (0, 0, 0))
        self.assertFalse(reports[-1]["runtime_authorized"])
        self.begin()
        self.assertEqual(self.run_request(data=content.replace("退出".encode(), "用户说法".encode()),
                                          review=review)[:3], (0, 0, -1))
        self.assertFalse(reports[-1]["saveable"])
        self.assertEqual((self.persistent / self.name).read_bytes(), content)
        self.assertEqual(record.read_bytes(), raw)
        self.assert_released()

    def test_original_helper_contends_during_request_review_and_runs_after_finish(self):
        h = self.hcls("test_show_missing_store_has_no_write_or_defaults_persisted")
        h.setUp()
        self.addCleanup(h.script.unlink, missing_ok=True)
        self.addCleanup(h.path.unlink, missing_ok=True)
        def review(scope):
            h.invoke("save", dict(action="save", values=dict(model="new", opaque="")), rc=2)
            h.invoke("forget", rc=2)
            return 0
        self.begin()
        self.assertEqual(self.run_request(review=review)[:3], (0, 0, 0))
        h.invoke("save", dict(action="save", values=dict(model="new", opaque="")))
        h.invoke("forget")
        self.assert_released()

    def test_invalid_writer_consumes_attempt_but_bad_output_does_not(self):
        self.begin()
        value = C.c_int(777)
        for outputs in ((None, C.byref(value)), (C.byref(value), None), (C.byref(value), C.byref(value))):
            self.assertEqual(self.lib.wr_direct(self.fixture, 1, self.name.encode(), self.content,
                                               len(self.content), *outputs), 3)
            self.assertEqual(value.value, 777)
            self.assertEqual(self.lib.wr_active_slot(self.fixture, 0), 1)
        self.assertEqual(self.run_request(operation=99), (0, -1, 888, []))
        self.assertEqual(self.run_request()[:3], (4, 777, 888))
        self.assertEqual(self.state(), (False, False, False))

    def test_review_rejection_and_exception_release_original_resources(self):
        self.begin()
        self.assertEqual(self.run_request(review=lambda scope: 1)[:3], (0, 0, -1))
        self.assert_released()
        self.begin()
        def failed(scope): raise RuntimeError("synthetic owner rejection")
        with self.assertRaisesRegex(RuntimeError, "synthetic owner rejection"):
            self.run_request(review=failed)
        self.assertEqual(self.state(), (False, False, False))
        self.assertEqual(self.run_request()[:3], (4, 777, 888))
        self.assert_released()

    def test_twenty_native_boundary_cycles_sanitizers_and_fd_cleanup(self):
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            self.begin(); self.assertEqual(self.run_request()[:3], (0, 0, 0))
            self.begin(); self.assertEqual(self.run_request(operation=2)[:3], (0, 0, 0))
            self.begin(); self.lib.wr_cancel(self.fixture)
            self.assertEqual(self.run_request()[:3], (1, 777, 888))
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)
        for executable in (self.request_runner, self.request_sanitized):
            run = subprocess.run([str(executable)], capture_output=True, text=True, timeout=60,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            self.assertIn("20 cycles x 50", run.stdout)
        self.assert_released()

    def test_fixture_guard_requires_explicit_macro(self):
        result = subprocess.run(["gcc", "-x", "c", "-c", str(writers.DRAFT / "ctl-web-request.inc"),
                                  "-o", str(self.work / "web-request-forbidden.o")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("web request adapter is fixture-only", result.stderr)


if __name__ == "__main__": unittest.main()
