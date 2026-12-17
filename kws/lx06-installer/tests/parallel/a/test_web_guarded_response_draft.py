"""T21/T24 guarded paths consumed by original auth/JSON/socket/retirement."""
import ctypes as C
import errno
import fcntl
import os
import shutil
import subprocess
import unittest

import test_web_response_draft as response
import test_web_uninstall_draft as uninstall


class WebGuardedResponse(unittest.TestCase):
    guard_paths = True

    @classmethod
    def setUpClass(cls):
        response.WebResponse.setUpClass.__func__(cls)
        cls.lib.guarded_config.argtypes = [C.c_int]
        cls.lib.guarded_events.argtypes = [uninstall.EVENT]
        cls.lib.guarded_attach.argtypes = [C.c_int] * 3
        cls.lib.guarded_attach.restype = C.c_int
        cls.lib.guarded_value.argtypes = [C.c_int]
        cls.lib.guarded_value.restype = C.c_int
        cls.lib.guarded_expire.argtypes = []
        cls.lib.guarded_expire.restype = None
        cls.lib.uninst_syncs.restype = C.c_int

    seed = response.WebResponse.seed
    state = response.WebResponse.state
    value = response.WebResponse.value
    wire = response.WebResponse.wire
    decode = response.WebResponse.decode
    attempt = response.WebResponse.attempt

    def assert_released(self):
        # Unknown deployment markers are intentionally retained. Check owned
        # locks/fds separately; each scenario asserts the marker's exact state.
        self.assertEqual([self.value(k) for k in (7, 8, 9, 10, 11, 12)], [-1, 0, 0, 0, 0, 0])
        self.assertEqual(self.lib.uninst_lock_errors(), 0)
        if self.lib.response_value(8) and not self.lib.response_value(11):
            self.assertFalse((self.metadata / ".deploy.lock").exists())
        with (self.hcls.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def attach(self):
        client, fd = response.WebResponse.attach(self)
        # guarded_attach clears the report at this explicit host request
        # boundary, including receive errors that never reach route.
        self.lib.guarded_events(self.callback)
        return client, fd

    def setUp(self):
        response.WebResponse.setUp(self)
        self.lib.guarded_config(0)
        self.callback_errors = []
        self.callback = uninstall.EVENT(lambda stage: None)
        self.addCleanup(self.lib.guarded_events, uninstall.EVENT())

    def event(self, action):
        def notify(stage):
            try: action(stage)
            except BaseException as error: self.callback_errors.append(error)
        self.callback = uninstall.EVENT(notify)

    def observe(self):
        self.assertFalse(self.callback_errors)
        self.assertEqual(self.lib.guarded_value(1), 0)
        return tuple(self.lib.response_value(i) for i in range(7, 12))

    def test_original_functions_and_complete_guarded_socket_uninstall(self):
        self.assertEqual(self.guarded_writer_pins, self.pins)
        self.assertEqual(self.guarded_uninstall_pins, self.uninstall_pins)
        self.assertTrue(self.decode(self.attempt(half_close=True), 200)["ok"])
        self.assertEqual(self.observe(), (1, 1, 1, 0, 0))
        self.assertEqual(self.state(), (False,) * 4)
        self.assertFalse(list(self.logs.iterdir()))
        self.assertFalse((self.backup / self.name).exists())

    def test_marker_replaced_during_take_is_retained_and_reports_original_failure(self):
        self.lib.guarded_config(1)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.observe(), (1, 1, 0, 0, 1))
        self.assertEqual(self.state(), (True,) * 4)
        self.assertEqual((self.metadata / ".deploy.lock").read_text(), self.name + "\n")
        self.assertTrue((self.metadata / "retained-marker").exists())

    def test_final_commit_success_retains_unknown_marker_with_separate_refusal(self):
        self.lib.guarded_config(2)
        self.assertTrue(self.decode(self.attempt(), 200)["ok"])
        self.assertEqual(self.observe(), (1, 1, 1, 0, 1))
        self.assertEqual(self.state(), (False,) * 4)
        self.assertTrue((self.metadata / ".deploy.lock").exists())
        self.assertEqual(self.lib.response_value(0), 1)

    def test_refusal_survives_failed_socket_send_without_mutation_retry(self):
        self.lib.guarded_config(2); self.lib.response_config(errno.EAGAIN, 1, 0, 0)
        self.assertEqual(self.attempt(), b"")
        self.assertEqual(self.observe(), (1, 1, 1, 0, 1))
        self.assertEqual(self.lib.response_value(0), 1)
        self.assertEqual(self.state(), (False,) * 4)

    def test_unknown_marker_blocks_fresh_explicit_request_without_adoption(self):
        self.lib.guarded_config(2); self.attempt()
        retained = (self.metadata / ".deploy.lock").stat().st_ino
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.observe(), (1, 0, 0, 0, 0))
        self.assertEqual((self.metadata / ".deploy.lock").stat().st_ino, retained)

    def test_expiry_before_start_has_unknown_progress_and_no_previous_release_refusal(self):
        self.lib.guarded_config(2); self.attempt()
        self.assertEqual(self.observe(), (1, 1, 1, 0, 1))
        self.lib.response_init(); self.lib.guarded_config(0); self.seed()
        self.lib.guarded_expire()
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.observe(), (1, 0, 0, 0, 0))
        self.assertEqual(self.lib.uninst_syncs(), 0)
        self.assertEqual(self.state(), (True,) * 4)

    def test_auth_and_json_rejection_clear_prior_refusal_without_touching_marker(self):
        self.lib.guarded_config(2); self.attempt()
        self.assertFalse(self.decode(self.attempt(cookie=b"webd=wrong"), 401)["ok"])
        self.assertEqual(self.observe(), (0,) * 5)
        self.assertFalse(self.decode(self.attempt(body=b"{}"), 400)["ok"])
        self.assertEqual(self.observe(), (0,) * 5)
        self.assertTrue((self.metadata / ".deploy.lock").exists())

    def test_root_replacement_at_user_cleanup_fails_before_managed_deletion(self):
        moved = self.work / "retained-log-root"
        def action(stage):
            if stage == 7:
                self.logs.rename(moved); self.logs.mkdir(mode=0o755)
                (self.logs / "keep").write_text("replacement")
        self.event(action)
        try:
            self.assertFalse(self.decode(self.attempt(), 503)["ok"])
            self.assertEqual(self.observe(), (1, 1, 0, 0, 0))
            self.assertEqual(self.state(), (True,) * 4)
            self.assertEqual((self.logs / "keep").read_text(), "replacement")
            self.assertEqual((moved / (self.name + ".log")).read_text(), "synthetic")
        finally:
            if moved.exists(): shutil.rmtree(self.logs); moved.rename(self.logs)

    def test_receive_rejection_clears_prior_report_before_route_is_reached(self):
        self.lib.guarded_config(2); self.attempt()
        self.assertEqual(self.observe(), (1, 1, 1, 0, 1))
        self.assertFalse(self.decode(self.attempt(extra=b"Content-Length: 999\r\n"), 400)["ok"])
        self.assertEqual(self.observe(), (0,) * 5)
        self.assertTrue((self.metadata / ".deploy.lock").exists())

    def test_missing_optional_roots_are_not_created_by_http_uninstall(self):
        for root in (self.logs, self.oldlogs, self.backup): shutil.rmtree(root)
        self.assertTrue(self.decode(self.attempt(), 200)["ok"])
        self.assertEqual(self.observe(), (1, 1, 1, 0, 0))
        self.assertTrue(all(not root.exists() for root in (self.logs, self.oldlogs, self.backup)))

    def test_bad_optional_root_is_preparation_failure_with_unknown_progress(self):
        self.logs.chmod(0o777)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.observe(), (1, 0, 0, 0, 0))
        self.assertEqual(self.state(), (True,) * 4)
        self.assertFalse((self.metadata / ".deploy.lock").exists())

    def test_close_reset_and_deadline_before_or_after_final_commit(self):
        for stage in (8, 10):
            for action in (1, 2, 5):
                with self.subTest(stage=stage, action=action):
                    self.lib.response_init(); self.lib.guarded_config(0); self.seed()
                    self.lib.uc_config(stage, action, 0)
                    body = self.decode(self.attempt(), 503 if stage == 8 else 200)
                    self.assertEqual(body["ok"], stage == 10)
                    self.assertEqual(self.observe(), (1, 1, int(stage == 10), 0, 0))
                    self.assertFalse((self.metadata / ".deploy.lock").exists())

    def test_close_and_reset_during_guarded_response_keep_borrow_until_return(self):
        for retire in (1, 2):
            with self.subTest(retire=retire):
                self.lib.response_init(); self.lib.guarded_config(2); self.seed()
                self.lib.response_config(0, 0, 11, retire)
                self.assertTrue(self.decode(self.attempt(), 200)["ok"])
                self.assertEqual(self.observe(), (1, 1, 1, 0, 1))

    def test_all_fsync_errors_separate_forget_uncertainty_from_release_and_send(self):
        self.attempt(); maximum = self.lib.uninst_syncs(); uncertain = 0
        for at in range(1, maximum + 1):
            self.lib.response_init(); self.lib.guarded_config(0); self.seed()
            self.lib.uninst_config(0, 0, 1, 0, 0, at)
            raw = self.attempt(); body = self.decode(raw, int(raw.split(b" ", 2)[1]))
            called, returned, removed, sync, refused = self.observe()
            self.assertEqual((called, refused), (1, 0))
            self.assertEqual(returned, int(self.value(1) == 0))
            if not returned: self.assertEqual((removed, sync), (0, 0))
            if sync:
                uncertain += 1; self.assertEqual(removed, 1); self.assertTrue(body["ok"])
        self.assertEqual(uncertain, 1)

    def test_native_guarded_matrix_and_sanitizers(self):
        env = dict(os.environ, ASAN_OPTIONS="detect_leaks=1:halt_on_error=1", UBSAN_OPTIONS="halt_on_error=1")
        for binary in (self.runner, self.sanitized):
            result = subprocess.run([str(binary)], env=env, capture_output=True, text=True, timeout=100)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertRegex(result.stdout, r"guarded response rounds=20 cases=\d+ fd_stable=1")
            self.assertFalse(result.stderr)

    test_fixture_macro_required = response.WebResponse.test_fixture_macro_required


if __name__ == "__main__":
    unittest.main()
