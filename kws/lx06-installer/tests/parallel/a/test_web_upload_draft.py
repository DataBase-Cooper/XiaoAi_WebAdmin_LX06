"""T21/T24 original upload preflight consuming existing request/locked writer."""
import ctypes as C
import fcntl
import importlib.util
import json
import os
import shutil
import subprocess
import unittest

import test_web_writer_draft as writers

EVENT = C.CFUNCTYPE(None, C.c_int)


class WebUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        writers.WebWriter.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location("upload_extract", writers.DRAFT / "extract-web-upload.py")
        cls.extractor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.extractor)
        cls.generated = cls.work / "web-upload.generated.h"
        cls.upload_pins = cls.extractor.extract(cls.webd, cls.generated)
        cls.upload_wrapper = cls.work / "upload-wrapper.c"
        cls.upload_wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
            '#undef main\n#include "ctl-owner.inc"\n#include "ctl-writer.inc"\n'
            '#include "ctl-bootstrap.inc"\n#include "web-writers.generated.h"\n'
            '#include "ctl-web-writer.inc"\n#include "ctl-request.h"\n#include "ctl-web-request.inc"\n'
            '#include "ctl-web-upload.inc"\n#include "test-web-upload.c"\n')
        cls.upload_sources = [str(cls.upload_wrapper), *cls.hcls.sources[1:], str(writers.DRAFT / "ctl-request.c")]
        cls.upload_library, cls.upload_runner, cls.upload_sanitized = [cls.work / n for n in
            ("upload.so", "upload-runner", "upload-sanitized")]
        cls.upload_command = [*cls.hcls.flags, "-I" + str(cls.work), *cls.upload_sources, "-Wl,--wrap=fsync"]
        for target, extra in ((cls.upload_library, ["-fPIC", "-shared", "-DWEB_UPLOAD_NO_MAIN"]),
                              (cls.upload_runner, []),
                              (cls.upload_sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                                  "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.upload_command, *extra, "-o", str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        cls.lib = C.CDLL(str(cls.upload_library))
        cls.lib.up_reset.argtypes = []
        cls.lib.up_reset.restype = C.c_int
        cls.lib.up_close.argtypes = []
        cls.lib.up_close.restype = None
        cls.lib.up_run.argtypes = [C.c_char_p, C.c_void_p, C.c_size_t, C.c_char_p, writers.REVIEW, C.c_void_p]
        cls.lib.up_run.restype = C.c_int
        cls.lib.up_value.argtypes, cls.lib.up_value.restype = [C.c_int], C.c_long
        cls.lib.up_config.argtypes = [C.c_int] * 4 + [C.c_long] * 2
        cls.lib.up_inject.argtypes = [C.c_int] * 5
        cls.lib.up_event.argtypes = [EVENT]
        cls.lib.up_reenter.argtypes = []
        cls.lib.up_reenter.restype = C.c_int
        cls.lib.web_writer_candidate_view.argtypes = [C.c_void_p, C.c_void_p]
        cls.lib.web_writer_candidate_view.restype = C.c_int
        cls.addClassCleanup(cls.lib.up_close)

    def setUp(self):
        for root, mode in ((self.uploads, 0o700), (self.persistent, 0o755),
                           (self.metadata, 0o755), (self.hcls.store, 0o700)):
            if root.exists(): shutil.rmtree(root)  # class-owned private TemporaryDirectory only
            root.mkdir(mode=mode)
        self.assertEqual(self.lib.up_reset(), 0)
        self.addCleanup(self.lib.up_close)
        self.name = "upload.sh"
        self.content = b"#!/bin/sh\r\n# synthetic upload\r\nexit 2\r\n"
        self.meta = self.metadata / ".appmeta"
        self.errors, self.seen = [], []
        self.callback = EVENT()

    def values(self, *keys):
        return tuple(self.lib.up_value(k) for k in keys)

    def multipart(self, content=None, filename=b"upload.sh", boundary=b"synthetic"):
        return b"--" + boundary + b'\r\nContent-Disposition: form-data; name="file"; filename="' + \
            filename + b'"\r\n\r\n' + (self.content if content is None else content) + b"\r\n--" + boundary + b"--\r\n"

    def run_upload(self, *, head=b"Content-Type: multipart/form-data; boundary=synthetic\r\n",
                   body=None, content=None, filename=b"upload.sh", query=None, review=None):
        body = self.multipart(content, filename) if body is None else body
        def audit(scope, operation, name, data, length, ctx):
            try:
                self.seen.append((operation, name, C.string_at(data, length)))
                return review(scope) if review else 0
            except BaseException as error:
                self.errors.append(error)
                return 1
        self.review = writers.REVIEW(audit)
        result = self.lib.up_run(head, body, len(body) if isinstance(body, bytes) else C.sizeof(body)-1,
                                 query, self.review, None)
        self.assertFalse(self.errors)
        self.assertEqual(self.values(7, 16), (0, 0))
        return result

    def fresh(self):
        self.lib.up_event(EVENT())
        self.assertEqual(self.lib.up_reset(), 0)
        self.seen.clear()

    def untouched(self):
        self.assertFalse(list(self.uploads.iterdir()))
        self.assertFalse(list(self.persistent.iterdir()))
        self.assertFalse(list(self.metadata.iterdir()))
        self.assertFalse(list(self.hcls.store.iterdir()))
        self.assertEqual(self.values(1, 2, 3, 4, 5, 8), (777, 777, 777, 0, 0, 1))

    def released(self):
        self.assertEqual(self.values(7, 8, 16), (0, 0, 0))
        self.assertFalse((self.metadata / ".deploy.lock").exists())
        with (self.hcls.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_original_parse_reaches_normalized_locked_writer_without_running_script(self):
        def review(scope):
            self.assertEqual(self.lib.up_reenter(), 0)
            with (self.hcls.store / ".lock").open("rb") as lock:
                with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return 0
        content = self.content + b"# LX06-RUN: root\r\n"
        self.assertEqual(self.run_upload(content=content, query=b"run=1&profile=resident", review=review), 0)
        self.assertEqual(self.values(0, 1, 2, 3, 5, 9, 10, 11, 12, 13),
                         (0, 0, 0, 0, 1, 1, 1 << 16, 1 << 17, len(content), 65536))
        self.assertEqual(self.seen, [(1, b"upload.sh", content.replace(b"\r", b""))])
        self.assertEqual((self.persistent / self.name).read_bytes(), self.seen[0][2])
        self.assertFalse(list(self.uploads.iterdir()))
        self.assertTrue(self.meta.read_text().startswith("upload.sh|"))
        self.released()

    def test_original_elf_and_crlf_policy_preserves_binary_nuls_and_marker_bits(self):
        content = b"\x7fELF\r\n\0binary\rfixture"
        self.assertEqual(self.run_upload(content=content, query=b"isroot=1"), 0)
        self.assertEqual((self.persistent / self.name).read_bytes(), content)
        self.assertEqual(self.values(9, 11), (0, (1 << 17) | (1 << 18)))
        self.assertEqual(self.seen[0][2], content)
        self.released()

    def test_original_header_case_quoted_boundary_and_query_flags(self):
        self.assertEqual(self.run_upload(head=b'cOnTeNt-TyPe:\tMULTIPART/form-data; boundary="synthetic"; other=x\r\n',
                                        query=b"profile=resident&isroot=1&run=1"), 0)
        self.assertEqual(self.values(9, 10, 11), (1, 1 << 16, (1 << 17) | (1 << 18)))

    def test_bad_content_type_and_boundary_never_start_request_or_prepare_store(self):
        for head in (b"", b"Content-Type: application/json\r\n", b"Content-Type: multipart/form-data\r\n",
                     b"Content-Type: multipart/form-data; boundary=\r\n",
                     b'Content-Type: multipart/form-data; boundary="synthetic\r\n',
                     b"Content-Type: multipart/form-data; boundary=" + b"x" * 220 + b"\r\n"):
            with self.subTest(head=head[:60]):
                self.fresh()
                self.assertEqual(self.run_upload(head=head), -1)
                self.assertEqual(self.values(0), (400,))
                self.untouched()

    def test_missing_or_bad_filename_and_multipart_header_do_not_mutate(self):
        cases = [b"missing separators", self.multipart().replace(b"filename=", b"other="),
                 self.multipart().replace(b'upload.sh"', b"upload.sh"),
                 *[self.multipart(filename=name) for name in
                   (b"", b"../upload.sh", b"dir/upload.sh", b"bad name.sh", b"x" * 65)]]
        for body in cases:
            with self.subTest(body=body[:90]):
                self.fresh()
                self.assertEqual(self.run_upload(body=body), -1)
                self.assertEqual(self.values(0), (400,)); self.untouched()

    def test_empty_multi_file_truncated_and_extra_tail_rejected_before_writer(self):
        body = self.multipart()
        for bad in (self.multipart(content=b""), body[:-1], body[:-4], body + b"extra",
                    body + self.multipart(filename=b"other.sh"),
                    body.replace(b"--synthetic--\r\n", b"--other--\r\n")):
            self.fresh()
            self.assertEqual(self.run_upload(body=bad), -1)
            self.assertEqual(self.values(0), (400,)); self.untouched()

    def test_original_preflight_busy_exit_conflict_and_free_space_refusals(self):
        for config, status, counts in (
            ((1, 0, 0, 0, 65536, 65536), 409, (1, 0, 0, 0)),
            ((0, 1, 0, 0, 65536, 65536), 400, (1, 1, 0, 0)),
            ((0, 0, 1, 0, 65536, 65536), 409, (1, 1, 1, 0)),
            ((0, 0, 0, 1, 65536, 65536), 507, (1, 1, 1, 1)),
            ((0, 0, 0, 0, 511, 65536), 507, (1, 1, 1, 1)),
            ((0, 0, 0, 0, 65536, 1023), 507, (1, 1, 1, 1)),
        ):
            self.fresh(); self.lib.up_config(*config)
            self.assertEqual(self.run_upload(), -1)
            self.assertEqual(self.values(0, 20, 21, 22, 23), (status, *counts)); self.untouched()

    def test_original_header_limit_and_integer_free_space_thresholds(self):
        head = b'--synthetic\r\nContent-Disposition: form-data; filename="upload.sh"\r\nX: '
        oversized = head + b"x" * 16384 + b"\r\n\r\n" + self.content + b"\r\n--synthetic--\r\n"
        self.assertEqual(self.run_upload(body=oversized), -1); self.untouched()
        for n in (1023, 1024, 2048):
            self.fresh(); self.lib.up_config(0, 0, 0, 0, n // 1024 + 512, n // 1024 + 1024)
            self.assertEqual(self.run_upload(content=b"x" * n), 0)
            self.assertEqual(self.values(1, 2, 3), (0, 0, 0))
            self.assertEqual((self.persistent / self.name).stat().st_size, n)

    def test_dependency_mutation_of_borrowed_body_cannot_change_copied_candidate(self):
        body = C.create_string_buffer(self.multipart())
        original = self.content.replace(b"\r", b"")
        def event(stage):
            if stage == 1:
                body.value = self.multipart(content=b"changed after snapshot", filename=b"other.sh")
        self.callback = EVENT(event); self.lib.up_event(self.callback)
        self.assertEqual(self.run_upload(body=body), 0)
        self.assertEqual(self.seen, [(1, b"upload.sh", original)])
        self.assertEqual((self.persistent / self.name).read_bytes(), original)
        self.assertFalse((self.persistent / "other.sh").exists())

    def test_cancellation_deadline_and_disconnect_before_writer_leave_outputs_layered(self):
        for action, reason in ((1, 1), (2, 2), (3, 1)):
            self.fresh(); self.lib.up_inject(0, 0, action, 0, 0)
            self.assertEqual(self.run_upload(), 0)
            # start checks the request; dependency runs at the writer's first
            # gate, so that refusal belongs to the writer layer (-2).
            self.assertEqual(self.values(1, 2, 3, 5, 8, 15), (0, -2, 777, 0, 0, reason))
            self.assertFalse(list(self.metadata.iterdir()))
            self.assertFalse(list(self.hcls.store.iterdir()))

    def test_reupload_preserves_exact_user_record_and_uses_current_native_view(self):
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"model":"user_value","opaque":"synthetic_private_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        content = ("#!/bin/sh\n" + writers.helper_tests.HEADER).encode()
        def review(scope):
            view = C.create_string_buffer(16385)
            self.assertEqual(self.lib.web_writer_candidate_view(scope, view), 0)
            parsed = json.loads(view.value)
            self.assertEqual(parsed["status"], "offline_unverified")
            self.assertNotIn(b"synthetic_private_value", view.value)
            self.assertIn("demo", [app["app"] for app in parsed["apps"]])
            return 0
        self.assertEqual(self.run_upload(content=content, review=review), 0)
        self.assertEqual(self.values(1, 2, 3), (0, 0, 0))
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))
        self.released()

    def test_mandatory_fresh_review_rejects_before_replacing_old_candidate(self):
        previous = self.persistent / self.name
        previous.write_bytes(b"old candidate"); previous.chmod(0o755)
        self.meta.write_text("upload.sh|1\n")
        self.assertEqual(self.run_upload(review=lambda scope: 1), 0)
        self.assertEqual(self.values(1, 2, 3, 5), (0, 0, -1, 1))
        self.assertEqual(previous.read_bytes(), b"old candidate")
        self.assertEqual(self.meta.read_text(), "upload.sh|1\n")
        self.assertFalse(list(self.uploads.iterdir())); self.released()

    def test_current_user_ctl_and_new_exit_conflict_are_rejected_by_existing_matcher(self):
        record = self.hcls.store / (self.name + ".json")
        raw = json.dumps({writers.helper_tests.RESERVED: json.dumps({"LX06-DEMO-CTL": "用户说法 => stop"}),
                          "opaque": "synthetic_private_field"}).encode()
        record.write_bytes(raw); record.chmod(0o600)
        content = ("#!/bin/sh\r\n# LX06-PHONE-APPS: demo\r\n# LX06-EXIT-DEMO: 退出\r\n"
                   "# LX06-DEMO-CTL: 默认 => stop\r\nexit 2\r\n").encode()
        reports = []
        def review(scope):
            out = C.create_string_buffer(8193)
            self.assertEqual(self.lib.web_writer_candidate_view(scope, out), 0)
            public = json.loads(out.value)
            self.assertEqual(public["apps"][0]["rows"], ["用户说法 => stop"])
            self.assertNotIn(b"synthetic_private_field", out.value)
            views = writers.owner_api.candidate_views(public, self.name, self.k4, {"demo": "command"})
            report = writers.form_api.review(views, [], self.matcher)
            reports.append(report)
            return 0 if report["saveable"] else 1
        self.assertEqual(self.run_upload(content=content, review=review), 0)
        self.assertEqual(self.values(1, 2, 3), (0, 0, 0))
        self.assertFalse(reports[-1]["runtime_authorized"])
        self.fresh()
        self.assertEqual(self.run_upload(content=content.replace("退出".encode(), "用户说法".encode()),
                                        review=review), 0)
        self.assertEqual(self.values(1, 2, 3), (0, 0, -1))
        self.assertFalse(reports[-1]["saveable"])
        self.assertEqual((self.persistent / self.name).read_bytes(), content.replace(b"\r", b""))
        self.assertEqual(record.read_bytes(), raw); self.released()

    def test_original_store_lock_and_deploy_marker_busy_refuse_without_review(self):
        lock = self.hcls.store / ".lock"
        lock.write_bytes(b""); lock.chmod(0o600)
        with lock.open("rb") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.run_upload(), 0)
            self.assertEqual(self.values(1, 2, 3, 5), (0, -1, 777, 0))
        self.fresh()
        marker = self.metadata / ".deploy.lock"
        marker.write_bytes(b"other.sh\n"); marker.chmod(0o600)
        self.assertEqual(self.run_upload(), 0)
        self.assertEqual(self.values(1, 2, 3, 5), (0, -1, 777, 0))
        self.assertEqual(marker.read_bytes(), b"other.sh\n")

    def test_cancel_at_actual_temp_fsync_keeps_old_file_and_releases_original_lock(self):
        (self.persistent / self.name).write_bytes(b"old")
        self.lib.up_inject(6, 1, 0, 0, 0)
        self.assertEqual(self.run_upload(), 0)
        self.assertEqual(self.values(1, 2, 3), (0, 0, -1))
        self.assertEqual((self.persistent / self.name).read_bytes(), b"old")
        self.assertFalse(list(self.uploads.iterdir())); self.released()

    def test_late_failure_preserves_precise_original_partial_state_and_no_retry(self):
        def event(stage):
            if stage == 109: self.lib.up_inject(0, 0, 1, 0, 0)  # persist-directory fsync complete
        self.callback = EVENT(event); self.lib.up_event(self.callback)
        self.assertEqual(self.run_upload(), 0)
        self.assertEqual(self.values(1, 2, 3, 5), (0, 0, -1, 1))
        self.assertEqual((self.persistent / self.name).read_bytes(), self.content.replace(b"\r", b""))
        self.assertTrue((self.uploads / self.name).exists())
        self.assertFalse(self.meta.exists()); self.released()

    def test_original_directory_fsync_failure_does_not_claim_rollback(self):
        self.lib.up_inject(0, 0, 0, 0, 9)
        self.assertEqual(self.run_upload(), 0)
        self.assertEqual(self.values(1, 2, 3), (0, 0, -1))
        self.assertTrue((self.persistent / self.name).exists())
        self.assertTrue((self.uploads / self.name).exists())
        self.assertFalse(self.meta.exists()); self.released()

    def test_cancel_after_final_commit_preserves_success_and_used_request_cannot_retry(self):
        self.lib.up_inject(12, 1, 0, 0, 0)
        self.assertEqual(self.run_upload(), 0)
        self.assertEqual(self.values(1, 2, 3, 5), (0, 0, 0, 1))
        old = (self.persistent / self.name).read_bytes(), self.meta.read_bytes()
        self.assertEqual(self.run_upload(content=b"different retry bytes"), 0)
        self.assertEqual(self.values(1, 2, 3, 5), (4, 777, 777, 1))
        self.assertEqual(((self.persistent / self.name).read_bytes(), self.meta.read_bytes()), old)
        self.released()

    def test_native_and_sanitized_runner_with_real_fsync_matrix_and_stable_fds(self):
        for binary in (self.upload_runner, self.upload_sanitized):
            result = subprocess.run([str(binary)], capture_output=True, text=True,
                                    env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=1"}, timeout=90)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("20 original upload", result.stdout)
            self.assertNotIn("ERROR:", result.stderr)

    def test_source_pins_output_guard_and_fixture_macro_are_required(self):
        self.assertEqual(set(self.upload_pins), {"app_marker_flags", "hdr_get", "h_apps_upload", "upload_preflight_prefix"})
        with self.assertRaises(ValueError): self.extractor.extract(self.webd, self.generated)
        with self.assertRaises(ValueError): self.extractor.extract(self.webd, self.work / ".." / ".." / "bad.h")
        drift = self.work / "changed-webd.c"
        drift.write_bytes(self.webd.read_bytes() + b"\n")
        with self.assertRaises(ValueError): self.extractor.extract(drift, self.work / "drift.h")
        result = subprocess.run(["gcc", "-std=c11", "-x", "c", "-fsyntax-only", "-"],
            input='#include "' + str(writers.DRAFT / "ctl-web-upload.inc") + '"\n', capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fixture-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
