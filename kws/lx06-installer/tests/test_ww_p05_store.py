"""Wipe, crash resume, empty listener, and publish-then-load. Synthetic bytes only."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import struct
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
FEATURE = "mfcc-lifter32:8:duration-bank2-candidate2-norm"
OLD = "mfcc-lifter32:8:duration-bank2-candidate1"


def retarget(text, tmp_prefix, **paths):
    """Rewrite device paths after /tmp so fixture directories under /tmp stay intact."""
    text = text.replace("/tmp/", tmp_prefix)
    for src, dst in paths.items():
        text = text.replace(src, dst)
    return text


def build(work):
    src = ROOT / "hooks/wakeword/ww_store.c"
    binary = work / "ww_store"
    subprocess.run(["gcc", "-O2", "-DWW_STORE_TOOL", str(src), "-o", str(binary)], check=True)
    return binary


class StoreMigration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name)
        self.store = build(self.work)
        self.data = self.work / "wakeword"
        (self.data / "models").mkdir(parents=True)
        (self.data / "recs" / "旧词旧词").mkdir(parents=True)
        (self.data / "recs" / "新词新词").mkdir(parents=True)
        (self.data / "models" / "旧词旧词.lwt").write_bytes(b"old-model")
        (self.data / "recs" / "旧词旧词" / "1.wav").write_bytes(b"old-wav")
        (self.data / "models" / "新词新词.lwt").write_bytes(b"new-model")
        (self.data / "official_xiaoai").write_bytes(b"1\n")
        self.outside = self.work / "account-config"
        self.outside.write_bytes(b"do-not-touch")
        (self.data / "keep-me.txt").write_bytes(b"inside-but-not-a-word")
        outside_target = self.work / "outside-target"
        outside_target.write_bytes(b"outside-bytes")
        (self.data / "models" / "链接词链接.lwt").symlink_to(outside_target)
        (self.data / "recs" / "链接词链接").mkdir()
        self.data.chmod(0o755)
        self.conf = self.data / "wakeword.conf"
        self.conf.write_text(
            "official=untouched\n"
            f"word=旧词旧词|threshold=0.220000|link=doubao.sh|enabled=1|feature={OLD}|model_sha256={'ab'*32}\n"
            f"word=新词新词|threshold=0.180000|link=|enabled=1|feature={FEATURE}|model_sha256={'cd'*32}\n"
            "word=链接词链接|threshold=0.200000|link=xz.sh|enabled=1|feature=mfcc-lifter32:8|model_sha256={'ef'*32}\n"
        )

    def tearDown(self):
        self.tmp.cleanup()

    def migrate(self, crash=None):
        env = os.environ.copy()
        if crash:
            env["WW_STORE_CRASH"] = crash
        return subprocess.run([str(self.store), "migrate", str(self.data), FEATURE], env=env, capture_output=True, text=True)

    def test_crash_after_intent_then_resume_is_idempotent(self):
        first = self.migrate("after-intent")
        self.assertEqual(first.returncode, 99, first.stderr)
        self.assertTrue((self.data / "journal" / "p05-wipe").read_text().endswith("END\n") or "END\n" in (self.data / "journal" / "p05-wipe").read_text())
        self.assertTrue((self.data / "models" / "旧词旧词.lwt").is_file())
        self.assertEqual((self.data / "official_xiaoai").read_bytes(), b"1\n")
        second = self.migrate()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertFalse((self.data / "models" / "旧词旧词.lwt").exists())
        self.assertFalse((self.data / "recs" / "旧词旧词").exists())
        self.assertFalse((self.data / "models" / "链接词链接.lwt").exists())
        self.assertEqual(self.outside.read_bytes(), b"do-not-touch")
        self.assertEqual((self.data / "keep-me.txt").read_bytes(), b"inside-but-not-a-word")
        self.assertEqual((self.work / "outside-target").read_bytes(), b"outside-bytes")
        notice = (self.data / "journal" / "p05-cleared.txt").read_text()
        self.assertIn("旧词旧词 doubao.sh\n", notice)
        self.assertNotIn("enabled=", notice)
        self.assertEqual((self.data / "official_xiaoai").read_bytes(), b"1\n")
        text = self.conf.read_text()
        self.assertIn("official=untouched", text)
        self.assertNotIn("旧词旧词", text)
        self.assertNotIn("链接词链接", text)
        self.assertIn("新词新词", text)
        self.assertIn("doubao.sh", (self.data / "journal" / "p05-cleared.txt").read_text())
        third = self.migrate()
        self.assertEqual(third.returncode, 0)
        self.assertEqual(self.conf.read_text(), text)
        self.assertTrue((self.data / "models" / "新词新词.lwt").read_bytes() == b"new-model")

    def test_crash_after_first_delete_resumes_without_touching_kept_files(self):
        first = self.migrate("after-first-delete")
        self.assertEqual(first.returncode, 99, first.stderr)
        self.assertFalse((self.data / "journal" / "p05-wipe.done").exists())
        self.assertEqual((self.data / "official_xiaoai").read_bytes(), b"1\n")
        self.assertEqual((self.data / "keep-me.txt").read_bytes(), b"inside-but-not-a-word")
        second = self.migrate()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertFalse((self.data / "models" / "旧词旧词.lwt").exists())
        self.assertFalse((self.data / "models" / "链接词链接.lwt").exists())
        self.assertEqual((self.data / "models" / "新词新词.lwt").read_bytes(), b"new-model")
        self.assertIn("新词新词", self.conf.read_text())
        self.assertNotIn("旧词旧词", self.conf.read_text())
        self.assertEqual((self.work / "outside-target").read_bytes(), b"outside-bytes")
        again = self.migrate()
        self.assertEqual(again.returncode, 0)
        self.assertEqual((self.data / "official_xiaoai").read_bytes(), b"1\n")

    def test_publish_then_watcher_loads_only_the_new_word(self):
        self.migrate()
        model = self.work / "trained.lwt"
        model.write_bytes(b"fresh-model")
        digest = hashlib.sha256(b"fresh-model").hexdigest()
        published = subprocess.run([str(self.store), "publish-model", str(self.data), "新词新词", str(model), "0.190000", FEATURE, digest], capture_output=True, text=True)
        self.assertEqual(published.returncode, 0, published.stderr)
        self.assertEqual((self.data / "models" / "新词新词.lwt").read_bytes(), b"fresh-model")
        self.assertIn(f"feature={FEATURE}", self.conf.read_text())
        self.assertIn(digest, self.conf.read_text())
        self.assertIn("official=untouched", self.conf.read_text())
        base = self.work / "bin"
        base.mkdir()
        (base / "wakeword_template").write_text(textwrap.dedent(f"""\
            #!/bin/sh
            case "$1" in
              info) echo 'FEATURE mfcc-lifter32 model_version=8 dimension=32 calibration=duration-bank2-candidate2-norm';;
              check) exit 0;;
              detect) printf '%s\\n' "$*" > "$FIXTURE/started"; echo 'WAKE 新词新词 0.1'; sleep 30;;
            esac
        """))
        (base / "wakeword_template").chmod(0o755)
        (base / "ww_store").write_bytes(self.store.read_bytes())
        (base / "ww_store").chmod(0o755)
        reader = self.work / "reader"
        reader.write_text("#!/bin/sh\nsleep 30\n")
        reader.chmod(0o755)
        supervisor = self.work / "supervisor"
        subprocess.run(["gcc", "-O2", str(ROOT / "hooks/wakeword/kws-supervisor.c"), "-o", str(supervisor)], check=True)
        watch = retarget(
            (ROOT / "hooks/wakeword/watch-ww.sh").read_text(),
            str(self.work) + "/",
            **{
                "/usr/lib/lx06/wakeword/wakeword_template": str(base / "wakeword_template"),
                "/usr/lib/lx06/xiaoai/processed-mic-read": str(reader),
                "/usr/lib/lx06/wakeword/kws-supervisor": str(supervisor),
                "/usr/lib/lx06/wakeword/ww-train.sh": str(base / "ww-train.sh"),
                "/data/wakeword": str(self.data),
            },
        )
        script = self.work / "watch.sh"
        script.write_text(watch)
        env = {**os.environ, "FIXTURE": str(self.work)}
        proc = subprocess.Popen(["sh", str(script)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            deadline = time.monotonic() + 8
            started = self.work / "started"
            while time.monotonic() < deadline and not started.exists() and proc.poll() is None:
                time.sleep(0.05)
            self.assertTrue(started.exists(), "detector was not started for the saved word")
            self.assertIn("新词新词", started.read_text())
            self.assertNotIn("旧词旧词", started.read_text())
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, 15)
                proc.wait(timeout=5)

    def test_model_still_has_live_name_when_replacement_stops_after_backup(self):
        model = self.work / "replacement.lwt"
        model.write_bytes(b"candidate")
        active = self.data / "models" / "新词新词.lwt"
        digest = hashlib.sha256(model.read_bytes()).hexdigest()
        command = [str(self.store), "publish-model", str(self.data),
                   "新词新词", str(model), "0.190000", FEATURE, digest]
        halted = subprocess.run(command, env={**os.environ, "WW_STORE_CRASH": "after-replace-backup"},
                                capture_output=True, text=True)
        self.assertEqual(halted.returncode, 99, halted.stderr)
        self.assertEqual(active.read_bytes(), b"new-model")
        backups = set((self.data / "journal").glob("prev-*"))
        self.assertEqual(len(backups), 1)
        again = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(active.read_bytes(), b"candidate")
        self.assertEqual(set((self.data / "journal").glob("prev-*")), backups)

    def test_explicit_word_cleanup_removes_owned_data_and_preserves_neighbors(self):
        store = ROOT / "hooks/wakeword/ww_store.c"
        cli = self.work / "remove-word"
        harness = self.work / "remove.c"
        harness.write_text('#include "ww_store.h"\n'
                           'int main(int n,char **v){return n!=3 || ww_store_remove_word(v[1],v[2]);}\n')
        subprocess.run(["gcc", "-O2", "-I", str(store.parent), str(store), str(harness), "-o", str(cli)], check=True)

        word = "旧词旧词"
        recs = self.data / "recs" / word
        (recs / "1.asr.json").write_text("voice-reference")
        (recs / "_test.wav").write_bytes(b"legacy-test")
        (recs / ".cache").write_bytes(b"legacy-cache")
        (recs / "never-follow").symlink_to(self.outside.parent, target_is_directory=True)
        root = self.data / "samples" / "acceptance"
        for label in (word, "新词新词"):
            rec = root / label / "s-fixture"
            rec.mkdir(parents=True)
            (rec / "audio.wav").write_bytes(b"legacy-independent-sample")
        (self.data / "models" / f"{word}.lwt.pending").write_bytes(b"incomplete")
        journal = self.data / "journal"
        journal.mkdir()
        (journal / "prev-1-1").write_bytes(struct.pack("<4sIII", b"LWT1", 8, 3, len(word.encode())) + word.encode())
        (journal / "prev-1-2").write_text("official=untouched\nword=旧词旧词|enabled=0\nword=新词新词|enabled=1\n", encoding="utf-8")
        (journal / "p05-cleared.txt").write_text("旧词旧词 -\n新词新词 -\n", encoding="utf-8")
        (journal / "p05-wipe").write_bytes(b"preserve migration intent")
        intent = "P05WIPE1\nfeature=prior\nword=旧词旧词\n".encode()
        (journal / "prev-1-3").write_bytes(intent + b"END\n")
        (journal / "prev-1-4").write_bytes(intent)
        for _ in range(2):
            subprocess.run([str(cli), str(self.data), word], check=True)
        self.assertFalse(recs.exists())
        self.assertFalse((root / word).exists())
        self.assertFalse(list((self.data / "models").glob(f"{word}.*")))
        self.assertFalse((journal / "prev-1-1").exists())
        self.assertEqual((journal / "prev-1-2").read_text(encoding="utf-8"), "official=untouched\nword=新词新词|enabled=1\n")
        self.assertEqual((journal / "p05-cleared.txt").read_text(encoding="utf-8"), "新词新词 -\n")
        self.assertEqual((journal / "p05-wipe").read_bytes(), b"preserve migration intent")
        self.assertEqual((journal / "prev-1-3").read_bytes(), intent + b"END\n")
        self.assertEqual((journal / "prev-1-4").read_bytes(), intent)
        self.assertEqual(self.outside.read_bytes(), b"do-not-touch")
        self.assertTrue((root / "新词新词" / "s-fixture" / "audio.wav").exists())

    def test_empty_library_idles_without_touching_official(self):
        empty = self.work / "empty"
        empty.mkdir()
        (empty / "official_xiaoai").write_bytes(b"0\n")
        (empty / "wakeword.conf").write_text("official=keep\n")
        empty.chmod(0o755)
        self.assertEqual(subprocess.run([str(self.store), "migrate", str(empty), FEATURE], check=True).returncode, 0)
        self.assertEqual((empty / "official_xiaoai").read_bytes(), b"0\n")
        self.assertIn("official=keep", (empty / "wakeword.conf").read_text())
        base = self.work / "empty-bin"
        base.mkdir()
        (base / "wakeword_template").write_text("#!/bin/sh\nif [ \"$1\" = info ]; then echo 'FEATURE mfcc-lifter32 model_version=8 dimension=32 calibration=duration-bank2-candidate2-norm'; fi\n")
        (base / "wakeword_template").chmod(0o755)
        (base / "ww_store").write_bytes(self.store.read_bytes()); (base / "ww_store").chmod(0o755)
        watch = retarget(
            (ROOT / "hooks/wakeword/watch-ww.sh").read_text(),
            str(self.work) + "/empty-tmp/",
            **{
                "/usr/lib/lx06/wakeword/wakeword_template": str(base / "wakeword_template"),
                "/data/wakeword": str(empty),
            },
        )
        (self.work / "empty-tmp").mkdir()
        from wake_log_fixture import relocate_wake_log
        (self.work / "empty-watch.sh").write_text(relocate_wake_log(watch, self.work / "empty-tmp" / "lx06-wake.log"))
        proc = subprocess.Popen(["sh", str(self.work / "empty-watch.sh")], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            time.sleep(0.4)
            self.assertIsNone(proc.poll(), "empty library must keep the listener running")
            log = (self.work / "empty-tmp" / "lx06-wake.log").read_text()
            self.assertIn("idle", log)
            self.assertEqual((empty / "official_xiaoai").read_bytes(), b"0\n")
        finally:
            proc.kill(); proc.wait(timeout=5)

    def test_train_script_saves_and_second_save_replaces_model(self):
        data = self.work / "train-data"
        (data / "recs" / "测试测试").mkdir(parents=True)
        for i in range(1, 7):
            (data / "recs" / "测试测试" / f"{i}.wav").write_bytes(b"R")
        data.chmod(0o755)
        (data / "wakeword.conf").write_text("official=keep\nword=测试测试|threshold=0.180000|link=app.sh|enabled=1\n")
        (data / "official_xiaoai").write_bytes(b"1\n")
        base = self.work / "train-bin"
        base.mkdir()
        (base / "wakeword_template").write_text(textwrap.dedent("""\
            #!/bin/sh
            if [ "$1" = info ]; then echo 'FEATURE mfcc-lifter32 model_version=8 dimension=32 calibration=duration-bank2-candidate2-norm'; exit 0; fi
            if [ "$1" = quality ]; then exit 0; fi
            if [ "$1" = train ]; then printf 'model-v1' > "$3"; exit 0; fi
            exit 1
        """))
        (base / "wakeword_template").chmod(0o755)
        (base / "wakeword_calibrate").write_text("#!/bin/sh\n# Stub joint success only; real all-word coverage is test_wake_joint.\n[ \"$1\" != joint ] || exit 0\necho 'CALIBRATED 0.210000 mfcc-lifter32:8:duration-bank2-candidate2-norm recordings=6'\n")
        (base / "wakeword_calibrate").chmod(0o755)
        (base / "ww_store").write_bytes(self.store.read_bytes()); (base / "ww_store").chmod(0o755)
        (self.work / "train-tmp").mkdir()
        script = retarget(
            (ROOT / "hooks/wakeword/ww-train.sh").read_text(),
            str(self.work) + "/train-tmp/",
            **{"/usr/lib/lx06/wakeword": str(base), "/data/wakeword": str(data)},
        )
        (base / "ww-train.sh").write_text(script)
        result = subprocess.run(["sh", str(base / "ww-train.sh"), "测试测试"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("训练完成", result.stdout)
        self.assertEqual((data / "models" / "测试测试.lwt").read_bytes(), b"model-v1")
        conf = (data / "wakeword.conf").read_text()
        self.assertIn("official=keep", conf)
        self.assertIn("link=app.sh", conf)
        self.assertIn(FEATURE, conf)
        self.assertEqual((data / "official_xiaoai").read_bytes(), b"1\n")
        (base / "wakeword_template").write_text(textwrap.dedent("""\
            #!/bin/sh
            if [ "$1" = info ]; then echo 'FEATURE mfcc-lifter32 model_version=8 dimension=32 calibration=duration-bank2-candidate2-norm'; exit 0; fi
            if [ "$1" = quality ]; then exit 0; fi
            if [ "$1" = train ]; then printf 'model-v2' > "$3"; exit 0; fi
            exit 1
        """))
        again = subprocess.run(["sh", str(base / "ww-train.sh"), "测试测试"], capture_output=True, text=True)
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual((data / "models" / "测试测试.lwt").read_bytes(), b"model-v2")
        self.assertFalse(list((data / "journal").glob("prev-*")),
                         "a durable publication must not accumulate old models or configs")


if __name__ == "__main__":
    unittest.main()
