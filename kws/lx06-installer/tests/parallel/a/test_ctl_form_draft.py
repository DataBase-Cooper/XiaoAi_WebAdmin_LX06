"""T24 codec/owner consumption and real helper/controller test, private TMP only."""
from copy import deepcopy
import importlib.util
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

ROOT = Path(__file__).resolve().parents[5]
GEN = ROOT / "kws/lx06-installer/scripts/bridge-generator"
sys.path.insert(0, str(GEN))
import form_codec_draft as form
import settings_draft as settings
import preflight_draft as analysis
import owner_transaction_draft as owner_api


class FixtureHost:
    """Test IPC adapter, NOT a production web endpoint or another store.

    Only synthetic scripts/records created by the tests are accepted. K4
    computes candidate views, existing owners audit them, native helper is
    the only writer. The optional new transaction audits inside the native
    lock; the original adapter remains a lock-external UI simulation.
    """
    def __init__(self, helper, script, store, owner, k4, caps=None, k3=None, transaction=None):
        self.helper, self.script, self.store = str(helper), Path(script), Path(store)
        self.owner, self.k4, self.caps, self.k3 = owner, k4, caps, k3
        self.source = "snapshot" if caps else "none"
        self.transaction = transaction

    def invoke(self, cmd, body=None):
        child = subprocess.run([self.helper, cmd, str(self.script)], capture_output=True,
                               input=json.dumps(body, ensure_ascii=False).encode() if body else b"")
        if child.returncode:
            raise settings.Invalid("helper_refused")
        return json.loads(child.stdout)

    def prepare(self):
        public = self.transaction.load() if self.transaction else self.invoke("ctl-show")
        return form.prepare(public, self.caps, source=self.source,
                            captured_at="2026-11-11T05:20:00Z" if self.caps else None, k3=self.k3)

    def views(self, request):
        current = self.invoke("ctl-show")
        path = self.store / (self.script.name + ".json")
        record = json.loads(path.read_text()) if path.exists() else {}
        overlay = json.loads(record.get(helper_tests.RESERVED, "{}"))
        action, body = request["action"], request["body"]
        if action == "ctl-save":
            overlay.update(body["values"])
        elif action == "ctl-restore":
            for key in body["keys"]:
                overlay.pop(key, None)
        else:
            raise settings.Invalid("action")
        # Test inputs only: no full script or private records enter a real UI.
        header = "\n".join(self.script.read_text().splitlines()[1:])
        text = "\n".join("# " + key + ": " + line
                         for key, value in overlay.items() for line in (value.split("\n") or [""]))
        views = []
        for app in current["apps"]:
            name = app["app"]
            defaults = settings.parse_header(header, name)
            user = settings.parse_header(text, name)
            if "LX06-" + name.upper() + "-CTL" not in overlay:
                user.pop("ctl_rows")
            views.append((self.script.name, name,
                          settings.effective(self.script.name, defaults, user, "command", self.k4.view_stub)))
        return views

    def review(self, request):
        return form.review(self.views(request), [], self.owner, caps=self.caps, k3=self.k3, source=self.source)

    def call(self, kind, payload=None):
        if kind == "load":
            return self.prepare()
        if kind == "encode":
            return form.encode_row(payload)
        if kind == "review":
            return self.review(payload)
        if kind == "write":
            if self.transaction:
                def audit(candidate):
                    views = owner_api.candidate_views(candidate, self.script.name, self.k4,
                                                       {a["app"]: "command" for a in candidate["apps"]})
                    return form.review(views, [], self.owner, caps=self.caps, k3=self.k3,
                                       source=self.source)["saveable"]
                self.transaction.write(payload, audit, compare_loaded=True)
                return self.prepare()
            # Recheck instead of trusting a stale UI report. The real handler
            # still needs this check inside the settings owner's transaction.
            if not self.review(payload)["saveable"]:
                raise settings.Invalid("conflict")
            self.invoke(payload["action"], payload["body"])
            return self.prepare()
        if kind == "reupload":
            self.script.write_text(self.script.read_text().replace("默认后行", "重传默认"))
            return True
        raise settings.Invalid("fixture_kind")


