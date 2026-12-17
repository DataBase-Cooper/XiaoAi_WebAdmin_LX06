"""Offline exercise of the production watcher with isolated device boundaries."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
WATCHER = ROOT / 'hooks/wakeword/watch-ww.sh'


class RuntimeNameFilterTest(unittest.TestCase):
    def test_detector_receives_only_three_or_four_cjk_names(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            data = root / 'data'
            models = data / 'models'
            models.mkdir(parents=True)
            names = ['豆包', '马斯克', '小智小智', '豆包豆包', '小智小智小', '小爱小爱同学', '小智A', '小智Ａ', '小智䷿', '小智ꀀ']
            rows = []
            for name in names:
                content = ('model:' + name).encode()
                (models / (name + '.lwt')).write_bytes(content)
                rows.append(('word=%s|enabled=1|threshold=0.18|feature=fixture:1|model_sha256=%s\n' %
                             (name, hashlib.sha256(content).hexdigest())).encode())
            for name, extra in [('禁用词', 'enabled=0|feature=fixture:1'),
                                ('错误摘要', 'enabled=1|feature=fixture:1'),
                                ('错误特征', 'enabled=1|feature=other:1')]:
                content = ('model:' + name).encode()
                (models / (name + '.lwt')).write_bytes(content)
                digest = '0' * 64 if name == '错误摘要' else hashlib.sha256(content).hexdigest()
                rows.append(('word=%s|%s|threshold=0.18|model_sha256=%s\n' %
                             (name, extra, digest)).encode())
                names.append(name)
            corrupt = b'\xe4\xb8\xad\xe6\x96\x87\xff'
            corrupt_model = b'corrupt-model'
            with open(os.fsencode(models) + b'/' + corrupt + b'.lwt', 'wb') as f:
                f.write(corrupt_model)
            rows.append(b'word=' + corrupt + b'|enabled=1|threshold=0.18|feature=fixture:1|model_sha256=' +
                        hashlib.sha256(corrupt_model).hexdigest().encode() + b'\n')
            conf = data / 'wakeword.conf'
            original = b''.join(rows)
            conf.write_bytes(original)
            tpl = root / 'tpl'
            tpl.write_text('''#!/bin/sh
case "$1" in
info) echo 'FEATURE fixture model_version=1 dimension=1';;
check) exit 0;;
detect) shift; printf '%s\\n' "$@" > "${FIXTURE}/args"; echo 'WAKE 小智小智 0.1'; sleep 30;;
esac
''')
            reader = root / 'reader'
            reader.write_text('#!/bin/sh\nsleep 30\n')
            tpl.chmod(0o755)
            reader.chmod(0o755)
            supervisor = root / 'supervisor'
            subprocess.run(['gcc', '-O2', str(ROOT / 'hooks/wakeword/kws-supervisor.c'), '-o', str(supervisor)], check=True)
            source = WATCHER.read_text(encoding='utf-8')
            source = source.replace('/usr/lib/lx06/wakeword/wakeword_template', str(tpl))
            source = source.replace('/usr/lib/lx06/wakeword/kws-supervisor', str(supervisor))
            source = source.replace('/usr/lib/lx06/xiaoai/processed-mic-read', str(reader))
            source = source.replace('/data/wakeword', str(data))
            source = source.replace('/tmp/', str(root) + '/')
            script = root / 'watch.sh'
            script.write_text(source, encoding='utf-8')
            env = dict(os.environ, FIXTURE=str(root), LC_ALL='C')
            proc = subprocess.Popen(['sh', str(script)], env=env, start_new_session=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                deadline = time.monotonic() + 10
                event = root / 'lx06-ww-event'
                while time.monotonic() < deadline and not event.exists() and proc.poll() is None:
                    time.sleep(.05)
                self.assertTrue(event.exists(), 'watcher did not produce event: ' +
                                (proc.stderr.read().decode(errors='replace') if proc.poll() is not None else 'timeout'))
                args = (root / 'args').read_text(encoding='utf-8').splitlines()
                self.assertEqual([arg.split('=', 1)[0] for arg in args], ['马斯克', '小智小智', '豆包豆包'])
                self.assertTrue(event.read_text(encoding='utf-8').startswith('小智小智 0.1 '))
                self.assertEqual(conf.read_bytes(), original)
                self.assertEqual({os.fsencode(p.name) for p in models.iterdir()},
                                 {n.encode() + b'.lwt' for n in names} | {corrupt + b'.lwt'})
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, 15)
                proc.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main()
