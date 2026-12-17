"""Offline characterization of current watcher leak; not a safety acceptance test.

Run only in a private mount/network namespace with a disposable /dev/shm tmpfs.
The production script is path-relocated; fixture files contain synthetic data.
"""
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAME = '小智小智'


def wait_until(predicate, timeout=8):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(.02)
    raise AssertionError('fixture did not reach expected state')


class LeakCharacterization(unittest.TestCase):
    def test_repeated_kill_and_active_watcher_preserve_existing_data(self):
        self.assertEqual(subprocess.check_output(['stat', '-f', '-c', '%T', '/dev/shm'], text=True).strip(), 'tmpfs')
        with tempfile.TemporaryDirectory(dir='/dev/shm', prefix='ww-leak-') as td:
            root = Path(td)
            data = root / 'data'
            models = data / 'models'
            models.mkdir(parents=True)
            model = models / (NAME + '.lwt')
            content = b'synthetic-trained-model-' * 4096
            model.write_bytes(content)
            digest = hashlib.sha256(content).hexdigest()
            historical = root / 'ww-watch-historical'
            historical.mkdir()
            (historical / 'keep').write_bytes(b'historical')
            victim = root / 'victim'
            victim.write_bytes(b'symlink target must survive')
            (historical / 'link').symlink_to(victim)
            tpl = root / 'tpl'
            tpl.write_text('''#!/bin/sh
case "$1" in
info) echo 'FEATURE fixture model_version=1 dimension=1';;
check) exit 0;;
detect) echo started > "$FIXTURE/started"; sleep 60;;
esac
''')
            tpl.chmod(0o755)
            reader = root / 'reader'
            reader.write_text('#!/bin/sh\nsleep 60\n')
            reader.chmod(0o755)
            supervisor = root / 'supervisor'
            subprocess.run(['gcc', '-O2', str(ROOT / 'hooks/wakeword/kws-supervisor.c'), '-o', str(supervisor)], check=True)
            watcher = (ROOT / 'hooks/wakeword/watch-ww.sh').read_text()
            watcher = watcher.replace('/usr/lib/lx06/wakeword/wakeword_template', str(tpl))
            watcher = watcher.replace('/usr/lib/lx06/wakeword/kws-supervisor', str(supervisor))
            watcher = watcher.replace('/usr/lib/lx06/xiaoai/processed-mic-read', str(reader))
            watcher = watcher.replace('/data/wakeword', str(data))
            watcher = watcher.replace('/tmp/', str(root) + '/')
            script = root / 'watch.sh'
            from wake_log_fixture import relocate_wake_log
            script.write_text(relocate_wake_log(watcher, root / 'lx06-wake.log'))
            conf = data / 'wakeword.conf'
            def config(value):
                conf.write_text(f'word={NAME}|enabled=1|feature=fixture:1|model_sha256={value}\n')
            def start():
                return subprocess.Popen(['sh', str(script)], env={**os.environ, 'FIXTURE': str(root)}, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            def kill(proc):
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(timeout=5)
            config(digest)
            active = start()
            try:
                wait_until(lambda: (root / 'started').exists())
                active_dir = root / f'ww-watch-{active.pid}'
                self.assertEqual((active_dir / (NAME + '.lwt')).read_bytes(), content)
                config('0' * 64)
                leaked = []
                for _ in range(3):
                    proc = start()
                    try:
                        snapshot = root / f'ww-watch-{proc.pid}' / (NAME + '.lwt')
                        wait_until(lambda: snapshot.exists() and snapshot.stat().st_size == len(content))
                        wait_until(lambda: (root / 'lx06-wake.log').exists() and 'idle:' in (root / 'lx06-wake.log').read_text())
                        kill(proc)
                        self.assertEqual(snapshot.read_bytes(), content)
                        leaked.append(snapshot)
                    finally:
                        kill(proc)
                self.assertIsNone(active.poll())
                self.assertEqual((active_dir / (NAME + '.lwt')).read_bytes(), content)
                self.assertEqual(model.read_bytes(), content)
                self.assertEqual((historical / 'keep').read_bytes(), b'historical')
                self.assertTrue((historical / 'link').is_symlink())
                self.assertEqual(victim.read_bytes(), b'symlink target must survive')
                saved_model = models / 'saved-trained.lwt'
                model.rename(saved_model)
                model.symlink_to(victim)
                proc = start()
                try:
                    snapshot = root / f'ww-watch-{proc.pid}' / (NAME + '.lwt')
                    wait_until(lambda: snapshot.exists() and snapshot.stat().st_size == len(victim.read_bytes()))
                    kill(proc)
                    self.assertEqual(snapshot.read_bytes(), victim.read_bytes())
                    self.assertTrue(model.is_symlink())
                    self.assertEqual(saved_model.read_bytes(), content)
                    self.assertEqual(victim.read_bytes(), b'symlink target must survive')
                    self.assertIsNone(active.poll())
                finally:
                    kill(proc)
                print(f'CHARACTERIZATION: {len(leaked)} rejected snapshots survived SIGKILL; symlink source was followed; active watcher and historical sentinel preserved')
            finally:
                kill(active)


if __name__ == '__main__':
    unittest.main(verbosity=2)
