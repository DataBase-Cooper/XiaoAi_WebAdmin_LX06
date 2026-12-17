"""T24 borrowed HTTP request lifetime on the actual native save/lease path."""
import ctypes as C
import fcntl
import os
import select
import socket
import struct
import subprocess
import time
import unittest
from unittest.mock import patch

import test_selection_catalog_draft as selection_tests
import test_catalog_review_draft as catalog_tests
import review_transaction_draft as review_api
import request_control_draft as api
from settings_draft import Invalid

Hook = C.CFUNCTYPE(None, C.c_int)


class RequestControl(unittest.TestCase):
    request = staticmethod(selection_tests.SelectionCatalog.request)
    setUp = selection_tests.SelectionCatalog.setUp
    new_session = selection_tests.SelectionCatalog.new_session
    acquire_external = selection_tests.SelectionCatalog.acquire_external
    save = selection_tests.SelectionCatalog.save

    @classmethod
    def setUpClass(cls):
        selection_tests.SelectionCatalog.setUpClass.__func__(cls)
        hook = cls.hcls.work / "request-fsync.c"
        hook.write_text('''#include <sys/stat.h>
#include <stddef.h>
static void (*hook)(int);
static int wanted;
void request_fsync_hook(int kind, void (*fn)(int)) { wanted=kind; hook=fn; }
int __real_fsync(int);
int __wrap_fsync(int fd) {
    int rc=__real_fsync(fd); struct stat st;
    if(!rc && hook && !fstat(fd,&st)) {
        int kind=S_ISREG(st.st_mode)?1:2;
        if(kind==wanted) { void (*fn)(int)=hook; hook=NULL; fn(kind); }
    }
    return rc;
}
''')
        subprocess.run([*cls.hcls.flags, "-fPIC", "-shared", *cls.sources, str(hook),
                        "-Wl,--wrap=fsync", "-o", str(cls.library)], check=True, capture_output=True)

    def connection(self):
        server, client = socket.socketpair()
        self.addCleanup(server.close)
        self.addCleanup(client.close)
        return server, client

    def begin(self, server=None, **kwargs):
        if server is None:
            server, _ = self.connection()
        slot = api.RequestSlot()
        self.addCleanup(slot.cancel)
        return slot, slot.begin(server, deadline=kwargs.pop("deadline", time.monotonic() + 30), **kwargs)

    def write(self, operation, request=None, acquire=None):
        return operation.write(self.reviewed, request or self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                               acquire or self.provider)

    def assert_clean(self, before=None):
        catalog_tests.CatalogReview.assert_clean(self, before)

    def fsync_hook(self, kind, callback):
        lib = self.session.lib
        lib.request_fsync_hook.argtypes = [C.c_int, Hook]
        lib.request_fsync_hook.restype = None
        fired = []
        @Hook
        def invoke(stage):
            fired.append(stage)
            callback()
        lib.request_fsync_hook(kind, invoke)
        self.addCleanup(lib.request_fsync_hook, 0, Hook())
        return invoke, fired  # hold callback through native return

    def test_request_uses_native_candidate_and_preserves_borrowed_socket_and_bytes(self):
        server, client = self.connection()
        pending = b"GET /fixture-next HTTP/1.1\r\n\r\n"
        client.sendall(pending)
        before = fcntl.fcntl(server, fcntl.F_GETFL), server.gettimeout()
        _, operation = self.begin(server)
        shown = self.write(operation)
        self.assertEqual(self.h.app(shown)["rows"], ["用户说法 => stop"])
        self.assertEqual(shown["status"], "offline_unverified")
        self.assertEqual(server.recv(len(pending), socket.MSG_PEEK), pending)
        self.assertEqual((fcntl.fcntl(server, fcntl.F_GETFL), server.gettimeout()), before)
        with self.assertRaisesRegex(Invalid, "request_already_used"):
            self.write(operation)
        self.assert_clean(self.h.path.read_bytes())

    def test_precancel_and_expiry_skip_native_and_external_owner_entirely(self):
        for stopped in ("cancel", "slot", "expired"):
            with self.subTest(stopped=stopped):
                slot, operation = self.begin(deadline=0 if stopped == "expired" else time.monotonic() + 30)
                if stopped == "cancel": operation.cancel()
                if stopped == "slot": slot.cancel()
                with patch.object(self.session, "write", wraps=self.session.write) as native:
                    with self.assertRaisesRegex(Invalid, "operation_deadline" if stopped == "expired" else "operation_cancelled"):
                        self.write(operation)
                    native.assert_not_called()
                self.assertFalse(self.external)
                self.assert_clean()

    def test_invalid_begin_does_not_retire_current_request(self):
        server, _ = self.connection()
        slot, operation = self.begin(server)
        datagram = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.addCleanup(datagram.close)
        closed, _ = self.connection()
        closed.close()
        cases = [(server, dict(deadline=v)) for v in (None, True, "30", float("nan"), float("inf"))]
        cases += [(server, dict(deadline=30, now=None)), (None, dict(deadline=30)),
                  (datagram, dict(deadline=30)), (closed, dict(deadline=30))]
        for connection, kwargs in cases:
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(Invalid, "request_control"):
                slot.begin(connection, **kwargs)
        self.write(operation)

    def test_closed_or_replaced_borrowed_fd_refuses_without_taking_ownership(self):
        for change in ("close", "reuse"):
            with self.subTest(change=change):
                server, _ = self.connection()
                _, operation = self.begin(server)
                if change == "close": server.close()
                else:
                    replacement, _ = self.connection()
                    os.dup2(replacement.fileno(), server.fileno())
                with self.assertRaisesRegex(Invalid, "operation_cancelled"):
                    self.write(operation)
                if change == "reuse": self.assertGreaterEqual(server.fileno(), 0)
                self.assertFalse(self.external)
                self.assert_clean()

    def test_peer_full_hangup_is_latched_even_when_next_poll_looks_live(self):
        server, client = self.connection()
        _, operation = self.begin(server)
        client.close()
        with self.assertRaisesRegex(Invalid, "operation_cancelled"):
            self.write(operation)
        self.assertTrue(operation._cancelled)
        self.assertFalse(self.external)
        self.assert_clean()

    def test_peer_write_half_close_still_allows_response_and_never_consumes_body(self):
        server, client = self.connection()
        client.sendall(b"fixture body")
        client.shutdown(socket.SHUT_WR)
        _, operation = self.begin(server)
        self.write(operation)
        self.assertEqual(server.recv(12), b"fixture body")
        server.sendall(b"fixture response")
        self.assertEqual(client.recv(16), b"fixture response")
        self.assert_clean(self.h.path.read_bytes())

    def test_tcp_reset_is_observed_without_consuming_socket_error(self):
        listener = socket.socket()
        self.addCleanup(listener.close)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        client = socket.create_connection(listener.getsockname(), timeout=2)
        self.addCleanup(client.close)
        server, _ = listener.accept()
        self.addCleanup(server.close)
        _, operation = self.begin(server)
        client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        client.close()
        poller = select.poll()
        poller.register(server, 0)
        self.assertTrue(poller.poll(1000), "loopback RST not observed")
        with self.assertRaisesRegex(Invalid, "operation_cancelled"):
            self.write(operation)
        self.assertNotEqual(server.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR), 0)
        self.assert_clean()

    def test_slot_reuse_during_acquire_cancels_old_and_keeps_new_request_live(self):
        server, _ = self.connection()
        slot, old = self.begin(server)
        newer = []
        def acquire():
            lease = self.provider()
            newer.append(slot.begin(server, deadline=time.monotonic() + 30))
            return lease
        with self.assertRaisesRegex(Invalid, "operation_cancelled"):
            self.write(old, acquire=acquire)
        self.assert_clean()
        self.write(newer[0])  # old finally must not clear/cancel this new slot
        self.assertEqual([e.releases for e in self.external], [1, 1])

    def test_disconnect_during_matcher_review_releases_both_owners(self):
        self.save()
        before = self.h.path.read_bytes()
        server, client = self.connection()
        _, operation = self.begin(server)
        original = review_api.review
        def close(*args, **kwargs):
            report = original(*args, **kwargs)
            client.close()
            return report
        with patch.object(review_api, "review", side_effect=close):
            with self.assertRaisesRegex(Invalid, "operation_cancelled"):
                self.write(operation, self.request({"LX06-DEMO-CTL-TIMEOUT": "end"}))
        self.assert_clean(before)

    def test_cancel_during_declaration_review_uses_same_gate_and_lease(self):
        _, operation = self.begin()
        def declarations(candidate, data):
            self.assertTrue(candidate)
            self.assertIsNotNone(data)
            operation.cancel()
            return True
        self.reviewed.declarations = declarations
        with self.assertRaisesRegex(Invalid, "operation_cancelled"):
            self.write(operation)
        self.assert_clean()

    def test_actual_temp_fsync_cancel_disconnect_deadline_preserve_last_value(self):
        self.save()
        before = self.h.path.read_bytes()
        for mode in ("cancel", "disconnect", "deadline"):
            with self.subTest(mode=mode):
                server, client = self.connection()
                now = [1.0]
                _, operation = self.begin(server, deadline=10, now=lambda: now[0])
                def stop():
                    if mode == "cancel": operation.cancel()
                    elif mode == "disconnect": client.close()
                    else: now[0] = 10
                held, fired = self.fsync_hook(1, stop)
                with self.assertRaisesRegex(Invalid, "operation_deadline" if mode == "deadline" else "operation_cancelled"):
                    self.write(operation, self.request({"LX06-DEMO-CTL-TIMEOUT": "end"}))
                self.assertEqual(fired, [1])
                self.assert_clean(before)

    def test_noop_and_restore_still_refuse_cancelled_review(self):
        self.save()
        before = self.h.path.read_bytes()
        for request in (self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                        self.request(keys=["LX06-DEMO-CTL"])):
            _, operation = self.begin()
            def acquire():
                lease = self.provider()
                operation.cancel()
                return lease
            with self.assertRaisesRegex(Invalid, "operation_cancelled"):
                self.write(operation, request, acquire)
            self.assert_clean(before)

    def test_disconnect_after_rename_during_directory_fsync_keeps_committed_success(self):
        server, client = self.connection()
        _, operation = self.begin(server)
        held, fired = self.fsync_hook(2, client.close)
        shown = self.write(operation)
        self.assertEqual(fired, [2])
        self.assertEqual(self.h.app(shown)["rows"], ["用户说法 => stop"])
        self.assert_clean(self.h.path.read_bytes())

    def test_disconnect_during_external_release_does_not_replace_success_with_cancel(self):
        slot, operation = self.begin()
        def acquire():
            lease = self.provider()
            self.external[-1].on_release = slot.cancel
            return lease
        self.write(operation, acquire=acquire)
        self.assert_clean(self.h.path.read_bytes())

    def test_committed_cleanup_failure_retains_error_and_blocks_retry(self):
        slot, operation = self.begin()
        def fail():
            slot.cancel()
            raise RuntimeError("fixture private cleanup detail")
        def acquire():
            lease = self.provider()
            self.external[-1].on_release = fail
            return lease
        with self.assertRaisesRegex(Invalid, "owner_committed_cleanup_failed"):
            self.write(operation, acquire=acquire)
        self.assert_clean(self.h.path.read_bytes())
        with self.assertRaisesRegex(Invalid, "request_already_used"):
            self.write(operation)
        _, next_request = self.begin()
        with self.assertRaisesRegex(Invalid, "review_session_unavailable"):
            self.write(next_request)

    def test_control_failure_is_sanitized_and_request_is_consumed(self):
        def fail_clock(): raise RuntimeError("fixture private clock detail")
        _, operation = self.begin(deadline=10, now=fail_clock)
        # OperationControl errors at the pre-native boundary must also be safe.
        with self.assertRaises(Invalid) as error:
            self.write(operation)
        self.assertNotIn("private", str(error.exception))
        with self.assertRaisesRegex(Invalid, "request_already_used"):
            self.write(operation)
        self.assertFalse(self.external)

    def test_repeated_success_cancel_and_contention_release_without_fd_growth(self):
        server, _ = self.connection()
        slot = api.RequestSlot()
        self.addCleanup(slot.cancel)
        before_fds = len(os.listdir("/proc/self/fd"))
        for n in range(20):
            operation = slot.begin(server, deadline=time.monotonic() + 30)
            self.write(operation, self.request({"LX06-DEMO-CTL": "用户%d => stop" % n}))
            before = self.h.path.read_bytes()
            operation = slot.begin(server, deadline=time.monotonic() + 30)
            def acquire():
                lease = self.provider()
                slot.cancel()
                return lease
            with self.assertRaisesRegex(Invalid, "operation_cancelled"):
                self.write(operation, acquire=acquire)
            self.assert_clean(before)
        with (self.h.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            count = len(self.external)
            _, operation = self.begin(server)
            with self.assertRaisesRegex(Invalid, "owner_write_refused"):
                self.write(operation)
            self.assertEqual(len(self.external), count)
        self.assertEqual(len(os.listdir("/proc/self/fd")), before_fds)
        self.assertGreaterEqual(server.fileno(), 0)


if __name__ == "__main__":
    unittest.main()
