"""T21/T24 original connection lifecycle -> existing request/writer, TMP only."""
import ctypes as C
import hashlib
import importlib.util
import os
import socket
import subprocess
import unittest

import test_web_writer_draft as writers

spec = importlib.util.spec_from_file_location("web_connection_extract", writers.DRAFT / "extract-web-connections.py")
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)


class WebConnection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        writers.WebWriter.setUpClass.__func__(cls)
        cls.connection_header = cls.work / "web-connections.generated.h"
        cls.connection_pins = extractor.extract(cls.webd, cls.connection_header)
        cls.connection_wrapper = cls.work / "connection-wrapper.c"
        text = cls.wrapper.read_text().replace('#include "test-web-writer.c"',
            '#include "ctl-request.h"\n#include "ctl-web-request.inc"\n'
            '#include "web-connections.generated.h"\n#include "ctl-web-connection.inc"\n'
            '#include "test-web-connection.c"')
        cls.connection_wrapper.write_text(text)
        cls.connection_library, cls.connection_runner, cls.connection_sanitized = [cls.work / n for n in
            ("connection.so", "connection-runner", "connection-sanitized")]
        sources = [str(cls.connection_wrapper), *cls.hcls.sources[1:], str(writers.DRAFT / "ctl-request.c")]
        for target, extra in ((cls.connection_library, ["-fPIC", "-shared", "-DWEB_CONNECTION_NO_MAIN"]),
                              (cls.connection_runner, []),
                              (cls.connection_sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                                  "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.hcls.flags, *extra, *sources, "-Wl,--wrap=fsync", "-o", str(target)],
                                    capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        cls.connection_lib = C.CDLL(str(cls.connection_library))
        for name, args in {
            "wc_first_init": [], "wc_init": [], "wc_attach": [C.c_int, C.c_int, C.c_long],
            "wc_bind_pending": [C.c_int], "wc_pending_reason": [C.c_int], "wc_finish_pending": [C.c_int],
            "wc_close": [C.c_int], "wc_reset": [C.c_int], "wc_receive": [C.c_int], "wc_step": [C.c_int],
            "wc_expire": [C.c_long], "wc_time": [C.c_long], "wc_budget": [C.c_size_t],
            "wc_reenter": [C.c_int],
            "wc_config": [C.c_int] * 4, "wc_value": [C.c_int, C.c_int],
        }.items():
            getattr(cls.connection_lib, name).argtypes = args
            getattr(cls.connection_lib, name).restype = C.c_int
        cls.connection_lib.wc_first_init()
        cls.addClassCleanup(cls.connection_lib.wc_init)

    def setUp(self):
        writers.WebWriter.setUp(self)
        self.lib = self.connection_lib
        self.lib.wc_init()
        self.addCleanup(self.lib.wc_init)
        self.name = "connection.sh"
        self.content = b"#!/bin/sh\r\nexit 2\r\n"

    def value(self, key, index=0):
        return self.lib.wc_value(key, index)

    def attach(self, index=0, last=100):
        server, client = socket.socketpair()
        self.addCleanup(server.close); self.addCleanup(client.close)
        fd = os.dup(server.fileno())  # original conn_close owns THIS duplicate
        self.assertEqual(self.lib.wc_attach(index, fd, last), 0)
        return server, client, fd

    def request(self, body=None):
        if body is None: body = self.content
        return b"POST /synthetic HTTP/1.1\r\nContent-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body

    def state(self):
        return tuple((root / name).exists() for root, name in
                     ((self.uploads, self.name), (self.persistent, self.name), (self.metadata, ".appmeta")))

    def clean_candidates(self):
        for root in (self.uploads, self.persistent, self.metadata):
            for path in root.iterdir(): path.unlink()

    def saved(self):
        self.assertEqual([self.value(k) for k in (1, 2, 3, 4, 9)], [1, 0, 0, 0, 0])
        self.assertEqual(self.state(), (False, True, True))
        self.assertEqual(self.value(0), -1)
        self.assertFalse(self.value(11)); self.assertFalse(self.value(13))

    def test_actual_receive_delivers_exact_normalized_body_then_closes(self):
        _, client, fd = self.attach()
        client.sendall(self.request()); self.lib.wc_receive(0)
        self.saved()
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))
        with self.assertRaises(OSError): os.fstat(fd)

    def test_actual_fragmented_header_and_body_route_only_after_complete(self):
        _, client, _ = self.attach()
        data = self.request()
        for part in (data[:7], data[7:-5], data[-5:]):
            client.sendall(part); self.lib.wc_receive(0)
            if part != data[-5:]: self.assertEqual(self.value(1), 0)
        self.saved()

    def test_complete_half_closed_request_still_saves(self):
        _, client, _ = self.attach()
        client.sendall(self.request()); client.shutdown(socket.SHUT_WR)
        self.lib.wc_receive(0); self.saved()

    def test_actual_receive_managed_delete_and_retirement_preserve_metadata_order(self):
        meta = self.metadata / ".appmeta"
        for action in (0, 1):
            with self.subTest(action=action):
                self.lib.wc_init(); self.clean_candidates()
                (self.uploads / self.name).write_bytes(b"tmp fixture")
                (self.persistent / self.name).write_bytes(b"persistent fixture")
                meta.write_text("first.sh|1\nconnection.sh|2\nlast.sh|3\n")
                _, client, _ = self.attach()
                # Two original deploy-lock + three bootstrap fsyncs precede deletion.
                self.lib.wc_config(6 if action else 0, action, 0, 2)
                client.sendall(self.request(b"")); self.lib.wc_receive(0)
                self.assertEqual([self.value(k) for k in (2, 3, 4, 9)], [0, 0, -1 if action else 0, 0])
                self.assertFalse((self.uploads / self.name).exists())
                self.assertEqual((self.persistent / self.name).exists(), bool(action))
                self.assertEqual(meta.read_text(), "first.sh|1\n" + ("connection.sh|2\n" if action else "") + "last.sh|3\n")

    def test_reset_cancels_before_releasing_resources_and_preserves_original_fd_contract(self):
        _, _, fd = self.attach()
        self.assertEqual(self.lib.wc_bind_pending(0), 0)
        self.lib.wc_reset(0)
        self.assertEqual(self.lib.wc_pending_reason(0), 1)
        self.assertFalse(self.value(11)); self.assertEqual(self.value(0), -1)
        os.fstat(fd); os.close(fd)  # reset itself deliberately does not close it

    def test_close_eof_and_repeated_close_cancel_original_slot_only(self):
        for mode in (0, 1):
            with self.subTest(mode=mode):
                self.lib.wc_init()
                _, client, fd = self.attach()
                self.attach(1)
                self.assertEqual(self.lib.wc_bind_pending(0), 0)
                self.assertEqual(self.lib.wc_bind_pending(1), 0)
                if mode: client.shutdown(socket.SHUT_WR); self.lib.wc_receive(0)
                else: self.lib.wc_close(0)
                self.lib.wc_close(0)
                self.assertEqual(self.lib.wc_pending_reason(0), 1)
                self.assertEqual(self.lib.wc_pending_reason(1), 0)
                self.assertTrue(self.value(11, 1))
                with self.assertRaises(OSError): os.fstat(fd)

    def test_original_idle_boundary_is_strict_and_does_not_expire_active_peer(self):
        self.attach(0, 100); self.attach(1, 160)
        self.lib.wc_bind_pending(0); self.lib.wc_bind_pending(1)
        self.lib.wc_expire(160)
        self.assertGreaterEqual(self.value(0), 0)
        self.lib.wc_expire(161)
        self.assertEqual(self.value(0), -1)
        self.assertEqual(self.lib.wc_pending_reason(0), 1)
        self.assertGreaterEqual(self.value(0, 1), 0)
        self.assertEqual(self.lib.wc_pending_reason(1), 0)

    def test_original_bad_headers_and_budget_refuse_before_route(self):
        bad = (b"POST / HTTP/1.1\r\nContent-Length: -1\r\n\r\n",
               b"POST / HTTP/1.1\r\nContent-Length: 0\r\nContent-Length: 0\r\n\r\n",
               b"POST / HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n")
        for data in bad:
            with self.subTest(data=data):
                self.lib.wc_init(); _, client, _ = self.attach(); self.lib.wc_bind_pending(0)
                client.sendall(data); self.lib.wc_receive(0)
                self.assertEqual([self.value(k) for k in (1, 6, 7, 0)], [0, 1, 400, -1])
                self.assertEqual(self.lib.wc_pending_reason(0), 1)
        self.lib.wc_init(); _, client, _ = self.attach(); self.lib.wc_budget(0)
        client.sendall(self.request()); self.lib.wc_receive(0)
        self.assertEqual([self.value(k) for k in (1, 6, 7, 0)], [0, 1, 503, -1])

    def test_original_loop_accept_receive_callbacks_and_same_slot_reuse(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0)); listener.listen(4); listener.setblocking(False)
            for cycle in range(2):
                with socket.create_connection(listener.getsockname()) as client:
                    client.sendall(self.request())
                    self.assertEqual(self.lib.wc_step(listener.fileno()), 0)
                    self.assertGreaterEqual(self.value(0), 0)  # new accept absent from old readiness set
                    self.assertEqual(self.lib.wc_step(listener.fileno()), 0)
                    self.assertEqual(self.value(0), -1)
                    self.assertEqual(self.value(1), cycle + 1)
            self.assertGreaterEqual(self.value(12, 3), 4)
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))

    def test_original_loop_maintenance_cannot_reenter_dispatch(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0)); listener.listen(4); listener.setblocking(False)
            self.lib.wc_reenter(listener.fileno())
            self.assertEqual(self.lib.wc_step(listener.fileno()), 0)
            self.assertEqual(self.value(14), 3)
            self.assertEqual(self.value(12, 3), 1)
        self.assertEqual(self.lib.wc_step(4096), 3)

    def test_retirement_inside_review_defers_close_and_elf_buffer_free(self):
        binary = b"\x7fELF\r\n\x00\x03"
        for action in (1, 2, 3, 9):
            with self.subTest(action=action):
                self.lib.wc_init(); _, client, fd = self.attach()
                self.lib.wc_config(-1, action, 0, 1)
                client.sendall(self.request(binary)); self.lib.wc_receive(0)
                self.assertEqual([self.value(k) for k in (1, 2, 3, 4, 8, 9, 5)], [1, 0, 0, -1, 1, 0, 1])
                self.assertEqual(self.state(), (False, False, False))
                if action == 2: os.close(fd)  # original reset contract

    def test_real_fsync_retirement_preserves_original_partial_commits(self):
        for at, state in ((6, (False, False, False)), (8, (True, False, False)), (10, (True, True, False))):
            for action in (1, 2, 3, 4, 5, 6, 9):
                with self.subTest(at=at, action=action):
                    self.lib.wc_init(); self.clean_candidates(); _, client, fd = self.attach()
                    self.lib.wc_config(at, action, 0, 1)
                    client.sendall(self.request()); self.lib.wc_receive(0)
                    self.assertEqual([self.value(k) for k in (2, 3, 4, 8, 9)], [0, 0, -1, 1, 0])
                    self.assertEqual(self.state(), state)
                    if action == 2: os.close(fd)

    def test_final_commit_retirement_keeps_success_and_directory_error_keeps_failure(self):
        for fault, at, state, expected in ((0, 12, (False, True, True), 0),
                                            (7, 7, (True, False, False), -1),
                                            (9, 9, (True, True, False), -1),
                                            (11, 11, (True, True, True), -1),
                                            (12, 12, (False, True, True), -1)):
            with self.subTest(fault=fault):
                self.lib.wc_init(); self.clean_candidates(); _, client, _ = self.attach()
                self.lib.wc_config(at, 1, fault, 1)
                client.sendall(self.request()); self.lib.wc_receive(0)
                self.assertEqual([self.value(k) for k in (2, 3, 4, 8, 9)], [0, 0, expected, 1, 0])
                self.assertEqual(self.state(), state)

    def test_explicit_deadline_does_not_use_http_idle_time(self):
        _, client, _ = self.attach(last=0); self.lib.wc_time(10)
        client.sendall(self.request()); self.lib.wc_receive(0)
        self.assertEqual([self.value(k) for k in (2, 3, 4, 5)], [2, 777, 888, 2])
        self.assertEqual(self.state(), (False, False, False))

    def test_borrowed_writer_rejects_recursive_dispatch_and_same_slot_attempt(self):
        for action in (7, 8):
            with self.subTest(action=action):
                self.lib.wc_init(); self.clean_candidates(); _, client, _ = self.attach()
                self.lib.wc_config(-1, action, 0, 1)
                client.sendall(self.request()); self.lib.wc_receive(0)
                self.saved(); self.assertEqual(self.value(8), 1)

    def test_old_finish_after_actual_slot_reuse_does_not_cancel_current_request(self):
        self.attach(); self.lib.wc_bind_pending(0); self.lib.wc_close(0)
        _, client, _ = self.attach()
        # A new route owns a separate request object on the same original slot.
        self.lib.wc_config(-1, 10, 0, 1)
        client.sendall(self.request()); self.lib.wc_receive(0); self.saved()
        self.assertEqual(self.value(8), 1)

    def test_native_runners_shell_elf_and_no_fd_growth(self):
        for binary in (self.connection_runner, self.connection_sanitized):
            with self.subTest(binary=binary.name):
                result = subprocess.run([str(binary)], capture_output=True, text=True,
                    env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("20 x 76", result.stdout); self.assertEqual(result.stderr, "")

    def test_extraction_refuses_drift_overwrite_and_non_tmp_output(self):
        changed = self.work / "connection-drift.c"
        changed.write_bytes(self.webd.read_bytes() + b"\n/* drift */\n")
        with self.assertRaises(ValueError): extractor.extract(changed, self.work / "connection-bad.h")
        with self.assertRaises(ValueError): extractor.extract(self.webd, self.connection_header)
        with self.assertRaises(ValueError): extractor.extract(self.webd, writers.DRAFT / "do-not-create.h")
        self.assertEqual(len(self.connection_pins), 11)
        self.assertEqual(hashlib.sha256(self.webd.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                         extractor.audit.PINS["hooks/webd/webd.c"])

    def test_fixture_macro_required(self):
        result = subprocess.run(["gcc", "-x", "c", "-fsyntax-only", "-"], input=
            '#include "' + str(writers.DRAFT / "ctl-web-connection.inc") + '"\n', capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("web connection adapter is fixture-only", result.stderr)