class CtlForm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper_tests.CtlHelper.setUpClass()
        cls.addClassCleanup(helper_tests.CtlHelper.tearDownClass)
        matcher_tests.GeneratorPreflight.setUpClass()
        cls.addClassCleanup(matcher_tests.GeneratorPreflight.doClassCleanups)
        generator_tests.K3Consumption.setUpClass()
        cls.addClassCleanup(generator_tests.K3Consumption.doClassCleanups)
        cls.k4 = matcher_tests.GeneratorPreflight.k4
        cls.owner = matcher_tests.GeneratorPreflight.owner
        cls.k3 = generator_tests.K3Consumption.k3
        cls.caps = generator_tests.K3Consumption.caps

    def setUp(self):
        self.h = helper_tests.CtlHelper("test_show_missing_store_has_no_write_or_defaults_persisted")
        self.h._testMethodName = self._testMethodName
        self.h.setUp()
        self.host = FixtureHost(self.h.binary, self.h.script, self.h.store, self.owner, self.k4)

    def test_codec_uses_existing_parser_and_preserves_variable_text_order(self):
        raw = "去{query}|导航到{query} => go dest={query}  "
        row = form.decode_row(raw)
        self.assertEqual(row["raw"], raw)
        self.assertEqual(row["params"], [{"key": "dest", "value": "{query}"}])
        self.assertEqual(form.encode_row(row), raw.rstrip())
        self.assertEqual(form.decode_row(form.encode_row(row))["phrases"], row["phrases"])

    def test_codec_rejects_unrepresentable_values_duplicate_keys_and_unbound_vars(self):
        row = dict(phrases=["去{query}"], op="go", params=[dict(key="dest", value="{query}")])
        for patch in (dict(op="flow:pending"), dict(phrases=["去{query}", "去{query}"]),
                      dict(phrases=["去{query}|导航"]), dict(params=[]), dict(op="two ops"),
                      dict(params=[dict(key="dest", value="white space")]),
                      dict(params=[dict(key="dest", value="{query}")]*2),
                      dict(params=[dict(key="dest", value="{other}")]), dict(phrases=[])):
            with self.subTest(patch=patch), self.assertRaises(settings.Invalid):
                form.encode_row(dict(row, **patch))

    def test_public_projection_never_exposes_unknown_helper_or_caps_fields(self):
        view = self.h.invoke("ctl-show")
        view["fixture_opaque"] = "fixture_opaque"
        view["apps"][0]["fixture_opaque"] = "fixture_opaque"
        out = form.prepare(view)
        self.assertNotIn("fixture_opaque", json.dumps(out))
        self.assertEqual(out["caps"], dict(source="none", captured_at=None))
        self.assertFalse(out["runtime_authorized"])
        out["apps"][0]["rows"].clear()
        self.assertEqual(len(view["apps"][0]["rows"]), 2)

    def test_owner_validated_caps_projects_integer_enum_bool_and_session(self):
        # The complete generator emits @@PORT@@, intentionally not a numeric
        # native declaration. Give only this synthetic test a numeric port;
        # templates stay byte-identical and no connection is made.
        self.h.write_script(generator_tests.generator.render_qishui().replace("@@PORT@@", "18765"))
        public = self.h.invoke("ctl-show")
        out = form.prepare(public, self.caps, source="snapshot", captured_at="2026-11-11T05:20:00Z", k3=self.k3)
        ops = {o["name"]: o for o in out["apps"][0]["ops"]}
        self.assertEqual(ops["control"]["params"]["mode"]["values"], [0, 1, 2])
        self.assertEqual(ops["play"]["params"]["search_only"]["type"], "bool")
        self.assertEqual(out["caps"]["source"], "snapshot")
        self.assertFalse(out["runtime_authorized"])
        for kwargs in (dict(source="none", caps=self.caps), dict(source="snapshot", caps=self.caps),
                       dict(source="snapshot", caps=self.caps, k3=self.k3), dict(source="invented")):
            with self.subTest(kwargs=kwargs.keys()), self.assertRaises(settings.Invalid):
                form.prepare(public, **kwargs)

    def test_no_caps_allows_unknown_op_save_but_never_runtime_authorization(self):
        req = dict(action="ctl-save", body=dict(version=1, values={"LX06-DEMO-CTL": "新句 => not_on_a_phone"}))
        report = self.host.review(req)
        self.assertTrue(report["saveable"])
        self.assertEqual(report["caps_status"], "unverified")
        self.assertFalse(report["runtime_authorized"])
        self.assertFalse(self.h.path.exists())
        view = self.host.call("write", req)
        self.assertEqual(view["apps"][0]["rows"], ["新句 => not_on_a_phone"])
        self.assertEqual(view["caps"]["source"], "none")

    def test_review_uses_real_matcher_for_conflicts_and_near_warnings_before_write(self):
        self.h.save({"LX06-DEMO-CTL": "用户后行 => stop"})
        before = self.h.path.read_bytes()
        for key, value in (("LX06-DEMO-CTL", "退出！ => go"), ("LX06-DEMO-BARGEIN", "用户后行"),
                           ("LX06-OTHER-CTL", "用户后行 => go"), ("LX06-LOCAL-CHANNEL", "小爱同学")):
            req = dict(action="ctl-save", body=dict(version=1, values={key: value}))
            self.assertFalse(self.host.review(req)["saveable"])
            with self.assertRaises(settings.Invalid):
                self.host.call("write", req)
            self.assertEqual(self.h.path.read_bytes(), before)
        req = dict(action="ctl-save", body=dict(version=1, values={"LX06-DEMO-CTL": "听{query} => play q={query}\n听{song} => play s={song}"}))
        report = self.host.review(req)
        self.assertIn("template_overlap", [i["kind"] for i in report["issues"]])
        self.assertFalse(report["complete"])
        self.assertNotIn("用户后行", json.dumps(report, ensure_ascii=False))

    def test_caps_operation_and_parameter_rejections_use_b_validator_before_write(self):
        self.h.write_script(generator_tests.generator.render_qishui().replace("@@PORT@@", "18765"))
        self.host.caps, self.host.k3, self.host.source = self.caps, self.k3, "snapshot"
        for row in ("一句 => unknown", "一句 => control op=loop mode=7", "一句 => play search_only=yes"):
            req = dict(action="ctl-save", body=dict(version=1, values={"LX06-QISHUI-CTL": row}))
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.host.call("write", req)
            self.assertFalse(self.h.path.exists())
        req = dict(action="ctl-save", body=dict(version=1, values={"LX06-QISHUI-CTL": "播放 => play query=曲目 search_only=false"}))
        self.assertTrue(self.host.review(req)["saveable"])
        self.host.call("write", req)
        self.assertTrue(self.h.path.exists())

    def test_cross_app_and_exit_pronunciation_warning_uses_original_threshold(self):
        request = dict(action="ctl-save", body=dict(version=1, values={
            "LX06-DEMO-CTL": "小智小智 => go", "LX06-OTHER-BARGEIN": "小明小明"}))
        report = self.host.review(request)
        paired = [i for i in report["issues"] if i["kind"] == "pronunciation_near" and len(i["locations"]) == 2]
        self.assertTrue(paired)
        self.assertTrue(any({loc["app"] for loc in i["locations"]} == {"0", "1"} for i in paired))
        self.assertTrue(report["saveable"])  # warning, never a softened gate
        self.assertAlmostEqual(self.owner.threshold, .6)
        self.assertNotIn("小明小明", json.dumps(report, ensure_ascii=False))

    def test_node_controller_real_codec_helper_save_reupload_restore(self):
        node = shutil.which("node") or shutil.which("node.exe")
        self.assertIsNotNone(node, "Node is required for this host integration")
        config = self.h.work / (self.h.script.stem + "-host.json")
        host_config = dict(helper=str(self.h.binary), script=str(self.h.script), store=str(self.h.store),
                           library=str(matcher_tests.GeneratorPreflight.library))
        if getattr(self, "transaction_library", None):
            host_config["transaction_library"] = str(self.transaction_library)
        config.write_text(json.dumps(host_config))
        driver = Path(__file__).with_name("ctl_form_integration.cjs")
        if node.endswith(".exe"):
            driver_name = subprocess.check_output(["wslpath", "-w", str(driver)], text=True).strip()
            command = [node, driver_name, "wsl.exe", "-d", "Debian", "--", "env", "PYTHONDONTWRITEBYTECODE=1",
                       sys.executable, str(Path(__file__).resolve()), "--fixture-host", str(config)]
        else:
            command = [node, str(driver), sys.executable, str(Path(__file__).resolve()), "--fixture-host", str(config)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=40)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"controller_helper_integration": "passed", "runtime_authorized": False})
        self.assertFalse(self.h.path.exists() and helper_tests.RESERVED in self.h.stored())


def fixture_main(config_file):
    config = json.loads(Path(config_file).read_text())
    spec = importlib.util.spec_from_file_location("form_fixture_k4", ROOT / "docs/plan/parallel-contracts-20261110/K4/settings_stub.py")
    k4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k4)
    transaction = owner_api.NativeTransaction(config["transaction_library"], Path(config["script"]).parent,
                                               Path(config["script"]).name) if "transaction_library" in config else None
    host = FixtureHost(config["helper"], config["script"], config["store"], analysis.NativeOwner(config["library"]), k4,
                      transaction=transaction)
    try:
        for line in sys.stdin:
            try:
                request = json.loads(line)
                response = dict(ok=True, result=host.call(request["kind"], request.get("payload")))
            except Exception:
                response = dict(ok=False, error="fixture_request_refused")
            print(json.dumps(response, ensure_ascii=False), flush=True)
    finally:
        if transaction:
            transaction.close()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--fixture-host":
        fixture_main(sys.argv[2])
    else:
        unittest.main()
