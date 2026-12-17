"""Verify the four RC135 upgrades and the actual account ASR endpoint in isolation."""
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
INPUTS = HERE.parents[1] / "scripts/examples/user-scripts/V20261214-rc135"
KEY = "MODEL_PAUSE_MS"


class AccountPauseTest(unittest.TestCase):
    def test_endpoint(self):
        core = HERE.parent / "dialogue-core"
        vad = core / "vendor/libfvad"
        with tempfile.TemporaryDirectory() as tmp:
            test = Path(tmp) / "test-pause"
            sp.run(["gcc", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-I", vad / "include", "-I", vad / "src",
                    "tests/test_question_pause.c", "asr/control_asr.c",
                    "asr/question-endpoint-vad.c", *sorted((vad / "src").rglob("*.c")),
                    "../doubao/src/json.c", "-lopus", "-o", test], check=True, cwd=core)
            sp.run([test], check=True, timeout=30, stderr=sp.PIPE)

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "script-settings requires root-owned fixture files")
    def test_save_and_reopen(self):
        update = runpy.run_path(str(HERE / "edge-tts/accounts.py"))["update"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            apps = root / "apps"
            apps.mkdir()
            tool = root / "settings"
            defs = dict(LX06_GREETING_DIR=root / "greetings", LX06_GREETING_APPS=apps,
                        LX06_SETTINGS_DIR=root / "store", LX06_GREETING_SYNTH=root / "unavailable")
            sp.run(["gcc", "-O2", *(f'-D{k}="{v}"' for k, v in defs.items()),
                    HERE / "script-settings.c", "-o", tool], check=True)
            sources = sorted(INPUTS.glob("*_account.sh"))
            self.assertEqual(len(sources), 4)
            saved = {}
            for old, ms in zip(sources, ["400", "800", "1600", "8000"]):
                actual = apps / old.name
                script = update(old.read_text())
                self.assertEqual(update(script), script)
                actual.write_text(script)
                sp.run(["sh", "-n", actual], check=True)
                schema = json.loads(script.split("# LX06-EXTENSION-BEGIN\n# ")[1].splitlines()[0])
                for objs, idx in [(schema["actions"], "save"), (schema["flow"]["steps"], "configure")]:
                    fields = next(s for s in objs if s["id"] == idx)["fields"]
                    self.assertEqual(fields.count(KEY), 1)

                def values():
                    return json.loads(sp.check_output([tool, "show", actual]))["values"]

                def save(val):
                    fields = next(a for a in schema["actions"] if a["id"] == "save")["fields"]
                    current = values()
                    form = {k: current.get(k, "") for k in fields}
                    form.update({KEY: val, "MODEL_GREETING": ""})
                    data = json.dumps(dict(name=actual.name, action="save", values=form), ensure_ascii=False)
                    return sp.run([tool, "save", actual], input=data.encode(), capture_output=True)

                self.assertEqual(values()[KEY], "600")
                self.assertEqual(save(ms).returncode, 0)
                self.assertEqual(values()[KEY], ms)
                self.assertNotEqual(save("10").returncode, 0)
                self.assertEqual(values()[KEY], ms)
                saved[actual] = ms
            for actual, ms in saved.items():
                value = sp.check_output([tool, "run", actual, "sh", "-c", 'printf %s "$MODEL_PAUSE_MS"'])
                self.assertEqual(value.decode(), ms, actual.name)


if __name__ == "__main__":
    unittest.main()
