"""T21 native isolated slice. Only synthetic files in private temporary dirs."""
import ctypes as C
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
EVIDENCE = ROOT / "docs/plan/parallel-evidence/a/settings-draft"
COMMON = ROOT / "kws/lx06-installer/runtime/common"
JSON = ROOT / "kws/lx06-installer/runtime/doubao/src"


class Entry(C.Structure):
    _fields_ = [("key", C.c_char * 81), ("offset", C.c_uint16), ("overridden", C.c_ubyte)]


class Config(C.Structure):
    _fields_ = [("arena", C.c_char * 8193), ("entries", Entry * 128),
                ("used", C.c_size_t), ("count", C.c_size_t),
                ("apps", (C.c_char * 33) * 16), ("app_count", C.c_size_t)]


class Override(C.Structure):
    _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]


class Arg(C.Structure):
    _fields_ = [("key", C.c_char * 81), ("ref", C.c_char * 17),
                ("offset", C.c_size_t), ("length", C.c_size_t)]


class Row(C.Structure):
    _fields_ = [("op", C.c_char * 81), ("refs", (C.c_char * 17) * 4),
                ("ref_count", C.c_size_t), ("arg_count", C.c_size_t),
                ("phrase_count", C.c_size_t), ("args", Arg * 32)]


class Control(C.Structure):
    _fields_ = [("start_ms", C.c_uint), ("max_ms", C.c_uint), ("enabled", C.c_int),
                ("end_on_timeout", C.c_int), ("bargein", C.c_char_p),
                ("exit", C.c_char_p), ("hangup", C.c_char_p)]


EDIT = C.CFUNCTYPE(C.c_int, C.c_char_p, C.POINTER(C.c_char), C.c_void_p)


class NativeConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="lane-a-ctl-native-")
        cls.work = Path(cls.tmp.name)
        cls.store = cls.work / "settings"
        cls.store.mkdir(mode=0o700)
        flags = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                 "-DLX06_SETTINGS_DRAFT_FIXTURE=1", f'-DLX06_SETTINGS_DIR="{cls.store}"',
                 "-I" + str(EVIDENCE), "-I" + str(COMMON), "-I" + str(JSON)]
        cls.flags = flags
        cls.sources = [str(EVIDENCE / "ctl-config.c"), str(EVIDENCE / "ctl-store.c")]
        subprocess.run([*flags, "-shared", "-fPIC", *cls.sources, "-o", str(cls.work / "ctl.so")],
                       check=True, capture_output=True)
        cls.helper = cls.work / "original-settings"
        subprocess.run(["gcc", "-O2", f'-DLX06_SETTINGS_DIR="{cls.store}"',
                        str(ROOT / "kws/lx06-installer/runtime/model-adapter/script-settings.c"),
                        "-o", str(cls.helper)], check=True, capture_output=True)
        cls.lib = C.CDLL(str(cls.work / "ctl.so"))
        cls.lib.cfg_parse.argtypes = [C.c_char_p, C.c_size_t, C.POINTER(Config)]
        cls.lib.cfg_effective.argtypes = [C.POINTER(Config), C.POINTER(Override), C.c_size_t, C.POINTER(Config)]
        cls.lib.cfg_parse_row.argtypes = [C.c_char_p, C.POINTER(Row)]
        cls.lib.cfg_value.argtypes = [C.POINTER(Config), C.c_char_p]
        cls.lib.cfg_value.restype = C.c_char_p
        cls.lib.cfg_ctl_row.argtypes = [C.POINTER(Config), C.c_char_p, C.c_size_t]
        cls.lib.cfg_ctl_row.restype = C.c_char_p
        cls.lib.cfg_control_view.argtypes = [C.POINTER(Config), C.c_char_p, C.POINTER(Control)]
        cls.lib.cfg_channel_timing.argtypes = [C.POINTER(Config), C.POINTER(C.c_uint), C.POINTER(C.c_uint)]
        cls.lib.cfg_require_exit.argtypes = [C.POINTER(Config), C.c_char_p, C.c_int]
        cls.lib.cfg_store_transaction.argtypes = [C.c_int, C.c_char_p, EDIT, C.c_void_p]
        cls.lib.cfg_store_transaction_locked.argtypes = [C.c_int, C.c_int, C.c_char_p, EDIT, C.c_void_p]
        cls.lib.cfg_store_read.argtypes = [C.c_int, C.c_char_p, C.POINTER(C.c_char)]
        spec = importlib.util.spec_from_file_location(
            "ctl_k4", ROOT / "docs/plan/parallel-contracts-20261110/K4/settings_stub.py")
        cls.k4 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.k4)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def parse(self, header):
        raw = header.encode() if isinstance(header, str) else header
        out = Config()
        self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(out)), 0)
        return out

    def effective(self, config, overrides):
        pairs = [(k.encode(), v.encode()) for k, v in overrides.items()]
        args = (Override * len(pairs))(*(Override(k, v) for k, v in pairs))
        result = Config()
        self.assertEqual(self.lib.cfg_effective(C.byref(config), args, len(args), C.byref(result)), 0)
        return result

    def control(self, c, app="demo"):
        result = Control()
        self.assertEqual(self.lib.cfg_control_view(C.byref(c), app.encode(), C.byref(result)), 0)
        return result

    def rows(self, c, app="demo"):
        result = []
        for i in range(129):
            row = self.lib.cfg_ctl_row(C.byref(c), app.encode(), i)
            if row is None:
                return result
            result.append(row.decode())
        self.fail("unbounded rows")

    def test_native_multi_app_rows_raw_order_and_no_ctl_for_legacy(self):
        c = self.parse("# LX06-DEMO-CTL: 后一句 => stop  \n# LX06-PHONE-APPS: demo,other\n"
                       "# LX06-OTHER-CTL: 另外 => go\n# LX06-DEMO-CTL: 前一句 => start\n")
        self.assertEqual([bytes(c.apps[i]).rstrip(b"\0") for i in range(c.app_count)], [b"demo", b"other"])
        self.assertEqual(self.rows(c), ["后一句 => stop  ", "前一句 => start"])
        self.assertEqual(self.rows(c, "other"), ["另外 => go"])
        c = self.parse("# LX06-PHONE-APPS: demo\n# CONTROL: unchanged\n# QUESTION: unchanged\n")
        self.assertEqual((self.rows(c), self.control(c).enabled, self.control(c).bargein), ([], 0, b""))
        self.assertNotEqual(self.lib.cfg_control_view(C.byref(c), b"unknown", C.byref(Control())), 0)

    def test_same_key_repeated_is_ordered_not_dictionary_overwrite(self):
        c = self.parse("# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: 一句 => go\n"
                       "# LX06-DEMO-CTL: 一句 => go\n")
        self.assertEqual(self.rows(c), ["一句 => go", "一句 => go"])
        # Cross-row duplicate/conflict checks are save-time matcher consumers,
        # not metadata parser deduplication that silently changes the data.

    def test_whole_list_replacement_reupload_and_restore_default(self):
        old = self.parse("# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: 默认 => go\n")
        user = {"LX06-DEMO-CTL": "用户后行 => stop  \n用户前行 => start", "LX06-LOCAL-CHANNEL": ""}
        e = self.effective(old, user)
        self.assertEqual(self.rows(e), user["LX06-DEMO-CTL"].splitlines())
        self.assertTrue(all(e.entries[i].overridden for i in range(e.count) if e.entries[i].key == b"LX06-DEMO-CTL"))
        new = self.parse("# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: 新默认 => new\n")
        self.assertEqual(self.rows(self.effective(new, user)), self.rows(e))
        self.assertEqual(self.rows(self.effective(new, {"LX06-DEMO-CTL": ""})), [])
        self.assertFalse(self.control(self.effective(new, {"LX06-DEMO-CTL": ""})).enabled)
        self.assertEqual(self.rows(self.effective(new, {})), ["新默认 => new"])
        self.assertEqual(self.rows(old), ["默认 => go"])

    def test_timing_parity_with_k4_and_control_does_not_inherit_channel(self):
        rng = random.Random(2111)
        for _ in range(100):
            values = {k: rng.choice([0, 1, 2999, 3000, 10000, 15001, 4294967295])
                      for k in ("channel_start_ms", "channel_max_ms", "ctl_start_ms", "ctl_max_ms", "ctl_legacy_ms")}
            keys = {"channel_start_ms": "LX06-CHANNEL-WINDOW-START-MS",
                    "channel_max_ms": "LX06-CHANNEL-WINDOW-MAX-MS",
                    "ctl_start_ms": "LX06-DEMO-CTL-WINDOW-START-MS",
                    "ctl_max_ms": "LX06-DEMO-CTL-WINDOW-MAX-MS", "ctl_legacy_ms": "LX06-DEMO-CTL-WINDOW-MS"}
            c = self.parse("# LX06-PHONE-APPS: demo\n" + "".join(f"# {keys[k]}: {v}\n" for k, v in values.items()))
            start, maximum = C.c_uint(), C.c_uint()
            self.lib.cfg_channel_timing(C.byref(c), C.byref(start), C.byref(maximum))
            ctl = self.control(c)
            oracle = self.k4.effective_stub(values, {})
            self.assertEqual((start.value, maximum.value, ctl.start_ms, ctl.max_ms),
                             tuple(oracle[k] for k in ("channel_start_ms", "channel_max_ms", "ctl_start_ms", "ctl_max_ms")))
        c = self.parse("# LX06-PHONE-APPS: demo\n# LX06-CHANNEL-WINDOW-MAX-MS: 14000\n"
                       "# LX06-DEMO-CTL-WINDOW-MS: 12000\n")
        self.assertEqual((self.control(c).start_ms, self.control(c).max_ms), (5000, 12000))
        c = self.effective(c, {"LX06-DEMO-CTL-WINDOW-MAX-MS": "0"})
        self.assertEqual(self.control(c).max_ms, 10000)

    def test_scalar_conflicts_bad_unicode_partial_header_and_capacity_preserve_output(self):
        invalid = [b"# LX06-PHONE-APPS: demo", b"# LX06-PHONE-APPS: demo,,other\n",
                   b"# LX06-PHONE-APPS: demo,demo\n", b"# LX06-PHONE-APPS: Demo\n",
                   b"# LX06-LOCAL-CHANNEL: a\n# LX06-LOCAL-CHANNEL: b\n",
                   b"# LX06-PHONE-TOKEN: \xff\n", b"# LX06-PHONE-TOKEN: \xc0\x80\n",
                   b"# LX06-PHONE-TOKEN: a\0b\n", b"# LX06-DEMO-CTL-TIMEOUT: invalid\n",
                   b"# LX06-DEMO-CTL-WINDOW-MS: 4294967296\n",
                   b"# LX06-DEMO-CTL-WINDOW-MS: -1\n", b"#" * 8193]
        for raw in invalid:
            out = Config()
            C.memset(C.byref(out), 0x5a, C.sizeof(out))
            before = bytes(out)
            with self.subTest(kind=raw[:30]):
                self.assertNotEqual(self.lib.cfg_parse(raw, len(raw), C.byref(out)), 0)
                self.assertEqual(bytes(out), before)

    def test_declarations_are_data_stop_at_body_and_keep_private_fields_private(self):
        c = self.parse("#!/bin/sh\n# LX06-PHONE-APPS: demo\n# LX06-PHONE-TOKEN: fixture_opaque\n"
                       "# LX06-LOCAL-CHANNEL:\n# 小爱通道唤醒词:\nexit 2\n# LX06-DEMO-CTL: ignored => go\n")
        self.assertEqual(self.rows(c), [])
        self.assertEqual(self.lib.cfg_value(C.byref(c), "小爱通道唤醒词".encode()), b"")
        self.assertEqual(self.lib.cfg_value(C.byref(c), b"LX06-LOCAL-CHANNEL"), b"")
        # Token remains private input to B's future connection consumer. The
        # public control view never contains token or a dump of the config.
        self.assertEqual(self.lib.cfg_value(C.byref(c), b"LX06-PHONE-TOKEN"), b"fixture_opaque")
        self.assertNotIn(b"fixture_opaque", repr(self.control(c)).encode())

    def test_structured_ctl_syntax_refs_and_argument_offsets(self):
        raw = "去{query}|导航到{query} => go dest={query} search_only=false".encode()
        row = Row()
        self.assertEqual(self.lib.cfg_parse_row(raw, C.byref(row)), 0)
        self.assertEqual((row.op, row.ref_count, row.arg_count, row.phrase_count), (b"go", 1, 2, 2))
        self.assertEqual(row.args[0].ref, b"query")
        self.assertEqual(raw[row.args[1].offset:row.args[1].offset+row.args[1].length], b"false")
        # Matching and typed params still belong to K1 and B K3 respectively.
        bad = [" => go", "a||b => go", "a|a => go", "a| => go", "a =>", "a => go x=",
               "去{query} => go", "去{query}|另一句 => go dest={query}", "a => go x={query}",
               "去{query} => go x={query} x={query}", "去{bad1} => go x={bad1}",
               "去{query} => go x=pre{query}", "a => go x='a b'", "a => go x=\\a",
               "a => go\nb => go", "a => go => stop", "a" * 160 + " => go"]
        for item in bad:
            C.memset(C.byref(row), 0x5a, C.sizeof(row))
            before = bytes(row)
            with self.subTest(row=item):
                self.assertNotEqual(self.lib.cfg_parse_row(item.encode(), C.byref(row)), 0)
            self.assertEqual(bytes(row), before)
        self.assertEqual(self.lib.cfg_parse_row("一句 => flow:候选".encode(), C.byref(row)), -3)

    def test_override_validation_and_arena_capacity_are_atomic(self):
        c = self.parse("# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: 默认 => go\n")
        for pairs in ([Override(b"LX06-DEMO-CTL", b"a => flow:unaccepted")],
                      [Override(b"LX06-DEMO-CTL", b"a => go\n")],
                      [Override(b"LX06-LOCAL-CHANNEL", b"a"), Override(b"LX06-LOCAL-CHANNEL", b"b")],
                      [Override(b"not-known", b"x")],
                      [Override(b"LX06-PHONE-TOKEN", b"")],
                      [Override(b"LX06-PHONE-TOKEN", b"fixture_opaque")],
                      [Override(b"LX06-LOCAL-CHANNEL", b"x" * 8192)]):
            args = (Override * len(pairs))(*pairs)
            before = bytes(c)
            self.assertNotEqual(self.lib.cfg_effective(C.byref(c), args, len(args), C.byref(c)), 0)
            self.assertEqual(bytes(c), before)

    def test_required_exit_uses_session_mode_without_app_specific_defaults(self):
        c = self.parse("# LX06-PHONE-APPS: demo,other\n# LX06-EXIT-DEMO: 退出\n# LX06-HANGUP-OTHER: 挂断\n")
        self.assertEqual(self.lib.cfg_require_exit(C.byref(c), b"demo", 0), 0)
        self.assertNotEqual(self.lib.cfg_require_exit(C.byref(c), b"demo", 1), 0)
        self.assertEqual(self.lib.cfg_require_exit(C.byref(c), b"other", 1), 0)
        self.assertNotEqual(self.lib.cfg_require_exit(C.byref(c), b"other", 0), 0)
        self.assertNotEqual(self.lib.cfg_require_exit(C.byref(c), b"absent", 0), 0)

    def test_existing_generator_examples_feed_native_parser_without_template_copies(self):
        examples = ROOT / "kws/lx06-installer/scripts/examples/bridge"
        for profile, app, count in (("qishui", "qishui", 15), ("navigation", "amap", 4)):
            # Keep unresolved endpoint placeholders: they are declaration data.
            header = (examples / (profile + ".draft.sh")).read_text()
            c = self.parse(header)
            self.assertEqual(len(self.rows(c, app)), count)
            self.assertEqual(self.lib.cfg_require_exit(C.byref(c), app.encode(), 0), 0)

    def test_candidate_budget_includes_exit_and_each_apps_scope_is_independent(self):
        phrases = "|".join(f"词{i}" for i in range(128))
        header = "# LX06-PHONE-APPS: demo,other\n# LX06-DEMO-CTL: " + phrases + " => go\n"
        self.assertEqual(self.control(self.parse(header)).enabled, 1)
        raw = (header + "# LX06-EXIT-DEMO: 退出\n").encode()
        self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(Config())), -2)
        # Other app's exit doesn't consume demo's candidate capacity.
        self.parse(header + "# LX06-EXIT-OTHER: 退出\n")

    def record(self, name, data):
        path = self.store / (name + ".json")
        path.write_bytes(data)
        path.chmod(0o600)
        return path

    def transaction(self, name, edit):
        errors = []
        @EDIT
        def callback(raw, dest, ctx):
            try:
                next_raw = edit(raw)
                if next_raw is None:
                    return -1
                if len(next_raw) > 8192:
                    return -1
                C.memmove(dest, next_raw + b"\0", len(next_raw)+1)
                return 0
            except BaseException as e:
                errors.append(e)
                return -1
        fd = self.lib.cfg_store_open(0)
        self.assertGreaterEqual(fd, 0)
        try:
            rc = self.lib.cfg_store_transaction(fd, name.encode(), callback, None)
        finally:
            os.close(fd)
        if errors:
            raise errors[0]
        return rc

    def test_existing_flat_record_preservation_reupload_restore_and_atomic_modes(self):
        initial = b'{"model":"old","opaque":"fixture_opaque","ctl":"user value"}'
        p = self.record("preserve", initial)
        inode = p.stat().st_ino
        self.assertEqual(self.transaction("preserve", lambda raw: raw), 0)
        self.assertEqual(p.stat().st_ino, inode)
        def change(raw):
            obj = json.loads(raw)
            self.assertEqual(obj["opaque"], "fixture_opaque")
            obj["ctl"] = "explicit user edit"
            return json.dumps(obj, separators=(",", ":")).encode()
        self.assertEqual(self.transaction("preserve", change), 0)
        self.assertEqual(json.loads(p.read_bytes()), dict(model="old", opaque="fixture_opaque", ctl="explicit user edit"))
        def restore(raw):
            obj = json.loads(raw)
            del obj["ctl"]  # Only remove this override, retaining other fields.
            return json.dumps(obj, separators=(",", ":")).encode()
        self.assertEqual(self.transaction("preserve", restore), 0)
        self.assertEqual(json.loads(p.read_bytes()), dict(model="old", opaque="fixture_opaque"))
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.store.glob(".preserve.*.new")), [])

    def test_checked_snapshot_and_reused_lock_validate_identity_and_ownership(self):
        raw = C.create_string_buffer(8193)
        calls = []
        @EDIT
        def callback(current, dest, ctx):
            calls.append(current)
            C.memmove(dest, b'{"model":"locked"}\0', 19)
            return 0
        fd = self.lib.cfg_store_open(0)
        self.assertGreaterEqual(fd, 0)
        try:
            self.assertEqual(self.lib.cfg_store_read(fd, b"locked-api", raw), 0)
            self.assertEqual(raw.value, b"{}")
            lock = os.open(self.store / ".lock", os.O_WRONLY | os.O_CREAT, 0o600)
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.assertEqual(self.lib.cfg_store_transaction_locked(fd, lock, b"locked-api", callback, None), 0)
                self.assertEqual(os.fstat(lock).st_nlink, 1)  # caller still owns descriptor
                self.assertEqual(self.lib.cfg_store_read(fd, b"locked-api", raw), 1)
                self.assertEqual(raw.value, b'{"model":"locked"}')
                wrong = os.open(self.work / "not-the-lock", os.O_WRONLY | os.O_CREAT, 0o600)
                try:
                    self.assertEqual(self.lib.cfg_store_transaction_locked(fd, wrong, b"locked-api", callback, None), -1)
                finally:
                    os.close(wrong)
                self.assertEqual(len(calls), 1)
            finally:
                os.close(lock)
        finally:
            os.close(fd)
        untrusted = self.work / "untrusted-dir"
        untrusted.mkdir(mode=0o755)
        fd = os.open(untrusted, os.O_RDONLY | os.O_DIRECTORY)
        try:
            self.assertEqual(self.lib.cfg_store_transaction(fd, b"invalid", callback, None), -1)
            self.assertEqual(self.lib.cfg_store_read(fd, b"invalid", raw), -1)
            self.assertFalse((untrusted / ".lock").exists())
        finally:
            os.close(fd)

    def test_complete_record_exact_8192_budget_and_failed_edits_preserve_bytes(self):
        p = self.record("budget", b'{"opaque":"fixture_opaque"}')
        exact = b'{"pad":"' + b"x" * (8192-10) + b'"}'
        self.assertEqual(len(exact), 8192)
        self.assertEqual(self.transaction("budget", lambda raw: exact), 0)
        self.assertEqual(p.read_bytes(), exact)
        for bad in (exact+b" ", b'{"a":"one","a":"two"}', b'{"a":{}}', b'{"a":1}',
                    b'{"a":"\\u0000"}', b'{"a":"\\ud800"}', b'{"\\u0061":"x"}', b'{"a":"\xff"}'):
            with self.subTest(kind=bad[:24]):
                self.assertEqual(self.transaction("budget", lambda raw: bad), -1)
                self.assertEqual(p.read_bytes(), exact)
        self.assertEqual(self.transaction("budget", lambda raw: None), -1)
        self.assertEqual(p.read_bytes(), exact)

    def test_original_settings_helper_reads_and_saves_adapter_record_without_secret_output(self):
        schema = dict(version=1, title="Synthetic adapter", fields=[
            dict(name="model", label="Model", type="text", default="script default"),
            dict(name="opaque", label="Secret", type="password"),
            dict(name="ctl", label="Synthetic field", type="textarea")],
            actions=[dict(id="save", label="Save", fields=["model", "opaque", "ctl"])])
        script = self.work / "compat.sh"
        script.write_text("#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# " + json.dumps(schema) +
                          "\n# LX06-EXTENSION-END\nexit 2\n")
        script.chmod(0o600)
        p = self.record("compat.sh", b'{"model":"user model","opaque":"fixture_opaque","ctl":"user map"}')
        def edit(raw):
            obj = json.loads(raw)
            obj["ctl"] = "edited map"
            return json.dumps(obj, separators=(",", ":")).encode()
        self.assertEqual(self.transaction("compat.sh", edit), 0)
        env = dict(os.environ)
        env.pop("LX06_EXTENSION_DIR", None)
        shown = subprocess.run([str(self.helper), "show", str(script)], env=env, check=True, capture_output=True)
        public = json.loads(shown.stdout)
        self.assertEqual(public["values"], dict(model="user model", ctl="edited map"))
        self.assertNotIn(b"fixture_opaque", shown.stdout + shown.stderr)
        request = json.dumps(dict(action="save", values=dict(model="changed model", opaque="", ctl="edited map"))).encode()
        saved = subprocess.run([str(self.helper), "save", str(script)], input=request, env=env,
                               check=True, capture_output=True)
        self.assertNotIn(b"fixture_opaque", saved.stdout + saved.stderr)
        self.assertEqual(json.loads(p.read_bytes()), dict(model="changed model", opaque="fixture_opaque", ctl="edited map"))
        # Same schema after reupload: changed default still cannot replace user value.
        schema["fields"][0]["default"] = "new default"
        script.write_text("#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# " + json.dumps(schema) +
                          "\n# LX06-EXTENSION-END\nexit 2\n")
        again = subprocess.run([str(self.helper), "show", str(script)], env=env, check=True, capture_output=True)
        self.assertEqual(json.loads(again.stdout)["values"]["model"], "changed model")

    def test_concurrent_writer_refuses_lock_and_retry_merges_latest_full_record(self):
        p = self.record("concurrent", b'{"initial":"keep"}')
        started_r, started_w = os.pipe()
        release_r, release_w = os.pipe()
        child = os.fork()
        if child == 0:
            os.close(started_r)
            os.close(release_w)
            def edit(raw):
                obj = json.loads(raw)
                obj["first"] = "one"
                os.write(started_w, b"1")
                if os.read(release_r, 1) != b"1":
                    return None
                return json.dumps(obj).encode()
            try:
                rc = self.transaction("concurrent", edit)
            except BaseException:
                rc = -1
            os._exit(0 if rc == 0 else 2)
        os.close(started_w)
        os.close(release_r)
        import select
        try:
            self.assertTrue(select.select([started_r], [], [], 5)[0], "child did not acquire the lock")
            self.assertEqual(os.read(started_r, 1), b"1")
            invoked = []
            def second(raw):
                invoked.append(1)
                obj = json.loads(raw)
                obj["second"] = "two"
                return json.dumps(obj).encode()
            self.assertEqual(self.transaction("concurrent", second), -1)
            self.assertEqual(invoked, [])
        finally:
            os.write(release_w, b"1")
            os.close(release_w)
            os.close(started_r)
            _, status = os.waitpid(child, 0)
        self.assertTrue(os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0)
        self.assertEqual(self.transaction("concurrent", second), 0)
        self.assertEqual(json.loads(p.read_bytes()), dict(initial="keep", first="one", second="two"))

    def test_corrupt_untrusted_records_lock_collision_and_missing_record(self):
        invoked = []
        def touch(raw):
            invoked.append(raw)
            return b'{"added":"fixture"}'
        self.assertEqual(self.transaction("missing", touch), 0)
        self.assertEqual(invoked, [b"{}"])
        for index, raw in enumerate((b'{"a":"x"}\0', b'{"a":"x","a":"y"}', b'{"a":[]}')):
            name = "corrupt" + str(index)
            p = self.record(name, raw)
            invoked.clear()
            self.assertEqual(self.transaction(name, touch), -1)
            self.assertEqual(invoked, [])
            self.assertEqual(p.read_bytes(), raw)
        p = self.record("mode", b"{}")
        p.chmod(0o644)
        invoked.clear()
        self.assertEqual(self.transaction("mode", touch), -1)
        self.assertEqual(invoked, [])
        p = self.record("locked", b"{}")
        with (self.store / ".lock").open("rb") as held:
            fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            invoked.clear()
            self.assertEqual(self.transaction("locked", touch), -1)
            self.assertEqual(invoked, [])
        stale = self.store / (f".locked.{os.getpid()}.new")
        stale.write_bytes(b"other transaction")
        self.assertEqual(self.transaction("locked", touch), -1)
        self.assertEqual(stale.read_bytes(), b"other transaction")
        stale.unlink()
        self.assertEqual(p.read_bytes(), b"{}")

    def test_symlinks_hardlinks_fifos_and_bad_lock_are_refused(self):
        original = self.record("source", b"{}")
        (self.store / "sym.json").symlink_to(original)
        os.link(original, self.store / "hard.json")
        os.mkfifo(self.store / "fifo.json", 0o600)
        invoked = []
        def edit(raw):
            invoked.append(1)
            return b'{"updated":"fixture"}'
        for name in ("sym", "hard", "fifo", "../source"):
            self.assertEqual(self.transaction(name, edit), -1)
        self.assertEqual(invoked, [])
        self.assertEqual(original.read_bytes(), b"{}")
        lock = self.store / ".lock"
        lock.chmod(0o644)
        try:
            self.assertEqual(self.transaction("new_safe", edit), -1)
            self.assertEqual(invoked, [])
        finally:
            lock.chmod(0o600)

    def test_missing_fixture_macro_refuses_build_and_native_sanitizers(self):
        cmd = [f for f in self.flags if not f.startswith("-DLX06_SETTINGS_DRAFT_FIXTURE")]
        bad = subprocess.run([*cmd, "-c", self.sources[0], "-o", str(self.work / "bad.o")], capture_output=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn(b"fixture-only", bad.stderr)
        binary = self.work / "sanitized"
        flags = [*self.flags, "-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-g"]
        subprocess.run([*flags, *self.sources, str(EVIDENCE / "test-ctl-config.c"),
                        "-Wl,--wrap=write,--wrap=fsync,--wrap=renameat", "-o", str(binary)],
                       check=True, capture_output=True)
        subprocess.run([str(binary)], check=True, capture_output=True,
                       env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1", UBSAN_OPTIONS="halt_on_error=1"))


if __name__ == "__main__":
    unittest.main()
