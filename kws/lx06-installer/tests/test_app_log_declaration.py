import ctypes
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LogAndNameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        web = (ROOT / 'hooks/webd/webd.c').read_text()
        names = web[web.index('static int ww_cjk3'):web.index('static int ww_cjk3') + 1100]
        names = names[:names.index('\n}', names.index('static int ww_name_ok')) + 2]
        source = '#define _GNU_SOURCE\n#include "app-log-declaration.h"\n' + names + '''
int parse(const char *s, char *out) {
 FILE *f=fmemopen((void *)s,strlen(s),"r");
 int rc=app_log_declaration(f,out,512); fclose(f);return rc;
}
int valid(const char *s) { return ww_name_ok(s); }
'''
        (root / 'test.c').write_text(source)
        subprocess.run(['gcc', '-shared', '-fPIC', '-Wall', '-Wextra', '-Werror',
                        '-I' + str(ROOT / 'hooks/webd'), str(root / 'test.c'),
                        '-o', str(root / 'test.so')], check=True)
        cls.lib = ctypes.CDLL(str(root / 'test.so'))
        cls.lib.parse.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        cls.lib.valid.argtypes = [ctypes.c_char_p]

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def parse(self, s):
        out = ctypes.create_string_buffer(512)
        rc = self.lib.parse(s.encode(), out)
        return rc, out.value.decode()

    def test_literal_and_prior_variables(self):
        cases = [
            ('logfile=/tmp/demo.log\n', '/tmp/demo.log'),
            ('logfile="/tmp/a b.log"\n', '/tmp/a b.log'),
            ("logfile='worker' # comment\n", 'worker'),
            ('BASE=/data/lx06\nLOG="${BASE}/logs/demo.log"\nlogfile=$LOG\n', '/data/lx06/logs/demo.log'),
            ('# LX06-LOGFILE: /tmp/explicit.log\n', '/tmp/explicit.log'),
            ('export LOG=/tmp/a.log\nlogfile="$LOG"\r\n', '/tmp/a.log'),
        ]
        for text, expected in cases:
            with self.subTest(text=text): self.assertEqual(self.parse(text), (1, expected))

    def test_missing_unsafe_and_malformed(self):
        for text in ['logfile=$UNKNOWN', 'logfile=$(touch /tmp/never)', 'logfile=`date`',
                     'logfile=', 'logfile=   ', 'logfile="unclosed', 'logfile=/tmp/a; rm -f /tmp/b',
                     'LOG=/tmp/a\nLOG=$(date)\nlogfile=$LOG']:
            with self.subTest(text=text): self.assertEqual(self.parse(text)[0], -1)
        for text in ['', 'l', 'echo logfile=/tmp/a', '# logfile=/tmp/a', 'xlogfile=/tmp/a',
                     'x' * 33000 + '\nlogfile=/tmp/late']:
            with self.subTest(text=text[:80]): self.assertEqual(self.parse(text)[0], 0)

    def test_real_xiaozhi_template(self):
        text = (ROOT.parent / 'webdeploy166/xz_watch.sh.tpl').read_text()
        self.assertEqual(self.parse(text), (1, '/data/lx06/logs/xiaozhi.watch.log'))

    def test_long_extension_line_does_not_hide_later_log_declaration(self):
        text='# LX06-EXTENSION-BEGIN\n# '+('x'*5000)+'\n# LX06-EXTENSION-END\nLOG=/tmp/watch.log\nlogfile=$LOG\n'
        self.assertEqual(self.parse(text),(1,'/tmp/watch.log'))
        # A continuation must never be mistaken for a fresh assignment.
        self.assertEqual(self.parse('#'+'x'*1022+'logfile=/tmp/not-a-declaration\n')[0],0)
        self.assertEqual(self.parse('#'+'x'*33000+'\nlogfile=/tmp/outside-budget\n')[0],0)

    def test_cjk_length_and_utf8(self):
        for word in ['豆包', '贾维斯', '小智小智', '小爱小爱同学', '龙龘', '\u4e00\u9fff']:
            with self.subTest(word=word): self.assertEqual(self.lib.valid(word.encode()), 1)
        for word in ['', '智', '小智小智小智智', '小a', ' 豆包', '豆包。']:
            self.assertEqual(self.lib.valid(word.encode()), 0)
        for raw in [b'\xe9', b'\xe9\x80', b'\xe9xx\xe9xx', b'\xc0\xaf' * 3]:
            self.assertEqual(self.lib.valid(raw), 0)


if __name__ == '__main__': unittest.main()
