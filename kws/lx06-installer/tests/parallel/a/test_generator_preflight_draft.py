"""T23 actual C-owner analysis. All inputs synthetic, all builds private TMP."""
from copy import deepcopy
import hashlib
import importlib.util
from itertools import product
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
WT1 = ROOT / "docs/plan/parallel-evidence/a/wt1-draft"
sys.path.insert(0, str(GEN))
import generate_draft as generator
import preflight_draft as analysis
import settings_draft as settings


class GeneratorPreflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="lane-a-preflight-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = Path(cls.tmp.name)
        analysis_pins = json.loads((EVIDENCE / "preflight-inputs.json").read_text())
        for name, sha in analysis_pins["source_refs"].items():
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha:
                raise AssertionError("T23 analysis owner input changed: " + name)
        pins = json.loads((WT1 / "inputs.json").read_text())
        for name, sha in pins["source_refs"].items():
            source = ROOT / name
            if hashlib.sha256(source.read_bytes()).hexdigest() != sha:
                raise AssertionError("WT1 owner source pin changed")
            (cls.path / source.name).write_text(source.read_text())
        subprocess.run(["patch", "--batch", "--fuzz=0", "-p1", "-i", str(WT1 / "matcher-listen.patch")],
                       cwd=cls.path, capture_output=True, check=True)
        cls.library = cls.path / "preflight.so"
        cls.compile_cmd = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                           "-Wno-unused-function", "-shared", "-fPIC", "-DLX06_PREFLIGHT_DRAFT_FIXTURE",
                           "-I", str(cls.path), "-I", str(ROOT / "kws/lx06-installer/hooks/wakeword"),
                           str(EVIDENCE / "matcher-preflight.c"),
                           str(ROOT / "kws/lx06-installer/hooks/wakeword/wake_pinyin.c"),
                           "-o", str(cls.library)]
        subprocess.run(cls.compile_cmd, capture_output=True, check=True)
        cls.owner = analysis.NativeOwner(cls.library)
        spec = importlib.util.spec_from_file_location(
            "a_preflight_k4", ROOT / "docs/plan/parallel-contracts-20261110/K4/settings_stub.py")
        cls.k4 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.k4)

    def view(self, rows=(), *, exit="结束", hangup=None, bargein="", local="", official="", app="demo"):
        defaults = {"ctl_rows": list(rows), "exit": exit, "bargein": bargein,
                    "local_channel": local, "official_channel": official}
        # A command fixture has no HANGUP declaration unless explicitly given;
        # K4 supplies the empty display value after effective validation.
        if hangup is not None:
            defaults["hangup"] = hangup
        return settings.effective("fixture.sh", defaults, {}, "command", self.k4.view_stub)

    def report(self, view, wakes=(), **kwargs):
        return analysis.preflight([("fixture.sh", "demo", view)], wakes, self.owner, **kwargs)

    def kinds(self, report):
        return [i["kind"] for i in report["issues"]]

    def test_canonical_equal_length_intersection_has_actual_runtime_witness(self):
        rows, _ = generator.canonical()
        witness = analysis.intersection(rows[0], rows[4], self.owner)
        self.assertIsNotNone(witness)
        self.assertTrue(self.owner.accepts(rows[0], witness))
        self.assertTrue(self.owner.accepts(rows[4], witness))
        self.assertEqual(self.owner.resolve(witness, [("one.sh", 1, rows[0]), ("one.sh", 2, rows[4])]), (2, 0))
        # The owner, not installation order or this analyzer, rejects ties.
        self.assertEqual(self.owner.resolve(witness, [("one.sh", 1, rows[0]), ("two.sh", 2, rows[4])])[0], 3)

    def test_intersection_disjoint_anchoring_and_nonempty_variables(self):
        self.assertIsNone(analysis.intersection("听{query}", "去{query}", self.owner))
        self.assertIsNone(analysis.intersection("a{x}z", "a{y}b", self.owner))
        self.assertIsNone(analysis.intersection("a{x}", "a", self.owner))
        self.assertIsNone(analysis.intersection("a{x}b", "ab", self.owner))
        self.assertEqual(analysis.intersection("a{x}", "ab", self.owner), "ab")
        self.assertEqual(analysis.intersection("a{x}{y}b", "a12b", self.owner), "a12b")

    def test_owner_variable_and_utf8_limits_are_used_without_truncation(self):
        for variable, maximum in (("artist", 32), ("song", 32), ("query", 64)):
            phrase = "听{" + variable + "}"
            boundary = "听" + "😀" * maximum
            self.assertEqual(analysis.intersection(phrase, boundary, self.owner), boundary)
            self.assertIsNone(analysis.intersection(phrase, boundary + "😀", self.owner))
        # Separate per-variable limits do not remove the owner's 128-char cap.
        text = "a" + "b" * 127
        self.assertEqual(analysis.intersection("a{x}{y}", text, self.owner), text)
        self.assertIsNone(analysis.intersection("a" * 65 + "{x}b", "a{y}" + "b" * 65, self.owner))
        with self.assertRaises(settings.Invalid):
            self.owner.describe("a" * 129)

    def test_normalization_internal_punctuation_and_canonical_last_character(self):
        self.assertEqual(analysis.intersection("a,{x}", "a,b", self.owner), "a,b")
        self.assertIsNone(analysis.intersection("a,{x}", "ab", self.owner))
        self.assertEqual(analysis.intersection("听 {query}！", "听 晴天！", self.owner), "听晴天")
        self.assertEqual(analysis.intersection("a{x},", "a{y}", self.owner), "ax")
        # An ignored trailing comma must not be mistaken for a required capture.
        self.assertIsNone(analysis.intersection("a{x}", "a，", self.owner))

    def test_product_analysis_agrees_with_exhaustive_real_c_on_small_languages(self):
        # For <=3 chars, this alphabet includes all literals and the wildcard
        # representative. The brute-force oracle calls only the existing C.
        patterns = ("a{x}", "{x}a", "a{x}b", "a{artist}", "b{x}", "{x}b", "a{x}{y}", "ab", "a")
        texts = ["".join(chars) for n in range(1, 4) for chars in product("abx", repeat=n)]
        accepted = {p: {t for t in texts if self.owner.accepts(p, t)} for p in patterns}
        for left, right in product(patterns, repeat=2):
            witness = analysis.intersection(left, right, self.owner)
            # Any longer intersection may need a longer string, so the
            # bounded exhaustive set proves positives; disjoint negatives
            # here are separated by literal prefixes/suffixes or exact text.
            expected = bool(accepted[left] & accepted[right])
            self.assertEqual(witness is not None, expected, (left, right))

    def test_budget_exhaustion_is_pending_never_claimed_disjoint(self):
        with self.assertRaisesRegex(settings.Invalid, "analysis_budget_exhausted"):
            analysis.intersection("a{x}", "a{y}", self.owner, state_budget=1)
        view = self.view(["a{x} => run q={x}", "{y}a => run q={y}"])
        report = self.report(view, state_budget=1)
        self.assertIn("intersection_unchecked", self.kinds(report))
        self.assertFalse(report["complete"])
        self.assertFalse(report["runtime_authorized"])

    def test_control_collisions_cover_all_aliases_and_exit_hangup_bargein(self):
        for field in ("exit", "hangup", "bargein"):
            args = {field: "甲|下一句！"}
            if field != "exit":
                args["exit"] = "结束"
            view = self.view(["首句|下一句 => run"], **args)
            report = self.report(view)
            duplicates = [i for i in report["issues"] if i["kind"] == "duplicate_phrase"]
            self.assertEqual(len(duplicates), 1)
            self.assertEqual(duplicates[0]["locations"][1]["field"], field)
            self.assertFalse(report["saveable"])
        report = self.report(self.view(["下一句 => run", "下 一句！ => other"]))
        self.assertFalse(report["saveable"])

    def test_protected_names_and_templates_that_absorb_wake_are_distinct(self):
        report = self.report(self.view(["小爱同学 => run"]))
        self.assertIn("protected_name", self.kinds(report))
        self.assertFalse(report["saveable"])
        report = self.report(self.view(["小{query} => run q={query}"]), ["小明小明"])
        self.assertIn("protected_wake_overlap", self.kinds(report))
        self.assertNotIn("protected_name", self.kinds(report))
        self.assertTrue(report["saveable"])

    def test_actual_existing_pinyin_warning_no_acoustic_acceptance(self):
        self.assertAlmostEqual(self.owner.threshold, .6)
        report = self.report(self.view(bargein="小明小明"), ["小智小智"])
        self.assertIn("pronunciation_near", self.kinds(report))
        self.assertTrue(report["complete"])
        self.assertTrue(report["saveable"])
        self.assertFalse(report["runtime_authorized"])
        self.assertEqual(report["status"], "offline_unverified")

    def test_unavailable_pinyin_and_dynamic_variables_remain_explicitly_unchecked(self):
        for word in ("synthetic", "😀", "一二三四五六七八九"):
            self.assertIsNone(self.owner.pronunciation(word, "小智小智"))
            report = self.report(self.view(bargein=word))
            self.assertIn("pronunciation_unchecked", self.kinds(report))
            self.assertFalse(report["complete"])
        report = self.report(self.view(["去{query} => go q={query}"]))
        self.assertIn("dynamic_pronunciation_unchecked", self.kinds(report))
        self.assertFalse(report["complete"])

    def test_scope_channel_ctl_and_official_local_are_independent(self):
        view = self.view(["去{query} => go q={query}"], local="去{query}", official="去{query}")
        report = self.report(view)
        self.assertTrue(report["saveable"])
        self.assertNotIn("duplicate_phrase", self.kinds(report))
        other = self.view(["去{query} => other q={query}"], exit="别的结束")
        report = analysis.preflight([("one.sh", "demo", view), ("two.sh", "demo", other)], [], self.owner)
        self.assertNotIn("duplicate_phrase", self.kinds(report))
        self.assertNotIn("cross_script_template_overlap", self.kinds(report))

    def test_cross_script_channel_runtime_rejection_both_orders_and_separators(self):
        for field in ("local", "official"):
            left = self.view(**{field: "a{x}"})
            right = self.view(**{field: "{y}a"})
            pairs = [("one.sh", "demo", left), ("two.sh", "demo", right)]
            for views in (pairs, list(reversed(pairs))):
                report = analysis.preflight(views, [], self.owner)
                overlaps = [i for i in report["issues"] if i["kind"] == "cross_script_template_overlap"]
                self.assertEqual(len(overlaps), 1)
                self.assertEqual(overlaps[0]["runtime"], "reject")
            left = self.view(**{field: "同一句"})
            right = self.view(**{field: "同 一句！"})
            report = analysis.preflight([("one.sh", "demo", left), ("two.sh", "demo", right)], [], self.owner)
            self.assertIn("cross_script_duplicate", self.kinds(report))
            self.assertEqual(self.owner.resolve("同一句", [("one.sh", 1, "同一句"),
                                                           ("two.sh", 1, "同 一句！")])[0], 5)
        report = self.report(self.view(official="甲,乙,甲！"))
        self.assertIn("duplicate_phrase", self.kinds(report))
        self.assertFalse(report["saveable"])

    def test_exact_precedence_is_not_a_template_tie_or_duplicate(self):
        view = self.view(["听{query} => play q={query}", "听歌 => connect"], local="听{query}|听歌")
        report = self.report(view)
        self.assertEqual(self.kinds(report).count("exact_precedence"), 2)
        self.assertNotIn("template_overlap", self.kinds(report))
        self.assertTrue(report["saveable"])

    def test_multi_app_same_script_uses_shared_control_but_single_channel_scope(self):
        first = self.view(["甲 => run"], exit="结束甲", local="去{query}")
        second = self.view(["乙 => run"], exit="结束乙", local="去{query}")
        views = [("one.sh", "one", first), ("one.sh", "two", second)]
        self.assertNotIn("duplicate_phrase", self.kinds(analysis.preflight(views, [], self.owner)))
        second["control"]["bargein"] = "甲"
        self.assertFalse(analysis.preflight(views, [], self.owner)["saveable"])
        second["channel"]["local"] = "别的"
        with self.assertRaisesRegex(settings.Invalid, "inconsistent_channel_view"):
            analysis.preflight(views, [], self.owner)

    def test_report_has_only_ordinals_and_never_values_or_private_identifiers(self):
        view = self.view(["synthetic_private_phrase => run"], bargein="synthetic_private_phrase")
        report = analysis.preflight([("private_script_id.sh", "private_app_id", view)], [], self.owner)
        text = json.dumps(report)
        for private in ("synthetic_private_phrase", "private_script_id", "private_app_id"):
            self.assertNotIn(private, text)
        before = deepcopy(view)
        self.report(view)
        self.assertEqual(view, before)

    def test_generator_consumes_effective_user_overrides_and_cli_outputs_metadata(self):
        header = generator.render_qishui()
        report = generator.audit(header, "qishui", self.owner)
        self.assertTrue(report["saveable"])
        self.assertEqual(report["caps_status"], "unverified")
        self.assertIn("template_overlap", self.kinds(report))
        bad = generator.audit(header, "qishui", self.owner, overrides={"bargein": "退出"})
        self.assertFalse(bad["saveable"])
        for profile in ("qishui", "navigation"):
            completed = subprocess.run([sys.executable, str(GEN / "generate_draft.py"), "--fixture-only",
                                        "--profile", profile, "--preflight-library", str(self.library)],
                                       check=True, capture_output=True, text=True)
            result = json.loads(completed.stdout)
            self.assertFalse(result["runtime_authorized"])
            self.assertNotIn("@@TOKEN@@", completed.stdout)
            self.assertNotIn("exit 2", completed.stdout)
            self.assertEqual(completed.stderr, "")

    def test_generator_audit_calls_existing_b_caps_owner_and_remains_nonruntime(self):
        # Reuse the reviewed owner's input loader, including git-show SHA
        # guards; never create another caps fixture or validator here.
        from test_settings_generator_draft import K3Consumption
        K3Consumption.setUpClass()
        self.addCleanup(K3Consumption.doClassCleanups)
        report = generator.audit(generator.render_qishui(), "qishui", self.owner,
                                 caps=K3Consumption.caps, k3=K3Consumption.k3, source="snapshot")
        self.assertEqual(report["caps_status"], "snapshot-unverified-online")
        self.assertFalse(report["runtime_authorized"])
        with self.assertRaises(ValueError):
            generator.audit(generator.render_qishui(), "qishui", self.owner,
                            caps=K3Consumption.caps, k3=K3Consumption.k3, source="online",
                            overrides={"ctl_rows": ["无效操作 => nonexistent"]})

    def test_capacity_invalid_patterns_and_duplicate_views_are_rejected(self):
        with self.assertRaisesRegex(settings.Invalid, "duplicate_app_view"):
            v = self.view()
            analysis.preflight([("one.sh", "demo", v)] * 2, [], self.owner)
        with self.assertRaisesRegex(settings.Invalid, "candidate_capacity"):
            self.report(self.view(local="|".join("词" + str(i) for i in range(129))))
        with self.assertRaisesRegex(settings.Invalid, "variables"):
            self.report(self.view(local="错误{bad-name}"))

    def test_empty_alias_is_rejected_but_empty_channel_keeps_legacy_meaning(self):
        for field, value in (("bargein", "甲||乙"), ("local", "甲|"), ("official", ",甲")):
            with self.subTest(field=field), self.assertRaisesRegex(settings.Invalid, "empty_alias"):
                self.report(self.view(**{field: value}))
        report = self.report(self.view())
        self.assertNotIn("duplicate_phrase", self.kinds(report))
        self.assertTrue(report["saveable"])

    def test_native_fixture_guard_and_sanitizer(self):
        cmd = [x for x in self.compile_cmd if x != "-DLX06_PREFLIGHT_DRAFT_FIXTURE"]
        refused = subprocess.run(cmd, capture_output=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(b"exclude from production", refused.stderr)
        # Exercise loaded native functions in a separate interpreter with the
        # ASan runtime preloaded before Python, avoiding an instrumented .so in
        # the uninstrumented test runner process.
        if os.environ.get("LX06_PREFLIGHT_SANITIZE") != "1":
            return
        output = self.path / "sanitized.so"
        cmd = self.compile_cmd[:-1] + [str(output)]
        cmd[cmd.index("-O2")] = "-O1"
        cmd[1:1] = ["-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer"]
        subprocess.run(cmd, capture_output=True, check=True)
        asan = subprocess.check_output(["gcc", "-print-file-name=libasan.so"], text=True).strip()
        env = dict(os.environ, LD_PRELOAD=asan, ASAN_OPTIONS="detect_leaks=0", PYTHONDONTWRITEBYTECODE="1")
        code = """
import sys
sys.path.insert(0, sys.argv[1])
from preflight_draft import NativeOwner, intersection
from generate_draft import audit, render_qishui
o = NativeOwner(sys.argv[2])
assert audit(render_qishui(), 'qishui', o)['saveable']
for phrase in ('听{query}', 'a{x}{y}', '小爱同学', '听晴天😀'):
    o.describe(phrase)
    o.resolve('听晴天', [('fixture.sh', 1, phrase)])
    o.pronunciation(phrase, '小智小智')
assert intersection('a{x}', '{y}a', o)
assert o.normalize('a' * 129) == ''
"""
        result = subprocess.run([sys.executable, "-c", code, str(GEN), str(output)], env=env, capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))


if __name__ == "__main__":
    unittest.main()
