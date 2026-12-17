"""T21/T24 original response sender and deferred connection retirement."""
import ctypes as C
import errno
import importlib.util
import json
import os
import socket
import subprocess
import unittest

import test_web_connection_draft as connections
import test_web_uninstall_connection_draft as combined
import test_web_uninstall_draft as uninstall
import test_web_uninstall_http_draft as http
import test_web_writer_draft as writers


class WebResponse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        uninstall.WebUninstall.setUpClass.__func__(cls)
        cls.connection_pins = connections.extractor.extract(cls.webd, cls.work / "web-connections.generated.h")
        modules = {}
        for name in ("extract-web-uninstall-http", "extract-web-response"):
            spec = importlib.util.spec_from_file_location(name, writers.DRAFT / (name + ".py"))
            modules[name] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modules[name])
        cls.sessions = cls.work / "sessions"
        cls.http_pins = modules["extract-web-uninstall-http"].extract(
            cls.webd, cls.work / "web-uninstall-http.generated.h", cls.sessions)
        cls.response_extractor = modules["extract-web-response"]
        cls.response_header = cls.work / "web-response.generated.h"
        cls.response_pins = cls.response_extractor.extract(cls.webd, cls.response_header)
        if getattr(cls, "guard_paths", False):
            (cls.work / "web-writers.generated.h").unlink()
            cls.guarded_writer_pins = writers.extractor.extract(cls.webd, cls.work / "web-writers.generated.h",
                cls.uploads, cls.persistent, cls.metadata, uninstall_paths=True)
            (cls.work / "web-uninstall.generated.h").unlink()
            cls.guarded_uninstall_pins = cls.extractor.extract(cls.webd, cls.work / "web-uninstall.generated.h",
                cls.logs, cls.oldlogs, cls.backup, uninstall_paths=True)
        wrapper = cls.work / "response-wrapper.c"
        wrapper.write_text(cls.uninstall_wrapper.read_text().replace('#include "test-web-uninstall-hooks.c"',
            '#include "web-uninstall-http.generated.h"\n#define app_json_str uninstall_name_shim\n'
            '#define send_json response_unused_json\n#define app_http_error response_unused_error\n'
            '#include "test-web-uninstall-hooks.c"\n#undef app_json_str\n#undef send_json\n#undef app_http_error').replace(
            '#include "ctl-web-uninstall.inc"',
            '#include "ctl-web-request.inc"\n#define send_err response_error\n'
            '#include "web-connections.generated.h"\n#undef send_err\n'
            '#include "ctl-web-connection.inc"\n#include "test-web-response-hooks.c"\n'
            '#include "ctl-web-uninstall.inc"\n#include "ctl-web-uninstall-connection.inc"\n'
            '#include "ctl-web-uninstall-http.inc"') +
            '\n#undef send_err\n#define send_err response_unused_send_err\n'
            '#define route response_unused_route\n#include "test-web-uninstall-connection.c"\n'
            '#undef route\n#undef send_err\n#define send_err response_error\n'
            '#include "test-web-response.c"\n')
        if getattr(cls, "guard_paths", False):
            wrapper.write_text('#define LX06_UNINSTALL_PATHS_FIXTURE 1\n'
                '#define WEB_RESPONSE_NO_MAIN 1\n' + wrapper.read_text() +
                '\n#include "test-web-guarded-response.c"\n')
        cls.command = [*cls.uninstall_flags, "-DWEB_UNINSTALL_NO_MAIN", "-DWEB_UNINSTALL_CONNECTION_NO_MAIN",
                       str(wrapper), *cls.uninstall_sources[1:], "-Wl,--wrap=fsync"]
        cls.library, cls.runner, cls.sanitized = [cls.work / p for p in ("response.so", "response-runner", "response-sanitized")]
        for target, extra in ((cls.library, ["-shared", "-fPIC", "-DWEB_RESPONSE_NO_MAIN"]),
                              (cls.runner, []), (cls.sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                               "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.command, *extra, "-o", str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        cls.lib = C.CDLL(str(cls.library))
        for name, args in {"uc_first_init": [], "response_init": [], "response_value": [C.c_int],
                           "response_config": [C.c_int] * 4, "uc_value": [C.c_int], "uc_config": [C.c_int] * 3,
                           "uc_attach": [C.c_int] * 3, "uc_receive": [C.c_int],
                           "uninst_config": [C.c_int] * 6}.items():
            getattr(cls.lib, name).argtypes, getattr(cls.lib, name).restype = args, C.c_int
        cls.lib.uc_first_init()
        cls.addClassCleanup(cls.lib.response_init)

    seed = uninstall.WebUninstall.seed
    state = uninstall.WebUninstall.state
    value = combined.WebUninstallConnection.value
    assert_released = combined.WebUninstallConnection.assert_released
    wire = http.WebUninstallHttp.wire

    def attach(self):
        server, client = socket.socketpair()
        self.addCleanup(client.close)
        fd = server.detach()
        identity = os.fstat(fd)
        def close_remaining():
            try:
                current = os.fstat(fd)
                if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino): os.close(fd)
            except OSError as error:
                if error.errno != errno.EBADF: raise
        self.addCleanup(close_remaining)
        self.close_remaining = close_remaining
        attach = getattr(self.lib, "guarded_attach", self.lib.uc_attach)
        self.assertEqual(attach(0, fd, client.fileno()), 0)
        return client, fd

    def setUp(self):
        self.lib.response_init(); self.addCleanup(self.lib.response_init)
        self.name = "uninstall.sh"
        self.record = self.hcls.store / (self.name + ".json")
        self.meta = self.metadata / ".appmeta"
        self.seed(); self.sessions.write_text("offline-session-a\n")
        (self.hcls.store / ".lock").touch(mode=0o600, exist_ok=True)

    def attempt(self, half_close=False, **kwargs):
        client, fd = self.attach()
        client.sendall(self.wire(**kwargs))
        if half_close: client.shutdown(socket.SHUT_WR)
        self.lib.uc_receive(0)
        self.close_remaining()  # Host owns old fd when original reset retires it.
        client.settimeout(1)
        chunks = []
        while True:
            part = client.recv(4096)
            if not part: break
            chunks.append(part)
        self.assertEqual(self.lib.response_value(5), 0)
        self.assertEqual(self.value(6), 0)
        self.assert_released()
        return b"".join(chunks)

    def decode(self, raw, status):
        head, body = raw.split(b"\r\n\r\n", 1)
        self.assertTrue(head.startswith(b"HTTP/1.1 " + str(status).encode() + b" "))
        self.assertEqual(raw.count(b"HTTP/1.1 "), 1)
        headers = dict(line.split(b": ", 1) for line in head.split(b"\r\n")[1:])
        self.assertEqual(int(headers[b"Content-Length"]), len(body))
        self.assertEqual(headers[b"Connection"], b"close")
        self.assertEqual(headers[b"Content-Type"], b"application/json; charset=utf-8")
        return json.loads(body)

    def test_original_response_bytes_and_close_on_complete_uninstall(self):
        body = self.decode(self.attempt(), 200)
        self.assertTrue(body["ok"]); self.assertEqual(body["cleanup"], 0)
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual([self.lib.response_value(i) for i in (0, 1, 6)], [1, 1, 1])

    def test_short_write_and_eintr_use_original_loop_without_duplicate_response(self):
        self.lib.response_config(errno.EINTR, 1, 7, 0)
        self.assertTrue(self.decode(self.attempt(), 200)["ok"])
        self.assertGreater(self.lib.response_value(2), 20)
        self.assertEqual(self.lib.response_value(0), 1)

    def test_eagain_before_header_does_not_retry_mutation_or_report_delivery(self):
        self.lib.response_config(errno.EAGAIN, 1, 0, 0)
        self.assertEqual(self.attempt(), b"")
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual([self.lib.response_value(i) for i in (0, 1, 2)], [1, 0, 1])

    def test_failure_after_header_preserves_exact_partial_wire_and_committed_files(self):
        self.lib.response_config(errno.EPIPE, 2, 0, 0)
        raw = self.attempt()
        self.assertTrue(raw.startswith(b"HTTP/1.1 200 OK\r\n")); self.assertTrue(raw.endswith(b"\r\n\r\n"))
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual([self.lib.response_value(i) for i in (0, 1, 2)], [1, 0, 2])

    def test_close_requested_during_actual_short_send_is_deferred_until_response_returns(self):
        self.lib.response_config(0, 0, 11, 1)
        self.assertTrue(self.decode(self.attempt(), 200)["ok"])
        self.assertEqual(self.lib.response_value(0), 1)

    def test_reset_during_send_preserves_body_until_return_and_host_closes_original_fd(self):
        self.lib.response_config(0, 0, 13, 2)
        self.assertTrue(self.decode(self.attempt(), 200)["ok"])
        self.assertEqual(self.lib.response_value(0), 1)

    def test_real_disconnected_peer_does_not_undo_last_commit_or_retry_send(self):
        self.lib.uc_config(10, 9, 0)
        self.assertEqual(self.attempt(), b"")
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual([self.lib.response_value(i) for i in (0, 1, 2, 4)], [1, 0, 1, errno.EPIPE])

    def test_real_nonblocking_full_socket_leaves_committed_state_with_no_response_retry(self):
        client, fd = self.attach()
        os.set_blocking(fd, False)
        filled = 0
        while True:
            try: filled += os.write(fd, b"x" * 4096)
            except BlockingIOError: break
        client.sendall(self.wire()); self.lib.uc_receive(0); self.close_remaining()
        data = bytearray()
        while True:
            part = client.recv(65536)
            if not part: break
            data.extend(part)
        self.assertEqual(data, b"x" * filled)
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual([self.lib.response_value(i) for i in (0, 1, 2, 4, 5)], [1, 0, 1, errno.EAGAIN, 0])
        self.assert_released()

    def test_authorization_failure_sends_original_401_without_starting_uninstall(self):
        self.assertFalse(self.decode(self.attempt(cookie=b"webd=wrong"), 401)["ok"])
        self.assertEqual(self.state(), (True, True, True, True))
        self.assertEqual(self.lib.response_value(6), 0)

    def test_invalid_json_sends_one_original_400_without_starting_request(self):
        self.assertFalse(self.decode(self.attempt(body=b"{}"), 400)["ok"])
        self.assertEqual(self.value(13), 0)
        self.assertEqual(self.state(), (True, True, True, True))

    def test_pending_external_cleanup_retains_original_success_with_pending(self):
        self.lib.uninst_config(errno.EBUSY, 0, 1, 0, 0, 0)
        self.assertTrue(self.decode(self.attempt(), 200)["pending"])
        self.assertEqual(self.state(), (True, True, True, True))

    def test_cancel_after_script_delete_sends_original_failure_and_keeps_partial_state(self):
        self.lib.uc_config(8, 1, 0)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.state(), (False, False, True, True))

    def test_cancel_after_last_commit_does_not_replace_original_success(self):
        self.lib.uc_config(10, 1, 0)
        self.assertTrue(self.decode(self.attempt(), 200)["ok"])
        self.assertEqual(self.state(), (False, False, False, False))

    def test_preparation_failure_has_single_fixture_error_before_socket_retirement(self):
        self.lib.uninst_config(0, 0, 1, 0, 0, 1)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.value(1), -1)
        self.assertEqual(self.value(13), 0)
        self.assertEqual(self.lib.response_value(0), 1)
        self.assertEqual(self.state(), (True, True, True, True))

    def test_half_closed_request_can_receive_complete_response(self):
        self.assertTrue(self.decode(self.attempt(half_close=True), 200)["ok"])

    def test_non_target_inline_logout_cannot_send_synthetic_success(self):
        self.assertTrue(self.decode(self.attempt(target=b"/api/logout"), 501)["fixture_unavailable"])
        self.assertEqual(self.state(), (True, True, True, True))
        self.assertEqual(self.lib.response_value(0), 1)
        self.assertTrue(self.decode(self.attempt(), 200)["ok"])
        self.assertEqual(self.state(), (False, False, False, False))

    def test_receive_header_rejection_sends_original_error_without_route_or_mutation(self):
        client, fd = self.attach()
        client.sendall(self.wire(extra=b"Content-Length: 999\r\n"))
        self.lib.uc_receive(0); self.close_remaining()
        raw = bytearray()
        while True:
            part = client.recv(4096)
            if not part: break
            raw.extend(part)
        self.assertFalse(self.decode(bytes(raw), 400)["ok"])
        self.assertEqual(self.value(0), 0)
        self.assertEqual(self.state(), (True, True, True, True))
        self.assertEqual(self.lib.response_value(5), 0)

    def test_all_original_sync_faults_keep_one_response_and_separate_uncertain_forget(self):
        self.attempt(); maximum = self.lib.uninst_syncs()
        uncertain = 0
        for index in range(1, maximum + 1):
            self.lib.response_init(); self.seed()
            self.lib.uninst_config(0, 0, 1, 0, 0, index)
            raw = self.attempt()
            status = int(raw.split(b" ", 2)[1]); body = self.decode(raw, status)
            self.assertEqual(self.lib.response_value(0), 1)
            if self.value(3) == 1:
                uncertain += 1
                self.assertEqual(self.value(2), 1)
                self.assertFalse(self.record.exists())
                self.assertTrue(body["ok"])  # Original helper ignores forget fsync error.
        self.assertEqual(uncertain, 1)

    def test_sender_extraction_rejects_drift_existing_or_non_tmp_output(self):
        bad = self.work / "response-drift.c"; bad.write_bytes(self.webd.read_bytes() + b"\n")
        for source, dest in ((bad, self.work / "bad-response.h"), (self.webd, self.response_header),
                             (self.webd, writers.DRAFT / "forbidden-response.h")):
            with self.assertRaises(ValueError): self.response_extractor.extract(source, dest)
        self.assertEqual(set(self.response_pins), set(self.response_extractor.FUNCTIONS))

    def test_native_socket_matrix_and_sanitizers(self):
        env = dict(os.environ, ASAN_OPTIONS="detect_leaks=1:halt_on_error=1", UBSAN_OPTIONS="halt_on_error=1")
        for binary in (self.runner, self.sanitized):
            result = subprocess.run([str(binary)], env=env, capture_output=True, text=True, timeout=100)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("response rounds=20 cases=180 fd_stable=1", result.stdout)
            self.assertFalse(result.stderr)

    def test_fixture_macro_required(self):
        command = [p for p in self.command if p != "-DLX06_SETTINGS_DRAFT_FIXTURE=1"]
        result = subprocess.run([*command, "-DWEB_RESPONSE_NO_MAIN", "-shared", "-fPIC", "-o",
                                 str(self.work / "forbidden-response.so")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
