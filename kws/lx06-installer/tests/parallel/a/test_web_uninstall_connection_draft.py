"""T21/T24 real receive + uninstall owners; synthetic dispatch/external hooks."""
import ctypes as C
import errno
import fcntl
import os
import socket
import subprocess
import unittest

import test_web_connection_draft as connections
import test_web_uninstall_draft as uninstall
import test_web_writer_draft as writers


class WebUninstallConnection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        uninstall.WebUninstall.setUpClass.__func__(cls)
        cls.connection_pins = connections.extractor.extract(cls.webd, cls.work / "web-connections.generated.h")
        wrapper = cls.work / "uninstall-connection-wrapper.c"
        wrapper.write_text(cls.uninstall_wrapper.read_text().replace('#include "ctl-web-uninstall.inc"',
            '#include "ctl-web-request.inc"\n#include "web-connections.generated.h"\n'
            '#include "ctl-web-connection.inc"\n#include "ctl-web-uninstall.inc"\n'
            '#include "ctl-web-uninstall-connection.inc"') + '\n#include "test-web-uninstall-connection.c"\n')
        cls.uc_library, cls.uc_runner, cls.uc_sanitized = [cls.work / n for n in
            ("uninstall-connection.so", "uninstall-connection-runner", "uninstall-connection-sanitized")]
        sources = [str(wrapper), *cls.uninstall_sources[1:]]
        cls.uc_command = [*cls.uninstall_flags, "-DWEB_UNINSTALL_NO_MAIN", *sources, "-Wl,--wrap=fsync"]
        for target, extra in ((cls.uc_library, ["-fPIC", "-shared", "-DWEB_UNINSTALL_CONNECTION_NO_MAIN"]),
                              (cls.uc_runner, []),
                              (cls.uc_sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                                  "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.uc_command, *extra, "-o", str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        cls.uc_lib = C.CDLL(str(cls.uc_library))
        signatures = {
            "uc_first_init": [], "uc_init": [], "uc_attach": [C.c_int] * 3,
            "uc_receive": [C.c_int], "uc_config": [C.c_int] * 3, "uc_value": [C.c_int],
            "uc_invalid": [], "uninst_config": [C.c_int] * 6,
            "uninst_response": [], "uninst_status": [], "uninst_syncs": [], "uninst_lock_errors": [],
        }
        for name, args in signatures.items():
            getattr(cls.uc_lib, name).argtypes = args
            getattr(cls.uc_lib, name).restype = C.c_char_p if name == "uninst_response" else C.c_int
        cls.uc_lib.uc_first_init()
        cls.addClassCleanup(cls.uc_lib.uc_init)

    seed = uninstall.WebUninstall.seed
    state = uninstall.WebUninstall.state
    configure = uninstall.WebUninstall.configure
    response = uninstall.WebUninstall.response

    def setUp(self):
        self.lib = self.uc_lib
        self.lib.uc_init()
        self.addCleanup(self.lib.uc_init)
        self.name = "uninstall.sh"
        self.record = self.hcls.store / (self.name + ".json")
        self.meta = self.metadata / ".appmeta"
        self.seed()

    def value(self, key):
        return self.lib.uc_value(key)

    def attach(self):
        server, client = socket.socketpair()
        self.addCleanup(server.close); self.addCleanup(client.close)
        fd = os.dup(server.fileno())
        identity = os.fstat(fd)
        # conn_reset deliberately leaves this original descriptor open.
        def close_remaining():
            try:
                current = os.fstat(fd)
                if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino): os.close(fd)
            except OSError as error:
                if error.errno != errno.EBADF: raise
        self.addCleanup(close_remaining)
        self.assertEqual(self.lib.uc_attach(0, fd, client.fileno()), 0)
        return client, fd

    def request(self, name=b"uninstall.sh"):
        return b"POST /synthetic HTTP/1.1\r\nContent-Length: " + str(len(name)).encode() + b"\r\n\r\n" + name

    def attempt(self, at=0, action=0, reject=0, half=False):
        client, fd = self.attach()
        client.sendall(self.request())
        if half: client.shutdown(socket.SHUT_WR)
        self.lib.uc_config(at, action, reject)
        self.lib.uc_receive(0)
        self.assertEqual(self.value(0), 1)
        self.assertIn(self.value(1), (0, -1))
        self.assertEqual(self.value(6), 0)
        self.assert_released()
        return fd

    def assert_released(self):
        self.assertEqual([self.value(k) for k in (7, 8, 9, 10, 11, 12)], [-1, 0, 0, 0, 0, 0])
        self.assertEqual(self.lib.uninst_lock_errors(), 0)
        self.assertFalse((self.metadata / ".deploy.lock").exists())
        with (self.hcls.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def restart(self):
        self.lib.uc_init(); self.seed()

    def test_complete_receive_uninstalls_and_closes_original_connection(self):
        fd = self.attempt()
        self.assertEqual(self.value(1), 0)
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual([self.value(k) for k in (2, 3, 4, 13)], [1, 0, 0, 6])
        self.assertTrue(self.response()["ok"])
        with self.assertRaises(OSError): os.fstat(fd)

    def test_fragmented_http_does_not_begin_uninstall_until_body_complete(self):
        client, _ = self.attach()
        data = self.request()
        for part in (data[:9], data[9:-3], data[-3:]):
            client.sendall(part); self.lib.uc_receive(0)
            if part != data[-3:]:
                self.assertEqual(self.value(0), 0)
                self.assertEqual(self.state(), (True, True, True, True))
        self.assertEqual(self.state(), (False, False, False, False))
        self.assert_released()

    def test_response_half_close_remains_valid_for_complete_request(self):
        self.attempt(half=True)
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual(self.lib.uninst_status(), 200)

    def test_retirement_before_declared_cleanup_prevents_later_file_changes(self):
        for action in (1, 2, 3, 4, 5, 6, 9, 10):
            with self.subTest(action=action):
                self.restart(); fd = self.attempt(6, action)
                self.assertEqual(self.state(), (True, True, True, True))
                self.assertEqual(self.value(5), 1)
                self.assertNotEqual(self.value(4), 0)
                if action == 2: os.fstat(fd)  # original reset retains old fd
                else:
                    with self.assertRaises(OSError): os.fstat(fd)

    def test_retirement_after_script_deletion_preserves_exact_partial_state(self):
        for action in (1, 2, 3, 4, 5, 6, 9, 10):
            with self.subTest(action=action):
                self.restart(); self.attempt(8, action)
                self.assertEqual(self.state(), (False, False, True, True))
                self.assertEqual(self.value(2), 0)
                self.assertEqual(self.lib.uninst_status(), 503)

    def test_new_explicit_connection_rereads_and_finishes_partial_uninstall(self):
        self.attempt(8, 1)
        self.lib.uc_init()  # no automatic retry/recovery
        self.attempt()
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual(self.value(2), 1)

    def test_late_retirement_at_resident_binding_steps_preserves_committed_result(self):
        for at in (10, 11, 12):
            for action in (1, 2, 4, 5, 6, 9, 10):
                with self.subTest(at=at, action=action):
                    self.restart(); self.attempt(at, action)
                    self.assertEqual(self.state(), (False, False, False, False))
                    self.assertEqual((self.value(2), self.value(3)), (1, 0))
                    self.assertTrue(self.response()["ok"])
                    self.assertEqual(self.lib.uninst_status(), 200)

    def test_nested_uninstall_other_writer_and_event_loop_reject_without_retirement(self):
        for action in (7, 8):
            for stage in (7, 2001, 2006):
                with self.subTest(action=action, stage=stage):
                    self.restart(); self.attempt(stage, action)
                    self.assertEqual(self.value(5), 1)
                    self.assertEqual(self.value(14), 0)
                    self.assertEqual(self.state(), (False, False, False, False))
                    self.assertEqual(self.value(4), 0)

    def test_each_fresh_managed_review_can_refuse_with_resources_released(self):
        expected = [(True, True, True, True), (False, True, True, True)] + [(False, False, True, True)] * 4
        for index, state in enumerate(expected, 1):
            with self.subTest(review=index):
                self.restart(); self.attempt(reject=index)
                self.assertEqual(self.value(13), index)
                self.assertEqual(self.state(), state)
                self.assertEqual(self.lib.uninst_status(), 503)

    def test_settings_sync_failure_is_not_hidden_by_connection_retirement(self):
        # Locate original forget fsync by its progress output, not fixed ordinal.
        self.attempt(); maximum = self.lib.uninst_syncs()
        found = False
        for at in range(1, maximum + 1):
            self.restart(); self.configure(fault=at); self.attempt(1000 + at, 1)
            if self.value(3) == 1:
                found = True
                self.assertEqual(self.value(2), 1)
                self.assertEqual(self.state(), (False, False, False, True))
                self.assertEqual(self.lib.uninst_status(), 503)
        self.assertTrue(found)

    def test_extension_and_keeper_failure_paths_also_release_connection(self):
        for config, status in ((dict(ext=errno.EBUSY), 200), (dict(ext=errno.EIO), 503),
                                (dict(keeper=errno.EBUSY), 200), (dict(keeper=errno.EIO), 503)):
            with self.subTest(config=config):
                self.restart(); self.configure(**config); self.attempt()
                self.assertEqual(self.state(), (True, True, True, True))
                self.assertEqual(self.lib.uninst_status(), status)

    def test_missing_keeper_slot_reread_is_cancelled_before_user_cleanup(self):
        for action in (1, 2, 3, 4, 5, 6, 9, 10):
            with self.subTest(action=action):
                self.restart(); self.configure(keeper=errno.ENOENT); self.attempt(5, action)
                self.assertEqual(self.value(5), 1)
                self.assertEqual(self.state(), (True, True, True, True))
                self.assertEqual(self.value(2), 0)

    def test_invalid_arguments_preserve_already_bound_slot(self):
        self.assertEqual(self.lib.uc_invalid(), 0)
        self.assert_released()
        self.assertEqual(self.state(), (True, True, True, True))

    def test_native_full_boundary_matrix_has_stable_fds(self):
        result = subprocess.run([str(self.uc_runner)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("20 receive/uninstall/retirement matrices", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_asan_ubsan_full_matrix_has_no_diagnostics(self):
        result = subprocess.run([str(self.uc_sanitized)], capture_output=True, text=True,
            env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(result.stderr, "")

    def test_fixture_macro_is_required(self):
        flags = [f for f in self.uc_command if f != "-DLX06_SETTINGS_DRAFT_FIXTURE=1"]
        result = subprocess.run([*flags, "-o", str(self.work / "forbidden")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
