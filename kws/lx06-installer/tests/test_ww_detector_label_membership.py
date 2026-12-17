"""Exercise actual watcher event forwarding with synthetic detector output, offline."""
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest

WATCHER = Path(__file__).resolve().parents[1] / 'hooks/wakeword/watch-ww.sh'


class DetectorLabelMembershipTest(unittest.TestCase):
    def test_only_exact_loaded_label_is_forwarded(self):
        # Valid-length but absent, disabled, incompatible, legacy, partial and
        # shell metacharacters must not become wake events or shell commands.
        for label in ('未加载', '禁用词', '错误摘要', '错误特征', '小智', '小智小',
                      '小智小智多', '小智小智*', '$(touch${IFS}PWNED)', '-n', '中\udcff文'):
            with self.subTest(label=label), tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as td:
                root = Path(td)
                data = root / 'data'
                models = data / 'models'
                models.mkdir(parents=True)
                rows = []
                for name, enabled, valid_hash, feature in [('小智小智', 1, True, 'fixture:1'), ('禁用词', 0, True, 'fixture:1'), ('错误摘要', 1, False, 'fixture:1'), ('错误特征', 1, True, 'other:1'), ('小智', 1, True, 'fixture:1')]:
                    content = ('fixture-' + name).encode()
                    (models / (name + '.lwt')).write_bytes(content)
                    digest = hashlib.sha256(content).hexdigest() if valid_hash else '0' * 64
                    rows.append(f'word={name}|enabled={enabled}|feature={feature}|model_sha256={digest}\n')
                conf = data / 'wakeword.conf'
                original = ''.join(rows).encode()
                conf.write_bytes(original)
                tpl = root / 'tpl'
                tpl.write_text('''#!/bin/sh
case "$1" in
 info) echo 'FEATURE fixture model_version=1 dimension=1';;
 check) exit 0;;
 detect) shift; printf '%s\\n' "$@" > "$FIXTURE/args"; printf 'WAKE %s 0.1\\n' "$BAD_LABEL"; : > "$FIXTURE/sent"; while [ ! -e "$FIXTURE/go" ]; do sleep .02; done; echo 'WAKE 小智小智 0.2'; sleep 30;;
esac
''', encoding='utf-8')
                reader = root / 'reader'
                reader.write_text('#!/bin/sh\nsleep 30\n')
                tpl.chmod(0o755)
                reader.chmod(0o755)
                supervisor = root / 'supervisor'
                subprocess.run(['gcc', '-O2', str(WATCHER.parent / 'kws-supervisor.c'), '-o', str(supervisor)], check=True)
                source = WATCHER.read_text(encoding='utf-8').replace('/usr/lib/lx06/wakeword/wakeword_template', str(tpl)).replace('/usr/lib/lx06/xiaoai/processed-mic-read', str(reader)).replace('/data/wakeword', str(data)).replace('/tmp/', str(root) + '/')
                source = source.replace('/usr/lib/lx06/wakeword/kws-supervisor', str(supervisor))
                script = root / 'watch.sh'
                script.write_text(source, encoding='utf-8')
                env = dict(os.environ, FIXTURE=str(root), BAD_LABEL=label, LC_ALL='C')
                proc = subprocess.Popen(['sh', str(script)], cwd=root, env=env, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    deadline = time.monotonic() + 10
                    while time.monotonic() < deadline and not (root / 'sent').exists() and proc.poll() is None:
                        time.sleep(.02)
                    self.assertTrue((root / 'sent').exists(), 'detector did not start')
                    self.assertEqual([(x.split('=', 1)[0]) for x in (root / 'args').read_text(encoding='utf-8').splitlines()], ['小智小智'])
                    # Allow the watcher to consume the emitted negative event.
                    time.sleep(.3)
                    event = root / 'lx06-ww-event'
                    self.assertFalse(event.exists(), f'forwarded non-member {label!r}')
                    self.assertFalse((root / 'PWNED').exists())
                    (root / 'go').touch()
                    deadline = time.monotonic() + 5
                    while time.monotonic() < deadline and not event.exists() and proc.poll() is None:
                        time.sleep(.02)
                    self.assertTrue(event.exists(), 'valid event not forwarded')
                    self.assertTrue(event.read_text(encoding='utf-8').startswith('小智小智 0.2 '))
                    self.assertEqual(conf.read_bytes(), original)
                finally:
                    if proc.poll() is None:
                        os.killpg(proc.pid, signal.SIGTERM)
                    proc.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main()
