"""T21 single native configuration supplies metadata; host declarations only."""
import ctypes as C
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_ctl_config_draft import Config, Override

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT / "docs/plan/parallel-evidence/a/settings-draft"


class Metadata(C.Structure):
    _fields_ = [("mode", C.c_int), ("bridge_enabled", C.c_int),
                ("protocol_declared", C.c_int), ("app_count", C.c_size_t),
                *[(name, C.c_int) for name in ("local_wakeup", "official_wakeup", "local_window", "official_channel")],
                ("start_ms", C.c_uint), ("max_ms", C.c_uint),
                *[(name, C.c_int) for name in ("host_state", "port_state", "token_state")],
                ("port", C.c_uint)]


class MetadataConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="lane-a-top-metadata-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work = Path(cls.tmp.name)
        cls.flags = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                     "-DLX06_SETTINGS_DRAFT_FIXTURE=1", "-I" + str(DRAFT)]
        cls.sources = [str(DRAFT / n) for n in ("ctl-config.c", "bridge-view.c")]
        subprocess.run([*cls.flags, "-fPIC", "-shared", *cls.sources, "-o", str(cls.work / "meta.so")],
                       check=True, capture_output=True)
        cls.lib = C.CDLL(str(cls.work / "meta.so"))
        cls.lib.cfg_parse.argtypes = [C.c_char_p, C.c_size_t, C.POINTER(Config)]
        cls.lib.cfg_effective.argtypes = [C.POINTER(Config), C.POINTER(Override), C.c_size_t, C.POINTER(Config)]
        cls.lib.cfg_metadata_view.argtypes = [C.POINTER(Config), C.POINTER(Metadata)]
        cls.lib.cfg_value.argtypes = [C.POINTER(Config), C.c_char_p]
        cls.lib.cfg_value.restype = C.c_char_p

    def parse(self, text):
        raw = text.encode()
        c = Config()
        self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(c)), 0)
        return c

    def view(self, c):
        out = Metadata()
        self.assertEqual(self.lib.cfg_metadata_view(C.byref(c), C.byref(out)), 0)
        return out

    def refused(self, text):
        c = self.parse(text)
        out = Metadata()
        C.memset(C.byref(out), 0x5a, C.sizeof(out))
        before = bytes(out)
        self.assertEqual(self.lib.cfg_metadata_view(C.byref(c), C.byref(out)), -1)
        self.assertEqual(bytes(out), before)

    def test_existing_nonbridge_modes_and_unknown_fallback_never_enable_bridge(self):
        for raw, mode in ((None, 0), ("cloud-e2e", 1), ("account-text", 2), ("action", 4),
                          ("future-mode", 5), ("", 5)):
            with self.subTest(raw=raw):
                c = self.parse("" if raw is None else "# LX06-AUDIO-MODE: " + raw + "\n")
                v = self.view(c)
                self.assertEqual((v.mode, v.bridge_enabled, v.app_count), (mode, 0, 0))
        # App-only partial drafts and unknown modes never infer a bridge.
        for prefix in ("", "# LX06-AUDIO-MODE: future-mode\n"):
            v = self.view(self.parse(prefix + "# LX06-PHONE-APPS: qishui\n"))
            self.assertEqual((v.bridge_enabled, v.app_count), (0, 1))

    def test_alias_is_order_independent_and_multi_app_does_not_select_first(self):
        for lines in (("# LX06-BRIDGE: on\n", "# LX06-AUDIO-MODE: phone-bridge\n"),
                      ("# LX06-AUDIO-MODE: phone-bridge\n", "# LX06-BRIDGE: on\n"),
                      ("# LX06-BRIDGE: on\n", "# LX06-BRIDGE: on\n")):
            v = self.view(self.parse("".join(lines) + "# LX06-PHONE-APPS: doubao,qishui,amap\n"))
            self.assertEqual((v.mode, v.bridge_enabled, v.app_count), (3, 1, 3))

    def test_old_single_app_and_new_single_list_share_one_effective_object(self):
        for app in ("doubao", "grok", "chatgpt", "qishui", "amap"):
            for key in ("LX06-PHONE-APP", "LX06-PHONE-APPS"):
                v = self.view(self.parse("# LX06-BRIDGE: on\n# " + key + ": " + app + "\n"))
                self.assertEqual((v.bridge_enabled, v.app_count), (1, 1))

    def test_explicit_conflicts_and_missing_apps_fail_atomically(self):
        for header in ("# LX06-BRIDGE: on\n", "# LX06-AUDIO-MODE: phone-bridge\n",
                       "# LX06-BRIDGE: on\n# LX06-PHONE-APPS:\n"):
            self.refused(header)
        for mode in ("cloud-e2e", "account-text", "action", "future-mode", ""):
            self.refused("# LX06-AUDIO-MODE: " + mode + "\n# LX06-BRIDGE: on\n# LX06-PHONE-APPS: qishui\n")
        for alias in ("off", "ON", "true", ""):
            self.refused("# LX06-BRIDGE: " + alias + "\n# LX06-PHONE-APP: qishui\n")
        for mode in ("cloud-e2e", "account-text", "action"):
            self.refused("# LX06-AUDIO-MODE: " + mode + "\n# LX06-PHONE-APPS: qishui\n")

    def test_bridge_protocol_is_declaration_not_runtime_version_acceptance(self):
        base = "# LX06-BRIDGE: on\n# LX06-PHONE-APPS: demo\n"
        self.assertEqual(self.view(self.parse(base)).protocol_declared, 0)
        self.assertEqual(self.view(self.parse(base + "# LX06-BRIDGE-PROTO: 2.0\n")).protocol_declared, 1)
        for version in ("", "1", "1.0", "2", "2.1", "2.0 extra", "@@PROTO@@"):
            self.refused(base + "# LX06-BRIDGE-PROTO: " + version + "\n")

    def test_missing_empty_placeholder_and_literal_endpoints_are_distinct(self):
        for value, state, port in ((None, 0, 0), ("", 1, 0), ("@@PORT@@", 2, 0), ("18765", 3, 18765)):
            h = "# LX06-BRIDGE: on\n# LX06-PHONE-APPS: demo\n"
            if value is not None:
                host = "@@HOST@@" if state == 2 else ("fixture.invalid" if state == 3 else "")
                opaque = "@@TOKEN@@" if state == 2 else ("fixture_opaque" if state == 3 else "")
                h += f"# LX06-PHONE-HOST: {host}\n# LX06-PHONE-PORT: {value}\n# LX06-PHONE-TOKEN: {opaque}\n"
            v = self.view(self.parse(h))
            self.assertEqual((v.host_state, v.port_state, v.token_state, v.port), (state, state, state, port))
            self.assertNotIn(b"fixture_opaque", bytes(v))
        for port in ("0", "65536", "4294967295"):
            self.refused("# LX06-PHONE-PORT: " + port + "\n")
        for port in ("1", "65535", "00080"):
            self.assertEqual(self.view(self.parse("# LX06-PHONE-PORT: " + port + "\n")).port, int(port))

    def test_port_placeholder_does_not_weaken_timing_or_numeric_syntax(self):
        for key, value in (("LX06-PHONE-PORT", "@@PORT@@x"), ("LX06-PHONE-PORT", "-1"),
                           ("LX06-PHONE-PORT", "4294967296"), ("LX06-CHANNEL-WINDOW-MS", "@@PORT@@"),
                           ("LX06-DEMO-CONNECT-TIMEOUT", "@@PORT@@")):
            raw = ("# " + key + ": " + value + "\n").encode()
            c = Config()
            self.assertNotEqual(self.lib.cfg_parse(raw, len(raw), C.byref(c)), 0)

    def test_entry_optins_and_channel_semantics_remain_independent(self):
        for local, official in (("", ""), ("开窗", ""), ("", "官方入口"), ("开窗", "官方入口")):
            for on in ("on", "off", "", "ON"):
                h = f"# LX06-LOCALWAKEUP: {on}\n# LX06-OFFICIALWAKEUP: {on}\n# LX06-LOCAL-CHANNEL: {local}\n# 小爱通道唤醒词: {official}\n"
                v = self.view(self.parse(h))
                self.assertEqual((v.local_wakeup, v.official_wakeup, v.local_window, v.official_channel),
                                 (int(on == "on"), int(on == "on"), int(bool(local)), int(bool(official))))
        c = self.parse("# LX06-CHANNEL-WINDOW-MS: 12000\n# LX06-DEMO-CTL-WINDOW-START-MS: 1000\n")
        self.assertEqual((self.view(c).start_ms, self.view(c).max_ms), (5000, 12000))

    def test_effective_overlay_uses_same_view_without_mutating_defaults_or_secret(self):
        c = self.parse("# LX06-BRIDGE: on\n# LX06-PHONE-APPS: demo\n# LX06-PHONE-PORT: @@PORT@@\n# LX06-PHONE-TOKEN: fixture_opaque\n")
        changed = Config()
        override = Override(b"LX06-PHONE-PORT", b"18765")
        self.assertEqual(self.lib.cfg_effective(C.byref(c), C.byref(override), 1, C.byref(changed)), 0)
        self.assertEqual(self.view(changed).port, 18765)
        self.assertEqual(self.view(c).port_state, 2)
        override = Override(b"LX06-PHONE-TOKEN", b"new_fixture")
        self.assertEqual(self.lib.cfg_effective(C.byref(c), C.byref(override), 1, C.byref(changed)), -1)
        self.assertEqual(self.view(changed).port, 18765)

    def test_real_generated_templates_feed_native_metadata_without_replacement(self):
        for name in ("qishui.draft.sh", "navigation.draft.sh"):
            h = (ROOT / "kws/lx06-installer/scripts/examples/bridge" / name).read_text()
            v = self.view(self.parse(h))
            self.assertEqual((v.mode, v.bridge_enabled, v.app_count, v.protocol_declared), (3, 1, 1, 1))
            self.assertEqual((v.host_state, v.port_state, v.token_state, v.port), (2, 2, 2, 0))

    def test_parser_header_boundary_body_comments_and_truncation(self):
        h = "#!/bin/sh\n# LX06-AUDIO-MODE: cloud-e2e\nexit 2\n# LX06-BRIDGE: on\n# LX06-PHONE-APPS: qishui\n"
        self.assertEqual(self.view(self.parse(h)).mode, 1)
        raw = b"# LX06-PHONE-PORT: @@PORT@@"
        self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(Config())), -1)
        self.assertEqual(self.lib.cfg_metadata_view(None, C.byref(Metadata())), -1)
        c = self.parse("")
        self.assertEqual(self.lib.cfg_metadata_view(C.byref(c), None), -1)

    def test_legacy_official_equals_and_colon_spellings_share_same_native_and_host_values(self):
        import importlib.util
        path = ROOT / "kws/lx06-installer/scripts/bridge-generator/settings_draft.py"
        spec = importlib.util.spec_from_file_location("metadata_host_policy", path)
        # Dataclasses require their defining module in sys.modules.
        import sys
        host = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = host
        try:
            spec.loader.exec_module(host)
            for value in ("", "召唤小智,播放{query}", "原文:a=b,其它"):
                for sep in (": ", "=", " = "):
                    header = "# 小爱通道唤醒词" + sep + value + "\n"
                    c = self.parse(header)
                    self.assertEqual(self.view(c).official_channel, int(bool(value)))
                    self.assertEqual(self.lib.cfg_value(C.byref(c), "小爱通道唤醒词".encode()), value.encode())
                    self.assertEqual(host.parse_header(header, "demo")["official_channel"], value)
                conflict = "# 小爱通道唤醒词=甲\n# 小爱通道唤醒词: 乙\n"
                raw = conflict.encode()
                self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(Config())), -1)
                with self.assertRaises(ValueError):
                    host.parse_header(conflict, "demo")
        finally:
            del sys.modules[spec.name]

    def test_native_sanitized_mutation_and_fixture_guard(self):
        binary = self.work / "metadata-sanitized"
        subprocess.run([*self.flags, "-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-g",
                        *self.sources, str(DRAFT / "test-metadata-config.c"), "-o", str(binary)],
                       check=True, capture_output=True)
        subprocess.run([str(binary)], check=True, capture_output=True,
                       env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1", UBSAN_OPTIONS="halt_on_error=1"))
        refused = subprocess.run([f for f in self.flags if not f.startswith("-DLX06_SETTINGS_DRAFT_FIXTURE")] +
                                 ["-c", self.sources[1], "-o", str(self.work / "bad.o")], capture_output=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(b"fixture-only", refused.stderr)


if __name__ == "__main__":
    unittest.main()
