"""Offline watcher/real supervisor: sequential loaded-set and restart isolation.

Synthetic detector emits controlled labels; no model inference or acoustic claims.
Run on private POSIX tmpfs with TMPDIR set there.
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


def wait_for(predicate, message, timeout=8):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = predicate()
        if value:
            return value
        time.sleep(.01)
    raise AssertionError(message)


class SequentialMembership(unittest.TestCase):
    def test_loaded_snapshot_and_detector_restart(self):
        with tempfile.TemporaryDirectory(prefix='membership-', dir=os.environ['TMPDIR']) as td:
            root = Path(td)
            data = root / 'data'
            models = data / 'models'
            models.mkdir(parents=True)
            old, similar, new = '小智小智', '小智小明', '小智小美'
            digests = {}
            for name in (old, similar, new):
                content = ('model-' + name).encode()
                (models / (name + '.lwt')).write_bytes(content)
                digests[name] = hashlib.sha256(content).hexdigest()
            conf = data / 'wakeword.conf'
            def config(names):
                conf.write_text(''.join('word=%s|enabled=1|feature=fixture:1|model_sha256=%s\n' % (name, digests[name]) for name in names))
            config((old, similar))
            tpl = root / 'tpl'
            tpl.write_text('''#!/bin/sh
case "$1" in
 info) echo 'FEATURE fixture model_version=1 dimension=1';;
 check) exit 0;;
 detect)
  shift
  n=1; [ ! -e "$FIXTURE/args1" ] || n=2
  printf '%s\\n' "$@" > "$FIXTURE/args$n"
  mkfifo "$FIXTURE/in$n"
  while IFS= read -r line; do printf '%s\\n' "$line"; done < "$FIXTURE/in$n"
  ;;
esac
''')
            reader = root / 'reader'
            reader.write_text('#!/bin/sh\nexec sleep 60\n')
            tpl.chmod(0o755); reader.chmod(0o755)
            supervisor = root / 'supervisor'
            cmd = ['arm-linux-gnueabihf-gcc', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-static'] if os.environ.get('KWS_SUPERVISOR_ARM') else ['gcc']
            subprocess.run(cmd + ['-O2', str(ROOT / 'hooks/wakeword/kws-supervisor.c'), '-o', str(supervisor)], check=True)
            if os.environ.get('KWS_SUPERVISOR_ARM'):
                supervisor.rename(root / 'supervisor-arm')
                supervisor.write_text('#!/bin/sh\nexec qemu-arm "' + str(root / 'supervisor-arm') + '" "$@"\n')
                supervisor.chmod(0o755)
            source = Path(os.environ.get('KWS_WATCHER_SOURCE', ROOT / 'hooks/wakeword/watch-ww.sh')).read_text()
            for a, b in [('/usr/lib/lx06/wakeword/wakeword_template', str(tpl)), ('/usr/lib/lx06/xiaoai/processed-mic-read', str(reader)), ('/usr/lib/lx06/wakeword/kws-supervisor', str(supervisor)), ('/data/wakeword', str(data)), ('/tmp/', str(root) + '/')]:
                source = source.replace(a, b)
            from wake_log_fixture import relocate_wake_log
            log_path = root / 'lx06-wake.log'
            script = root / 'watch.sh'; script.write_text(relocate_wake_log(source, log_path))
            proc = subprocess.Popen(['sh', str(script)], env={**os.environ, 'FIXTURE': str(root), 'LC_ALL': 'C'}, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            event = root / 'lx06-ww-event'
            try:
                wait_for(lambda: (root / 'in1').exists(), 'first detector missing')
                args = (root / 'args1').read_text().splitlines()
                self.assertEqual([x.split('=', 1)[0] for x in args], [old, similar])
                with open(root / 'in1', 'w', buffering=1) as stream:
                    def emit(label, score):
                        stream.write('WAKE %s %s\n' % (label, score))
                    def expect(label, score):
                        wait_for(lambda: event.exists() and event.read_text().startswith(label + ' ' + score + ' '), 'missing expected event ' + label)
                    emit(similar, '0.11'); expect(similar, '0.11')
                    config((new,))
                    # Old detector output delayed until after config replacement:
                    # its membership is the snapshot actually loaded, not new config.
                    emit(old, '0.12'); expect(old, '0.12')
                    emit(new, '0.13')
                    emit(similar, '0.14'); expect(similar, '0.14')
                    self.assertNotIn(new + ' 0.13', event.read_text())
                wait_for(lambda: (root / 'in2').exists(), 'replacement detector missing')
                args2 = (root / 'args2').read_text().splitlines()
                self.assertEqual([x.split('=', 1)[0] for x in args2], [new])
                with open(root / 'in2', 'w', buffering=1) as stream:
                    # Stale labels and confusables cannot cross to this instance.
                    stream.write('WAKE %s 0.21\nWAKE %s 0.22\nWAKE %s 0.23\n' % (old, similar, new))
                    wait_for(lambda: event.read_text().startswith(new + ' 0.23 '), 'replacement valid event missing')
                wait_for(lambda: log_path.exists() and 'wake label=' + new + ' score=0.23' in log_path.read_text(), 'replacement log missing')
                log = log_path.read_text()
                self.assertIn('wake label=' + old + ' score=0.12', log)
                self.assertIn('wake label=' + similar + ' score=0.14', log)
                for label, score in ((new, '0.13'), (old, '0.21'), (similar, '0.22')):
                    self.assertNotIn('wake label=' + label + ' score=' + score, log)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL); proc.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main(verbosity=2)
