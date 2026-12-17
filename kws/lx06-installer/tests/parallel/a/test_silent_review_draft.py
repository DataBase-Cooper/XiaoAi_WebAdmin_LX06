"""T21/T24 silent session-owner facts through the real locked native path.

Synthetic host fixtures only. No silent caps policy, runtime authorization,
audio service, second parser, or production registration is introduced.
"""
from copy import deepcopy
import ctypes as C
from unittest.mock import patch
import unittest

import test_catalog_review_draft as catalog_tests
import test_ctl_owner_draft as native_tests
import declaration_review_draft as declarations
import review_transaction_draft as review_api
from owner_transaction_draft import candidate_views
from settings_draft import Invalid, effective, parse_header
from test_ctl_config_draft import Config


class SilentReview(unittest.TestCase):
    setUpClass = classmethod(native_tests.CtlOwner.setUpClass.__func__)
    request = staticmethod(native_tests.CtlOwner.request)
    acquire_external = catalog_tests.CatalogReview.acquire_external
    assert_locked = catalog_tests.CatalogReview.assert_locked
    assert_clean = catalog_tests.CatalogReview.assert_clean
    peer = catalog_tests.CatalogReview.peer

    def setUp(self):
        catalog_tests.CatalogReview.setUp(self)
        self.reports = []
        self.load()
        self.reviewed.declarations = self.audit_declarations

    def load(self, header="# LX06-PHONE-APPS: demo\n", modes=None):
        self.h.write_script(header)
        self.public = self.session.load()
        self.data["modes_by_script"][self.h.script.name] = modes or {"demo": "silent"}

    def audit_declarations(self, candidate, snapshot):
        self.reports.append(declarations.audit_native_declarations(
            self.session.lib, candidate, snapshot["modes"], snapshot["caps"], self.k3,
            source=snapshot["source"], resolve_steps=lambda app, raw: [{"op": "state", "params": {}}]))
        return True

    def save(self, values=None, *, keys=None, control=None):
        request = self.request(values if values is not None else {"LX06-LOCAL-CHANNEL": "静默入口"}, keys)
        return self.reviewed.write(request, self.provider, control=control)

    def test_effective_silent_preserves_controls_and_independent_timing(self):
        defaults = dict(ctl_rows=["查询 => state"], channel_start_ms=15000,
                        channel_max_ms=15000, ctl_legacy_ms=12000)
        before = deepcopy(defaults)
        value = effective("silent.sh", defaults, {}, "silent", self.k4.view_stub)
        self.assertEqual(value["control"], dict(rows=["查询 => state"], start_ms=5000,
                                               max_ms=12000, timeout="resume", bargein="", exit="", hangup=""))
        self.assertEqual(defaults, before)
        for mode in ("voice", "command", "unknown", None, True):
            with self.subTest(mode=mode), self.assertRaises(Invalid):
                effective("silent.sh", defaults, {}, mode, self.k4.view_stub)

    def test_explicit_exit_aliases_match_native_policy_for_all_owner_kinds(self):
        for mode in ("silent", "voice", "command"):
            for key in ("exit", "hangup"):
                for value in ("", " \t", "|", "退出|", "|退出", "退出| \t|结束"):
                    defaults = dict(exit="退出", hangup="挂断")
                    overrides = {key: value}
                    before = deepcopy((defaults, overrides))
                    with self.subTest(mode=mode, key=key, value=value), self.assertRaisesRegex(Invalid, "required_exit"):
                        effective("fixture.sh", defaults, overrides, mode, self.k4.view_stub)
                    self.assertEqual((defaults, overrides), before)
            value = effective("fixture.sh", dict(exit="", hangup=""),
                              dict(exit="退出 | 结束", hangup="挂断"), mode, self.k4.view_stub)
            self.assertEqual(value["control"]["exit"], "退出 | 结束")

    def test_native_projection_preserves_absence_without_inventing_exits(self):
        original = deepcopy(self.public)
        views = candidate_views(self.public, self.h.script.name, self.k4, {"demo": "silent"})
        self.assertEqual(views[0][2]["control"]["exit"], "")
        self.assertEqual(views[0][2]["control"]["hangup"], "")
        self.assertEqual(self.public, original)
        for modes in ({}, {"demo": "voice"}, {"demo": "command"}, {"demo": "guess"}):
            with self.subTest(modes=modes), self.assertRaises(Invalid):
                candidate_views(self.public, self.h.script.name, self.k4, modes)

    def test_exit_presence_and_aliases_agree_with_actual_native_view(self):
        parse = self.session.lib.cfg_parse
        parse.argtypes = [C.c_char_p, C.c_size_t, C.POINTER(Config)]
        cases = ("", "# LX06-EXIT-DEMO: 退出\n", "# LX06-HANGUP-DEMO: 挂断\n",
                 "# LX06-EXIT-DEMO: 退出\n# LX06-HANGUP-DEMO: 挂断\n",
                 "# LX06-EXIT-DEMO: \n", "# LX06-HANGUP-DEMO: \t \n",
                 "# LX06-EXIT-DEMO: 退出|\n", "# LX06-HANGUP-DEMO: |挂断\n",
                 "# LX06-EXIT-DEMO: 退出 | 结束\n# LX06-HANGUP-DEMO: 挂断 | 拜拜\n")
        for mode in ("silent", "command", "voice"):
            for extra in cases:
                with self.subTest(mode=mode, extra=extra):
                    header = "# LX06-PHONE-APPS: demo\n" + extra
                    raw = header.encode()
                    config = Config()
                    self.assertEqual(parse(raw, len(raw), C.byref(config)), 0)
                    try:
                        declarations.native_declaration(self.session.lib, config, "demo", mode)
                        native_ok = True
                    except Invalid:
                        native_ok = False
                    try:
                        effective("fixture.sh", parse_header(header, "demo"), {}, mode, self.k4.view_stub)
                        projected_ok = True
                    except Invalid:
                        projected_ok = False
                    self.assertEqual(projected_ok, native_ok)

    def test_silent_save_without_ctl_keeps_no_window_and_no_fabricated_exit(self):
        value = self.save()
        app = self.h.app(value)
        self.assertEqual((app["rows"], app["exit"], app["hangup"]), ([], "", ""))
        self.assertEqual(self.reports[0][0]["status"], "unverified")
        self.assertFalse(self.reports[0][0]["runtime_authorized"])
        self.assertNotIn("silent", self.h.path.read_text())
        self.assertNotIn("EXIT", self.h.path.read_text())
        self.assert_clean(self.h.path.read_bytes())

    def test_silent_save_clear_restore_and_reupload_preserve_user_values(self):
        header = "# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: 默认查询 => state\n"
        self.load(header)
        value = self.save({"LX06-DEMO-CTL": "用户查询 => state  "})
        self.assertEqual(self.h.app(value)["rows"], ["用户查询 => state  "])
        self.load(header.replace("默认查询", "重传默认"))
        self.assertEqual(self.h.app(self.public)["rows"], ["用户查询 => state  "])
        value = self.save({"LX06-DEMO-CTL": ""})
        self.assertEqual(self.h.app(value)["rows"], [])
        value = self.save(keys=["LX06-DEMO-CTL"])
        self.assertEqual(self.h.app(value)["rows"], ["重传默认 => state"])
        self.assertEqual(self.h.app(value)["exit"], "")
        self.assertNotIn("lx06_ctl_v1", self.h.path.read_text())
        self.assert_clean(self.h.path.read_bytes())

    def test_noop_reaudits_owner_mode_and_rejects_new_exit_requirement(self):
        self.save()
        before = self.h.path.read_bytes()
        self.data["modes_by_script"][self.h.script.name]["demo"] = "command"
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean(before)
        self.data["modes_by_script"][self.h.script.name]["demo"] = "silent"
        self.save()
        self.assert_clean(before)

    def test_mixed_apps_use_each_owner_kind_and_native_declaration_order(self):
        self.load("# LX06-PHONE-APPS: demo,other,third\n# LX06-HANGUP-OTHER: 挂断\n"
                  "# LX06-EXIT-THIRD: 退出第三\n",
                  dict(demo="silent", other="voice", third="command"))
        value = self.save()
        self.assertEqual([a["app"] for a in value["apps"]], ["demo", "other", "third"])
        self.assertEqual([a["app"] for a in self.reports[0]], ["demo", "other", "third"])
        before = self.h.path.read_bytes()
        del self.data["modes_by_script"][self.h.script.name]["other"]
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assert_clean(before)

    def test_silent_peer_is_audited_for_ctl_and_channel_wake_conflicts(self):
        self.peer("# LX06-PHONE-APPS: peer\n# LX06-PEER-CTL: 对端查询 => state\n"
                  "# LX06-LOCAL-CHANNEL: 对端入口\n")
        self.data["modes_by_script"]["peer.sh"] = {"peer": "silent"}
        self.save()
        before = self.h.path.read_bytes()
        for wake in ("对端查询", "对端入口"):
            self.data["local_wakes"] = [wake]
            with self.subTest(wake=wake), self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
            self.assert_clean(before)

    def test_silent_controls_still_run_existing_matcher_conflict_rules(self):
        for values in ({"LX06-DEMO-CTL": "小爱同学 => state"},
                       {"LX06-DEMO-CTL": "同句 => state", "LX06-DEMO-BARGEIN": "同句"},
                       {"LX06-DEMO-CTL": "退出 => state", "LX06-EXIT-DEMO": "退出"}):
            with self.subTest(values=values), self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                self.save(values)
            self.assert_clean()

    def test_snapshot_silent_uses_pinned_k3_and_never_authorizes_runtime(self):
        self.load("# LX06-PHONE-APPS: qishui\n# LX06-QISHUI-CTL: 查询 => state\n",
                  {"qishui": "silent"})
        self.data.update(caps=deepcopy(self.caps), source="snapshot")
        value = self.save()
        self.assertEqual(self.reports[0][0]["operations"][0]["op"], "state")
        self.assertEqual(self.reports[0][0]["status"], "snapshot-unverified-online")
        self.assertFalse(self.reports[0][0]["runtime_authorized"])
        self.assertEqual(self.h.app(value, "qishui")["exit"], "")
        before = self.h.path.read_bytes()
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save({"LX06-QISHUI-CTL": "查询 => absent"})
        self.assert_clean(before)

    def test_silent_audio_capabilities_still_belong_to_pinned_k3(self):
        header = ("# LX06-PHONE-APPS: qishui\n# LX06-QISHUI-AUDIO: "
                  "mic=open,speaker=open,ring=close\n")
        self.load(header, {"qishui": "silent"})
        self.data.update(caps=deepcopy(self.caps), source="snapshot")
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assert_clean()
        self.load(header.replace("mic=open", "mic=close"), {"qishui": "silent"})
        self.save()
        self.assertFalse(self.reports[-1][0]["runtime_authorized"])
        self.assert_clean(self.h.path.read_bytes())

    def test_explicit_blank_silent_exit_is_refused_by_real_native_before_audit(self):
        for key in ("LX06-EXIT-DEMO", "LX06-HANGUP-DEMO"):
            for value in ("", "退出|"):
                with self.subTest(key=key, value=value), self.assertRaises(Invalid):
                    self.save({key: value})
                self.assert_clean()
        self.assertEqual(self.external, [])

    def test_silent_owner_change_after_audit_and_cancellation_keep_original_record(self):
        self.save()
        before = self.h.path.read_bytes()
        original = review_api.review
        def cancel_after_audit(*args, **kwargs):
            report = original(*args, **kwargs)
            stopped[0] = True
            return report
        stopped = [False]
        with patch.object(review_api, "review", side_effect=cancel_after_audit):
            with self.assertRaisesRegex(Invalid, "operation_cancelled"):
                self.save({"LX06-DEMO-CTL": "用户查询 => state"},
                          control=review_api.OperationControl(cancelled=lambda: stopped[0]))
        self.assert_clean(before)
        def invalidate(candidate, snapshot):
            self.external[-1].live = False
            return True
        self.reviewed.declarations = invalidate
        with self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
            self.save({"LX06-DEMO-CTL": "用户查询 => state"})
        self.assert_clean(before)


if __name__ == "__main__":
    unittest.main()
