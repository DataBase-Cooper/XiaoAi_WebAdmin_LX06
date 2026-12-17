"""T24 real locked transaction + owner lease/cancellation; synthetic host data."""
import fcntl
import subprocess
from unittest.mock import patch
import unittest

import test_ctl_owner_draft as native_tests
import test_ctl_helper_draft as helper_tests
import review_transaction_draft as api
from settings_draft import Invalid, effective


class Lease:
    """Test owner only; no production revision or storage implementation."""
    def __init__(self, data):
        self.data, self.live = data, True
        self.checks = self.releases = 0
        self.on_check = self.on_release = None

    def current(self):
        self.checks += 1
        return self.on_check() if self.on_check else self.live

    def release(self):
        self.releases += 1
        if self.on_release:
            self.on_release()


class ReviewTransaction(unittest.TestCase):
    setUpClass = classmethod(native_tests.CtlOwner.setUpClass.__func__)
    request = staticmethod(native_tests.CtlOwner.request)

    def setUp(self):
        native_tests.CtlOwner.setUp(self)
        self.data = dict(modes={"demo": "command", "other": "command"},
                         other_views=[], local_wakes=[], caps=None, source="none")
        self.leases = []
        self.reviewed = api.ReviewedTransaction(self.session, self.h.script.name, self.k4,
                                               self.owner, k3=self.k3)

    def acquire(self):
        # The dependency owner is invoked while the ORIGINAL native lock is held.
        with (self.h.store / ".lock").open("rb") as competing:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(competing, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lease = Lease(self.data)
        self.leases.append(lease)
        return lease

    def save(self, values=None, *, acquire=None, control=None, request=None):
        return self.reviewed.write(request or self.request(values or {"LX06-DEMO-CTL": "用户说法 => stop"}),
                                   acquire or self.acquire, control=control)

    def assert_clean(self, before=None):
        if before is None:
            self.assertFalse(self.h.path.exists())
        else:
            self.assertEqual(self.h.path.read_bytes(), before)
        self.assertEqual(list(self.h.store.glob("." + self.h.script.name + ".*.new")), [])
        # Refusal releases original lock as well as acquired owner leases.
        with (self.h.store / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertTrue(all(l.releases == 1 for l in self.leases))

    def test_acquires_latest_owner_dependencies_inside_lock_and_does_not_persist_them(self):
        self.data["local_wakes"].append("新词")  # added after native load
        shown = self.save()
        self.assertEqual(self.h.app(shown)["rows"], ["用户说法 => stop"])
        self.assertNotIn("新词", self.h.path.read_text())
        self.assertNotIn("caps", shown)
        self.assertEqual(self.leases[0].checks, 3)
        self.assertEqual(self.leases[0].releases, 1)
        self.assertEqual(shown["status"], "offline_unverified")

    def test_other_scripts_and_local_wakes_use_existing_warning_and_rejection_policy(self):
        view = effective("another.sh", dict(local_channel="公共入口", exit="另退"),
                         {}, "command", self.k4.view_stub)
        self.data["other_views"] = [("another.sh", "another", view)]
        reports, original = [], api.review
        def observe(*args, **kwargs):
            report = original(*args, **kwargs)
            reports.append(report)
            return report
        with patch.object(api, "review", side_effect=observe):
            self.save({"LX06-LOCAL-CHANNEL": "公共入口"})
        # Preserve existing owner policy: cross-script channel duplicates
        # warn about runtime refusal; they do not forbid saving configuration.
        self.assertIn("cross_script_duplicate", [i["kind"] for i in reports[0]["issues"]])
        before = self.h.path.read_bytes()
        self.data.update(other_views=[], local_wakes=["用户说法"])
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean(before)

    def test_caps_snapshot_consumes_pinned_b_validator_inside_lease(self):
        self.h.write_script(native_tests.generator_tests.generator.render_qishui())
        self.session.load()
        self.data.update(modes={"qishui": "command"}, caps=self.caps, source="snapshot")
        for row in ("说法 => unknown", "说法 => control op=loop mode=7"):
            with self.subTest(row=row), self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                self.save({"LX06-QISHUI-CTL": row})
            self.assert_clean()
        self.save({"LX06-QISHUI-CTL": "说法 => play query=曲目"})
        self.assertEqual(self.leases[-1].releases, 1)

    def test_snapshot_is_private_copy_and_changed_revision_refuses(self):
        original = api.review
        def change(views, wakes, *args, **kwargs):
            self.data["local_wakes"].append("用户说法")
            self.leases[-1].live = False
            self.assertEqual(wakes, [])
            return original(views, wakes, *args, **kwargs)
        with patch.object(api, "review", side_effect=change), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
            self.save()
        self.assert_clean()

    def test_dependency_revision_final_gate_after_audit_and_temp_fsync(self):
        self.h.save({"LX06-DEMO-CTL": "旧值 => stop"})
        before = self.h.path.read_bytes()
        def acquire():
            lease = self.acquire()
            lease.on_check = lambda: lease.checks < 3
            return lease
        with self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
            self.save(acquire=acquire)
        self.assertEqual(self.leases[-1].checks, 3)
        self.assert_clean(before)

    def test_dependency_guard_runs_for_noop_and_restore(self):
        self.h.save({"LX06-DEMO-CTL": "用户说法 => stop"})
        before = self.h.path.read_bytes()
        for request in (self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                        self.request(keys=["LX06-DEMO-CTL"])):
            def acquire():
                lease = self.acquire()
                lease.on_check = lambda: lease.checks < 3
                return lease
            with self.subTest(request=request), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                self.save(acquire=acquire, request=request)
            self.assert_clean(before)

    def test_owner_lease_false_truthy_and_exception_fail_closed_and_release_once(self):
        for result in (False, 1, None, RuntimeError("fixture private detail")):
            def acquire():
                lease = self.acquire()
                def check():
                    if isinstance(result, Exception): raise result
                    return result
                lease.on_check = check
                return lease
            with self.subTest(result=result), self.assertRaises(Invalid) as cm:
                self.save(acquire=acquire)
            self.assertNotIn("private detail", str(cm.exception))
            self.assert_clean()

    def test_acquire_failure_bad_shape_and_duplicate_target_fail_without_private_error(self):
        def fail(): raise RuntimeError("fixture private detail")
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save(acquire=fail)
        for data in ({}, dict(self.data, source="online"),
                     dict(self.data, other_views=[(self.h.script.name, "demo", {})])):
            self.data = data
            with self.subTest(data=data), self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                self.save()
            self.assert_clean()

    def test_precancelled_and_expired_never_acquire_or_audit(self):
        for control, error in ((api.OperationControl(cancelled=lambda: True), "operation_cancelled"),
                               (api.OperationControl(deadline=10, now=lambda: 10), "operation_deadline")):
            with self.subTest(error=error), self.assertRaisesRegex(Invalid, error):
                self.save(control=control)
            self.assertFalse(self.leases)
            self.assert_clean()

    def test_cancellation_during_acquire_and_review_releases_and_preserves_record(self):
        self.h.save({"LX06-DEMO-CTL": "旧值 => stop"})
        before = self.h.path.read_bytes()
        for stage in ("acquire", "review"):
            stopped = [False]
            control = api.OperationControl(cancelled=lambda: stopped[0])
            def acquire():
                lease = self.acquire()
                if stage == "acquire": stopped[0] = True
                return lease
            original = api.review
            def cancel(*args, **kwargs):
                report = original(*args, **kwargs)
                stopped[0] = True
                return report
            with patch.object(api, "review", side_effect=cancel), self.subTest(stage=stage), self.assertRaisesRegex(Invalid, "operation_cancelled"):
                self.save(acquire=acquire, control=control)
            self.assert_clean(before)

    def test_cancellation_at_final_gate_refuses_without_automatic_retry(self):
        control = api.OperationControl(cancelled=lambda: bool(self.leases and self.leases[-1].checks >= 3))
        with self.assertRaisesRegex(Invalid, "operation_cancelled"):
            self.save(control=control)
        self.assertEqual(len(self.leases), 1)
        self.assertEqual(self.leases[-1].checks, 3)
        self.assert_clean()
        self.save()  # explicit NEW request with a NEW owner lease
        self.assertEqual(len(self.leases), 2)

    def test_deadline_during_slow_review_discards_its_success(self):
        clock = [9]
        original = api.review
        def slow(*args, **kwargs):
            result = original(*args, **kwargs)
            clock[0] = 10
            return result
        with patch.object(api, "review", side_effect=slow), self.assertRaisesRegex(Invalid, "operation_deadline"):
            self.save(control=api.OperationControl(deadline=10, now=lambda: clock[0]))
        self.assert_clean()

    def test_postcommit_cancel_does_not_turn_commit_into_refusal(self):
        stopped = [False]
        def acquire():
            lease = self.acquire()
            lease.on_release = lambda: stopped.__setitem__(0, True)
            return lease
        shown = self.save(acquire=acquire, control=api.OperationControl(cancelled=lambda: stopped[0]))
        self.assertTrue(stopped[0])
        self.assertEqual(self.h.app(shown)["rows"], ["用户说法 => stop"])
        self.assertIn("用户说法", self.h.path.read_text())

    def test_cleanup_failure_after_commit_is_explicit_and_blocks_reuse(self):
        def acquire():
            lease = self.acquire()
            def fail(): raise RuntimeError("fixture private detail")
            lease.on_release = fail
            return lease
        with self.assertRaisesRegex(Invalid, "owner_committed_cleanup_failed"):
            self.save(acquire=acquire)
        self.assertTrue(self.h.path.exists())
        self.assertTrue(self.reviewed.cleanup_failed)
        with self.assertRaisesRegex(Invalid, "review_session_unavailable"):
            self.save()
        self.assertEqual(len(self.leases), 1)

    def test_cleanup_failure_after_refusal_preserves_original_error_and_blocks_reuse(self):
        def acquire():
            lease = self.acquire()
            lease.live = False
            def fail(): raise RuntimeError("fixture private detail")
            lease.on_release = fail
            return lease
        with self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
            self.save(acquire=acquire)
        self.assertTrue(self.reviewed.cleanup_failed)
        self.assert_clean()
        with self.assertRaisesRegex(Invalid, "review_session_unavailable"):
            self.save()

    def test_deadline_expiring_in_final_owner_check_is_observed_before_rename(self):
        clock = [9]
        def acquire():
            lease = self.acquire()
            def check():
                if lease.checks == 3: clock[0] = 10
                return True
            lease.on_check = check
            return lease
        with self.assertRaisesRegex(Invalid, "operation_deadline"):
            self.save(acquire=acquire, control=api.OperationControl(deadline=10, now=lambda: clock[0]))
        self.assertEqual(self.leases[0].checks, 3)
        self.assert_clean()

    def test_interrupt_in_foreign_callback_refuses_without_undefined_c_return(self):
        def interrupt(*_): raise KeyboardInterrupt("fixture private detail")
        for stage in ("audit", "gate"):
            with self.subTest(stage=stage), self.assertRaisesRegex(Invalid, "owner_.*refused"):
                self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                                   interrupt if stage == "audit" else lambda _: True,
                                   gate=interrupt if stage == "gate" else None)
            self.assert_clean()

    def test_wrapper_target_cannot_differ_from_loaded_native_target(self):
        for target in ("different.sh", "另一脚本.sh", None):
            with self.subTest(target=target), self.assertRaisesRegex(Invalid, "review_target"):
                api.ReviewedTransaction(self.session, target, self.k4, self.owner)

    def test_falsey_callable_gate_is_still_enforced(self):
        class Refuse:
            def __bool__(self): return False
            def __call__(self): return False
        with self.assertRaisesRegex(Invalid, "owner_gate_refused"):
            self.session.write(self.request({"LX06-DEMO-CTL": "用户说法 => stop"}),
                               lambda _: True, gate=Refuse())
        self.assert_clean()

    def test_reentrant_session_close_load_write_and_review_refuse_without_freeing_revision(self):
        original = api.review
        def reentrant(*args, **kwargs):
            for action in (self.session.close, self.session.load,
                           lambda: self.session.write(self.request({}), lambda _: True),
                           lambda: self.save()):
                with self.assertRaisesRegex(Invalid, "unavailable"):
                    action()
            return original(*args, **kwargs)
        with patch.object(api, "review", side_effect=reentrant):
            self.save()
        self.assertEqual(self.leases[-1].releases, 1)
        self.session.load()

    def test_invalid_controls_and_owner_exceptions_never_leak_details(self):
        for args in (dict(deadline=True), dict(deadline=float("nan")), dict(deadline=float("inf")),
                     dict(cancelled=True), dict(now=1)):
            with self.subTest(args=args), self.assertRaisesRegex(Invalid, "operation_control"):
                api.OperationControl(**args)
        for control in (api.OperationControl(cancelled=lambda: 1),
                        api.OperationControl(deadline=1, now=lambda: float("nan")),
                        api.OperationControl(cancelled=lambda: (_ for _ in ()).throw(RuntimeError("private detail")))):
            with self.subTest(control=control), self.assertRaises(Invalid) as cm:
                self.save(control=control)
            self.assertNotIn("private detail", str(cm.exception))
            self.assert_clean()

    def test_native_final_gate_after_fsync_and_uncertain_commit_sanitized(self):
        runner = self.h.work / "review-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(helper_tests.DRAFT / "test-ctl-owner.c"),
                        "-Wl,--wrap=fsync,--wrap=renameat", "-o", str(runner)], check=True, capture_output=True)
        import os
        for mode in range(5, 9):
            self.h.write_script()
            result = subprocess.run([str(runner), str(self.h.work), self.h.script.name, str(mode)],
                                    capture_output=True, text=True,
                                    env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                             UBSAN_OPTIONS="halt_on_error=1"))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout + result.stderr, "")
            if mode in (6, 8):
                self.assertTrue(self.h.path.exists())
                self.h.path.unlink()
            self.assert_clean()


if __name__ == "__main__":
    unittest.main()
