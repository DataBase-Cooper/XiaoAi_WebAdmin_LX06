"""T21 typed declaration adapter: host-only, synthetic metadata, no transport."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_ctl_config_draft import Config, Control, Override

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT / "docs/plan/parallel-evidence/a/settings-draft"


class BridgeApp(C.Structure):
    _fields_ = [("app", C.c_char_p), ("control", Control),
                ("audio_present", C.c_uint), ("audio_open", C.c_uint),
                ("connect_timeout_ms", C.c_uint32), ("connect_timeout_present", C.c_int),
                *[(name, C.c_char_p) for name in
                  ("ring_tone", "workflow", "set", "conn", "play_tpl", "mute", "unmute", "muteout")]]


class BridgeView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="lane-a-bridge-view-")
        cls.work = Path(cls.tmp.name)
        cls.flags = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                     "-DLX06_SETTINGS_DRAFT_FIXTURE=1", "-I" + str(DRAFT)]
        cls.sources = [str(DRAFT / name) for name in ("ctl-config.c", "bridge-view.c")]
        subprocess.run([*cls.flags, "-fPIC", "-shared", *cls.sources, "-o", str(cls.work / "view.so")],
                       check=True, capture_output=True)
        cls.lib = C.CDLL(str(cls.work / "view.so"))
        cls.lib.cfg_parse.argtypes = [C.c_char_p, C.c_size_t, C.POINTER(Config)]
        cls.lib.cfg_effective.argtypes = [C.POINTER(Config), C.POINTER(Override), C.c_size_t, C.POINTER(Config)]
        cls.lib.cfg_bridge_app_view.argtypes = [C.POINTER(Config), C.c_char_p, C.c_int, C.POINTER(BridgeApp)]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def parse(self, header):
        raw = header.encode()
        c = Config()
        self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(c)), 0)
        return c

    def view(self, c, app="demo", session=0):
        v = BridgeApp()
        self.assertEqual(self.lib.cfg_bridge_app_view(C.byref(c), app.encode(), session, C.byref(v)), 0)
        v._config_owner = c  # Returned pointers borrow the retained config arena.
        return v

    def refused(self, c, app="demo", session=0):
        v = BridgeApp()
        C.memset(C.byref(v), 0x5a, C.sizeof(v))
        before = bytes(v)
        self.assertEqual(self.lib.cfg_bridge_app_view(C.byref(c), app.encode(), session, C.byref(v)), -1)
        self.assertEqual(bytes(v), before)

    def test_all_eight_audio_combinations_are_declarations_including_closed_pair(self):
        for mask in range(8):
            fields = ",".join(key + "=" + ("open" if mask & (1 << i) else "close")
                              for i, key in enumerate(("mic", "speaker", "ring")))
            c = self.parse("# LX06-PHONE-APPS: demo\n# LX06-DEMO-AUDIO: " + fields + "\n")
            v = self.view(c)
            self.assertEqual((v.audio_present, v.audio_open), (7, mask))
            self.assertEqual(v.control.enabled, 0)  # Audio alone never enables CTL.

    def test_absent_empty_and_partial_audio_keep_unspecified_keys(self):
        for value, expected in ((None, (0, 0)), ("", (0, 0)), ("speaker=open", (2, 2)),
                                (" ring = close , mic = open ", (5, 1))):
            h = "# LX06-PHONE-APPS: demo\n"
            if value is not None:
                h += "# LX06-DEMO-AUDIO: " + value + "\n"
            v = self.view(self.parse(h))
            self.assertEqual((v.audio_present, v.audio_open), expected)

    def test_bad_audio_is_rejected_atomically_without_capability_synonyms(self):
        for value in ("mic=input", "speaker=output", "ring=ringtone", "mic=OPEN", "mic=",
                      "unknown=open", "mic=open,mic=open", "mic=open,mic=close", ",mic=open",
                      "mic=open,", "mic=open,,ring=close", "mic=open=close", "open", "mic open"):
            with self.subTest(value=value):
                c = self.parse("# LX06-PHONE-APPS: demo\n# LX06-DEMO-AUDIO: " + value + "\n")
                self.refused(c)

    def test_connection_timeout_never_inherits_channel_or_control_defaults(self):
        base = ("# LX06-PHONE-APPS: demo\n# LX06-CHANNEL-WINDOW-MAX-MS: 15000\n"
                "# LX06-DEMO-CTL-WINDOW-MS: 12000\n")
        for raw, expected in ((None, (0, 0)), ("", (0, 0)), ("0", (1, 0)),
                              ("30000", (1, 30000)), ("4294967295", (1, 4294967295))):
            c = self.parse(base + ("" if raw is None else "# LX06-DEMO-CONNECT-TIMEOUT: " + raw + "\n"))
            v = self.view(c)
            self.assertEqual((v.connect_timeout_present, v.connect_timeout_ms), expected)
            self.assertEqual((v.control.start_ms, v.control.max_ms), (5000, 12000))
        for value in ("4294967296", "-1", "1.5", "1s"):
            raw = (base + "# LX06-DEMO-CONNECT-TIMEOUT: " + value + "\n").encode()
            self.assertNotEqual(self.lib.cfg_parse(raw, len(raw), C.byref(Config())), 0)

    def test_session_exit_is_selected_by_owner_and_not_app_or_audio_name(self):
        c = self.parse("# LX06-PHONE-APPS: arbitrary\n# LX06-EXIT-ARBITRARY: 退出\n"
                       "# LX06-ARBITRARY-AUDIO: mic=open,speaker=open\n")
        self.view(c, "arbitrary", 0)
        self.view(c, "arbitrary", 2)
        self.refused(c, "arbitrary", 1)
        d = self.parse("# LX06-PHONE-APPS: arbitrary\n# LX06-HANGUP-ARBITRARY: 挂断\n")
        self.view(d, "arbitrary", 1)
        self.refused(d, "arbitrary", 2)

    def test_explicit_blank_or_empty_exit_aliases_never_save_as_only_active_exit(self):
        for name in ("EXIT", "HANGUP"):
            for value in ("", " ", "|", "退出|", "|退出", "退出| \t|结束"):
                with self.subTest(name=name, value=value):
                    c = self.parse("# LX06-PHONE-APPS: demo\n# LX06-" + name + "-DEMO: " + value + "\n")
                    self.refused(c)
        c = self.parse("# LX06-PHONE-APPS: demo\n# LX06-EXIT-DEMO: 退出 | 结束\n")
        self.assertEqual(self.view(c, session=2).control.exit.decode(), "退出 | 结束")

    def test_multiple_apps_have_independent_fields_no_global_ring_fallback(self):
        c = self.parse("# LX06-PHONE-APPS: demo,other\n# LX06-RING-TONE: retired-global\n"
                       "# LX06-DEMO-RING-TONE: default\n# LX06-OTHER-RING-TONE: local.wav\n"
                       "# LX06-DEMO-AUDIO: mic=open\n# LX06-OTHER-AUDIO: ring=close\n"
                       "# LX06-DEMO-CONNECT-TIMEOUT: 30000\n# LX06-OTHER-CONNECT-TIMEOUT: 15000\n"
                       "# LX06-DEMO-CTL: 下一句 => action\n# LX06-EXIT-DEMO: 退出\n")
        a, b = self.view(c), self.view(c, "other")
        self.assertEqual((a.ring_tone, b.ring_tone), (b"default", b"local.wav"))
        self.assertEqual((a.audio_present, b.audio_present), (1, 4))
        self.assertEqual((a.connect_timeout_ms, b.connect_timeout_ms), (30000, 15000))
        self.assertEqual((a.control.enabled, b.control.enabled), (1, 0))
        self.assertEqual(b.control.exit, b"")
        self.refused(c, "absent")

    def test_remaining_declarations_preserve_bytes_without_execution_or_flow_adoption(self):
        values = {"LX06-WORKFLOW-DEMO": "flow:pending_owner_contract",
                  "LX06-DEMO-SET": "volume=70 quality=high",
                  "LX06-CONN-DEMO": "连接|打开", "LX06-DEMO-PLAY-TPL": "放{query}",
                  "LX06-MUTE-DEMO": "闭麦|别听", "LX06-UNMUTE-DEMO": "打开麦克风",
                  "LX06-MUTEOUT-DEMO": "静音", "LX06-DEMO-RING-TONE": "$(never_execute)"}
        c = self.parse("# LX06-PHONE-APPS: demo\n" +
                       "".join("# " + k + ": " + v + "\n" for k, v in values.items()))
        v = self.view(c)
        for field, key in zip(("workflow", "set", "conn", "play_tpl", "mute", "unmute", "muteout", "ring_tone"), values):
            self.assertEqual(getattr(v, field).decode(), values[key])
        self.assertEqual(v.control.enabled, 0)
        self.assertNotIn("token", dict(BridgeApp._fields_))

    def test_legacy_single_app_feeds_same_object_without_enabling_control(self):
        for app in ("doubao", "grok", "chatgpt", "qishui"):
            c = self.parse("# LX06-AUDIO-MODE: phone-bridge\n# LX06-PHONE-APP: " + app + "\n")
            self.assertEqual(c.app_count, 1)
            self.assertEqual(bytes(c.apps[0]).split(b"\0")[0], app.encode())
            v = self.view(c, app)
            self.assertEqual(v.app, app.encode())
            self.assertEqual((v.control.enabled, v.audio_present, v.connect_timeout_present), (0, 0, 0))

    def test_legacy_and_multi_app_conflicts_and_truncated_alias_are_atomic(self):
        valid = self.parse("# LX06-PHONE-APP: qishui\n# LX06-PHONE-APPS: qishui\n")
        self.assertEqual(valid.app_count, 1)
        for suffix in ("# LX06-PHONE-APPS: demo\n", "# LX06-PHONE-APPS: qishui,demo\n",
                       "# LX06-PHONE-APPS:\n", "# LX06-PHONE-APP: demo\n"):
            raw = ("# LX06-PHONE-APP: qishui\n" + suffix).encode()
            before = bytes(valid)
            self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(valid)), -1)
            self.assertEqual(bytes(valid), before)
        for raw in (b"# LX06-PHONE-APP:", b"# LX06-PHONE-APP: qishui", b"# LX06-PHONE-APP: \n"):
            self.assertEqual(self.lib.cfg_parse(raw, len(raw), C.byref(Config())), -1)

    def test_legacy_override_restore_reuses_existing_control_policy_and_keeps_defaults(self):
        c = self.parse("# LX06-PHONE-APP: qishui\n# LX06-QISHUI-CTL: 原说法 => action\n"
                       "# LX06-QISHUI-AUDIO: speaker=open\n# LX06-EXIT-QISHUI: 退出\n")
        changed = Config()
        override = Override(b"LX06-QISHUI-CTL", b"")
        self.assertEqual(self.lib.cfg_effective(C.byref(c), C.byref(override), 1, C.byref(changed)), 0)
        self.assertEqual(self.view(changed, "qishui", 2).control.enabled, 0)
        self.assertEqual(self.view(c, "qishui", 2).control.enabled, 1)
        self.assertEqual(self.view(changed, "qishui").audio_open, 2)

    def test_typed_view_does_not_scan_body_or_enable_undeclared_apps(self):
        c = self.parse("# LX06-PHONE-APP: qishui\nexit 2\n# LX06-PHONE-APPS: demo\n"
                       "# LX06-QISHUI-AUDIO: mic=open\n")
        self.assertEqual(self.view(c, "qishui").audio_present, 0)
        self.refused(c, "demo")
        self.refused(c, "qishui", 3)

    def test_native_declarations_still_require_pinned_owner_caps_validation(self):
        peer = Path(os.environ.get("LX06_LANE_B_REFERENCE", str(ROOT.parent / "lane-b")))
        if not peer.is_dir():
            self.skipTest("B K3 read-only reference missing; no owner validation claim")
        pins = json.loads((DRAFT / "inputs.json").read_text())
        with tempfile.TemporaryDirectory(prefix="lane-a-bridge-k3-") as temp:
            for name, sha in pins["external_reference_only"].items():
                raw = ((peer / name).read_bytes() if "LX06_LANE_B_REFERENCE" in os.environ else
                       subprocess.check_output(["git", "-C", str(peer), "show", pins["external_reference_commit"] + ":" + name]))
                self.assertEqual(hashlib.sha256(raw).hexdigest(), sha, "review owner change before repinning")
                target = Path(temp) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            path = Path(temp) / "kws/lx06-installer/runtime/common/bridge-contract"
            spec = importlib.util.spec_from_file_location("bridge_view_k3", path / "validate.py")
            k3 = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(k3)
            caps = json.loads((path / "caps-apps.fixture.json").read_text())
            k3.caps(caps)
            for mask in range(8):
                fields = ",".join(key + "=" + ("open" if mask & (1 << i) else "close")
                                  for i, key in enumerate(("mic", "speaker", "ring")))
                c = self.parse("# LX06-PHONE-APPS: qishui\n# LX06-QISHUI-AUDIO: " + fields + "\n")
                v = self.view(c, "qishui")
                requested = {key: "open" if v.audio_open & (1 << i) else "close"
                             for i, key in enumerate(("mic", "speaker", "ring")) if v.audio_present & (1 << i)}
                if mask & 1:  # Native declarations do not claim qishui has a mic.
                    with self.assertRaises(k3.Refused):
                        k3.operation(caps, "qishui", "play", {"query": "fixture"}, audio=requested)
                else:
                    result = k3.operation(caps, "qishui", "play", {"query": "fixture"}, audio=requested)
                    self.assertEqual(result["requested_audio"], requested)

    def test_missing_macro_is_rejected_and_native_boundary_sanitizers(self):
        flags = [f for f in self.flags if not f.startswith("-DLX06_SETTINGS_DRAFT_FIXTURE")]
        refused = subprocess.run([*flags, "-c", self.sources[1], "-o", str(self.work / "bad.o")], capture_output=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(b"fixture-only", refused.stderr)
        binary = self.work / "sanitized-view"
        subprocess.run([*self.flags, "-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-g",
                        *self.sources, str(DRAFT / "test-bridge-view.c"), "-o", str(binary)],
                       check=True, capture_output=True)
        subprocess.run([str(binary)], check=True, capture_output=True,
                       env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1", UBSAN_OPTIONS="halt_on_error=1"))


if __name__ == "__main__":
    unittest.main()
