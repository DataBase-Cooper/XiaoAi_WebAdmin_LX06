"""Offline exercise of the real watcher, FIFO drain protocol and supervisor."""
from pathlib import Path
import os
import signal
import subprocess
import tempfile
import time
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "hooks/wakeword"


class MicPrivacy(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = root = Path(temp.name)
        self.marker = root / "mipns/mute"
        self.marker.parent.mkdir()
        (root / "weights.bin").touch()
        self.status = root / "lx06-openwakeword/capture-status"
        self.ready = self.status.parent / "ready"
        self.event = root / "lx06-ww-event.paired"
        self.signal = root / "say"
        self.reader = root / "reader.pid"
        self.detector = root / "detector.pid"
        self.drain = root / "draining"
        self.supervisor = root / "kws-supervisor"
        subprocess.run(["cc", "-O2", f'-DLX06_MIC_MUTE_FILE="{self.marker}"',
                        SOURCE / "kws-supervisor.c", "-o", self.supervisor], check=True)
        watcher = (SOURCE / "watch-openwakeword.sh").read_text()
        for old, new in [("/tmp/", str(root) + "/"), ("/usr/lib/lx06/wakeword", str(root)),
                         ("/usr/lib/lx06/xiaoai", str(root)), ("/usr/bin/lx06-keeper", str(root / "absent"))]:
            watcher = watcher.replace(old, new)
        (root / "watch.sh").write_text(watcher)
        for name, body in {
            "session-run": "exit 1",
            "processed-mic-read": "echo $$ >reader.pid\nexec sleep 60",
            "openwakeword-detect": """
[ "$1" != --enabled ] || exit 0
echo $$ >detector.pid
echo OWW_CAPTURE_READY
while [ ! -f say ]; do sleep .02; done
read -r word <say
echo "WAKE_PAIRED $word 0.91 stock 0 16000 physical idle 0 16000 999"
cat >/dev/null
touch draining
if [ -f delay ]; then exec sleep 60; fi
""",
        }.items():
            p = root / name
            p.write_text("#!/bin/sh\n" + body + "\n")
            p.chmod(0o700)

    def start(self):
        self.p = subprocess.Popen(["sh", "watch.sh"], cwd=self.root, start_new_session=True)
        self.addCleanup(self.stop)

    def stop(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:
                self.p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(self.p.pid, signal.SIGKILL)
                self.p.wait()
                raise

    def until(self, test):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            self.assertIsNone(self.p.poll())
            if test():
                return
            time.sleep(.01)
        self.fail("timeout waiting for pipeline, state " + self.status.read_text())

    def state(self, status):
        self.until(lambda: self.status.exists() and self.status.read_text().strip() == status)

    def say(self, word):
        p = self.root / "pending"
        p.write_text(word + "\n")
        p.replace(self.signal)

    def test_muted_start(self):
        self.marker.touch()
        self.event.write_text("stale")
        self.start()
        self.state("muted")
        self.assertFalse(self.event.exists() or self.reader.exists() or self.detector.exists())
        self.marker.unlink()
        self.state("listening")
        self.say("nihao_xiaozhi")
        self.until(self.event.exists)
        self.assertTrue(self.event.read_text().startswith("nihao_xiaozhi "))

    def test_no_pcm_and_resume(self):
        self.start()
        self.state("listening")
        self.until(self.reader.exists)
        old = [int(p.read_text()) for p in (self.reader, self.detector)]
        self.marker.touch()
        self.state("muted")
        self.assertFalse(self.ready.exists() or self.event.exists())
        for pid in old:
            self.assertFalse(Path(f"/proc/{pid}").exists())
        self.marker.unlink()
        self.state("listening")
        self.assertNotEqual(old[1], int(self.detector.read_text()))
        self.say("nihao_guanjia")
        self.until(self.event.exists)
        self.assertTrue(self.event.read_text().startswith("nihao_guanjia "))

    def test_mute_during_drain(self):
        (self.root / "delay").touch()
        self.start()
        self.state("listening")
        self.say("nihao_xiaozhi")
        self.until(self.drain.exists)
        self.marker.touch()
        self.state("muted")
        self.assertFalse(self.event.exists())
        self.signal.unlink()
        self.marker.unlink()
        self.state("listening")
        self.assertFalse(self.event.exists())


if __name__ == "__main__":
    unittest.main()
