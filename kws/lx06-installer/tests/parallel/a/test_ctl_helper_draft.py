"""PROVISIONAL(P-20261111-1235-A): real original helper, patched in private TMP.

No production files, user scripts, devices, credentials or network inputs.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT / "docs/plan/parallel-evidence/a/settings-draft"
ORIGINAL = ROOT / "kws/lx06-installer/runtime/model-adapter/script-settings.c"
ORIGINAL_SHA = "8034bdf4ff881734a7c42102c4531d764f097c5fb8e5e75663a18b81fdada122"
RESERVED = "lx06_ctl_v1"
SCHEMA = dict(version=1, title="Synthetic settings", fields=[
    dict(name="model", label="Model", type="text", default="script default", env="DEMO_MODEL"),
    dict(name="opaque", label="Secret", type="password", env="DEMO_OPAQUE")],
    actions=[dict(id="save", label="Save", fields=["model", "opaque"])])
HEADER = ("# LX06-PHONE-APPS: demo,other\n"
          "# LX06-PHONE-TOKEN: fixture_opaque_declaration\n"
          "# LX06-DEMO-CTL: 默认后行 => stop  \n"
          "# LX06-DEMO-CTL: 默认前行 => start\n"
          "# LX06-OTHER-CTL: 另外 => run\n# LX06-EXIT-DEMO: 退出\n"
          "# LX06-EXIT-OTHER: 退出其它\n# LX06-DEMO-CTL-WINDOW-MS: 12000\n")


class CtlHelper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == ORIGINAL_SHA, "review original helper before repinning"
        cls.tmp = tempfile.TemporaryDirectory(prefix="lane-a-ctl-helper-")
        cls.work = Path(cls.tmp.name)
        cls.store = cls.work / "settings"
        cls.store.mkdir(mode=0o700)
        source = cls.work / "script-settings.c"
        source.write_bytes(ORIGINAL.read_bytes())
        subprocess.run(["patch", "--batch", "--fuzz=0", "-p1", "-i", str(DRAFT / "helper.patch")],
                       cwd=cls.work, check=True, capture_output=True)
        cls.flags = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function",
                     "-DLX06_SETTINGS_DRAFT_FIXTURE=1", f'-DLX06_SETTINGS_DIR="{cls.store}"',
                     "-iquote", str(ORIGINAL.parent), "-I" + str(DRAFT),
                     "-I" + str(ROOT / "kws/lx06-installer/runtime/common"),
                     "-I" + str(ROOT / "kws/lx06-installer/runtime/doubao/src")]
        # Original app-extension embeds json.c; reuse it in that same TU.
        cls.sources = [str(source), str(DRAFT / "ctl-config.c"), str(DRAFT / "bridge-view.c")]
        cls.binary = cls.work / "helper"
        result = subprocess.run([*cls.flags, *cls.sources, "-o", str(cls.binary)], capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        # Real settings_name permits <=64 bytes, including the suffix.
        self.script = self.work / (self._testMethodName[:40] + hashlib.sha256(self.id().encode()).hexdigest()[:8] + ".sh")
        self.write_script()
        self.path = self.store / (self.script.name + ".json")

    def write_script(self, header=HEADER, schema=SCHEMA):
        extension = "" if schema is None else ("# LX06-EXTENSION-BEGIN\n# " + json.dumps(schema) + "\n# LX06-EXTENSION-END\n")
        self.script.write_text("#!/bin/sh\n" + header + extension + "exit 2\n")
        self.script.chmod(0o600)

    def invoke(self, cmd, data=None, rc=0, binary=None, extra=(), env=None):
        payload = data if isinstance(data, bytes) else (json.dumps(data, ensure_ascii=False).encode() if data is not None else b"")
        result = subprocess.run([str(binary or self.binary), cmd, str(self.script), *extra],
                                input=payload, capture_output=True, env=env)
        self.assertEqual(result.returncode, rc, result.stderr.decode(errors="replace") + result.stdout.decode(errors="replace"))
        self.assertEqual(result.stderr, b"")
        self.assertNotIn(b"fixture_opaque", result.stdout)
        return json.loads(result.stdout) if result.stdout else None

    def save(self, values, **kw):
        return self.invoke("ctl-save", dict(version=1, values=values), **kw)

    def restore(self, keys, **kw):
        return self.invoke("ctl-restore", dict(version=1, keys=keys), **kw)

    @staticmethod
    def app(view, name="demo"):
        return next(a for a in view["apps"] if a["app"] == name)

    def stored(self):
        return json.loads(self.path.read_bytes())

    def record(self, raw):
        self.path.write_bytes(raw)
        self.path.chmod(0o600)

    def test_show_missing_store_has_no_write_or_defaults_persisted(self):
        view = self.invoke("ctl-show")
        self.assertEqual((view["version"], view["status"], view["overridden"]), (1, "offline_unverified", []))
        self.assertEqual(self.app(view)["rows"], ["默认后行 => stop  ", "默认前行 => start"])
        self.assertEqual(self.app(view)["max_ms"], 12000)
        self.assertFalse(self.path.exists())
        self.assertNotIn("token", json.dumps(view))
        self.assertNotIn(RESERVED, json.dumps(view))

    def test_save_ordered_rows_reupload_empty_disable_and_targeted_restore(self):
        rows = "用户后行 => stop  \n用户前行 => start"
        view = self.save({"LX06-DEMO-CTL": rows, "LX06-LOCAL-CHANNEL": "", "小爱通道唤醒词": ""})
        self.assertEqual(self.app(view)["rows"], rows.split("\n"))
        self.assertEqual(self.app(view, "other")["rows"], ["另外 => run"])
        self.assertEqual(json.loads(self.stored()[RESERVED])["LX06-DEMO-CTL"], rows)
        before = self.path.read_bytes()
        self.write_script(HEADER.replace("默认后行", "新默认后行"))
        self.assertEqual(self.app(self.invoke("ctl-show"))["rows"], rows.split("\n"))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.app(self.save({"LX06-DEMO-CTL": ""}))["rows"], [])
        self.assertEqual(self.app(self.restore(["LX06-DEMO-CTL"]))["rows"][0], "新默认后行 => stop  ")
        self.assertEqual(self.stored()[RESERVED], '{"LX06-LOCAL-CHANNEL":"","小爱通道唤醒词":""}')
        self.restore(["LX06-LOCAL-CHANNEL", "小爱通道唤醒词"])
        self.assertNotIn(RESERVED, self.stored())
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_multi_app_scope_and_orphan_override_survives_reupload(self):
        self.save({"LX06-OTHER-CTL": "保留 => user"})
        before = self.path.read_bytes()
        self.write_script(HEADER.replace("demo,other", "demo"))
        view = self.invoke("ctl-show")
        self.assertEqual([a["app"] for a in view["apps"]], ["demo"])
        self.assertIn("LX06-OTHER-CTL", view["overridden"])
        self.assertEqual(self.path.read_bytes(), before)
        self.save({"LX06-OTHER-CTL": "新值 => go"}, rc=2)
        self.assertEqual(self.path.read_bytes(), before)
        self.write_script()
        self.assertEqual(self.app(self.invoke("ctl-show"), "other")["rows"], ["保留 => user"])
        self.write_script(HEADER.replace("demo,other", "demo"))
        self.restore(["LX06-OTHER-CTL"])
        self.assertNotIn(RESERVED, self.stored())

    def test_timings_zero_legacy_priority_independent_control_and_empty_channels(self):
        view = self.save({"LX06-DEMO-CTL-WINDOW-MAX-MS": "0", "LX06-DEMO-CTL-WINDOW-START-MS": "1",
                          "LX06-CHANNEL-WINDOW-MAX-MS": "14000", "LX06-CHANNEL-WINDOW-START-MS": "20000",
                          "LX06-DEMO-CTL-TIMEOUT": "end", "LX06-LOCAL-CHANNEL": "", "小爱通道唤醒词": ""})
        self.assertEqual((self.app(view)["start_ms"], self.app(view)["max_ms"], self.app(view)["timeout"]), (1000, 10000, "end"))
        self.assertEqual(view["channel"], dict(local="", official="", start_ms=15000, max_ms=14000))
        self.assertEqual((self.app(view, "other")["start_ms"], self.app(view, "other")["max_ms"]), (5000, 10000))
        view = self.restore(["LX06-DEMO-CTL-WINDOW-MAX-MS"])
        self.assertEqual(self.app(view)["max_ms"], 12000)

    def test_original_show_save_run_forget_preserves_whole_record_and_secret(self):
        # Escaped opaque value bytes must not be decoded/re-encoded by CTL edits.
        self.record(b'{"model":"user model","opaque":"fixture_opaque_\\u0078","retired":"keep"}')
        self.save({"LX06-DEMO-CTL": "用户 => go"})
        self.assertIn(b'"opaque":"fixture_opaque_\\u0078"', self.path.read_bytes())
        shown = self.invoke("show")
        self.assertEqual(shown["values"], {"model": "user model"})
        self.invoke("save", dict(action="save", values=dict(model="edited", opaque="")))
        obj = self.stored()
        self.assertEqual((obj["model"], obj["opaque"], obj["retired"]), ("edited", "fixture_opaque_x", "keep"))
        self.assertEqual(self.app(self.invoke("ctl-show"))["rows"], ["用户 => go"])
        # Run only a synthetic interpreter command, never the script body.
        child = subprocess.run([str(self.binary), "run", str(self.script), "python3", "-c",
                                "import os; assert os.environ['DEMO_MODEL']=='edited'; "
                                "assert os.environ['DEMO_OPAQUE']=='fixture_opaque_x'; "
                                "assert 'lx06_ctl_v1' not in os.environ"], capture_output=True)
        self.assertEqual((child.returncode, child.stdout, child.stderr), (0, b"", b""))
        self.restore(["LX06-DEMO-CTL"])
        self.assertEqual(self.stored()["opaque"], "fixture_opaque_x")
        self.invoke("forget")
        self.assertFalse(self.path.exists())

    def test_long_ctl_value_can_coexist_with_original_helper_fields(self):
        rows = "\n".join(f"第{i}句 => go value={i}" for i in range(100))
        self.assertGreater(len(rows.encode()), 2048)
        self.save({"LX06-DEMO-CTL": rows})
        self.invoke("save", dict(action="save", values=dict(model="next", opaque="")))
        self.assertEqual(self.app(self.invoke("ctl-show"))["rows"], rows.split("\n"))
        self.assertEqual(self.invoke("show")["values"], {"model": "next"})

    def test_rejects_bad_requests_without_mutation_or_private_error_values(self):
        self.save({"LX06-DEMO-CTL": "用户 => go"})
        before = self.path.read_bytes()
        invalid = [b'{"version":1,"values":{}}', b'{"version":"1","values":{"LX06-DEMO-CTL":""}}',
                   b'{"version":2,"values":{"LX06-DEMO-CTL":""}}', b'{"version":1,"version":1,"values":{}}',
                   b'{"version":1,"values":{"LX06-DEMO-CTL":"","LX06-DEMO-CTL":""}}',
                   b'{"version":1,"values":{"LX06-DEMO-CTL":[]}}',
                   b'{"version":1,"values":{"LX06-\\u0044EMO-CTL":""}}',
                   b'{"version":1,"values":{"LX06-DEMO-CTL":"\\u0000"}}',
                   b'{"version":1,"values":{"LX06-DEMO-CTL":"\\ud800"}}',
                   b'{"version":1,"values":{"LX06-DEMO-CTL":"\xff"}}',
                   b'{"version":1,"values":{"LX06-DEMO-CTL":""}}\0', b"x"*8193]
        for raw in invalid:
            with self.subTest(raw=raw[:75]):
                self.invoke("ctl-save", raw, rc=2)
                self.assertEqual(self.path.read_bytes(), before)
        for key, value in [("LX06-PHONE-TOKEN", "fixture_opaque_input"), ("LX06-PHONE-HOST", "fixture_opaque_input"),
                           ("LX06-PHONE-APPS", "demo"), ("CONTROL", "old"), ("LX06-DEMO-AUDIO", "mic=open"),
                           ("LX06-DEMO-CTL", "a => flow:pending"), ("LX06-DEMO-CTL", "a => go\n"),
                           ("LX06-DEMO-CTL", "去{query} => go"), ("LX06-DEMO-BARGEIN", "a\nb"),
                           ("LX06-DEMO-CTL-TIMEOUT", "invalid"), ("LX06-DEMO-CTL-WINDOW-MS", "4294967296"),
                           ("LX06-EXIT-DEMO", ""), ("LX06-HANGUP-DEMO", " | ")]:
            with self.subTest(key=key):
                self.save({key: value}, rc=2)
                self.assertEqual(self.path.read_bytes(), before)
        for data in (dict(version=1, keys=[]), dict(version=1, keys=["LX06-DEMO-CTL"]*2),
                     dict(version=1, keys=["LX06-PHONE-TOKEN"]), dict(version=1, keys="LX06-DEMO-CTL"),
                     dict(version=1, keys=[None]), dict(version=1, keys=["LX06-DEMO-CTL"], extra=True)):
            self.invoke("ctl-restore", data, rc=2)
            self.assertEqual(self.path.read_bytes(), before)

    def test_complete_budget_candidate_limit_and_public_output_failure_are_atomic(self):
        self.save({"LX06-LOCAL-CHANNEL": "old"})
        before = self.path.read_bytes()
        self.save({"LX06-DEMO-CTL": "|".join(f"词{i}" for i in range(128))+" => go"}, rc=2)  # plus EXIT = 129
        self.assertEqual(self.path.read_bytes(), before)
        self.save({"LX06-LOCAL-CHANNEL": "x"*8192}, rc=2)
        self.assertEqual(self.path.read_bytes(), before)
        # Existing unrelated bytes count against the SAME complete file budget.
        self.record(json.dumps(dict(pad="x"*7900), separators=(",", ":")).encode())
        before = self.path.read_bytes()
        self.save({"LX06-DEMO-CTL": "\n".join(f"第{i}句 => go" for i in range(40))}, rc=2)
        self.assertEqual(self.path.read_bytes(), before)
        # Public effective defaults + user's row list can overflow stdout even
        # when only overrides would fit disk. Refuse before rename.
        self.record(b'{"retired":"keep"}')
        self.write_script(HEADER + "# LX06-LOCAL-CHANNEL: " + "a"*5000 + "\n")
        before = self.path.read_bytes()
        self.save({"小爱通道唤醒词": "b"*4000}, rc=2)
        self.assertEqual(self.path.read_bytes(), before)

    def test_schema_reserved_collision_and_untrusted_script_record_nodes_refuse(self):
        bad_schema = json.loads(json.dumps(SCHEMA))
        bad_schema["fields"].append(dict(name=RESERVED, label="Collision", type="textarea"))
        self.write_script(schema=bad_schema)
        self.invoke("ctl-show", rc=2)
        self.invoke("show", rc=2)
        self.assertFalse(self.path.exists())
        self.write_script()
        self.script.chmod(0o622)
        self.invoke("ctl-show", rc=2)
        self.script.chmod(0o600)
        for raw in (b'{"lx06_ctl_v1":"not json"}', b'{"a":"x","a":"y"}', b'{"a":1}',
                    b'{"a":"x"}\0', b'{"a":"\\u0000"}'):
            self.record(raw)
            self.invoke("ctl-show", rc=2)
            self.save({"LX06-DEMO-CTL": "a => go"}, rc=2)
            self.assertEqual(self.path.read_bytes(), raw)
        self.path.unlink()
        target = self.work / "symlink-target"
        target.write_text("{}")
        self.path.symlink_to(target)
        self.invoke("ctl-show", rc=2)
        self.assertEqual(target.read_text(), "{}")

    def test_same_lock_rejects_ctl_schema_save_and_forget_then_retry_retains_all(self):
        self.save({"LX06-DEMO-CTL": "用户 => go"})
        before = self.path.read_bytes()
        with (self.store / ".lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.save({"LX06-DEMO-CTL": "新值 => go"}, rc=2)
            self.invoke("save", dict(action="save", values=dict(model="edited", opaque="")), rc=2)
            self.invoke("forget", rc=2)
            self.assertEqual(self.path.read_bytes(), before)
        self.invoke("save", dict(action="save", values=dict(model="edited", opaque="")))
        self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertEqual(self.stored()["model"], "edited")
        self.assertEqual(self.app(self.invoke("ctl-show"))["rows"], ["用户 => go"])

    def test_metadata_only_legacy_empty_and_guarded_build(self):
        self.write_script("# LX06-AUDIO-MODE: cloud-e2e\n# CONTROL: unchanged\n# QUESTION: unchanged\n", schema=None)
        view = self.invoke("ctl-show")
        self.assertEqual(view["apps"], [])
        self.assertEqual(view["overridden"], [])
        flags = [f for f in self.flags if not f.startswith("-DLX06_SETTINGS_DRAFT_FIXTURE=")]
        result = subprocess.run([*flags, *self.sources, "-o", str(self.work / "refused")], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"exclude from production", result.stderr)

    def test_single_app_legacy_uses_same_saved_overrides_across_multi_app_reupload(self):
        header = ("# LX06-AUDIO-MODE: phone-bridge\n# LX06-PHONE-APP: doubao\n"
                  "# LX06-HANGUP-DOUBAO: 挂断\n")
        self.write_script(header)
        view = self.invoke("ctl-show")
        self.assertEqual(self.app(view, "doubao")["rows"], [])
        self.assertFalse(self.path.exists())
        self.save({"LX06-DOUBAO-CTL": "用户说法 => action"})
        self.invoke("save", dict(action="save", values=dict(model="user model", opaque="fixture_opaque")))
        before = self.path.read_bytes()
        multi = header.replace("# LX06-PHONE-APP: doubao\n", "# LX06-PHONE-APPS: doubao,other\n")
        self.write_script(multi + "# LX06-OTHER-CTL: 另外 => action\n")
        shown = self.invoke("ctl-show")
        self.assertEqual(self.app(shown, "doubao")["rows"], ["用户说法 => action"])
        self.assertEqual(self.app(shown, "other")["rows"], ["另外 => action"])
        self.assertEqual(self.path.read_bytes(), before)
        self.write_script(header)
        self.restore(["LX06-DOUBAO-CTL"])
        self.assertEqual(self.app(self.invoke("ctl-show"), "doubao")["rows"], [])
        self.assertEqual(self.stored()["model"], "user model")
        self.assertEqual(self.stored()["opaque"], "fixture_opaque")

    def test_typed_declaration_failures_are_rejected_before_ctl_store_rename(self):
        self.save({"LX06-DEMO-CTL": "用户 => action"})
        before = self.path.read_bytes()
        for declaration in ("# LX06-DEMO-AUDIO: mic=input\n", "# LX06-DEMO-AUDIO: ring=open,ring=close\n",
                            "# LX06-HANGUP-DEMO:\n", "# LX06-HANGUP-DEMO: 挂断|\n"):
            self.write_script(HEADER + declaration)
            self.assertEqual(self.invoke("ctl-show", rc=2)["message"], "invalid_or_unavailable_ctl_configuration")
            self.assertEqual(self.save({"LX06-DEMO-CTL-TIMEOUT": "end"}, rc=2)["message"], "invalid_or_unavailable_ctl_configuration")
            self.assertEqual(self.path.read_bytes(), before)
        # Syntax success is not caps approval: the offline helper cannot know
        # whether this declared App has mic capability or a live hook.
        self.write_script(HEADER + "# LX06-DEMO-AUDIO: mic=open\n# LX06-WORKFLOW-DEMO: flow:pending\n")
        self.assertEqual(self.invoke("ctl-show")["status"], "offline_unverified")
        self.assertEqual(self.path.read_bytes(), before)

    def test_top_level_metadata_failures_preserve_record_and_legacy_modes_still_work(self):
        self.save({"LX06-DEMO-CTL": "用户 => action"})
        before = self.path.read_bytes()
        for declaration in ("# LX06-BRIDGE: off\n", "# LX06-BRIDGE: on\n# LX06-BRIDGE-PROTO: 1.0\n",
                            "# LX06-BRIDGE: on\n# LX06-AUDIO-MODE: account-text\n",
                            "# LX06-BRIDGE: on\n# LX06-PHONE-PORT: 65536\n"):
            self.write_script(HEADER + declaration)
            self.invoke("ctl-show", rc=2)
            self.save({"LX06-DEMO-CTL-TIMEOUT": "end"}, rc=2)
            self.restore(["LX06-DEMO-CTL"], rc=2)
            self.assertEqual(self.path.read_bytes(), before)
        # Unknown/missing mode preserves the old fallback, never starts a
        # bridge. Original schema show/save/run still has the original shape.
        for mode in ("cloud-e2e", "account-text", "action", "future-mode"):
            self.write_script("# LX06-AUDIO-MODE: " + mode + "\n")
            self.assertEqual(self.invoke("ctl-show")["apps"], [])
            self.assertEqual(self.invoke("show")["values"], {"model": "script default"})
            self.assertEqual(self.path.read_bytes(), before)
        self.write_script(HEADER + "# LX06-AUDIO-MODE: future-mode\n")
        self.assertEqual(self.app(self.invoke("ctl-show"))["rows"], ["用户 => action"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_generated_placeholder_script_save_reupload_restore_never_persists_endpoints(self):
        example = ROOT / "kws/lx06-installer/scripts/examples/bridge/qishui.draft.sh"
        # Place the synthetic extension before the inert executable body.
        # The checked-in generator/example remains byte-identical.
        header = example.read_text().removesuffix("exit 2\n")
        self.write_script(header)
        shown = self.invoke("ctl-show")
        self.assertEqual(len(self.app(shown, "qishui")["rows"]), 15)
        self.assertFalse(self.path.exists())
        self.save({"LX06-QISHUI-CTL": "合成说法 => control op=pause"})
        self.invoke("save", dict(action="save", values=dict(model="retained", opaque="fixture_opaque")))
        before = self.path.read_bytes()
        self.write_script(header.replace("# LX06-PHONE-APPS: qishui", "# LX06-PHONE-APPS: doubao,qishui") +
                          "# LX06-HANGUP-DOUBAO: 挂断\n# LX06-DOUBAO-AUDIO: mic=open,speaker=open,ring=open\n")
        shown = self.invoke("ctl-show")
        self.assertEqual([a["app"] for a in shown["apps"]], ["doubao", "qishui"])
        self.assertEqual(self.app(shown, "qishui")["rows"], ["合成说法 => control op=pause"])
        self.assertEqual(self.path.read_bytes(), before)
        self.restore(["LX06-QISHUI-CTL"])
        self.assertEqual(len(self.app(self.invoke("ctl-show"), "qishui")["rows"]), 15)
        self.assertEqual(self.stored(), {"model": "retained", "opaque": "fixture_opaque"})
        for private in ("@@HOST@@", "@@PORT@@", "@@TOKEN@@", "PHONE-", "BRIDGE-PROTO"):
            self.assertNotIn(private, json.dumps(shown))
            self.assertNotIn(private, self.path.read_text())

    def test_sanitized_helper_and_io_failure_statuses(self):
        sanitized = self.work / "helper-sanitized"
        subprocess.run([*self.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                        "-fno-pie", "-no-pie", *self.sources, "-o", str(sanitized)], check=True, capture_output=True)
        for cmd, data in (("ctl-show", None), ("ctl-save", dict(version=1, values={"LX06-DEMO-CTL": "去{query} => go dest={query}"})),
                          ("ctl-restore", dict(version=1, keys=["LX06-DEMO-CTL"])),
                          ("save", dict(action="save", values=dict(model="edited", opaque="")))):
            self.invoke(cmd, data, binary=sanitized)
        wrapper = self.work / "fault.c"
        wrapper.write_text('''#define _GNU_SOURCE
#include <unistd.h>
#include <sys/stat.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
int __real_fsync(int);
int __real_renameat(int,const char*,int,const char*);
int __wrap_fsync(int fd) {
    const char *f=getenv("LX06_HELPER_TEST_FAULT");struct stat s;
    if(f&&!fstat(fd,&s)&&((!strcmp(f,"directory")&&S_ISDIR(s.st_mode))||
        (!strcmp(f,"file")&&S_ISREG(s.st_mode)))) { errno=EIO;return -1; }
    return __real_fsync(fd);
}
int __wrap_renameat(int a,const char*b,int c,const char*d) {
    const char *f=getenv("LX06_HELPER_TEST_FAULT");
    if(f&&!strcmp(f,"rename")) {errno=EIO;return -1;}
    return __real_renameat(a,b,c,d);
}
''')
        fault = self.work / "helper-fault"
        subprocess.run([*self.flags, *self.sources, str(wrapper), "-Wl,--wrap=fsync", "-Wl,--wrap=renameat",
                        "-o", str(fault)], check=True, capture_output=True)
        self.save({"LX06-DEMO-CTL": "旧值 => go"})
        before = self.path.read_bytes()
        for name in ("file", "rename"):
            self.save({"LX06-DEMO-CTL": "新值 => go"}, binary=fault, rc=2,
                      env=dict(os.environ, LX06_HELPER_TEST_FAULT=name))
            self.assertEqual(self.path.read_bytes(), before)
        error = self.save({"LX06-DEMO-CTL": "新值 => go"}, binary=fault, rc=3,
                          env=dict(os.environ, LX06_HELPER_TEST_FAULT="directory"))
        self.assertEqual(error["message"], "durability_uncertain")
        self.assertEqual(self.app(self.invoke("ctl-show"))["rows"], ["新值 => go"])
        # Legacy schema save also reports the post-rename uncertainty distinctly.
        self.invoke("save", dict(action="save", values=dict(model="uncertain", opaque="")), binary=fault, rc=3,
                    env=dict(os.environ, LX06_HELPER_TEST_FAULT="directory"))
        self.assertEqual(self.stored()["model"], "uncertain")
        self.assertEqual(list(self.store.glob("." + self.script.name + ".*.new")), [])


if __name__ == "__main__":
    unittest.main()
