"""Exercise the typed door action with simulated login and unlock endpoints."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "runtime/model-adapter/open-door.sh"


@unittest.skipUnless(os.name == "posix", "requires local shell fixtures")
class DoorActionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.script = self.root / "open-door.sh"
        settings = self.root / "settings"
        self.script.write_text(SCRIPT.read_text(encoding="utf-8").replace(
            "/usr/lib/lx06/script-settings", shlex.quote(str(settings))).replace("/tmp/lx06-keeper-logs", str(self.root)), encoding="utf-8")
        self.fake("settings", '''#!/bin/sh
[ "$2" -ef ./open-door.sh ] || exit 2
if [ "$1" = show ]; then
    printf '%s\n' '{"message":"saved values","values":{"phone":"12345678900"}}'
    exit 0
fi
[ "$1" = run ] || exit 2
shift 2
export LOOKDOOR_PHONE=12345678900 LOOKDOOR_PASSWORD=fixture-only
exec "$@"
''')
        self.fake("curl", '''#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
assert '-q' in args and '--max-time' in args
log = pathlib.Path('calls')
with log.open('a') as f:
    if '-b' in args:
        [equipment] = [x.split('=', 1)[1] for x in args if x.startswith('equipmentId=')]
        f.write('open:' + equipment + '\\n')
        if os.environ.get('FIXTURE_OPEN_TIMEOUT'):
            sys.exit(28)
    else:
        assert '-c' in args
        f.write('login\\n')
pathlib.Path(args[args.index('-o')+1]).write_text(json.dumps({'code': 200}))
''')
        self.fake("jsonfilter", '''#!/usr/bin/env python3
import json, sys
if sys.argv[1:] == ['-e', '@.values']:
    print(json.dumps(json.load(sys.stdin)['values']))
    sys.exit(0)
assert sys.argv[1] == '-i' and sys.argv[3:] == ['-e', '@.code']
with open(sys.argv[2]) as f:
    print(json.load(f)['code'])
''')
        self.fake("ubus", "#!/bin/sh\n: > unexpected-tts\nexit 9\n")

    def fake(self, name, contents):
        path = self.root / name
        path.write_text(contents, encoding="utf-8")
        path.chmod(0o700)

    def invoke(self, action, target, **changes):
        env = dict(os.environ, PATH=f"{self.root}:{os.environ['PATH']}",
                   LOOKDOOR_MCP_CLIENT_ID="fixture-client", LOOKDOOR_MCP_GLASS_ID="fixture-glass",
                   LOOKDOOR_MCP_COMMUNITY_ID="fixture-community")
        env.update(changes)
        # Exercise the same inode-based invocation the Mi Home provider uses.
        with self.script.open("rb") as script_fd:
            fd = script_fd.fileno()
            env["LX06_HOME_DEVICE_PATH"] = str(self.script)
            run = subprocess.run(["sh", f"/proc/self/fd/{fd}", "--home-device-action", action, target, ""],
                                 cwd=self.root, env=env, pass_fds=(fd,), text=True,
                                 capture_output=True, check=True, timeout=6)
        self.assertNotIn("fixture-only", run.stdout + run.stderr)
        self.assertFalse((self.root / "unexpected-tts").exists())
        return json.loads(run.stdout)

    def test_targets_are_distinct_and_acceptance_does_not_claim_movement(self):
        for name in ("玻璃门", "小区门", "小区的门"):
            self.assertEqual(self.invoke("on", name, LOOKDOOR_OFFICIAL_COMMAND="")["status"], "accepted")
        log = (self.root / "open-door.sh.log").read_text()
        self.assertEqual(log.count("[成功]"), 3)
        self.assertEqual(log.count("code=200"), 3)
        self.assertEqual((self.root / "calls").read_text().splitlines(),
                         ["login", "open:fixture-glass", "login", "open:fixture-community",
                          "login", "open:fixture-community"])

    def test_rejects_unrelated_target_and_never_retries_uncertain_open(self):
        self.assertEqual(self.invoke("off", "玻璃门")["status"], "unsupported")
        self.assertEqual(self.invoke("on", "车库门")["status"], "unknown")
        self.assertFalse((self.root / "calls").exists())
        self.assertEqual(self.invoke("on", "小区的门", FIXTURE_OPEN_TIMEOUT="1")["status"], "unconfirmed")
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["login", "open:fixture-community"])

    def test_missing_private_settings_do_not_send_any_request(self):
        self.assertIn("登录设备标识未配置", self.invoke("on", "玻璃门", LOOKDOOR_MCP_CLIENT_ID="")["message"])
        self.assertIn("玻璃门设备标识未配置", self.invoke("on", "玻璃门", LOOKDOOR_MCP_GLASS_ID="")["message"])
        self.assertIn("小区门设备标识未配置", self.invoke("on", "小区的门", LOOKDOOR_MCP_COMMUNITY_ID="")["message"])
        self.assertFalse((self.root / "calls").exists())

    def test_web88_load_returns_one_complete_public_event(self):
        env = dict(os.environ, PATH=f"{self.root}:{os.environ['PATH']}")
        run = subprocess.run(["sh", str(self.script), "--web-action", "load"],
                             cwd=self.root, env=env, text=True, capture_output=True,
                             check=True, timeout=5)
        self.assertEqual(len(run.stdout.splitlines()), 1)
        event = json.loads(run.stdout)
        self.assertEqual(event["values"], {"phone": "12345678900"})
        self.assertIn("门禁账号 已保存", event["message"])
        self.assertNotIn("fixture-only", run.stdout + run.stderr)
        self.assertFalse((self.root / "calls").exists())


if __name__ == "__main__":
    unittest.main()
