"""Directory stage consumes original HTTP borrow/auth/send, opt-in only."""
import unittest
import test_web_upload_http_draft as http
import test_web_upload_draft as upload


class WebUploadDirectoriesHttp(unittest.TestCase):
    DIRECTORY_STAGE = True
    setUpClass = classmethod(http.WebUploadHttp.setUpClass.__func__)
    values = http.WebUploadHttp.values
    multipart = http.WebUploadHttp.multipart
    wire = http.WebUploadHttp.wire
    attach = http.WebUploadHttp.attach
    audit = http.WebUploadHttp.audit
    receive_all = http.WebUploadHttp.receive_all
    attempt = http.WebUploadHttp.attempt
    decode = http.WebUploadHttp.decode

    def setUp(self):
        http.WebUploadHttp.setUp(self)
        if self.logs.exists(): http.writers.shutil.rmtree(self.logs)
        moved = self.work / "moved-logs"
        if moved.exists(): http.writers.shutil.rmtree(moved)

    def test_original_http_prepares_missing_directories_and_sends_after_release(self):
        self.uploads.rmdir(); self.persistent.rmdir(); self.metadata.rmdir()
        reply = self.decode(self.attempt(half_close=True, fragments=[17, 53]), 200)
        self.assertTrue(reply["fixture_saved"]); self.assertFalse(reply["run_executed"])
        self.assertTrue(self.logs.is_dir()); self.assertEqual(self.values(3, 4, 5, 6), (0, 0, 0, 1))

    def test_original_auth_and_preflight_reject_before_any_directory_preparation(self):
        self.uploads.rmdir(); self.persistent.rmdir()
        self.assertFalse(self.decode(self.attempt(cookie=b"webd=wrong"), 401)["ok"])
        self.assertFalse(self.uploads.exists()); self.assertFalse(self.persistent.exists()); self.assertFalse(self.logs.exists())
        self.lib.uh_init()
        self.assertFalse(self.decode(self.attempt(body=b"bad multipart"), 400)["ok"])
        self.assertFalse(self.uploads.exists()); self.assertFalse(self.persistent.exists()); self.assertFalse(self.logs.exists())

    def test_every_directory_boundary_close_reset_cancel_expiry_or_dependency_refusal_retires_borrow(self):
        for stage in (201, 202, 203, 220, 221, 222, 230, 231, 232):
            for action in (1, 2, 3, 4, 5):
                with self.subTest(stage=stage, action=action):
                    self.setUp(); self.lib.uh_config(stage, action, 0, 0)
                    self.assertFalse(self.decode(self.attempt(), 503)["ok"])
                    self.assertEqual(self.values(3, 4, 5, 6, 24), (0, -3, 777, 0, 1))
                    self.assertFalse((self.persistent / self.name).exists())

    def test_directory_replacement_refuses_write_and_returns_single_fixture_response(self):
        def change(stage):
            if stage == 232:
                self.logs.rename(self.work / "moved-logs"); self.logs.mkdir(mode=0o755)
        callback = upload.EVENT(change); self.lib.uh_set_event(callback)
        self.assertFalse(self.decode(self.attempt(), 503)["ok"])
        self.assertEqual(self.values(3, 4, 5, 6, 10), (0, -3, 777, 0, 1))
        self.assertFalse((self.persistent / self.name).exists())

    def test_native_and_sanitized_original_socket_lifecycle_matrix(self):
        http.WebUploadHttp.test_native_and_sanitized_socket_lifecycle_matrix(self)


if __name__ == "__main__": unittest.main()
