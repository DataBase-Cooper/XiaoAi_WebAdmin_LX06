"""T24 C HTTP owner lifecycle + direct native locked transaction gate."""
import ctypes as C
import fcntl
import os
import socket
import struct
import select
import subprocess
import unittest

import test_selection_catalog_draft as selection_tests
import test_ctl_helper_draft as helper_tests

DRAFT = helper_tests.DRAFT

BRIDGE = r'''
#include "ctl-request.h"
#include <stdlib.h>
struct fixture {
    struct ctl_http_slot slot;
    struct ctl_http_request r[2];
    struct timespec now;
    int clock_mode,dependency_mode,calls;
};
static int clock_now(void *ctx,struct timespec *out) {
    struct fixture *f=ctx; *out=f->now;
    if(f->clock_mode==1) return -1;
    if(f->clock_mode==2) out->tv_nsec=1000000000L;
    if(f->clock_mode==3) ctl_http_slot_cancel(&f->slot);
    if(f->clock_mode==4) ctl_http_request_finish(f->slot.active);
    return 0;
}
static int dependency(void *ctx) {
    struct fixture *f=ctx; f->calls++;
    if(f->dependency_mode==1) ctl_http_slot_cancel(&f->slot);
    if(f->dependency_mode==2) f->now=(struct timespec){20,0};
    if(f->dependency_mode==3) return -1;
    if(f->dependency_mode==4) return ctl_http_request_gate(f->slot.active);
    if(f->dependency_mode==5) ctl_http_request_finish(f->slot.active);
    return 0;
}
void *fixture_new(void) { return calloc(1,sizeof(struct fixture)); }
void fixture_drop(struct fixture *f) {
    ctl_http_slot_cancel(&f->slot);
    for(int i=0;i<2;i++) ctl_http_request_finish(&f->r[i]);
    free(f);
}
int fixture_begin(struct fixture *f,int i,int fd,long sec,long nsec,int system_clock) {
    struct timespec deadline={sec,nsec};
    return ctl_http_request_begin(&f->r[i],&f->slot,fd,&deadline,
                                  system_clock?NULL:clock_now,f,dependency,f);
}
int fixture_start(struct fixture *f,int i) { return ctl_http_request_start(&f->r[i]); }
int fixture_gate(struct fixture *f,int i) { return ctl_http_request_gate(&f->r[i]); }
void fixture_finish(struct fixture *f,int i) { ctl_http_request_finish(&f->r[i]); }
void fixture_cancel(struct fixture *f,int i) {
    if(i<0) ctl_http_slot_cancel(&f->slot); else ctl_http_request_cancel(&f->r[i]);
}
void fixture_time(struct fixture *f,long sec,long nsec) { f->now=(struct timespec){sec,nsec}; }
void fixture_mode(struct fixture *f,int clock,int dep) { f->clock_mode=clock; f->dependency_mode=dep; }
int fixture_calls(struct fixture *f) { return f->calls; }
int fixture_active(struct fixture *f,int i) { return f->slot.active==&f->r[i]; }
int fixture_nulls(void) {
    ctl_http_request_cancel(NULL); ctl_http_slot_cancel(NULL); ctl_http_request_finish(NULL);
    return ctl_http_request_gate(NULL)==CTL_REQUEST_USED&&ctl_http_request_start(NULL)==CTL_REQUEST_USED&&
        ctl_http_request_begin(NULL,NULL,-1,NULL,NULL,NULL,NULL,NULL)==CTL_REQUEST_CONTROL;
}
'''


