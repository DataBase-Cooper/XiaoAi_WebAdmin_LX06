"""Offline handler counterexamples; synthetic files only, no service or network.

Run on Linux in a private mount/network namespace with TMPDIR on a POSIX tmpfs.
Real multipart handler and app_atomic; deployment, locks and capacity are stubs.
These tests characterize current behavior, not quota acceptance.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_greeting_upload_handler_red import PREFIX, ROOT


class StagingCounterexamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='upload-accounting-', dir=os.environ['TMPDIR'])
        cls.root = Path(cls.temp.name)
        src = (ROOT/'hooks/webd/webd.c').read_text(encoding='utf8')
        write = src[src.index('static int write_all('):src.index('\n}', src.index('static int write_all('))+2]
        atomic = src[src.index('static int app_atomic('):src.index('/* 部署：', src.index('static int app_atomic('))]
        handler = src[src.index('static void h_apps_upload('):src.index('static int app_log_open(')]
        prefix = PREFIX.replace('#define LX06_STATAT fstatat', '#define LX06_STATAT fstatat\n#define LX06_FSTAT fstat')
        start = prefix.index('static int app_atomic(')
        end = prefix.index('static int appmeta_append(', start)
        prefix = prefix[:start] + write + '\n' + atomic + '\nstatic int app_copy_from_tmp(int d,const char*n,size_t len){(void)d;(void)n;(void)len;errno=EIO;return -1;}\n' + prefix[end:]
        main = r'''
int main(void) {
 const char body[]="--testboundary\r\nContent-Disposition: form-data; name=\"file\"; filename=\"fixture.sh\"\r\n\r\nNEW-CONTENT\r\n--testboundary--\r\n";
 h_apps_upload(0,"",body,sizeof(body)-1,"");
 printf("%d\n",status); return 0;
}
'''
        c = cls.root/'harness.c'; c.write_text(prefix+handler+main, encoding='utf8')
        subprocess.run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror',str(c),'-o',str(cls.root/'harness')], check=True)

    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()

    def fixture(self):
        root = Path(tempfile.mkdtemp(dir=self.root))
        (root/'tmp').mkdir(mode=0o700)
        return root

    def upload(self, root):
        p = subprocess.run([str(self.root/'harness')],cwd=root,check=True,capture_output=True,text=True,timeout=5,env={'PATH':'/usr/bin:/bin'})
        return int(p.stdout.strip())

    def test_deploy_failure_retains_new_file_and_preexisting_different_file(self):
        p=self.fixture(); old=p/'tmp'/'old.sh'; old.write_bytes(b'OLD')
        self.assertEqual(self.upload(p),500)
        self.assertEqual(old.read_bytes(),b'OLD')
        self.assertEqual((p/'tmp'/'fixture.sh').read_bytes(),b'NEW-CONTENT')

    def test_same_name_failed_deployment_replaces_old_staged_file(self):
        p=self.fixture(); old=p/'tmp'/'fixture.sh'; old.write_bytes(b'OLD')
        self.assertEqual(self.upload(p),500)
        self.assertEqual(old.read_bytes(),b'NEW-CONTENT')

    def test_symlink_target_is_untouched(self):
        p=self.fixture(); outside=p/'outside'; outside.write_bytes(b'OLD')
        (p/'tmp'/'fixture.sh').symlink_to(outside)
        self.assertEqual(self.upload(p),500)
        self.assertTrue((p/'tmp'/'fixture.sh').is_symlink())
        self.assertEqual(outside.read_bytes(),b'OLD')

    def test_existing_staged_bytes_do_not_trigger_aggregate_rejection(self):
        p=self.fixture(); old=p/'tmp'/'old.sh'; old.write_bytes(b'X'*1024*1024)
        self.assertEqual(self.upload(p),500) # injected DATA failure, not a quota rejection
        self.assertEqual(old.stat().st_size,1024*1024)
        self.assertEqual((p/'tmp'/'fixture.sh').read_bytes(),b'NEW-CONTENT')

if __name__ == '__main__': unittest.main()
