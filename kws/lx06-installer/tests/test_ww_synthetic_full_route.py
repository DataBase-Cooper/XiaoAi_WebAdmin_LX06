"""Synthetic detector -> real watcher -> webd event dispatcher, NOT acoustic acceptance.

Run only inside a private mount/network namespace with TMPDIR on private tmpfs.
The webd translation unit is path-relocated, and only the final native-request
file is the sink; no web server, device, model inference or network is started.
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
WORDS = ('小智小智', '豆包豆包', '马斯克', '小美小美')


def wait(predicate, what):
    end = time.monotonic() + 10
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(.02)
    raise AssertionError('timeout: ' + what)


class RouteFixture(unittest.TestCase):
    epoch_mode = False

    def setUp(self):
        # Mandatory explicit isolation; never point fixture at persistent DATA.
        if os.environ.get('KWS_ISOLATED_SYNTHETIC') != '1' or os.environ.get('TMPDIR') != '/dev/shm':
            raise RuntimeError('run in private mount and network namespace with TMPDIR=/dev/shm')
        mounts = Path('/proc/self/mountinfo').read_text()
        if not any(' /dev/shm ' in line and ' - tmpfs ' in line for line in mounts.splitlines()):
            raise RuntimeError('/dev/shm must be an isolated tmpfs mount')
        if os.stat('/proc/self/ns/mnt').st_ino == os.stat('/proc/1/ns/mnt').st_ino:
            raise RuntimeError('private mount namespace required')
        if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
            raise RuntimeError('private network namespace required')
        self.tmp = tempfile.TemporaryDirectory(prefix='wwroute-', dir='/dev/shm')
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        root = self.root
        data = root / 'data'
        store = data / 'profiles/raw-slot4-hp65-g8-kwe2-v2' if self.epoch_mode else data
        models = store / 'models'; models.mkdir(parents=True)
        names = list(WORDS) + ['禁用词', '小智']
        rows = []
        for name in names:
            model = ('synthetic:' + name).encode() + b'x' * 128
            (models / (name + '.lwt')).write_bytes(model)
            rows.append('word=%s|enabled=%d|threshold=0.18|feature=fixture:1|model_sha256=%s\n' %
                        (name, name != '禁用词', hashlib.sha256(model).hexdigest()))
        (store / 'wakeword.conf').write_text(''.join(rows), encoding='utf-8')
        home = root / 'home'; home.mkdir()
        (home / 'epoch-capture-v2').touch()
        if self.epoch_mode:
            (store / 'capture-domain').write_text('raw-slot4-hp65-g8-kwe2-v2\n')
            (data / 'wakeword.conf').write_text(''.join(rows).replace('enabled=1','enabled=0'))
        else:
            shadow = data/'profiles/raw-slot4-hp65-g8-kwe2-v2'
            shadow.mkdir(parents=True)
            (shadow/'capture-domain').write_text('raw-slot4-hp65-g8-kwe2-v2\n')
            (shadow/'wakeword.conf').write_text(''.join(rows).replace('enabled=1','enabled=0'))
        tpl = home / 'wakeword_template'
        tpl.write_text('''#!/bin/sh
case "$1" in
 info) echo 'FEATURE fixture model_version=1 dimension=1';;
 check) exit 0;;
 detect|detect-epoch)
   mode=$1; shift; printf '%s\\n' "$@" > "$FIXTURE/args"
   [ -p "$FIXTURE/input" ] || mkfifo "$FIXTURE/input"
   if [ "$mode" = detect-epoch ]; then
     echo start >> "$FIXTURE/starts"
     IFS= read -r line < "$FIXTURE/input" && printf '%s\\n' "$line"
     cat >/dev/null
     echo committed > "$FIXTURE/flushed"
   else
     while IFS= read -r line; do printf '%s\\n' "$line"; done < "$FIXTURE/input"
   fi;;
esac
''', encoding='utf-8'); tpl.chmod(0o755)
        reader = root / 'reader'; reader.write_text('#!/bin/sh\nexec sleep 60\n'); reader.chmod(0o755)
        busy = root / 'session-run'
        busy.write_text('#!/bin/sh\n[ "$1" = busy ] && [ -f "$FIXTURE/managed-session" ]\n')
        busy.chmod(0o755)
        supervisor = root / 'supervisor'
        subprocess.run(['gcc', '-O2', str(ROOT / 'hooks/wakeword/kws-supervisor.c'), '-o', str(supervisor)], check=True)
        source = (ROOT / 'hooks/wakeword/watch-ww.sh').read_text(encoding='utf-8')
        for a, b in [('/usr/lib/lx06/wakeword/wakeword_template', str(tpl)),
                     ('/usr/lib/lx06/xiaoai/processed-mic-read', str(reader)),
                     ('/usr/lib/lx06/wakeword/kws-supervisor', str(supervisor)),
                     ('/data/wakeword', str(data)), ('/tmp/', str(root) + '/')]:
            source = source.replace(a, b)
        from wake_log_fixture import relocate_wake_log
        watch = root / 'watch.sh'; watch.write_text(relocate_wake_log(source, root / 'lx06-wake.log'), encoding='utf-8')
        args = ['sh', str(watch)]
        if self.epoch_mode:
            args.append('--attest-only')
        self.proc = subprocess.Popen(args, env={**os.environ, 'FIXTURE': str(root), 'LC_ALL': 'C'}, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(self.stop)
        wait(lambda: (root / 'input').exists(), 'watcher detector')
        self.assertEqual([x.split('=', 1)[0] for x in (root / 'args').read_text(encoding='utf-8').splitlines()], list(WORDS))
        self.stream = open(root / 'input', 'w', buffering=1, encoding='utf-8')
        self.addCleanup(self.stream.close)
        # Compile the actual webd translation unit and call its production poll;
        # relocate absolute fixture paths, never replace the decision functions.
        web = (ROOT / 'hooks/webd/webd.c').read_text(encoding='utf-8')
        # The production script checker trusts sticky /tmp as an ancestor.
        apps = tempfile.TemporaryDirectory(prefix='wwroute-apps-',dir='/tmp')
        self.addCleanup(apps.cleanup)
        self.apps = Path(apps.name)
        self.apps.chmod(0o755)
        for a, b in [('/tmp/', str(root) + '/'), ('/data/wakeword', str(data)), ('/data/lx06/apps', str(self.apps)), ('/usr/lib/lx06/wakeword', str(home))]:
            web = web.replace(a, b)
        relocated = root / 'webd.c'; relocated.write_text(web, encoding='utf-8')
        harness = root / 'poll.c'
        harness.write_text('''#include "webd.c"
int main(int argc, char **argv) {
  if (argc == 2 && !strcmp(argv[1], "profile-init"))
    return ww_raw_store_ready(1) ? 0 : 1;
  if (argc == 2 && !strcmp(argv[1], "profile-state")) {
    printf("%s %d %d\\n", WWCONF, ww_official_read(), ww_cloud_on());
    return 0;
  }
  if (argc > 1) {
    unsigned char epoch[LX06_IDLE_EPOCH_BYTES];
    if (lx06_idle_epoch_snapshot(epoch)) return 1;
    for (size_t i = 0; i < sizeof(epoch); ++i) printf("%02x", epoch[i]);
    puts("");
  } else ww_poll_routes();
  return 0;
}
''')
        exe = root / 'poll'; self.exe = exe
        subprocess.run(['gcc', '-O0', '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections', '-DARGTYPE=4',
                        *(['-DLX06_PRIVATE_RAW_PROFILE=1'] if self.epoch_mode else []),
                        f'-DLX06_SESSION_FILE="{root / "session"}"',
                        f'-DLX06_NATIVE_REQUEST="{root / "lx06-native-request"}"',
                        '-I' + str(ROOT / 'hooks/webd'), '-I' + str(ROOT / 'hooks/unified/dropbear-2017.75'),
                        '-I' + str(ROOT / 'hooks/robust'), '-I' + str(ROOT / 'hooks/unified/dropbear-2017.75/libtomcrypt/src/headers'),
                        str(harness), '-o', str(exe)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def stop(self):
        if self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(self.proc.pid, signal.SIGKILL); self.proc.wait(timeout=5)

    def emit(self, label, score='0.10'):
        self.stream.write('WAKE %s %s\n' % (label, score))

    def event_for(self, label, score):
        event = self.root / 'lx06-ww-event'
        wait(lambda: event.exists() and event.read_text(encoding='utf-8').startswith(label + ' ' + score + ' '), 'watcher event ' + label)
        return event

    def poll(self):
        subprocess.run([str(self.exe)], check=True, timeout=5)


class FullRoute(RouteFixture):
    def test_reject_unloaded_confusables_disabled_and_legacy(self):
        for label in ('小智', '小智小', '小智小明', '豆包', '豆包豆', '马斯', '小美小', '禁用词'):
            self.emit(label)
        # A following valid event is a barrier proving earlier lines consumed.
        self.emit(WORDS[0], '0.11'); event = self.event_for(WORDS[0], '0.11')
        log = (self.root / 'lx06-wake.log').read_text(encoding='utf-8')
        for label in ('小智', '小智小', '小智小明', '豆包', '豆包豆', '马斯', '小美小', '禁用词'):
            self.assertNotIn('wake label=' + label + ' score=', log)
        self.poll(); self.assertFalse(event.exists())
        self.assertFalse((self.root / 'lx06-native-request').exists())
        self.assertIn('TRIGGER-SUPPRESS-UNFENCED label=' + WORDS[0], (self.root / 'lx06-wake.log').read_text(encoding='utf-8'))

    def test_four_valid_synthetic_labels_are_fail_closed(self):
        for i, word in enumerate(WORDS):
            score = '0.%02d' % (10 + i)
            self.emit(word, score); event = self.event_for(word, score)
            self.poll(); self.assertFalse(event.exists())
            self.assertFalse((self.root / 'lx06-native-request').exists())
            self.assertIn('TRIGGER-SUPPRESS-UNFENCED label=' + word, (self.root / 'lx06-wake.log').read_text(encoding='utf-8'))

    def test_target_disabled_after_detection_is_rejected_by_dispatcher(self):
        self.emit(WORDS[0]); event = self.event_for(WORDS[0], '0.10')
        conf = self.root / 'data/wakeword.conf'
        original = conf.read_text(encoding='utf-8')
        conf.write_text(original.replace('word=' + WORDS[0] + '|enabled=1', 'word=' + WORDS[0] + '|enabled=0'), encoding='utf-8')
        self.poll(); self.assertFalse(event.exists())
        log = (self.root / 'lx06-wake.log').read_text(encoding='utf-8')
        self.assertIn('TRIGGER-MISS label=' + WORDS[0], log)
        self.assertNotIn('TRIGGER-SUPPRESS-UNFENCED label=' + WORDS[0], log)
        self.assertFalse((self.root / 'lx06-native-request').exists())

    def test_old_event_from_watcher_is_rejected(self):
        self.emit(WORDS[0]); event = self.event_for(WORDS[0], '0.10')
        label, score, stamp = event.read_text(encoding='utf-8').split()
        event.write_text('%s %s %.2f\n' % (label, score, float(stamp) - 10), encoding='utf-8')
        self.poll(); self.assertFalse(event.exists())
        self.assertFalse((self.root / 'lx06-native-request').exists())
        self.assertNotIn('TRIGGER-SUPPRESS-UNFENCED label=' + label, (self.root / 'lx06-wake.log').read_text(encoding='utf-8'))

    @unittest.expectedFailure
    def test_intended_valid_wake_remains_blocked_without_session_provenance(self):
        # This desired outcome is intentionally XFAIL; failing closed is required.
        self.emit(WORDS[0]); event = self.event_for(WORDS[0], '0.10')
        self.poll()
        self.assertFalse(event.exists())
        self.assertIn('TRIGGER-SUPPRESS-UNFENCED label=' + WORDS[0], (self.root / 'lx06-wake.log').read_text(encoding='utf-8'))
        self.assertTrue((self.root / 'lx06-native-request').exists(), 'valid wake intentionally blocked: event lacks session provenance')


class AttestedRoute(RouteFixture):
    epoch_mode = True

    def test_session_handoff_flushes_and_only_resumes_when_idle(self):
        epoch = subprocess.check_output([str(self.exe), 'snapshot'], text=True).strip()
        token = self.root/'managed-session'
        token.touch()
        self.stream.write(f'WAKE_EPOCH {WORDS[0]} 0.1 {"01"*16} {epoch} 0 19200 {time.monotonic_ns()//1_000_000}\n')
        wait((self.root/'lx06-ww-attestation.epoch').exists, 'drained detector handoff')
        self.poll()
        self.assertFalse((self.root/'lx06-ww-event.epoch').exists())
        self.assertFalse((self.root/'lx06-native-request').exists())
        self.assertTrue((self.root/'flushed').exists())
        time.sleep(2.3)
        self.assertEqual((self.root/'starts').read_text(), 'start\n')
        token.unlink()
        wait(lambda: (self.root/'starts').read_text() == 'start\nstart\n', 'idle detector restart')

    def test_initialization_and_profile_switch_preserve_original_state(self):
        root = self.root / 'data'
        raw = root/'profiles/raw-slot4-hp65-g8-kwe2-v2'
        old_config = (root/'wakeword.conf').read_bytes()
        (root/'official_xiaoai').write_text('0')
        (root/'cloud-verify').write_text('on\n')
        (raw/'official_xiaoai').write_text('1')
        (raw/'cloud-verify').write_text('off\n')
        def state():
            return subprocess.check_output([self.exe, 'profile-state'],text=True).split()
        self.assertEqual(state(), [str(raw/'wakeword.conf'), '0', '0'])
        (self.root/'home/epoch-capture-v2').unlink()
        self.assertEqual(state(), [str(root/'wakeword.conf'), '0', '1'])
        (self.root/'home/epoch-capture-v2').touch()
        raw.rename(raw.with_name('existing-domain'))
        self.assertEqual(state()[0], '/dev/null/wakeword.conf')
        self.assertFalse(raw.exists(), 'ordinary status reads must not create a profile')
        subprocess.run([self.exe,'profile-init'],check=True)
        self.assertEqual((raw/'capture-domain').read_text(),'raw-slot4-hp65-g8-kwe2-v2\n')
        (raw/'capture-domain').write_text('foreign\n')
        self.assertNotEqual(subprocess.run([self.exe,'profile-init']).returncode,0)
        self.assertEqual((raw/'capture-domain').read_text(),'foreign\n')
        self.assertEqual((root/'wakeword.conf').read_bytes(),old_config)

    def test_matching_epoch_reaches_native_and_fenced_events_are_refused(self):
        epoch = subprocess.check_output([str(self.exe), 'snapshot'], text=True).strip()
        source = '01' * 16
        event = self.root / 'lx06-ww-event.epoch'
        request = self.root / 'lx06-native-request'

        def send(token, offset_ms):
            stamp = time.monotonic_ns() // 1_000_000 + offset_ms
            record = f'{WORDS[0]} 0.1 {source} {token} 0 19200 {stamp}\n'
            # Exercise the private Web consumer in isolation from the sidecar.
            event.write_text(record)
            event.chmod(0o600)
            wait(event.exists, 'attested watcher event')
            self.poll()
            self.assertFalse(event.exists())
            return stamp

        other = '02' * 16
        self.assertNotEqual(other, epoch)
        stamp = send(epoch, 0)
        self.assertEqual(request.read_text(), f'wake2 {epoch} {source} 19200 {stamp + 3000}\n')
        request.unlink()
        send(other, 0)
        self.assertFalse(request.exists())
        send(epoch, -3250)
        self.assertFalse(request.exists())
        raw = self.root / 'data/profiles/raw-slot4-hp65-g8-kwe2-v2'
        config = raw / 'wakeword.conf'
        original = config.read_text()
        config.write_text(original.replace('threshold=0.18', 'threshold=0.09'))
        send(epoch, 0)
        self.assertFalse(request.exists(), 'Web must recheck the raw threshold')
        config.write_text(original.replace('enabled=1', 'enabled=0'))
        send(epoch, 0)
        self.assertFalse(request.exists(), 'disabled raw word must not dispatch')
        (self.apps/'probe.sh').write_text('#!/bin/sh\n# LX06-LOCALWAKEUP: on\n')
        config.write_text(original.replace('enabled=1','enabled=1|link=probe.sh'))
        send(epoch, 0)
        self.assertFalse(request.exists(), 'a raw script binding must not use the native route')
        self.assertIn('GUARDED-SCRIPT-REQUIRED', (self.root/'lx06-wake.log').read_text())
        config.write_text(original)
        (raw/'capture-domain').write_text('wrong-profile\n')
        send(epoch, 0)
        self.assertFalse(request.exists(), 'a mismatched domain must refuse dispatch')


if __name__ == '__main__':
    unittest.main(verbosity=2)