class NativeRequest(unittest.TestCase):
    setUpClass = classmethod(selection_tests.SelectionCatalog.setUpClass.__func__)
    new_session = selection_tests.SelectionCatalog.new_session
    acquire_external = selection_tests.SelectionCatalog.acquire_external

    def setUp(self):
        selection_tests.SelectionCatalog.setUp(self)
        # Keep native transaction compilation/pins identical to preceding slice.
        path = self.h.work / "native-request-bridge.so"
        if not path.exists():
            bridge = self.h.work / "native-request-bridge.c"
            bridge.write_text(BRIDGE)
            subprocess.run([*self.h.flags, "-fPIC", "-shared", str(bridge), str(DRAFT / "ctl-request.c"),
                            "-o", str(path)], check=True, capture_output=True)
        self.lib = C.CDLL(str(path))
        self.lib.fixture_new.restype = C.c_void_p
        signatures = {
            "fixture_drop": (None, [C.c_void_p]),
            "fixture_begin": (C.c_int, [C.c_void_p, C.c_int, C.c_int, C.c_long, C.c_long, C.c_int]),
            "fixture_start": (C.c_int, [C.c_void_p, C.c_int]),
            "fixture_gate": (C.c_int, [C.c_void_p, C.c_int]),
            "fixture_finish": (None, [C.c_void_p, C.c_int]),
            "fixture_cancel": (None, [C.c_void_p, C.c_int]),
            "fixture_time": (None, [C.c_void_p, C.c_long, C.c_long]),
            "fixture_mode": (None, [C.c_void_p, C.c_int, C.c_int]),
            "fixture_calls": (C.c_int, [C.c_void_p]),
            "fixture_active": (C.c_int, [C.c_void_p, C.c_int]),
        }
        for name, (result, args) in signatures.items():
            getattr(self.lib, name).restype, getattr(self.lib, name).argtypes = result, args
        self.fixture = self.lib.fixture_new()
        self.assertTrue(self.fixture)
        self.addCleanup(self.lib.fixture_drop, self.fixture)
        self.server, self.client = self.connection()

    def call(self, name, *args):
        return getattr(self.lib, "fixture_" + name)(self.fixture, *args)

    def connection(self):
        pair = socket.socketpair()
        for s in pair:
            self.addCleanup(s.close)
        return pair

    def begin(self, index=0, fd=None, sec=10, nsec=0, system_clock=0):
        return self.call("begin", index, self.server.fileno() if fd is None else fd, sec, nsec, system_clock)

    def start(self, index=0):
        self.assertEqual(self.call("start", index), 0)

    def test_native_borrow_preserves_pending_bytes_flags_and_response_half_close(self):
        self.client.sendall(b"request body")
        self.client.shutdown(socket.SHUT_WR)
        before = fcntl.fcntl(self.server, fcntl.F_GETFL), self.server.gettimeout()
        self.assertEqual(self.begin(), 0)
        self.start()
        self.assertEqual(self.call("gate", 0), 0)
        self.call("finish", 0)
        self.assertEqual(self.server.recv(12), b"request body")
        self.server.sendall(b"response")
        self.assertEqual(self.client.recv(8), b"response")
        self.assertEqual((fcntl.fcntl(self.server, fcntl.F_GETFL), self.server.gettimeout()), before)
        self.assertEqual(self.call("gate", 0), 4)
        self.assertEqual(self.call("start", 0), 4)

    def test_invalid_begin_preserves_active_request_and_borrowed_fd(self):
        self.assertEqual(self.begin(), 0)
        datagram = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.addCleanup(datagram.close)
        for kwargs in (dict(fd=-1), dict(fd=datagram.fileno()), dict(sec=-1),
                       dict(nsec=-1), dict(nsec=1000000000)):
            self.assertEqual(self.begin(index=1, **kwargs), 3)
            self.assertEqual(self.call("active", 0), 1)
        with self.h.script.open("rb") as ordinary:
            self.assertEqual(self.begin(index=1, fd=ordinary.fileno()), 3)
        self.assertEqual(self.begin(index=0), 3)  # Do not reuse an unfinished object.
        self.start()
        self.assertEqual(self.call("gate", 0), 0)

    def test_slot_reuse_retires_old_request_and_old_finish_keeps_new(self):
        self.assertEqual(self.begin(), 0)
        self.start()
        self.assertEqual(self.begin(1), 0)
        self.assertEqual(self.call("gate", 0), 1)
        self.call("finish", 0)
        self.assertEqual(self.call("active", 1), 1)
        self.start(1)
        self.assertEqual(self.call("gate", 1), 0)
        self.call("finish", 1)
        self.assertEqual(self.begin(), 0)  # Finished object can be explicitly reused.
        self.start()

    def test_request_and_slot_cancel_before_start_consume_attempt(self):
        for i in (0, -1):
            self.assertEqual(self.begin(), 0)
            self.call("cancel", i)
            self.assertEqual(self.call("start", 0), 1)
            self.assertEqual(self.call("calls"), 0)
            self.assertEqual(self.call("start", 0), 4)
            self.call("finish", 0)

    def test_absolute_deadline_exact_nanosecond_and_latched_refusal(self):
        self.assertEqual(self.begin(sec=2, nsec=1), 0)
        self.call("time", 2, 0)
        self.start()
        self.assertEqual(self.call("gate", 0), 0)
        self.call("time", 2, 1)
        self.assertEqual(self.call("gate", 0), 2)
        self.call("time", 0, 0)
        self.assertEqual(self.call("gate", 0), 2)

    def test_expired_system_monotonic_deadline_refuses_without_dependency(self):
        self.assertEqual(self.begin(sec=0, system_clock=1), 0)
        self.assertEqual(self.call("start", 0), 2)
        self.assertEqual(self.call("calls"), 0)

    def test_clock_error_invalid_time_and_clock_side_cancel_fail_closed(self):
        for mode, reason in ((1, 3), (2, 3), (3, 1), (4, 4)):
            with self.subTest(mode=mode):
                self.assertEqual(self.begin(), 0)
                self.call("mode", mode, 0)
                self.assertEqual(self.call("start", 0), reason)
                self.call("finish", 0)

    def test_dependency_callback_cancel_expiry_refusal_and_recursive_gate(self):
        for mode, reason in ((1, 1), (2, 2), (3, 5), (4, 3), (5, 4)):
            with self.subTest(mode=mode):
                self.call("time", 0, 0)
                self.assertEqual(self.begin(), 0)
                self.call("mode", 0, mode)
                self.start()
                self.assertEqual(self.call("gate", 0), reason)
                self.call("finish", 0)

    def test_fd_close_and_reuse_refuse_without_closing_replacement(self):
        for change in ("close", "reuse"):
            server, _ = self.connection()
            self.assertEqual(self.begin(fd=server.fileno()), 0)
            self.start()
            if change == "close":
                server.close()
            else:
                other, _ = self.connection()
                os.dup2(other.fileno(), server.fileno())
            self.assertEqual(self.call("gate", 0), 1)
            if change == "reuse":
                self.assertGreaterEqual(fcntl.fcntl(server, fcntl.F_GETFD), 0)
            self.call("finish", 0)

    def test_full_peer_close_refuses_and_does_not_consume_dependency(self):
        self.assertEqual(self.begin(), 0)
        self.start()
        self.client.close()
        self.assertEqual(self.call("gate", 0), 1)
        self.assertEqual(self.call("calls"), 0)

    def test_loopback_reset_preserves_pending_socket_error(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            with socket.create_connection(listener.getsockname(), timeout=2) as client:
                server, _ = listener.accept()
                self.addCleanup(server.close)
                self.assertEqual(self.begin(fd=server.fileno()), 0)
                self.start()
                client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            poller = select.poll()
            poller.register(server, 0)
            self.assertTrue(poller.poll(1000))
            self.assertEqual(self.call("gate", 0), 1)
            self.assertNotEqual(server.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR), 0)

    def test_repeated_native_request_lifetimes_have_no_fd_growth(self):
        before = len(os.listdir("/proc/self/fd"))
        for _ in range(20):
            self.assertEqual(self.begin(), 0)
            self.start()
            self.assertEqual(self.call("gate", 0), 0)
            self.call("finish", 0)
            self.assertEqual(self.begin(), 0)
            self.call("cancel", -1)
            self.assertEqual(self.call("start", 0), 1)
            self.call("finish", 0)
        self.assertEqual(len(os.listdir("/proc/self/fd")), before)
        self.assertEqual(self.lib.fixture_nulls(), 1)

    def test_direct_native_gate_after_real_fsync_and_dependency_callbacks_sanitized(self):
        runner = self.h.work / "request-native-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(DRAFT / "ctl-request.c"), str(DRAFT / "test-ctl-request.c"),
                        "-Wl,--wrap=fsync", "-o", str(runner)], check=True, capture_output=True)
        for mode in range(1, 14):
            with self.subTest(mode=mode):
                result = subprocess.run([str(runner), str(self.base), self.h.script.name, str(mode)],
                                        capture_output=True, text=True,
                                        env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                                 UBSAN_OPTIONS="halt_on_error=1"))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout + result.stderr, "")
                self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["rows"],
                                 ["fault => stop" if mode in (6, 13) else "go19 => stop"])
                self.assertFalse(list(self.h.store.glob(".*.new")))
                self.h.path.unlink()

    def test_production_build_without_fixture_macro_is_rejected(self):
        result = subprocess.run(["gcc", "-std=c11", "-c", str(DRAFT / "ctl-request.c"),
                                 "-o", str(self.h.work / "forbidden-request.o")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("request adapter is fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
