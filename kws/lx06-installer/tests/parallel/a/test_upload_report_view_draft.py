"""Real original C upload reports -> read-only JS consumer, private TMP only."""
import errno
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import test_web_upload_report_draft as native


class UploadReportView(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = ADMISSION_STAGE = BACKUP_STAGE = POSTRUN_STAGE = REPORT_STAGE = True
    BACKUP_NESTED = True
    setUpClass = classmethod(native.WebUploadReport.setUpClass.__func__)
    setUp = native.WebUploadReport.setUp
    values = native.WebUploadReport.values
    multipart = native.WebUploadReport.multipart
    wire = native.WebUploadReport.wire
    attach = native.WebUploadReport.attach
    audit = native.WebUploadReport.audit
    attempt = native.WebUploadReport.attempt
    decode = native.WebUploadReport.decode
    receive_all = native.WebUploadReport.receive_all
    event = native.WebUploadReport.event
    pv = native.WebUploadReport.pv
    old_file = native.WebUploadReport.old_file
    step = native.WebUploadReport.step
    report = native.WebUploadReport.report
    sync_fault = native.WebUploadReport.sync_fault
    step_live_published = native.WebUploadReport.step_live_published

    def sample(self, status=200, **kwargs):
        report = self.report(status, **kwargs)
        error = self.lib.ur_run_error()
        return dict(report=report, runError=error.decode() if error else "")

    def consume(self, samples):
        node = shutil.which("node") or shutil.which("node.exe")
        self.assertIsNotNone(node, "Node is required for the real C/JS consumer check")
        driver = Path(__file__).with_name("upload_report_native.cjs")
        if node.endswith(".exe"):
            driver = subprocess.check_output(["wslpath", "-w", str(driver)], text=True).strip()
        child = subprocess.run([node, str(driver)], input=json.dumps(samples, ensure_ascii=False),
                               encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(child.returncode, 0, child.stderr)
        output = json.loads(child.stdout)
        self.assertEqual(len(output), len(samples))
        for sample, view in zip(samples, output):
            self.assertEqual(view["phase"], "unknown" if sample.get("lost") or sample.get("invalid") else "reported")
            if sample.get("lost") or sample.get("invalid"):
                self.assertIsNone(view["observation"])
            else:
                # Exact private C summary values survive the JS projection.
                self.assertEqual(view["observation"]["report"], sample["report"])
                self.assertEqual(view["message"], sample["report"]["message"])
                if sample.get("runError"):
                    self.assertIn(["运行诊断", sample["runError"]], view["observation"]["rows"])
            self.assertEqual(view["current"]["text"], "合成当前状态")
        return output

    def test_actual_fragmented_save_and_user_record_preservation_reach_the_view(self):
        record = self.hcls.store / (self.name + ".json")
        raw = b'{"opaque":"synthetic_user_value","lx06_ctl_v1":"{}"}'
        record.write_bytes(raw); record.chmod(0o600); inode = record.stat().st_ino
        sample = self.sample(fragments=[13, 65], half_close=True)
        view, = self.consume([sample])
        self.assertEqual(view["observation"]["rows"][0], ["保存", "保存已完成"])
        self.assertEqual((record.read_bytes(), record.stat().st_ino), (raw, inode))
        self.assertEqual(self.pv(7, 11, 12), (0, 0, 0))

    def test_actual_atomic_file_and_parent_sync_failures_remain_distinct(self):
        samples = []
        for phase in (native.TMP, native.PERSIST, native.META):
            for parent in (False, True):
                with self.subTest(phase=phase, parent=parent):
                    self.setUp(); seen = self.sync_fault(phase, parent)
                    sample = self.sample(503, target=b"/api/apps?run=1")
                    self.assertTrue(seen)
                    self.assertEqual(sample["report"]["sync_uncertain"], parent)
                    self.assertEqual(self.pv(7, 11, 12), (0, 0, 0))
                    samples.append(sample)
        views = self.consume(samples)
        for index, view in enumerate(views):
            rows = dict(view["observation"]["rows"])
            self.assertEqual(rows["保存"], "上传未完成")
            self.assertEqual(rows["同步"].startswith("同步结果不确定"), bool(index % 2))

    def test_actual_cleanup_errors_keep_original_save_and_separate_pid_and_resident_observations(self):
        samples = []
        for kind in ("sync", "unlink", "marker", "resident"):
            self.setUp()
            if kind == "sync": self.sync_fault(native.RELEASE, True)
            elif kind == "unlink": self.lib.ur_fault(1)
            elif kind == "marker": self.lib.um_faults(0, 1)
            else: self.lib.up_config(1, 0, 0, 4321, -1)
            sample = self.sample(503 if kind == "unlink" else 200, target=b"/api/apps?run=1&profile=resident")
            samples.append(sample)
            if kind == "marker": (self.metadata / ".deploy.lock").unlink()
        views = self.consume(samples)
        for index, view in enumerate(views):
            report = view["observation"]["report"]
            self.assertEqual(report["fixture_saved"], index != 1)
            self.assertEqual(report["cleanup_needs_check"], index != 3)
            self.assertEqual(report["synthetic_pid_observed"], 0 if index == 1 else 4321)
        self.assertIn("回调结果 -1", dict(views[-1]["observation"]["rows"])["常驻登记"])

    def test_actual_run_rejection_disable_keeper_error_and_post_pid_cancel_keep_saved_result(self):
        samples = []
        for kind in ("refusal", "disabled", "keeper", "cancel"):
            self.setUp()
            if kind == "cancel": self.lib.uh_config(406, 3, 0, 0)
            else:
                self.lib.up_config(0 if kind == "disabled" else 1, int(kind == "refusal"),
                                   0, 0 if kind == "keeper" else 4321, 0)
            samples.append(self.sample(target=b"/api/apps?run=1&profile=resident"))
        views = self.consume(samples)
        self.assertEqual([v["observation"]["report"]["run_state"] for v in views], [2, 3, 4, 5])
        self.assertTrue(all(v["observation"]["report"]["fixture_saved"] for v in views))
        self.assertTrue(samples[2]["runError"])
        self.assertEqual(views[3]["observation"]["report"]["resident_result"], -1)

    def test_actual_response_loss_after_commit_never_turns_current_read_into_upload_proof(self):
        samples = []
        for fault in (errno.EPIPE, errno.EAGAIN):
            self.setUp(); self.lib.uh_send_config(fault, 1, 0, 0)
            self.assertEqual(self.attempt(target=b"/api/apps?run=1"), b"")
            self.assertEqual(self.step(native.PERSIST, 4), (1,))
            self.assertEqual(self.pv(7, 9, 11), (1, 1, 1))
            samples.append(dict(lost=True))
        views = self.consume(samples)
        self.assertTrue(all(v["phase"] == "unknown" for v in views))
        self.assertTrue(all("可能已有文件变更或运行" in v["message"] for v in views))
        self.assertEqual(self.pv(7, 9, 11), (1, 1, 1))  # JS did not contact the native writer

    def test_original_auth_error_is_not_an_upload_report_or_an_execution_result(self):
        reply = self.decode(self.attempt(cookie=b"webd=wrong"), 401)
        self.assertFalse(reply["ok"]); self.assertEqual(self.step(-1, 0), (0,))
        self.assertEqual(self.values(1, 6), (0, 0))
        # Feed the actual original response into the report reader; it must not
        # silently coerce an auth response into fixture_saved:false.
        views = self.consume([dict(invalid=True, report=reply)])
        self.assertIsNone(views[0]["observation"])


if __name__ == "__main__":
    unittest.main()
