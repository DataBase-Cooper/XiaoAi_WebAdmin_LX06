"""Production shell paths on disposable tmpfs fixtures; no device access."""
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
WATCH = ROOT / 'hooks/wakeword/watch-ww.sh'
TRAIN = ROOT / 'hooks/wakeword/ww-train.sh'
NAME = '小智小智'
FEATURE = 'mfcc-lifter32:8:duration-bank2-candidate1'


def snapshot(path):
    result = {}
    for p in sorted(path.rglob('*')):
        key = str(p.relative_to(path))
        st = p.lstat()
        metadata = (st.st_mode, st.st_ino, st.st_mtime_ns, st.st_ctime_ns)
        if p.is_symlink():
            result[key] = ('link', os.readlink(p), metadata)
        elif p.is_file():
            result[key] = ('file', p.read_bytes(), metadata)
        else:
            result[key] = ('dir', metadata)
    return result


class StoreReadOnly(unittest.TestCase):
    def setUp(self):
        fs = subprocess.check_output(['stat', '-f', '-c', '%T', '/dev/shm'], text=True).strip()
        self.assertEqual(fs, 'tmpfs', 'fixtures require a disposable tmpfs')
        self.tmp = tempfile.TemporaryDirectory(dir='/dev/shm', prefix='ww-store-test-')
        self.root = Path(self.tmp.name)
        self.data = self.root / 'data'
        (self.data / 'models').mkdir(parents=True)
        rec = self.data / 'recs' / NAME
        rec.mkdir(parents=True)
        for i in range(1, 4):
            (rec / f'{i}.wav').write_bytes(b'synthetic recording')
        self.base = self.root / 'base'
        self.base.mkdir()
        self.tpl = self.base / 'wakeword_template'
        self.tpl.write_text('''#!/bin/sh
case "$1" in
 info) echo 'FEATURE mfcc-lifter32 model_version=8 dimension=32 calibration=duration-bank2-candidate1';;
 check) [ "$(cat "$2")" = eligible ];;
 train) printf trained > "$3";;
 detect) echo "$@" > "$FIXTURE/started"; echo 'WAKE 小智小智 0.1'; sleep 30;;
esac
''')
        self.tpl.chmod(0o755)
        cal = self.base / 'wakeword_calibrate'
        cal.write_text(f'#!/bin/sh\necho "CALIBRATED 0.20 {FEATURE}"\n')
        cal.chmod(0o755)
        self.reader = self.root / 'reader'
        self.reader.write_text('#!/bin/sh\nsleep 30\n')
        self.reader.chmod(0o755)
        self.supervisor = self.root / 'supervisor'
        subprocess.run(['gcc', '-O2', str(WATCH.parent / 'kws-supervisor.c'), '-o', str(self.supervisor)], check=True)
        # Execute the production script with only absolute deployment paths redirected.
        self.trainer = self.root / 'train.sh'
        self.trainer.write_text(TRAIN.read_text().replace('/usr/lib/lx06/wakeword', str(self.base)).replace('/data/wakeword', str(self.data)).replace('/tmp/', str(self.root) + '/'))
        watcher = WATCH.read_text().replace('/usr/lib/lx06/wakeword/wakeword_template', str(self.tpl)).replace('/usr/lib/lx06/xiaoai/processed-mic-read', str(self.reader)).replace('/usr/lib/lx06/wakeword/kws-supervisor', str(self.supervisor)).replace('/usr/lib/lx06/wakeword/ww-train.sh', str(self.trainer)).replace('/data/wakeword', str(self.data)).replace('/tmp/', str(self.root) + '/')
        self.watcher = self.root / 'watch.sh'
        from wake_log_fixture import relocate_wake_log
        self.watcher.write_text(relocate_wake_log(watcher, self.root / 'lx06-wake.log'))
        self.conf = self.data / 'wakeword.conf'

    def tearDown(self):
        self.tmp.cleanup()

    def config(self, digest='0' * 64, feature=FEATURE):
        self.conf.write_text(f'official=untouched\nword={NAME}|enabled=1|threshold=0.2|feature={feature}|model_sha256={digest}\n')

    def run_watcher(self, expected, via_service=False):
        before = snapshot(self.data)
        command = ['sh', str(self.watcher)]
        if via_service:
            service = WATCH.parent / 'lx06wakeword'
            source = service.read_text().replace('/usr/lib/lx06/wakeword/watch-ww.sh', str(self.watcher))
            wrapper = self.root / 'service.sh'
            wrapper.write_text('''procd_open_instance() { :; }
procd_set_param() { if [ "$1" = command ]; then shift; sh "$@" & child=$!; fi; }
procd_close_instance() { :; }
''' + source + '\nstart_service\nwait "$child"\n')
            command = ['sh', str(wrapper)]
        proc = subprocess.Popen(command, env=dict(os.environ, FIXTURE=str(self.root)), start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            end = time.monotonic() + 8
            marker = self.root / ('started' if expected else 'lx06-wake.log')
            while time.monotonic() < end and not marker.exists() and proc.poll() is None:
                time.sleep(.02)
            self.assertTrue(marker.exists(), 'watcher did not reach expected path')
            if expected:
                event = self.root / 'lx06-ww-event'
                while time.monotonic() < end and not event.exists() and proc.poll() is None:
                    time.sleep(.02)
                self.assertTrue(event.exists(), 'eligible model was not recognized')
                self.assertTrue(event.read_text().startswith(NAME + ' 0.1 '))
            else:
                time.sleep(.3)
                self.assertFalse((self.root / 'started').exists())
            self.assertEqual(snapshot(self.data), before)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
            proc.communicate(timeout=5)
        self.assertEqual(snapshot(self.data), before, 'shutdown changed persistent store')

    def test_service_start_missing_model_is_read_only(self):
        self.config()
        self.run_watcher(False, via_service=True)

    def test_service_start_existing_model_recognizes_read_only(self):
        content = b'eligible'
        (self.data / 'models' / (NAME + '.lwt')).write_bytes(content)
        self.config(hashlib.sha256(content).hexdigest())
        self.run_watcher(True, via_service=True)

    def test_direct_trainer_with_valid_inputs_is_disabled(self):
        content = b'eligible'
        (self.data / 'models' / (NAME + '.lwt')).write_bytes(content)
        self.config(hashlib.sha256(content).hexdigest())
        before = snapshot(self.data)
        for lock in ('0', '1'):
            result = subprocess.run(['sh', str(self.trainer), NAME], env={**os.environ, 'LX06_WW_LOCK_HELD': lock}, capture_output=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn('训练已暂停', result.stderr.decode())
            self.assertEqual(snapshot(self.data), before)

    def test_watcher_missing_model_does_not_train_or_rewrite_config(self):
        self.config()
        self.run_watcher(False)

    def test_watcher_incompatible_model_does_not_create_marker(self):
        self.config()
        (self.data / 'models' / (NAME + '.lwt')).write_bytes(b'incompatible')
        self.run_watcher(False)

    def test_watcher_legacy_calibration_is_not_migrated(self):
        content = b'eligible'
        (self.data / 'models' / (NAME + '.lwt')).write_bytes(content)
        self.config(hashlib.sha256(content).hexdigest(), feature='mfcc-lifter32:8')
        self.run_watcher(False)

    def test_watcher_eligible_model_still_recognizes(self):
        content = b'eligible'
        (self.data / 'models' / (NAME + '.lwt')).write_bytes(content)
        self.config(hashlib.sha256(content).hexdigest())
        self.run_watcher(True)

    def test_direct_trainer_refuses_symlink_and_preserves_config(self):
        self.config()
        victim = self.data / 'victim'
        victim.write_bytes(b'valuable user data')
        (self.data / 'wakeword.conf.tmp').symlink_to(victim)
        before = snapshot(self.data)
        result = subprocess.run(['sh', str(self.trainer), NAME], capture_output=True, timeout=10)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(snapshot(self.data), before)


if __name__ == '__main__':
    unittest.main()
