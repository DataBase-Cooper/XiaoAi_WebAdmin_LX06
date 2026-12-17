"""T24 real native script/settings snapshot under original lock; offline only."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest
from unittest.mock import patch

import test_ctl_owner_draft as native_tests
import test_ctl_helper_draft as helper_tests
import review_transaction_draft as review_api
import catalog_review_draft as api
from owner_transaction_draft import NativeTransaction
from settings_draft import Invalid


class ExternalLease:
    def __init__(self, data):
        self.data, self.live, self.releases = data, True, 0
        self.on_release = None

    def current(self):
        return self.live

    def release(self):
        self.releases += 1
        if self.on_release:
            self.on_release()


class CatalogReview(unittest.TestCase):
    setUpClass = classmethod(native_tests.CtlOwner.setUpClass.__func__)
    request = staticmethod(native_tests.CtlOwner.request)

    def setUp(self):
        native_tests.CtlOwner.setUp(self)
        self.session.close()
        self.uploads = self.h.work / (self.h.script.name + ".uploads")
        self.uploads.mkdir(mode=0o700)
        moved = self.uploads / self.h.script.name
        self.h.script.rename(moved)
        self.h.script = moved
        self.session = NativeTransaction(self.library, self.uploads, moved.name)
        self.addCleanup(self.session.close)
        self.session.load()
        self.data = dict(modes_by_script={moved.name: {"demo": "command", "other": "command"}},
                         local_wakes=[], caps=None, source="none")
        self.external = []
        self.provider = api.CatalogReviewProvider(self.session, self.k4, self.acquire_external)
        self.reviewed = review_api.ReviewedTransaction(self.session, moved.name, self.k4, self.owner, k3=self.k3)

    def acquire_external(self):
        self.assert_locked()
        lease = ExternalLease(self.data)
        self.external.append(lease)
        return lease

    def assert_locked(self):
        with (self.h.store / ".lock").open("rb") as lock:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def assert_clean(self, before=None):
        if before is None:
            self.assertFalse(self.h.path.exists())
        else:
            self.assertEqual(self.h.path.read_bytes(), before)
        self.assertEqual(list(self.h.store.glob("." + self.h.script.name + ".*.new")), [])
        self.assertFalse(self.provider.busy)
        self.assertTrue(all(l.releases == 1 for l in self.external))
        with (self.h.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def peer(self, header=None, name="peer.sh"):
        script = self.uploads / name
        header = header if header is not None else (
            "# LX06-PHONE-APPS: peer\n# LX06-PEER-CTL: 对端说法 => run\n# LX06-EXIT-PEER: 对端退出\n")
        script.write_text("#!/bin/sh\n" + header + "exit 2\n")
        script.chmod(0o600)
        self.data["modes_by_script"][name] = {"peer": "command"}
        self.addCleanup((self.h.store / (name + ".json")).unlink, missing_ok=True)
        return script

    def save(self, values=None):
        return self.reviewed.write(self.request(values or {"LX06-DEMO-CTL": "用户说法 => stop"}), self.provider)

    def test_reads_latest_other_script_user_override_and_does_not_persist_snapshots(self):
        self.peer()
        record = self.h.store / "peer.sh.json"
        record.write_text(json.dumps({helper_tests.RESERVED: json.dumps({"LX06-PEER-CTL": "当前用户说法 => run"}),
                                      "opaque": "fixture_private_field"}))
        record.chmod(0o600)
        seen, original = [], review_api.review
        def observe(views, *args, **kwargs):
            seen.extend(views)
            return original(views, *args, **kwargs)
        with patch.object(review_api, "review", side_effect=observe):
            shown = self.save()
        peer = next(v for s, a, v in seen if s == "peer.sh" and a == "peer")
        self.assertEqual(peer["control"]["rows"], ["当前用户说法 => run"])
        public = json.dumps([seen, shown], ensure_ascii=False)
        self.assertNotIn("fixture_private_field", public)
        self.assertNotIn("fixture_opaque", public)
        self.assertNotIn("当前用户说法", self.h.path.read_text())
        self.assertEqual(self.external[0].releases, 1)
        self.assertFalse(self.provider.busy)

    def test_legacy_script_without_phone_app_keeps_channels_in_existing_audit(self):
        self.peer("# LX06-LOCAL-CHANNEL: 旧脚本入口\n# 小爱通道唤醒词 = 官方旧入口\n")
        self.data["modes_by_script"].pop("peer.sh")  # no session kind exists/needed
        self.data["local_wakes"] = ["旧脚本入口"]
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean()
        self.data["local_wakes"] = []
        reports, original = [], review_api.review
        def observe(*args, **kwargs):
            report = original(*args, **kwargs); reports.append(report); return report
        with patch.object(review_api, "review", side_effect=observe):
            self.save({"LX06-LOCAL-CHANNEL": "旧脚本入口"})
        self.assertIn("cross_script_duplicate", [i["kind"] for i in reports[0]["issues"]])

    def test_appless_target_also_cannot_bypass_channel_wake_conflict(self):
        self.h.write_script("# LX06-LOCAL-CHANNEL: 本地入口\n", schema=None)
        self.session.load()
        self.data["modes_by_script"][self.h.script.name] = {}
        self.data["local_wakes"] = ["本地入口"]
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save({"LX06-CHANNEL-WINDOW-START-MS": "7000"})
        self.assert_clean()

    def test_other_script_change_deletion_addition_or_same_byte_reupload_refuses(self):
        original = review_api.review
        for action in ("tail", "delete", "add", "reupload"):
            with self.subTest(action=action):
                peer = self.peer()
                extra = self.uploads / "added.sh"
                def change(*args, **kwargs):
                    report = original(*args, **kwargs)
                    if action == "tail":
                        st = peer.stat(); peer.write_bytes(peer.read_bytes() + b"# tail\n")
                        os.utime(peer, ns=(st.st_atime_ns, st.st_mtime_ns))
                    elif action == "delete": peer.unlink()
                    elif action == "add": self.peer(name="added.sh")
                    else:
                        temp = self.uploads / ".replacement"
                        temp.write_bytes(peer.read_bytes()); temp.chmod(0o600); temp.replace(peer)
                    return report
                with patch.object(review_api, "review", side_effect=change), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                    self.save()
                self.assert_clean()
                if extra.exists(): extra.unlink()

    def test_entire_other_record_including_unknown_secret_change_is_a_dependency(self):
        self.peer()
        record = self.h.store / "peer.sh.json"
        original = review_api.review
        def change(*args, **kwargs):
            report = original(*args, **kwargs)
            record.write_text('{"opaque":"fixture_private_late_value"}'); record.chmod(0o600)
            return report
        with patch.object(review_api, "review", side_effect=change), self.assertRaisesRegex(Invalid, "review_dependencies_changed") as cm:
            self.save()
        self.assertNotIn("private_late", str(cm.exception))
        self.assert_clean()

    def test_missing_session_owner_and_invalid_legacy_headers_refuse_without_partial_commit(self):
        peer = self.peer()
        self.data["modes_by_script"].pop(peer.name)
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean()
        self.peer("# LX06-PHONE-APPS: peer,peer\n")
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean()

    def test_unsafe_peer_script_or_record_is_rejected_by_existing_native_policy(self):
        peer = self.peer()
        record = self.h.store / "peer.sh.json"
        hardlink_source = self.h.work / "private-hardlink-source"
        hardlink_source.write_text("# synthetic peer\n"); hardlink_source.chmod(0o600)
        for kind in ("symlink", "hardlink", "permissions", "fifo", "directory", "bad_record", "record_link"):
            with self.subTest(kind=kind):
                if peer.exists(): peer.unlink()
                if record.exists() or record.is_symlink(): record.unlink()
                if kind == "symlink": peer.symlink_to(self.h.script)
                elif kind == "hardlink": os.link(hardlink_source, peer)
                elif kind == "fifo": os.mkfifo(peer, 0o600)
                elif kind == "directory": peer.mkdir(mode=0o700)
                else:
                    self.peer()
                    if kind == "permissions": peer.chmod(0o622)
                    elif kind == "bad_record": record.write_text('{"x":1}'); record.chmod(0o600)
                    else: record.symlink_to(self.h.path)
                with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                    self.save()
                if peer.is_dir(): peer.rmdir()
                else: peer.unlink()
                self.session.load()
                self.assert_clean()

    def test_native_catalog_reuses_original_lock_until_external_release_after_commit(self):
        self.peer()
        original = self.acquire_external
        def acquire():
            lease = original()
            def released():
                self.assertTrue(self.h.path.exists())  # native commit completed
                self.assert_locked()  # duplicate SAME lock outlives native close
                self.h.save({"LX06-DEMO-CTL": "竞争说法 => stop"}, rc=2)
            lease.on_release = released
            return lease
        self.provider.acquire_external = acquire
        self.save()
        self.h.save({"LX06-DEMO-CTL": "后续说法 => stop"})  # now lock is released

    def test_native_public_bounds_release_idempotence_and_scope_lifetime(self):
        self.peer()
        catalogs = []
        with self.assertRaisesRegex(Invalid, "catalog_scope_unavailable"):
            self.session.acquire_catalog()
        def audit(_):
            catalog = self.session.acquire_catalog(); catalogs.append(catalog)
            self.assertEqual([s for s, v in catalog.public_views()], ["peer.sh"])
            out = C.create_string_buffer(b"x" * 8193)
            self.assertEqual(catalog.lib.ctl_catalog_public(catalog.handle, C.c_size_t(-1).value, out), -1)
            self.assertEqual(out.raw[:8193], b"x" * 8193)
            return True
        try:
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}), audit)
            self.assert_locked()
            with self.assertRaisesRegex(Invalid, "catalog_scope_unavailable"):
                self.session.acquire_catalog()
        finally:
            for catalog in catalogs:
                catalog.release(); catalog.release()
                self.assertFalse(catalog.current())
                with self.assertRaisesRegex(Invalid, "catalog_changed"):
                    catalog.public_views()

    def test_count_and_aggregate_byte_budgets_refuse_instead_of_truncating(self):
        for index in range(32): self.peer(name=f"peer{index:02d}")
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean()
        for path in self.uploads.iterdir():
            if path != self.h.script: path.unlink()
        for index in range(3):
            script = self.peer("# legacy\n", name=f"peer{index}")
            script.write_bytes(script.read_bytes() + b"#" * (750 * 1024))
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean()

    def test_external_lease_change_cancel_and_cleanup_failure_preserve_commit_boundary(self):
        self.peer()
        original = review_api.review
        def change(*args, **kwargs):
            report = original(*args, **kwargs); self.external[-1].live = False; return report
        with patch.object(review_api, "review", side_effect=change), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
            self.save()
        self.assert_clean()
        self.reviewed.write(self.request({"LX06-DEMO-CTL": "新说法 => stop"}), self.provider)
        before = self.h.path.read_bytes()
        with self.assertRaisesRegex(Invalid, "operation_cancelled"):
            self.reviewed.write(self.request({"LX06-DEMO-CTL": "取消说法 => stop"}), self.provider,
                                control=review_api.OperationControl(cancelled=lambda: self.provider.busy))
        self.assert_clean(before)
        acquire = self.acquire_external
        def fail_release():
            lease = acquire()
            def fail(): raise RuntimeError("fixture private failure")
            lease.on_release = fail
            return lease
        self.provider.acquire_external = fail_release
        with self.assertRaisesRegex(Invalid, "owner_committed_cleanup_failed"):
            self.save()
        self.assertTrue(self.provider.cleanup_failed)
        self.assertTrue(self.reviewed.cleanup_failed)
        self.assert_clean(self.h.path.read_bytes())

    def test_acquisition_failure_unwinds_and_hides_external_owner_error(self):
        self.peer()
        self.data["other_views"] = ["old caller report"]  # never accepted
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean()
        self.data.pop("other_views")
        acquire = self.acquire_external
        def fail():
            lease = acquire()
            def broken(): raise RuntimeError("fixture private details")
            lease.current = broken
            return lease
        self.provider.acquire_external = fail
        with self.assertRaisesRegex(Invalid, "owner_audit_refused") as cm:
            self.save()
        self.assertNotIn("private details", str(cm.exception))
        self.assert_clean()

    def test_caps_owner_and_noop_restore_still_run_with_catalog_lease(self):
        self.peer("# legacy\n")
        # This legacy-size catalog fixture tests caps/no-op/restore admission,
        # not today's authority emitter. Keep using the historical checked-in
        # fixture; generate_draft correctly refuses the now-official rev12 pin.
        self.h.write_script((helper_tests.ROOT /
            'kws/lx06-installer/scripts/examples/bridge/qishui.draft.sh').read_text(encoding='utf-8'))
        self.session.load()
        self.data.update(modes_by_script={self.h.script.name: {"qishui": "command"}},
                         caps=self.caps, source="snapshot")
        self.save({"LX06-QISHUI-CTL": "合成说法 => play query=test"})
        before = self.h.path.read_bytes()
        self.data["local_wakes"] = ["合成说法"]
        for request in (self.request({"LX06-QISHUI-CTL": "合成说法 => play query=test"}),
                        self.request(keys=["LX06-QISHUI-CTL"])):
            self.data["local_wakes"] = ["合成说法"] if request["action"] == "ctl-save" else ["对端入口"]
            if request["action"] == "ctl-restore": self.peer("# LX06-LOCAL-CHANNEL: 对端入口\n")
            with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                self.reviewed.write(request, self.provider)
            self.assert_clean(before)

    def test_twenty_request_cycles_leave_no_native_fds_or_leases(self):
        self.peer()
        start = len(os.listdir("/proc/self/fd"))
        for index in range(20):
            self.save({"LX06-DEMO-CTL": f"说法{index} => stop"})
            self.assertFalse(self.provider.busy)
        self.assertEqual(len(os.listdir("/proc/self/fd")), start)
        self.assertEqual(len(self.external), 20)
        self.assertTrue(all(l.releases == 1 for l in self.external))

    def test_native_sanitizer_cycles_and_dependency_change_after_temp_fsync(self):
        runner = self.h.work / "catalog-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(helper_tests.DRAFT / "test-ctl-catalog.c"),
                        "-Wl,--wrap=fsync", "-o", str(runner)], check=True, capture_output=True)
        for mode in range(1, 5):
            self.peer()
            result = subprocess.run([str(runner), str(self.uploads), self.h.script.name, str(mode)],
                                    capture_output=True, text=True,
                                    env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                             UBSAN_OPTIONS="halt_on_error=1"))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout + result.stderr, "")
            if mode == 3: (self.uploads / "added.sh").unlink()
            self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["rows"], ["go19 => stop"])
            self.h.path.unlink()
            self.assert_clean()


if __name__ == "__main__":
    unittest.main()
