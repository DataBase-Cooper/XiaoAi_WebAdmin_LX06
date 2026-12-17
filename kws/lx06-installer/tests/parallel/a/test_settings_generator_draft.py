"""T21/T23 host-only consumers. No device, private settings, or network input."""
from copy import deepcopy
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
GEN = ROOT / "kws/lx06-installer/scripts/bridge-generator"
EVIDENCE = ROOT / "docs/plan/parallel-evidence/a/settings-draft"
sys.path.insert(0, str(GEN))
import settings_draft as settings
import generate_draft as generator


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class SettingsDraft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.k4 = module("a_k4_policy", ROOT / "docs/plan/parallel-contracts-20261110/K4/settings_stub.py")

    def view(self, header="", overrides=None, mode="command", app="demo"):
        defaults = settings.parse_header(header, app)
        return settings.effective("sample.sh", defaults, overrides or {}, mode, self.k4.view_stub)

    def test_duplicate_rows_order_and_app_isolation(self):
        header = "\n".join(("# LX06-DEMO-CTL: 后一句 => stop  ", "# LX06-OTHER-CTL: 别的 => run",
                            "# LX06-DEMO-CTL: 前一句 => start", "# LX06-EXIT-DEMO: 退出"))
        view = self.view(header)
        self.assertEqual(view["control"]["rows"], ["后一句 => stop  ", "前一句 => start"])
        self.assertEqual(view["channel"], {"local": "", "official": "", "start_ms": 5000, "max_ms": 10000})
        self.assertEqual(settings.parse_header(header, "other")["ctl_rows"], ["别的 => run"])

    def test_opposite_empty_channels_and_no_ctl_default(self):
        view = self.view("# LX06-EXIT-DEMO: 退出\n# LX06-LOCAL-CHANNEL:\n# 小爱通道唤醒词:\n")
        self.assertEqual((view["channel"]["local"], view["channel"]["official"]), ("", ""))
        self.assertEqual(view["control"]["rows"], [])
        self.assertEqual(view["control"]["bargein"], "")
        # Legacy CONTROL/QUESTION and its behavior remain outside this parser.
        other = "# DB_BARGE_ANY: 1\n# CONTROL: old\n# QUESTION: old\n# LX06-EXIT-DEMO: 退出"
        self.assertEqual(self.view(other), view)

    def test_timings_legacy_zero_priority_and_independent_defaults(self):
        h = "\n".join(("# LX06-EXIT-DEMO: 退出", "# LX06-CHANNEL-WINDOW-START-MS: 1",
                       "# LX06-CHANNEL-WINDOW-MAX-MS: 20000", "# LX06-DEMO-CTL-WINDOW-MS: 12000"))
        view = self.view(h)
        self.assertEqual((view["channel"]["start_ms"], view["channel"]["max_ms"]), (1000, 15000))
        self.assertEqual((view["control"]["start_ms"], view["control"]["max_ms"]), (5000, 12000))
        self.assertEqual(self.view(h + "\n# LX06-DEMO-CTL-WINDOW-MAX-MS: 0")["control"]["max_ms"], 10000)
        self.assertEqual(self.view(h + "\n# LX06-DEMO-CTL-WINDOW-MAX-MS: 1")["control"]["max_ms"], 3000)

    def test_reupload_explicit_empty_and_restore_default(self):
        h = "# LX06-EXIT-DEMO: 退出\n# LX06-DEMO-CTL: 新默认 => new\n# LX06-LOCAL-CHANNEL: 新入口\n"
        overrides = {"ctl_rows": ["用户后行 => stop", "用户前行 => start"], "local_channel": ""}
        view = self.view(h, overrides)
        self.assertEqual(view["control"]["rows"], overrides["ctl_rows"])
        self.assertEqual(view["channel"]["local"], "")
        self.assertEqual(view["overridden"], ["ctl_rows", "local_channel"])
        view["control"]["rows"].clear()
        self.assertEqual(len(overrides["ctl_rows"]), 2)
        disabled = dict(overrides, ctl_rows=[])
        self.assertEqual(self.view(h, disabled)["control"]["rows"], [])
        del disabled["ctl_rows"]
        self.assertEqual(self.view(h, disabled)["control"]["rows"], ["新默认 => new"])

    def test_exit_and_malformed_keys_fail_without_values(self):
        for h in ("", "# LX06-EXIT-DEMO: ", "# LX06-EXIT-DEMO: 退出\n# LX06-DEMO-CTL-TIMEOUT: bad",
                  "# LX06-EXIT-DEMO: 退出\n# LX06-CHANNEL-WINDOW-MS: 4294967296",
                  "# LX06-EXIT-DEMO: 退出\n# LX06-CHANNEL-WINDOW-MS: -1",
                  "# LX06-EXIT-DEMO: 退出\n# LX06-DEMO-CTL-TIMEOUT: end\n# LX06-DEMO-CTL-TIMEOUT: resume"):
            with self.subTest(header=h), self.assertRaises(ValueError):
                self.view(h)
        self.assertEqual(self.view("# LX06-HANGUP-DEMO: 挂断", mode="voice")["control"]["hangup"], "挂断")
        for overrides in ({"ctl_start_ms": True}, {"ctl_rows": "not-list"}, {"PHONE-TOKEN": "synthetic_secret"}):
            with self.assertRaises(settings.Invalid) as cm:
                self.view("# LX06-EXIT-DEMO: 退出", overrides)
            self.assertNotIn("synthetic_secret", str(cm.exception))

    def test_budget_rejection_preserves_caller_and_candidate_capacity(self):
        user = {"bargein": "音" * 1400, "exit": "退" * 1400}
        before = deepcopy(user)
        with self.assertRaisesRegex(settings.Invalid, "settings_record"):
            self.view("# LX06-EXIT-DEMO: 退出", user)
        self.assertEqual(user, before)
        rows = [f"词{i} => op" for i in range(128)]
        with self.assertRaisesRegex(settings.Invalid, "candidate_capacity"):
            self.view("# LX06-EXIT-DEMO: 退出", {"ctl_rows": rows})
        rows.pop()
        self.assertEqual(len(self.view("# LX06-EXIT-DEMO: 退出", {"ctl_rows": rows})["control"]["rows"]), 127)

    def test_header_does_not_execute_or_read_body_and_hides_secrets(self):
        h = "# LX06-PHONE-TOKEN: synthetic_private\n# LX06-EXIT-DEMO: 退出\nfalse\n# LX06-DEMO-CTL: ignored => op\n"
        view = self.view(h)
        self.assertNotIn("synthetic_private", json.dumps(view))
        self.assertEqual(view["control"]["rows"], [])
        with self.assertRaises(settings.Invalid):
            settings.parse_header("#" * 8193, "demo")
        with self.assertRaises(settings.Invalid):
            settings.parse_header("# LX06-EXIT-DEMO: 退出\0", "demo")

    def test_row_variables_and_pending_flow_are_not_guessed(self):
        for raw in ("一句话", " => op", "a||b => op", "a|a => op", "去{bad1} => go dest={bad1}",
                    "去{query} => go", "去{query}|另一句 => go dest={query}", "句子 => go dest={query}",
                    "去{query} => go dest={query} dest={query}", "a => flow:候选", "a => op x='a b'",
                    "a => op x={not_closed", "a => op\nb => op"):
            with self.subTest(raw=raw), self.assertRaises(settings.Invalid):
                settings.parse_row(raw)
        row = settings.parse_row("去{query}|导航到{query} => go dest={query}")
        self.assertEqual(row.phrases, ("去{query}", "导航到{query}"))
        self.assertEqual(row.args, (("dest", settings.Ref("query")),))
        custom = settings.parse_row("一句 => Custom-op some-key=value")
        self.assertEqual((custom.op, custom.args), ("Custom-op", (("some-key", "value"),)))

    def test_structured_vars_are_used_verbatim_and_bounded(self):
        row = settings.parse_row("去{query} => go dest={query}")
        decl = {"dest": {"type": "string", "max": 64}}
        text = "A B，晴天;$(example)"
        self.assertEqual(settings.bind_params(row, {"query": text}, decl), {"dest": text})
        for variables in ({}, {"query": ""}, {"query": "音" * 65}, {"query": "x", "extra": "y"}):
            with self.assertRaises(settings.Invalid):
                settings.bind_params(row, variables, decl)
        for size in (1, 64):
            self.assertEqual(settings.bind_params(row, {"query": "音" * size}, decl)["dest"], "音" * size)

    def test_literal_json_types_come_from_caps(self):
        row = settings.parse_row("循环 => control op=loop mode=2 search_only=false")
        decl = {"op": {"type": "enum", "values": ["loop"]},
                "mode": {"type": "enum", "values": [0, 1, 2]}, "search_only": {"type": "bool"}}
        out = settings.bind_params(row, {}, decl)
        self.assertEqual(out, {"op": "loop", "mode": 2, "search_only": False})
        self.assertIs(type(out["mode"]), int)
        self.assertIs(type(out["search_only"]), bool)
        self.assertEqual(settings.literal("-1", {"type": "int"}), -1)
        for text, declaration in (("yes", {"type": "bool"}), ("01", {"type": "int"}),
                                  ("2", {"type": "enum", "values": [2, "2"]})):
            with self.assertRaises(settings.Invalid):
                settings.literal(text, declaration)


