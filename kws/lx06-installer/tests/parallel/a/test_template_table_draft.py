"""rev11 declarations and actual existing C matcher; private host TMP only."""
from copy import deepcopy
import ctypes as C
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
GEN = ROOT / "kws/lx06-installer/scripts/bridge-generator"
DRAFT = ROOT / "docs/plan/parallel-evidence/a/settings-draft"
WT1 = DRAFT.parent / "wt1-draft"
sys.path.insert(0, str(GEN))
import template_table_draft as table
from settings_draft import Invalid, VAR, bind_params, parse_row


class Candidate(C.Structure):
    _fields_ = [("script", C.c_char_p), ("line", C.c_int), ("phrase", C.c_char_p)]


class Variable(C.Structure):
    _fields_ = [("name", C.c_char * 17), ("value", C.c_char * 257)]


class Result(C.Structure):
    _fields_ = [("kind", C.c_int), ("index", C.c_int), ("fixed", C.c_int),
                ("count", C.c_int), ("vars", Variable * 4), ("prompt", C.c_char * 96)]


class TemplateTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="lane-a-rev11-template-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work = Path(cls.tmp.name)
        pins = json.loads((WT1 / "inputs.json").read_text())
        for name, sha in pins["source_refs"].items():
            source = ROOT / name
            if hashlib.sha256(source.read_bytes()).hexdigest() != sha:
                raise AssertionError("WT1 owner input changed")
            (cls.work / source.name).write_text(source.read_text())
        cls.patch(WT1 / "matcher-listen.patch")
        cls.flags = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
        cls.build_library("old.so")
        cls.old = cls.load(cls.work / "old.so")
        cls.patch(DRAFT / "rev11-matcher-capacity.patch")
        cls.flags += ["-DLX06_REV11_TEMPLATE_FIXTURE"]
        cls.build_library("rev11.so")
        cls.native = cls.load(cls.work / "rev11.so")
        cls.master = table.qishui()
        cls.values = table.qishui_targets(cls.master, ctl=True)
        cls.phrases = tuple(cls.values["LX06-LOCAL-CHANNEL"].split("|"))
        cls.candidates = tuple(("qishui.sh", i, p) for i, p in enumerate(cls.phrases))

    @classmethod
    def patch(cls, path):
        result = subprocess.run(["patch", "--batch", "--fuzz=0", "-p1", "-i", str(path)],
                                cwd=cls.work, capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)

    @classmethod
    def build_library(cls, name):
        result = subprocess.run([*cls.flags, "-shared", "-fPIC", str(cls.work / "template-matcher.c"),
                                 "-o", str(cls.work / name)], capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)

    @staticmethod
    def load(path):
        lib = C.CDLL(str(path))
        lib.lx06_template_match.argtypes = [C.c_char_p, C.POINTER(Candidate), C.c_int, C.POINTER(Result)]
        return lib

    def match(self, text, candidates=None, native=None):
        candidates = self.candidates if candidates is None else candidates
        data = (Candidate * len(candidates))(*(Candidate(s.encode(), i, p.encode()) for s, i, p in candidates))
        out = Result()
        rc = (native or self.native).lx06_template_match(text.encode(), data, len(data), C.byref(out))
        captures = {v.name.decode(): v.value.decode() for v in out.vars[:out.count]}
        return rc, out.kind, out.index, captures

    def test_authority_lf_and_crlf_pin_refuse_unreviewed_drift(self):
        raw = table.PLAN.read_bytes().replace(b"\r\n", b"\n")
        for value in (raw, raw.replace(b"\n", b"\r\n")):
            path = self.work / "plan.md";path.write_bytes(value)
            self.assertEqual(table.qishui(path), self.master)
        path.write_bytes(raw + b"\n")
        with self.assertRaisesRegex(Invalid, "authority_sha"):
            table.qishui(path)

    def test_source_order_complete_cross_product_and_original_eight(self):
        rows = self.master.templates
        self.assertEqual((len(self.master.prefixes), len(rows), len(self.master.connections)), (28, 224, 56))
        self.assertEqual(rows[0].phrases, ("我要听{artist}的{song}那首歌",))
        self.assertEqual(rows[-1].phrases, ("点播{query}",))
        for prefix in self.master.prefixes:
            expected = ("{artist}的{song}那首歌", "{artist}的{song}", "{artist}的歌",
                        "{artist}的歌曲", "{artist}的那首歌", "{query}那首歌", "{query}歌", "{query}")
            for tail in expected:
                self.assertIn(prefix + tail, self.phrases)
        for old in ("我要听{artist}的{song}", "播放{artist}的{song}", "听{artist}的{song}",
                    "我要听{artist}的歌", "我要听{query}歌", "我要听{query}", "来一首{query}", "播放{query}"):
            self.assertIn(old, self.phrases)
        self.assertEqual([r.phrases[0] for r in rows[56:62]],
                         ["我要听" + s for s in expected[2:5]] + ["我想听" + s for s in expected[2:5]])

    def test_generic_navigation_uses_same_expansion_no_dedicated_play_key(self):
        frames = ((table.Frame("{query}", "go dest={query}"),),)
        rows = table.expand(("导航到", "带我去", "帮我导航到", "去"), frames,
                            complete=(table.Frame("附近的{query}", "search keyword={query}"),))
        master = table.Table((), rows, (), ())
        values = table.targets(master, "amap", ctl=True)
        self.assertEqual(set(values), {"小爱通道唤醒词", "LX06-LOCAL-CHANNEL", "LX06-AMAP-CTL"})
        self.assertEqual(values["小爱通道唤醒词"].split(","), values["LX06-LOCAL-CHANNEL"].split("|"))
        for row in rows:
            phrase = row.phrases[0];text = phrase.replace("{query}", "人民广场")
            rc, kind, index, capture = self.match(text, [("nav.sh", i, r.phrases[0]) for i, r in enumerate(rows)])
            self.assertEqual((rc, kind, rows[index]), (0, 2, row))
            self.assertEqual(bind_params(row, capture, {row.args[0][0]: {"type": "string", "max": 64}}),
                             {row.args[0][0]: "人民广场"})

    def test_identical_mapping_deduplicates_first_conflicting_mapping_refuses(self):
        f = table.Frame("{query}", "go dest={query}")
        rows = table.expand(("去", "去"), ((f,), (f,)))
        self.assertEqual([r.raw for r in rows], ["去{query} => go dest={query}"])
        with self.assertRaisesRegex(Invalid, "template_conflict"):
            table.expand(("去",), ((f,), (table.Frame("{query}", "search keyword={query}"),)))

    def test_literal_operators_separators_and_unbound_refs_refuse(self):
        for prefix in ("", "去|到", "去,到", "(去)", "去.*", "去?", "去\\", " 去", "去\n", "去\0", "{query}"):
            with self.subTest(prefix=prefix), self.assertRaises(Invalid):
                table.expand((prefix,), ((table.Frame("{query}", "go dest={query}"),),))
        for frame in (table.Frame("{query}", "go"), table.Frame("{query}", "go dest={artist}"),
                      table.Frame("{query}|别的", "go dest={query}"), table.Frame("{query}", "go\n")):
            with self.subTest(frame=frame), self.assertRaises(Invalid):
                table.expand(("去",), ((frame,),))
        for budget in (True, 0, 65537, 223):
            with self.assertRaises(Invalid):
                table.expand(("去",) * 224, ((table.Frame("{query}", "go dest={query}"),),), analysis_budget=budget)

    def test_four_targets_full_order_exact_words_and_explicit_ctl(self):
        values = self.values
        expected = tuple(r.phrases[0] for r in self.master.templates)
        self.assertEqual(tuple(values["LX06-QISHUI-PLAY-TPL"].split("|")), expected)
        self.assertEqual(tuple(values["小爱通道唤醒词"].split(",")), (*expected, *self.master.connections))
        self.assertEqual(tuple(values["LX06-LOCAL-CHANNEL"].split("|")), (*expected, *self.master.connections))
        self.assertEqual(values["LX06-QISHUI-CTL"][:224], tuple(r.raw for r in self.master.templates))
        self.assertEqual(values["LX06-QISHUI-CTL"][224:280],
                         tuple(p + " => control op=resume" for p in self.master.connections))
        generic = table.targets(self.master, "qishui", ctl=True)
        self.assertEqual(len(generic["LX06-QISHUI-CTL"]), 224)
        table.verify_qishui_targets(values, self.master, ctl=True)
        for local in (False, True):
            for official in (False, True):
                for ctl in (False, True):
                    selected = table.qishui_targets(self.master, official=official, local=local, ctl=ctl)
                    self.assertEqual(bool(selected["小爱通道唤醒词"]), official)
                    self.assertEqual(bool(selected["LX06-LOCAL-CHANNEL"]), local)
                    self.assertEqual(bool(selected["LX06-QISHUI-CTL"]), ctl)

    def test_every_target_mutation_reordering_and_missing_exact_refuses(self):
        for key, value in self.values.items():
            bad = deepcopy(self.values)
            if isinstance(value, tuple): bad[key] = (value[1], value[0], *value[2:])
            else:
                separator = "," if key == "小爱通道唤醒词" else "|"
                items = value.split(separator);items[0], items[1] = items[1], items[0]
                bad[key] = separator.join(items)
            with self.subTest(key=key), self.assertRaisesRegex(Invalid, "template_target_drift"):
                table.verify_qishui_targets(bad, self.master, ctl=True)
        bad = dict(self.values);bad["LX06-QISHUI-CTL"] = self.values["LX06-QISHUI-CTL"][:224]
        with self.assertRaises(Invalid): table.verify_qishui_targets(bad, self.master, ctl=True)
        bad = dict(self.values);bad["小爱通道唤醒词"] += ",多余词"
        with self.assertRaises(Invalid): table.verify_qishui_targets(bad, self.master, ctl=True)

    def test_all_224_templates_match_existing_c_owner_and_bind_same_params_in_both_channels(self):
        for index, row in enumerate(self.master.templates):
            captures = {name: ("周杰伦" if name == "artist" else "晴天") for name in VAR.findall(row.phrases[0])}
            text = row.phrases[0]
            for name, value in captures.items(): text = text.replace("{" + name + "}", value)
            for key, sep in (("小爱通道唤醒词", ","), ("LX06-LOCAL-CHANNEL", "|")):
                candidates = [("qishui.sh", i, p) for i, p in enumerate(self.values[key].split(sep))]
                with self.subTest(index=index, entry=key):
                    self.assertEqual(self.match(text, candidates), (0, 2, index, captures))
                    decl = {k: {"type": "string", "max": 32 if k in ("artist", "song") else 64} for k in captures}
                    self.assertEqual(bind_params(row, captures, decl), captures)
            controls = [("qishui.sh", i, p) for i, raw in enumerate(self.values["LX06-QISHUI-CTL"])
                        for p in parse_row(raw).phrases]
            self.assertEqual(self.match(text, controls), (0, 2, index, captures))

    def test_all_56_connections_win_exact_and_ctl_resumes_without_query(self):
        controls = [("qishui.sh", i, p) for i, raw in enumerate(self.values["LX06-QISHUI-CTL"])
                    for p in parse_row(raw).phrases]
        for i, word in enumerate(self.master.connections):
            self.assertEqual(self.match(word), (0, 1, 224 + i, {}))
            rc, kind, index, capture = self.match(word, controls)
            self.assertEqual((rc, kind, capture), (0, 1, {}))
            row = parse_row(self.values["LX06-QISHUI-CTL"][controls[index][1]])
            self.assertEqual((row.op, row.args), ("control", (("op", "resume"),)))

    def test_whole_sentence_missing_slots_overlap_suffixes_and_literal_preservation(self):
        samples = {
            "我要听周杰伦的晴天歌": {"artist": "周杰伦", "song": "晴天歌"},
            "我想听周杰伦的晴天那首歌": {"artist": "周杰伦", "song": "晴天"},
            "给我播放一下周杰伦的歌": {"artist": "周杰伦"},
            "帮我播放周杰伦的歌曲": {"artist": "周杰伦"},
            "给我听周杰伦的那首歌": {"artist": "周杰伦"},
            "听一下晴天那首歌": {"query": "晴天"},
            "播放一下A B的C D": {"artist": "A B", "song": "C D"},
        }
        for text, captures in samples.items():
            rc, kind, index, actual = self.match(text)
            self.assertEqual((rc, kind, actual), (0, 2, captures))
        for prefix in self.master.prefixes:
            # A longer incomplete prefix does not outrank a COMPLETE shorter
            # template under §4.1. No new implicit query blacklist is invented.
            if prefix.endswith("一下"):
                self.assertEqual(self.match(prefix)[3], {"query": "一下"}, prefix)
            else:
                self.assertEqual(self.match(prefix)[1], 4, prefix)
        self.assertEqual(self.match("请你帮我播放晴天")[:2], (0, 0))
        # A trailing word belongs to the whole query; no substring stripping.
        self.assertEqual(self.match("点播晴天结束")[3], {"query": "晴天结束"})

    def test_boundaries_and_cross_script_ambiguity_keep_original_rules(self):
        for name, limit, phrase in (("query", 64, "点播{query}"), ("artist", 32, "播放{artist}的歌"),
                                    ("song", 32, "播放甲的{song}")):
            candidate = [("one.sh", 0, phrase)]
            for n in (1, limit):
                text = phrase.replace("{" + name + "}", "音" * n)
                self.assertEqual(self.match(text, candidate)[3][name], "音" * n)
            text = phrase.replace("{" + name + "}", "🦊" * limit)
            self.assertEqual(self.match(text, candidate)[3][name], "🦊" * limit)
            text = phrase.replace("{" + name + "}", "音" * (limit + 1))
            self.assertEqual(self.match(text, candidate)[1], 0)
        duplicate = (*self.candidates, *(("other.sh", i, p) for _, i, p in self.candidates))
        self.assertEqual(self.match("点播晴天", duplicate)[1], 3)
        self.assertEqual(self.match("点播歌曲", duplicate)[1], 5)
        self.assertEqual(self.match("去晴天", [("one.sh", 8, "去{query}"), ("one.sh", 2, "去{query}")])[2], 1)

    def test_old_capacity_refusal_and_no_truncation_install_claim(self):
        self.assertEqual(self.match("点播晴天", native=self.old)[:3], (-1, 0, -1))
        self.assertEqual(self.match("点播晴天")[:3], (0, 2, 223))
        report = table.capacity_report(self.values)
        self.assertEqual((report["channel_candidates"], report["ctl_candidates"]), (280, 292))
        self.assertEqual(report["existing_host_parser_refusal"], "header")
        self.assertGreater(report["header_utf8_bytes"], 8192)
        self.assertGreater(report["value_utf8_bytes"]["LX06-QISHUI-CTL"], 8192)
        self.assertEqual(self.match("x", [("one.sh", i, "x") for i in range(1025)])[:3], (-1, 0, -1))

    def test_cli_only_metadata_requires_fixture_opt_in(self):
        command = [sys.executable, str(GEN / "template_table_draft.py")]
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
        result = subprocess.run([*command, "--fixture-only"], check=True, capture_output=True)
        value = json.loads(result.stdout)
        self.assertEqual((value["template_rows"], value["exact_words"]), (224, 56))
        self.assertNotIn(b"#!/bin/sh", result.stdout)
        self.assertNotIn("周杰伦", result.stdout.decode())

    def test_capacity_patch_cannot_build_without_fixture_macro(self):
        result = subprocess.run([f for f in self.flags if f != "-DLX06_REV11_TEMPLATE_FIXTURE"] +
                                ["-c", str(self.work / "template-matcher.c"), "-o", str(self.work / "bad.o")],
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"revision11 capacity experiment is fixture-only", result.stderr)

    def test_exact_control_aliases_and_disabled_entries_stay_explicit(self):
        controls = [("qishui.sh", i, p) for i, raw in enumerate(self.values["LX06-QISHUI-CTL"])
                    for p in parse_row(raw).phrases]
        for row in self.master.controls:
            for word in row.phrases:
                rc, kind, index, captures = self.match(word, controls)
                selected = parse_row(self.values["LX06-QISHUI-CTL"][controls[index][1]])
                self.assertEqual((rc, kind, captures, selected), (0, 1, {}, row))
        original = deepcopy(self.values)
        for options in (dict(local=1), dict(ctl="on"), dict(play_key="LX06-OTHER-PLAY-TPL")):
            with self.assertRaises(Invalid): table.targets(self.master, "qishui", **options)
        with self.assertRaisesRegex(Invalid, "undeclared_ctl"):
            table.targets(self.master, "qishui", exact_controls=self.master.controls)
        self.assertEqual(self.values, original)

    def test_repeated_full_tables_original_c_runner_and_sanitizers(self):
        controls = tuple(("qishui.sh", i, p) for i, raw in enumerate(self.values["LX06-QISHUI-CTL"])
                         for p in parse_row(raw).phrases)
        declarations = []
        for name, candidates in (("channel", self.candidates), ("control", controls)):
            declarations.append("static const struct lx06_match_candidate " + name + "[]={\n" +
                                ",\n".join("{" + json.dumps(s) + "," + str(i) + "," +
                                          json.dumps(p, ensure_ascii=False) + "}" for s, i, p in candidates) + "\n};")
        (self.work / "candidates.generated.h").write_text("\n".join(declarations))
        for name, extra in (("ordinary", ()), ("sanitized", ("-O1", "-g", "-fsanitize=address,undefined",
                                     "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"))):
            target = self.work / name
            built = subprocess.run([*self.flags, *extra, "-I", str(self.work),
                                    str(self.work / "template-matcher.c"),
                                    str(DRAFT / "test-template-table.c"), "-o", str(target)], capture_output=True)
            self.assertEqual(built.returncode, 0, built.stderr.decode())
            result = subprocess.run([str(target)], capture_output=True)
            self.assertEqual((result.returncode, result.stderr), (0, b""))
            self.assertIn(b"1000 full-candidate matches", result.stdout)


if __name__ == "__main__":
    unittest.main()
