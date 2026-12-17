"""T24 locked native candidate audit; private synthetic host data only."""
import ctypes as C
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_ctl_helper_draft as helper_tests
import test_generator_preflight_draft as matcher_tests
import test_settings_generator_draft as generator_tests

ROOT, DRAFT = helper_tests.ROOT, helper_tests.DRAFT
sys.path.insert(0, str(ROOT / "kws/lx06-installer/scripts/bridge-generator"))
import owner_transaction_draft as owner_api
import form_codec_draft as form
from settings_draft import Invalid


class CtlOwner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper_tests.CtlHelper.setUpClass()
        cls.addClassCleanup(helper_tests.CtlHelper.tearDownClass)
        matcher_tests.GeneratorPreflight.setUpClass()
        cls.addClassCleanup(matcher_tests.GeneratorPreflight.doClassCleanups)
        generator_tests.K3Consumption.setUpClass()
        cls.addClassCleanup(generator_tests.K3Consumption.doClassCleanups)
        cls.hcls = helper_tests.CtlHelper
        cls.owner, cls.k4 = matcher_tests.GeneratorPreflight.owner, matcher_tests.GeneratorPreflight.k4
        cls.k3, cls.caps = generator_tests.K3Consumption.k3, generator_tests.K3Consumption.caps
        cls.wrapper = cls.hcls.work / "owner-wrapper.c"
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
                               '#undef main\n#include "ctl-owner.inc"\n')
        cls.library = cls.hcls.work / "owner.so"
        cls.sources = [str(cls.wrapper), *cls.hcls.sources[1:]]
        cmd = [*cls.hcls.flags, "-fPIC", "-shared", *cls.sources, "-o", str(cls.library)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)

    def setUp(self):
        self.h = self.hcls("test_show_missing_store_has_no_write_or_defaults_persisted")
        self.h._testMethodName = self._testMethodName
        self.h.setUp()
        self.session = owner_api.NativeTransaction(self.library, self.h.work, self.h.script.name)
        self.addCleanup(self.session.close)
        self.public = self.session.load()
        self.candidates = []

    @staticmethod
    def request(values=None, keys=None):
        return dict(action="ctl-restore" if keys is not None else "ctl-save",
                    body=dict(version=1, **(dict(keys=keys) if keys is not None else dict(values=values))))

    def audit(self, public):
        self.candidates.append(public)
        views = owner_api.candidate_views(public, self.h.script.name, self.k4,
                                           {a["app"]: "command" for a in public["apps"]})
        return form.review(views, [], self.owner)["saveable"]

    def write(self, values, audit=None):
        return self.session.write(self.request(values), audit or self.audit)

    def test_locked_candidate_rechecks_latest_settings_and_preserves_other_fields(self):
        self.h.invoke("save", dict(action="save", values=dict(model="user", opaque="fixture_opaque")))
        # A stale UI reviewed only the old defaults; the actual transaction
        # must include a different client's later control mapping.
        self.h.save({"LX06-OTHER-CTL": "新说法 => run"})
        before = self.h.path.read_bytes()
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.write({"LX06-DEMO-CTL": "新说法 => stop"})
        self.assertEqual(self.h.path.read_bytes(), before)
        self.assertEqual(self.h.app(self.candidates[-1], "other")["rows"], ["新说法 => run"])
        shown = self.write({"LX06-DEMO-CTL": "用户说法 => stop"})
        self.assertEqual(self.h.app(shown)["rows"], ["用户说法 => stop"])
        self.assertEqual(self.h.stored()["model"], "user")
        self.assertEqual(self.h.stored()["opaque"], "fixture_opaque")
        self.assertNotIn("fixture_opaque", json.dumps(self.candidates))

    def test_audit_holds_original_lock_against_save_forget_and_upload_owner(self):
        self.h.save({"LX06-OTHER-CTL": "保留 => run"})
        before = self.h.path.read_bytes()
        def check(candidate):
            self.h.save({"LX06-DEMO-CTL": "竞争 => stop"}, rc=2)
            result = subprocess.run([str(self.h.binary), "forget", str(self.h.script)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            with (self.h.store / ".lock").open("rb") as competing_upload:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(competing_upload, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.h.path.read_bytes(), before)
            return self.audit(candidate)
        self.write({"LX06-DEMO-CTL": "用户说法 => stop"}, check)
        # Lock is released: the next legitimate helper transaction can proceed.
        self.h.save({"LX06-OTHER-CTL": "后来 => run"})

    def test_reupload_same_bytes_at_new_inode_requires_reload(self):
        self.h.save({"LX06-DEMO-CTL": "用户 => stop"})
        before = self.h.path.read_bytes()
        temp = self.h.script.with_suffix(".replacement")
        temp.write_bytes(self.h.script.read_bytes()); temp.chmod(0o600)
        temp.replace(self.h.script)
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.write({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertFalse(self.candidates)
        self.assertEqual(self.h.path.read_bytes(), before)
        self.session.load()
        self.write({"LX06-DEMO-CTL-TIMEOUT": "end"})

    def test_body_after_header_budget_and_restored_mtime_is_still_stale(self):
        self.h.script.write_bytes(self.h.script.read_bytes() + b"#" * 9000 + b"A\n")
        self.session.load()
        st = self.h.script.stat()
        with self.h.script.open("r+b") as f:
            f.seek(-2, os.SEEK_END); f.write(b"B")
        os.utime(self.h.script, ns=(st.st_atime_ns, st.st_mtime_ns))
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.write({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertFalse(self.candidates)
        self.assertFalse(self.h.path.exists())

    def test_script_changes_during_audit_refuse_and_cleanup_temp(self):
        self.h.save({"LX06-DEMO-CTL": "旧值 => stop"})
        before = self.h.path.read_bytes()
        def changing(candidate):
            self.h.write_script(helper_tests.HEADER.replace("demo,other", "demo"))
            return self.audit(candidate)
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.write({"LX06-DEMO-CTL": "新说法 => stop"}, changing)
        self.assertEqual(self.h.path.read_bytes(), before)
        self.assertEqual(list(self.h.store.glob("." + self.h.script.name + ".*.new")), [])

    def test_uncooperative_record_change_is_detected_without_overwriting_it(self):
        self.h.save({"LX06-DEMO-CTL": "旧值 => stop"})
        external = b'{"model":"external writer"}'
        def changing(candidate):
            self.h.record(external)
            return self.audit(candidate)
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.write({"LX06-DEMO-CTL": "新说法 => stop"}, changing)
        self.assertEqual(self.h.path.read_bytes(), external)

    def test_noop_still_audits_and_checks_revision(self):
        self.h.save({"LX06-DEMO-CTL": "用户说法 => stop"})
        before = self.h.path.stat()
        self.write({"LX06-DEMO-CTL": "用户说法 => stop"})
        self.assertEqual(self.h.path.stat().st_ino, before.st_ino)
        self.assertEqual(len(self.candidates), 1)
        def changing(candidate):
            self.h.script.chmod(0o640)
            return True
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.write({"LX06-DEMO-CTL": "用户说法 => stop"}, changing)
        self.assertEqual(self.h.path.stat().st_ino, before.st_ino)

    def test_restore_uses_locked_defaults_and_preserves_dormant_overrides(self):
        self.h.save({"LX06-DEMO-CTL": "用户说法 => stop", "LX06-OTHER-CTL": "休眠说法 => run"})
        self.h.write_script(helper_tests.HEADER.replace("demo,other", "demo").replace("默认后行", "新默认"))
        self.session.load()
        shown = self.session.write(self.request(keys=["LX06-DEMO-CTL"]), self.audit)
        self.assertEqual(self.h.app(shown)["rows"][0], "新默认 => stop  ")
        self.assertEqual(json.loads(self.h.stored()[helper_tests.RESERVED]), {"LX06-OTHER-CTL": "休眠说法 => run"})

    def test_restore_conflict_is_refused_inside_transaction(self):
        self.h.save({"LX06-DEMO-CTL": "用户说法 => stop", "LX06-OTHER-CTL": "默认后行 => run"})
        before = self.h.path.read_bytes()
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.session.write(self.request(keys=["LX06-DEMO-CTL"]), self.audit)
        self.assertEqual(self.h.path.read_bytes(), before)

    def test_malformed_and_stale_ui_authorization_never_reach_audit(self):
        for request in (dict(action="ctl-save", body=dict(version=1, values={}), saveable=True),
                        dict(action="save", body={}), self.request({"LX06-PHONE-TOKEN": "fixture_opaque"}),
                        self.request({"LX06-DEMO-CTL": "bad row"}), self.request({"LX06-UNKNOWN-CTL": "合成 => go"}),
                        self.request(keys=[])):
            with self.subTest(request=request), self.assertRaises(Invalid):
                self.session.write(request, self.audit)
        self.assertFalse(self.candidates)
        self.assertFalse(self.h.path.exists())

    def test_audit_missing_false_exception_and_truthy_nonbool_fail_closed(self):
        for callback in (None, lambda _: False, lambda _: 1, lambda _: dict(saveable=True),
                         lambda _: (_ for _ in ()).throw(RuntimeError("fixture private detail"))):
            with self.subTest(callback=callback), self.assertRaises(Invalid) as cm:
                self.session.write(self.request({"LX06-DEMO-CTL": "合成说法 => go"}), callback)
            self.assertNotIn("private detail", str(cm.exception))
        self.assertFalse(self.h.path.exists())

    def test_busy_lock_load_failure_and_retry_keep_revision_and_user_values(self):
        self.h.save({"LX06-DEMO-CTL": "用户说法 => stop"})
        before = self.h.path.read_bytes()
        with (self.h.store / ".lock").open("rb") as held:
            fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(Invalid, "owner_write_refused"):
                self.write({"LX06-DEMO-CTL-TIMEOUT": "end"})
            with self.assertRaisesRegex(Invalid, "owner_load_refused"):
                self.session.load()
        self.assertEqual(self.h.path.read_bytes(), before)
        self.write({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["rows"], ["用户说法 => stop"])

    def test_caps_validation_uses_same_b_owner_on_actual_locked_candidate(self):
        # This tests the locked K3 consumer, not the historical rev9 emitter.
        # Use an explicit bounded fixture; complete rev12 generation/authority
        # remains covered by its own tests, without changing the old pin.
        self.h.write_script("# LX06-PHONE-APPS: qishui\n"
            "# LX06-QISHUI-CTL: 暂停 => control op=pause\n"
            "# LX06-EXIT-QISHUI: 退出\nexit 2\n")
        self.session.load()
        def caps_audit(candidate):
            views = owner_api.candidate_views(candidate, self.h.script.name, self.k4, {"qishui": "command"})
            return form.review(views, [], self.owner, caps=self.caps, k3=self.k3, source="snapshot")["saveable"]
        for row in ("一句 => unknown", "一句 => control op=loop mode=7", "一句 => play search_only=yes"):
            with self.subTest(row=row), self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                self.write({"LX06-QISHUI-CTL": row}, caps_audit)
            self.assertFalse(self.h.path.exists())
        shown = self.write({"LX06-QISHUI-CTL": "播放 => play query=曲目 search_only=false"}, caps_audit)
        self.assertEqual(shown["status"], "offline_unverified")
        self.assertNotIn("token", json.dumps(shown))

    def test_untrusted_script_nodes_and_name_mismatch_are_refused(self):
        other = self.h.work / ("other-" + self.h.script.name)
        other.write_bytes(self.h.script.read_bytes()); other.chmod(0o600)
        original = self.h.script.read_bytes()
        for kind in ("symlink", "hardlink", "fifo", "writable", "missing"):
            self.h.script.unlink()
            if kind == "symlink": self.h.script.symlink_to(other)
            elif kind == "hardlink": os.link(other, self.h.script)
            elif kind == "fifo": os.mkfifo(self.h.script, 0o600)
            elif kind == "writable": self.h.script.write_bytes(original); self.h.script.chmod(0o666)
            with self.subTest(kind=kind), self.assertRaises(Invalid):
                self.write({"LX06-DEMO-CTL-TIMEOUT": "end"})
            if not self.h.script.exists(): self.h.script.write_bytes(original)
        self.assertFalse(self.candidates)
        self.assertFalse(self.h.path.exists())

    def test_session_mode_is_supplied_by_owner_without_guessing(self):
        with self.assertRaisesRegex(Invalid, "session_owner_missing"):
            owner_api.candidate_views(self.public, self.h.script.name, self.k4, {})
        with self.assertRaisesRegex(Invalid, "required_exit"):
            owner_api.candidate_views(self.public, self.h.script.name, self.k4, {"demo": "voice", "other": "voice"})

    def test_node_controller_uses_locked_owner_save_reupload_restore(self):
        import test_ctl_form_draft as form_tests
        self.transaction_library = self.library
        form_tests.CtlForm.test_node_controller_real_codec_helper_save_reupload_restore(self)

    def test_lock_inode_replaced_during_audit_refuses_commit(self):
        self.h.save({"LX06-DEMO-CTL": "旧值 => stop"})
        before = self.h.path.read_bytes()
        def changing(candidate):
            lock = self.h.store / ".lock"
            lock.unlink(); lock.touch(mode=0o600)
            return self.audit(candidate)
        with self.assertRaisesRegex(Invalid, "owner_write_refused"):
            self.write({"LX06-DEMO-CTL": "新说法 => stop"}, changing)
        self.assertEqual(self.h.path.read_bytes(), before)

    def test_native_sanitizers_faults_final_guard_and_macro_refusal(self):
        runner = self.h.work / "owner-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(DRAFT / "test-ctl-owner.c"),
                        "-Wl,--wrap=fsync,--wrap=renameat", "-o", str(runner)], check=True, capture_output=True)
        for mode in range(5):
            self.h.write_script()
            if self.h.path.exists(): self.h.path.unlink()
            result = subprocess.run([str(runner), str(self.h.work), self.h.script.name, str(mode)],
                                    capture_output=True, text=True,
                                    env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                             UBSAN_OPTIONS="halt_on_error=1"))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout + result.stderr, "")
            self.assertEqual(self.h.path.exists(), mode in (0, 3))
            self.assertEqual(list(self.h.store.glob("." + self.h.script.name + ".*.new")), [])
        bad = subprocess.run([*[f for f in self.h.flags if not f.startswith("-DLX06_SETTINGS_DRAFT_FIXTURE")],
                              "-c", str(self.wrapper), "-o", str(self.h.work / "owner-bad.o")], capture_output=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn(b"fixture-only", bad.stderr)


if __name__ == "__main__":
    unittest.main()