class GeneratorDraft(unittest.TestCase):
    def test_four_canonical_targets_and_no_literal_table_copy(self):
        header = generator.render_qishui()
        self.assertEqual(generator.verify_qishui(header), {"template_rows": 8, "targets": 4, "status": "byte-identical"})
        canonical, _ = generator.canonical()
        source = (GEN / "generate_draft.py").read_text()
        for row in canonical:
            self.assertNotIn(row, source)
        self.assertEqual(len(settings.parse_header(header, "qishui")["ctl_rows"]), 15)

    def test_each_target_mutation_and_reorder_is_refused(self):
        header = generator.render_qishui()
        for target in ("LX06-QISHUI-PLAY-TPL", "小爱通道唤醒词", "LX06-LOCAL-CHANNEL", "LX06-QISHUI-CTL"):
            lines = header.splitlines()
            index = next(i for i, s in enumerate(lines) if s.startswith("# " + target + ": ") and "{artist}" in s)
            lines[index] = lines[index].replace("我要听", "我想听", 1)
            with self.subTest(target=target), self.assertRaises(settings.Invalid):
                generator.verify_qishui("\n".join(lines))
        rows, _ = generator.canonical()
        swapped = header.replace("|".join(rows), "|".join((rows[1], rows[0], *rows[2:])), 1)
        with self.assertRaises(settings.Invalid):
            generator.verify_qishui(swapped)

    def test_authority_and_canonical_drift_refused(self):
        with tempfile.TemporaryDirectory(prefix="lane-a-generator-") as tmp:
            p = Path(tmp)
            bad_plan = p / "plan.md"
            bad_plan.write_bytes(generator.PLAN.read_bytes() + b"\n")
            with self.assertRaisesRegex(settings.Invalid, "authority_sha"):
                generator.canonical(plan=bad_plan)
            bad_table = p / "table.h"
            bad_table.write_text(generator.TABLE.read_text().replace("我要听{query}歌", "错行{query}歌"))
            with self.assertRaisesRegex(settings.Invalid, "canonical_drift"):
                generator.canonical(table=bad_table)

    def test_cli_examples_are_deterministic_inert_lf_placeholders(self):
        for profile, name, render in (("qishui", "qishui.draft.sh", generator.render_qishui),
                                      ("navigation", "navigation.draft.sh", generator.render_navigation)):
            result = subprocess.run([sys.executable, str(GEN / "generate_draft.py"), "--fixture-only", "--profile", profile],
                                    capture_output=True, check=True)
            self.assertEqual(result.stdout, render().encode())
            self.assertNotIn(b"\r", result.stdout)
            self.assertIn(b"@@TOKEN@@", result.stdout)
            self.assertIn(b"LX06_TEST_FIXTURE_ONLY", result.stdout)
            example = ROOT / "kws/lx06-installer/scripts/examples/bridge" / name
            self.assertEqual(example.read_bytes(), result.stdout)
            executed = subprocess.run(["sh"], input=result.stdout, capture_output=True)
            self.assertEqual((executed.returncode, executed.stdout, executed.stderr), (2, b"", b""))
        result = subprocess.run([sys.executable, str(GEN / "generate_draft.py"), "--profile", "qishui"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")


class MetadataAndMatcherConsumer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="lane-a-settings-c-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = Path(cls.tmp.name)
        x = ROOT / "kws/lx06-installer/hooks/xiaoai"
        cls.types = module("a_k1_types", ROOT / "docs/plan/parallel-contracts-20261110/K1/test_contract.py")
        output = cls.path / "matcher.so"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function",
                        "-shared", "-fPIC", str(x / "template-matcher.c"), "-o", str(output)], check=True, capture_output=True)
        cls.lib = C.CDLL(str(output))
        cls.lib.lx06_phrase_normalize.argtypes = [C.c_char_p, C.c_char_p, C.c_size_t]
        cls.lib.lx06_template_match.argtypes = [C.c_char_p, C.POINTER(cls.types.Candidate), C.c_int, C.POINTER(cls.types.Match)]

    def normalize(self, phrase):
        raw = phrase.encode()
        output = C.create_string_buffer(len(raw) + 1)
        self.lib.lx06_phrase_normalize(raw, output, len(output))
        return output.value.decode()

    def test_conflict_check_uses_real_matcher_normalizer(self):
        k4 = module("a_k4_collision_policy", ROOT / "docs/plan/parallel-contracts-20261110/K4/settings_stub.py")
        defaults = settings.parse_header(generator.render_navigation(), "amap")
        view = settings.effective("sample.sh", defaults, {}, "command", k4.view_stub)
        self.assertEqual(settings.check_conflicts(view, ["导航导航"], self.normalize), ["pronunciation_unchecked"])
        for phrase in ("退出导航", "退出导航！", "小爱同学", "导航导航"):
            bad = deepcopy(view)
            bad["control"]["bargein"] = phrase
            with self.subTest(phrase=phrase), self.assertRaisesRegex(settings.Invalid, "phrase_conflict"):
                settings.check_conflicts(bad, ["导航导航"], self.normalize)
        # Owner supplies pronunciation decisions; A does not create a pinyin matcher.
        warnings = settings.check_conflicts(view, [], self.normalize, near=lambda a, b: True)
        self.assertTrue(warnings)
        self.assertTrue(all(w["kind"] == "pronunciation_near" for w in warnings))

    def test_real_k1_result_binds_without_reparsing_utterance(self):
        row = settings.parse_row("去{query} => go dest={query}")
        candidate = self.types.Candidate(b"sample.sh", 1, row.phrases[0].encode())
        matched = self.types.Match()
        self.assertEqual(self.lib.lx06_template_match("去晴天公园".encode(), C.byref(candidate), 1, C.byref(matched)), 0)
        self.assertEqual(matched.kind, 2)
        variables = {v.name.decode(): v.value.decode() for v in matched.vars[:matched.count]}
        self.assertEqual(settings.bind_params(row, variables, {"dest": {"type": "string", "max": 64}}), {"dest": "晴天公园"})

    def test_isolated_c_qishui_alias_and_legacy_metadata(self):
        pins = json.loads((EVIDENCE / "inputs.json").read_text())
        for name, digest in pins["source_refs"].items():
            path = ROOT / name
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
            # Normalize only the TMP copy for GNU patch, never the source.
            (self.path / path.name).write_text(path.read_text())
        subprocess.run(["patch", "--batch", "--fuzz=0", "-p1", "-i", str(EVIDENCE / "audio-mode.patch")],
                       cwd=self.path, check=True, capture_output=True)
        output = self.path / "metadata"
        cmd = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-DLX06_TEST_FIXTURE_ONLY",
               "-DLX06_SETTINGS_DRAFT_FIXTURE=1", "-I", str(EVIDENCE),
               "-I", str(self.path), str(EVIDENCE / "test-audio-mode.c"),
               str(EVIDENCE / "ctl-config.c"), str(EVIDENCE / "bridge-view.c"), "-o", str(output)]
        if os.environ.get("LX06_SETTINGS_SANITIZE") == "1":
            cmd[cmd.index("-O2")] = "-O1"
            cmd[1:1] = ["-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer"]
        subprocess.run(cmd, check=True, capture_output=True)
        result = subprocess.run([str(output)], capture_output=True, text=True, check=True)
        self.assertIn("passed", result.stdout)
        cmd.remove("-DLX06_TEST_FIXTURE_ONLY")
        refused = subprocess.run(cmd, capture_output=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(b"exclude from production", refused.stderr)


class K3Consumption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Path(os.environ.get("LX06_LANE_B_REFERENCE", str(ROOT.parent / "lane-b")))
        path = cls.b / "kws/lx06-installer/runtime/common/bridge-contract"
        if not path.is_dir():
            raise unittest.SkipTest("B K3 read-only reference missing; not a signed consumption")
        pins = json.loads((EVIDENCE / "inputs.json").read_text())
        if "LX06_LANE_B_REFERENCE" not in os.environ:
            # A live peer may be editing. Read only the reviewed owner commit,
            # into private TMP, without altering/copying into either checkout.
            frozen = tempfile.TemporaryDirectory(prefix="lane-a-k3-owner-")
            cls.addClassCleanup(frozen.cleanup)
            for name in pins["external_reference_only"]:
                raw = subprocess.check_output(["git", "-C", str(cls.b), "show",
                                               pins["external_reference_commit"] + ":" + name])
                target = Path(frozen.name) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            cls.b = Path(frozen.name)
            path = cls.b / "kws/lx06-installer/runtime/common/bridge-contract"
        for name, digest in pins["external_reference_only"].items():
            if hashlib.sha256((cls.b / name).read_bytes()).hexdigest() != digest:
                raise AssertionError("B owner content changed: " + name)
        cls.k3 = module("b_k3_settings_consumer", path / "validate.py")
        cls.caps = json.loads((path / "caps-apps.fixture.json").read_text())

    def test_generated_rows_use_owner_validation(self):
        rows = settings.parse_header(generator.render_qishui(), "qishui")["ctl_rows"]
        for source in ("online", "snapshot"):
            out = settings.check_rows(rows, "qishui", self.caps, self.k3, source)
            self.assertEqual(len(out["rows"]), 15)
            self.assertFalse(out["runtime_authorized"])
        out = settings.check_rows(rows, "qishui", None, None)
        self.assertEqual(out["status"], "unverified")
        self.assertFalse(out["runtime_authorized"])

    def test_owner_rejects_op_keys_types_ranges_and_incompatible_app(self):
        cases = ("一句 => unknown", "一句 => control mode=2", "一句 => control op=loop mode=7",
                 "一句 => play wrong=bad", "一句 => play search_only=yes")
        for raw in cases:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                settings.check_rows([raw], "qishui", self.caps, self.k3, "online")
        caps = deepcopy(self.caps)
        caps["apps"][0]["compat"] = "absent"
        caps["apps"][0]["reason"] = "protocol"
        with self.assertRaises(self.k3.Refused) as cm:
            settings.check_rows(["一句 => play query=曲目"], "qishui", caps, self.k3, "online")
        self.assertEqual(cm.exception.code, "hook_version_mismatch")

    def test_max_variable_boundary_is_checked_by_owner(self):
        caps = deepcopy(self.caps)
        play = next(op for op in caps["apps"][0]["ops"] if op["name"] == "play")
        play["params"]["query"]["max"] = 63
        with self.assertRaises(self.k3.Refused):
            settings.check_rows(["听{query} => play query={query}"], "qishui", caps, self.k3, "snapshot")

    def test_fake_navigation_uses_identical_generic_parser_and_owner(self):
        caps = deepcopy(self.caps)
        caps["apps"] = [{"app": "amap", "hook_protocol": {"min": "1.0", "max": "1.0"},
                         "audio": {"mic": "none", "speaker": "output", "ring": "none"},
                         "session": {"cancel": "pause_hold", "end_op": "stop_nav"},
                         "ops": [{"name": "status", "params": {}, "timeout_ms": 5000},
                                 {"name": "reroute", "timeout_ms": 10000,
                                  "params": {"prefer": {"type": "enum", "values": ["avoid_jam"]}}},
                                 {"name": "go", "timeout_ms": 10000,
                                  "params": {"dest": {"type": "string", "max": 64}}},
                                 {"name": "search", "timeout_ms": 10000,
                                  "params": {"keyword": {"type": "string", "max": 64}}},
                                 {"name": "stop_nav", "timeout_ms": 5000, "session": "end", "params": {}}]}]
        rows = settings.parse_header(generator.render_navigation(), "amap")["ctl_rows"]
        result = settings.check_rows(rows, "amap", caps, self.k3, "snapshot")
        self.assertEqual(result["status"], "snapshot-unverified-online")
        self.assertEqual(len(result["rows"]), 4)
        self.assertFalse(result["runtime_authorized"])


if __name__ == "__main__":
    unittest.main()
