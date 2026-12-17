"""T21/T24 original upload route/auth/receive and borrowed response lifetime."""
import ctypes as C
import errno
import fcntl
import importlib.util
import json
import os
import socket
import subprocess
import unittest

import test_web_upload_draft as upload
import test_web_writer_draft as writers


class WebUploadHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        writers.WebWriter.setUpClass.__func__(cls)
        cls.modules, cls.extracted = {}, {}
        cls.sessions = cls.work / "sessions"
        extractions = [
            ("extract-web-connections", "web-connections.generated.h", (), {}),
            ("extract-web-response", "web-response.generated.h", (), {}),
            ("extract-web-uninstall-http", "web-http.generated.h", (cls.sessions,), {"upload": True}),
            ("extract-web-upload", "web-upload.generated.h", (), {"shared_header": True}),
        ]
        directories = getattr(cls, "DIRECTORY_STAGE", False)
        marker = getattr(cls, "MARKER_STAGE", False)
        admission = getattr(cls, "ADMISSION_STAGE", False)
        backup = getattr(cls, "BACKUP_STAGE", False)
        postrun = getattr(cls, "POSTRUN_STAGE", False)
        report = getattr(cls, "REPORT_STAGE", False)
        if postrun:
            extractions.append(("extract-web-upload-postrun", "web-upload-postrun.generated.h", (), {}))
        if admission:
            cls.backup = cls.work / ("backup-parent/backup" if getattr(cls, "BACKUP_NESTED", False) else "backup")
            extractions.append(("extract-web-upload-admission", "web-upload-admission.generated.h", (cls.backup,), {"backup_guard": backup}))
        if backup:
            extractions.append(("extract-web-upload-backup", "web-upload-backup.generated.h", (), {}))
        if marker:
            cls.marker_pins = writers.extractor.extract(cls.webd, cls.work / "web-writers-marker.generated.h",
                cls.uploads, cls.persistent, cls.metadata, upload_marker=True, upload_report=report)
            spec = importlib.util.spec_from_file_location("upload_marker_extract", writers.DRAFT / "extract-web-upload-marker.py")
            cls.marker_module = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.marker_module)
            cls.shared_marker_pins = cls.marker_module.extract(cls.work / "web-upload-marker.generated.h", upload_report=report)
        if directories:
            cls.logs = cls.work / "upload-logs"
            extractions.append(("extract-web-upload-directories", "web-upload-directories.generated.h", (cls.logs,), {}))
        for name, output, args, kwargs in extractions:
            spec = importlib.util.spec_from_file_location(name, writers.DRAFT / (name + ".py"))
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            cls.modules[name] = module
            cls.extracted[name] = module.extract(cls.webd, cls.work / output, *args, **kwargs)
        wrapper = cls.work / "upload-http-wrapper.c"
        wrapper.write_text(('#define LX06_UPLOAD_REPORT_FIXTURE 1\n' if report else '') +
            ('#define LX06_UPLOAD_POSTRUN_FIXTURE 1\n' if postrun else '') +
            ('#define LX06_UPLOAD_BACKUP_FIXTURE 1\n' if backup else '') +
            ('#define LX06_UPLOAD_ADMISSION_FIXTURE 1\n' if admission else '') +
            ('#define LX06_UPLOAD_MARKER_FIXTURE 1\n' if marker else '') +
            ('#define LX06_UPLOAD_DIRECTORIES_FIXTURE 1\n' if directories else '') +
            '#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
            '#undef main\n#include "ctl-owner.inc"\n#include "ctl-writer.inc"\n'
            '#include "ctl-bootstrap.inc"\n' +
            ('#include "web-writers-marker.generated.h"\n' if marker else '#include "web-writers.generated.h"\n') +
            '#include "ctl-web-writer.inc"\n#include "ctl-request.h"\n#include "ctl-web-request.inc"\n' +
            ('#include "ctl-web-upload-directories.inc"\n' if directories else '') +
            '#include "web-connections.generated.h"\n#include "ctl-web-connection.inc"\n'
            '#include "web-http.generated.h"\n#include "ctl-web-upload.inc"\n' +
            ('#include "test-web-upload-report.c"\n' if report else
             '#include "test-web-upload-postrun.c"\n' if postrun else
             '#include "test-web-upload-backup.c"\n' if backup else
             '#include "test-web-upload-admission.c"\n' if admission else
             '#include "test-web-upload-marker.c"\n' if marker else '#include "test-web-upload-http.c"\n'))
        cls.command = [*cls.hcls.flags, "-I" + str(cls.work), str(wrapper), *cls.hcls.sources[1:],
                       str(writers.DRAFT / "ctl-request.c"), "-Wl,--wrap=fsync"]
        if marker: cls.command.append("-Wl,--wrap=fcntl,--wrap=unlinkat")
        if backup: cls.command.append("-Wl,--wrap=mkdirat,--wrap=fchmod")
        cls.library, cls.runner, cls.sanitized = [cls.work / n for n in ("upload-http.so", "upload-http-runner", "upload-http-sanitized")]
        for target, extra in ((cls.library, ["-shared", "-fPIC", "-DWEB_UPLOAD_HTTP_NO_MAIN"]),
                              (cls.runner, []), (cls.sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                               "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.command, *extra, "-o", str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        cls.lib = C.CDLL(str(cls.library))
        for name, args, restype in (("uh_first_init", [], None), ("uh_init", [], None),
            ("uh_attach", [C.c_int, C.c_int], C.c_int), ("uh_receive", [], None),
            ("uh_value", [C.c_int], C.c_long), ("uh_config", [C.c_int] * 4, None),
            ("uh_send_config", [C.c_int] * 4, None),
            ("uh_preflight_config", [C.c_int] * 4 + [C.c_long] * 2, None),
            ("uh_set_review", [writers.REVIEW, C.c_void_p], None),
            ("uh_set_event", [upload.EVENT], None),
            ("web_writer_candidate_view", [C.c_void_p, C.c_void_p], C.c_int)):
            getattr(cls.lib, name).argtypes, getattr(cls.lib, name).restype = args, restype
        cls.lib.uh_first_init(); cls.addClassCleanup(cls.lib.uh_init)

    multipart = upload.WebUpload.multipart

    def setUp(self):
        self.lib.uh_init(); self.addCleanup(self.lib.uh_init)
        # Reuse the existing class-owned private directory initialization.
        for root, mode in ((self.uploads, 0o700), (self.persistent, 0o755),
                           (self.metadata, 0o755), (self.hcls.store, 0o700)):
            if root.exists(): writers.shutil.rmtree(root)
            root.mkdir(mode=mode)
        self.sessions.write_text("offline-session-a\n"); self.sessions.chmod(0o600)
        self.name = "upload.sh"; self.content = b"#!/bin/sh\r\n# synthetic upload\r\nexit 2\r\n"
        self.meta = self.metadata / ".appmeta"
        self.errors, self.seen = [], []

    def values(self, *keys):
        return tuple(self.lib.uh_value(key) for key in keys)

    def wire(self, *, body=None, cookie=b"webd=offline-session-a", target=b"/api/apps", method=b"POST", extra=b""):
        body = self.multipart() if body is None else body
        return method + b" " + target + b" HTTP/1.1\r\nCookie: " + cookie + \
            b"\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: " + \
            str(len(body)).encode() + b"\r\n" + extra + b"\r\n" + body

    def attach(self):
        server, client = socket.socketpair(); self.addCleanup(client.close)
        fd = server.detach(); identity = os.fstat(fd)
        def close_remaining():
            try:
                current = os.fstat(fd)
                if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino): os.close(fd)
            except OSError as error:
                if error.errno != errno.EBADF: raise
        self.addCleanup(close_remaining); self.close_remaining = close_remaining
        self.assertEqual(self.lib.uh_attach(fd, client.fileno()), 0)
        return client, fd

    def audit(self, review=None):
        def check(scope, operation, name, data, length, ctx):
            try:
                self.seen.append((operation, name, C.string_at(data, length)))
                with (self.hcls.store / ".lock").open("rb") as lock:
                    with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return review(scope) if review else 0
            except BaseException as error:
                self.errors.append(error); return 1
        self.review = writers.REVIEW(check); self.lib.uh_set_review(self.review, None)

    def receive_all(self, client):
        self.close_remaining(); client.settimeout(1)
        raw = bytearray()
        while True:
            part = client.recv(65536)
            if not part: break
            raw.extend(part)
        self.assertFalse(self.errors)
        self.assertEqual(self.values(13, 14, 15, 16, 17, 18, 19, 23, 25), (0, -1, 0, 0, 0, 0, 0, 0, 0))
        if (self.hcls.store / ".lock").exists():
            with (self.hcls.store / ".lock").open("rb") as lock: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertFalse((self.metadata / ".deploy.lock").exists())
        return bytes(raw)

    def attempt(self, *, half_close=False, fragments=None, review=None, **kwargs):
        client, fd = self.attach(); self.audit(review)
        wire = self.wire(**kwargs)
        if fragments:
            start = 0
            for end in fragments:
                client.sendall(wire[start:end]); self.lib.uh_receive(); start = end
                self.assertEqual(self.values(0, 1, 6), (0, 0, 0))
            client.sendall(wire[start:])
        else: client.sendall(wire)
        if half_close: client.shutdown(socket.SHUT_WR)
        self.lib.uh_receive()
        return self.receive_all(client)

    def decode(self, raw, status):
        head, body = raw.split(b"\r\n\r\n", 1)
        self.assertTrue(head.startswith(b"HTTP/1.1 " + str(status).encode() + b" "))
        self.assertEqual(raw.count(b"HTTP/1.1 "), 1)
        headers = dict(line.split(b": ", 1) for line in head.split(b"\r\n")[1:])
        self.assertEqual(int(headers[b"Content-Length"]), len(body))
        self.assertEqual(headers[b"Connection"], b"close")
        return json.loads(body)

    def no_write(self):
        self.assertFalse(list(self.uploads.iterdir())); self.assertFalse(list(self.persistent.iterdir()))
        self.assertFalse(list(self.metadata.iterdir())); self.assertFalse(list(self.hcls.store.iterdir()))

    def test_original_route_auth_receive_preflight_reaches_locked_write_and_borrowed_send(self):
        result = self.decode(self.attempt(target=b"/api/apps?run=1&profile=resident&isroot=1"), 200)
        self.assertEqual(result, {"fixture_saved": True, "run_executed": False})
        self.assertEqual(self.values(0, 1, 2, 3, 4, 5, 6, 10, 11, 20), (1, 1, 0, 0, 0, 0, 1, 1, 1, 1))
        self.assertEqual(self.seen, [(1, b"upload.sh", self.content.replace(b"\r", b""))])
        self.assertEqual((self.persistent / self.name).read_bytes(), self.seen[0][2])

    def test_fragmented_receive_and_half_close_do_not_start_until_complete(self):
        result = self.decode(self.attempt(fragments=[17, 53, len(self.wire())-9], half_close=True), 200)
        self.assertTrue(result["fixture_saved"]); self.assertEqual(self.values(0, 1, 6), (1, 1, 1))

    def test_auth_rejects_missing_wrong_or_nonexact_token_without_preflight(self):
        for cookie in (b"", b"webd=wrong", b"webd=offline-session-ax"):
            self.lib.uh_init()
            self.assertFalse(self.decode(self.attempt(cookie=cookie), 401)["ok"])
            self.assertEqual(self.values(1, 6, 30, 31, 32, 33), (0, 0, 0, 0, 0, 0)); self.no_write()

    def test_original_substring_cookie_selection_is_retained_with_exact_valid_token(self):
        # Original sess_token_from_cookie uses strstr("webd="). This fixture
        # characterizes that legacy behavior; it does not introduce a parser
        # fix or claim an exact cookie-name boundary was validated.
        self.assertTrue(self.decode(self.attempt(cookie=b"xwebd=offline-session-a"), 200)["fixture_saved"])
        self.assertEqual(self.values(1, 6), (1, 1))

    def test_original_duplicate_length_rejection_precedes_route_and_write(self):
        self.assertFalse(self.decode(self.attempt(extra=b"Content-Length: 999\r\n"), 400)["ok"])
        self.assertEqual(self.values(0, 1, 6), (0, 0, 0)); self.no_write()

    def test_original_multipart_error_sends_once_and_finishes_unstarted_request(self):
        self.assertFalse(self.decode(self.attempt(body=self.multipart()[:-1]), 400)["ok"])
        self.assertEqual(self.values(1, 2, 3, 4, 5, 6, 10), (1, -1, 777, 777, 777, 0, 1)); self.no_write()

    def test_original_external_preflight_refusals_do_not_prepare_store(self):
        for config, status in (((1, 0, 0, 0, 65536, 65536), 409), ((0, 1, 0, 0, 65536, 65536), 400),
                               ((0, 0, 1, 0, 65536, 65536), 409), ((0, 0, 0, 0, 511, 65536), 507)):
            self.lib.uh_init(); self.lib.uh_preflight_config(*config)
            self.assertFalse(self.decode(self.attempt(), status)["ok"])
            self.assertEqual(self.values(2, 3, 6, 10), (-1, 777, 0, 1)); self.no_write()

    def test_close_reset_cancel_expiry_and_dependency_loss_during_original_preflight(self):
        for stage in (10, 11, 12, 13):
            for action in (1, 2, 3, 4, 5):
                self.lib.uh_init(); self.lib.uh_config(stage, action, 0, 0)
                self.assertFalse(self.decode(self.attempt(), 503)["ok"])
                self.assertEqual(self.values(6, 24), (0, 1)); self.no_write()

    def test_reentrant_upload_during_preflight_and_review_cannot_retire_outer_request(self):
        for stage in (11, 20):
            self.lib.uh_init(); self.lib.uh_config(stage, 7, 0, 0)
            self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
            self.assertEqual(self.values(6, 24), (1, 1))

    def test_locked_review_rejection_preserves_existing_candidate_and_private_user_record(self):
        old = self.persistent / self.name; old.write_bytes(b"old candidate"); old.chmod(0o755)
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"opaque":"synthetic_private_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        self.lib.uh_config(0, 0, 0, 1)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.values(3, 4, 5, 6), (0, 0, -1, 1))
        self.assertEqual(old.read_bytes(), b"old candidate")
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))

    def test_current_native_view_reupload_preserves_user_settings_under_actual_http(self):
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"opaque":"synthetic_private_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        def review(scope):
            view = C.create_string_buffer(16385)
            self.assertEqual(self.lib.web_writer_candidate_view(scope, view), 0)
            self.assertNotIn(b"synthetic_private_value", view.value)
            self.assertEqual(json.loads(view.value)["status"], "offline_unverified")
            return 0
        body = self.multipart(content=("#!/bin/sh\n" + writers.helper_tests.HEADER).encode())
        self.assertTrue(self.decode(self.attempt(body=body, review=review), 200)["fixture_saved"])
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))

    def test_cancel_after_temp_fsync_preserves_old_candidate(self):
        old = self.persistent / self.name; old.write_bytes(b"old candidate"); old.chmod(0o755)
        self.lib.uh_config(106, 1, 0, 0)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(old.read_bytes(), b"old candidate"); self.assertFalse(list(self.uploads.iterdir()))
        self.assertEqual(self.values(3, 4, 5, 24), (0, 0, -1, 1))

    def test_late_cancellation_keeps_partial_files_and_does_not_retry(self):
        self.lib.uh_config(109, 3, 0, 0)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.values(3, 4, 5, 6), (0, 0, -1, 1))
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))
        self.assertTrue((self.uploads / self.name).exists()); self.assertFalse(self.meta.exists())

    def test_cancel_after_last_commit_preserves_success_and_final_file(self):
        self.lib.uh_config(112, 1, 0, 0)
        self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
        self.assertEqual(self.values(3, 4, 5, 24), (0, 0, 0, 1))
        self.assertTrue(self.meta.exists()); self.assertFalse(list(self.uploads.iterdir()))

    def test_sender_eintr_short_writes_and_retirement_after_commit(self):
        for retire in (0, 1, 2):
            self.lib.uh_init(); self.lib.uh_send_config(errno.EINTR, 1, 7, retire)
            self.assertTrue(self.decode(self.attempt(), 200)["fixture_saved"])
            self.assertEqual(self.values(10, 11, 6), (1, 1, 1))

    def test_send_failure_before_or_after_header_never_retries_committed_upload(self):
        for code, at in ((errno.EAGAIN, 1), (errno.EPIPE, 2)):
            self.lib.uh_init(); self.lib.uh_send_config(code, at, 0, 0)
            raw = self.attempt()
            if at == 1: self.assertEqual(raw, b"")
            else: self.assertTrue(raw.startswith(b"HTTP/1.1 200 OK\r\n")); self.assertTrue(raw.endswith(b"\r\n\r\n"))
            self.assertEqual(self.values(3, 4, 5, 6, 10, 11, 12, 22), (0, 0, 0, 1, 1, 0, at, code))
            self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))

    def test_failed_original_preflight_send_is_not_replaced_by_fixture_error(self):
        self.lib.uh_send_config(errno.EAGAIN, 1, 0, 0)
        self.assertEqual(self.attempt(body=b"invalid multipart"), b"")
        self.assertEqual(self.values(2, 6, 10, 12), (-1, 0, 1, 1)); self.no_write()

    def test_real_disconnect_after_commit_preserves_saved_bytes(self):
        self.lib.uh_config(30, 6, 0, 0)
        self.assertEqual(self.attempt(), b"")
        self.assertEqual(self.values(3, 4, 5, 6, 10, 22), (0, 0, 0, 1, 1, errno.EPIPE))
        self.assertTrue(self.meta.exists())

    def test_real_nonblocking_full_socket_cannot_retry_committed_upload(self):
        client, fd = self.attach(); self.audit(); os.set_blocking(fd, False)
        filled = 0
        while True:
            try: filled += os.write(fd, b"x" * 4096)
            except BlockingIOError: break
        client.sendall(self.wire()); self.lib.uh_receive()
        self.assertEqual(self.receive_all(client), b"x" * filled)
        self.assertEqual(self.values(3, 4, 5, 6, 10, 11, 12, 22), (0, 0, 0, 1, 1, 0, 1, errno.EAGAIN))
        self.assertTrue(self.meta.exists())

    def test_close_during_original_preflight_error_send_remains_borrowed_until_return(self):
        self.lib.uh_send_config(0, 0, 7, 1)
        self.assertFalse(self.decode(self.attempt(body=b"bad multipart"), 400)["ok"])
        self.assertEqual(self.values(2, 6, 10), (-1, 0, 1)); self.no_write()

    def test_original_sync_failures_retire_request_and_keep_layered_partial_results(self):
        self.attempt(); maximum = self.values(8)[0]
        for fault in range(1, maximum + 1):
            self.setUp(); self.lib.uh_config(0, 0, fault, 0)
            raw = self.attempt(); self.decode(raw, int(raw.split(b" ", 2)[1]))
            self.assertEqual(self.values(10), (1,))
            if fault == 9:
                self.assertEqual(self.values(3, 4, 5), (0, 0, -1))
                self.assertTrue((self.persistent / self.name).exists())
                self.assertTrue((self.uploads / self.name).exists()); self.assertFalse(self.meta.exists())

    def test_non_target_handlers_remain_unavailable(self):
        for target in (b"/api/apps/uninstall", b"/api/logout", b"/api/apps/run"):
            self.lib.uh_init()
            self.assertTrue(self.decode(self.attempt(target=target), 501)["fixture_unavailable"])
            self.assertEqual(self.values(1, 6), (0, 0)); self.no_write()

    def test_shared_extractors_keep_original_pins_and_default_output_unchanged(self):
        normal = self.work / "normal-upload.h"
        module = self.modules["extract-web-upload"]
        pins = module.extract(self.webd, normal)
        self.assertEqual(pins, self.extracted["extract-web-upload"])
        self.assertEqual(normal.read_text().count("static const char *hdr_get("), 1)
        self.assertNotIn("static const char *hdr_get(", (self.work / "web-upload.generated.h").read_text())
        self.assertEqual((self.work / "web-http.generated.h").read_text().count("static const char *hdr_get("), 1)
        with self.assertRaises(ValueError): module.extract(self.webd, self.work / "invalid.h", shared_header=1)
        with self.assertRaises(ValueError): self.modules["extract-web-uninstall-http"].extract(
            self.webd, self.work / "invalid-http.h", self.sessions, upload="upload")

    def test_native_and_sanitized_socket_lifecycle_matrix(self):
        for binary in (self.runner, self.sanitized):
            result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=100,
                env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("upload HTTP rounds=20 cases=240 fd_stable=1", result.stdout)
            self.assertFalse(result.stderr)

    def test_fixture_macro_required(self):
        command = [p for p in self.command if p != "-DLX06_SETTINGS_DRAFT_FIXTURE=1"]
        result = subprocess.run([*command, "-DWEB_UPLOAD_HTTP_NO_MAIN", "-shared", "-fPIC", "-o",
                                 str(self.work / "forbidden.so")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn("fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
