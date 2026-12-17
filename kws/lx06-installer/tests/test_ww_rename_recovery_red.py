"""RED: offline production wakeword rename, process crashes and namespace attacks.

Run on Linux: python3 -m unittest discover -s tests -p test_ww_rename_recovery_red.py -v
Set CC=arm-linux-gnueabihf-gcc and RUNNER=qemu-arm to exercise a static ARM
fixture. Uses only temporary relative data/ paths, never the device /data.
These are known failures, not a claim of exhaustive crash/power-loss coverage.
"""
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RenameRecoveryRed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        root = Path(cls.tmp.name)
        web = (ROOT / 'hooks/webd/webd.c').read_text(encoding='utf-8')
        names = web[web.index('static int ww_cjk3'):web.index('/* A compatible feature')]
        conf = web[web.index('static int ww_read_conf'):web.index('static int ww_link_missing')]
        handlers = web[web.index('static int ww_body_word'):web.index('/* POST /api/wakeword/del')]
        harness = r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdarg.h>
#define LX06_STATBUF struct stat
#define LX06_STATAT(fd,p,st,flags) fstatat(fd,p,st,flags)
#define WW_MAXWORDS 6
#define WW_RECFREE_MIN_KB 256
#define WWBASE "data"
#define WWCONF "data/wakeword.conf"
typedef struct {char name[24]; double th; char feature[64],model_sha256[65],link[65]; int enabled;} ww_word_t;
static const char *fault;
static int moves, status;
static void die(const char *s){perror(s);exit(2);}
static int app_json_str(const char *b,const char *k,char *out,size_t cap){
 const char *p=!strcmp(k,"old")?b:strchr(b,'|');if(!p)return -1;
 if(strcmp(k,"old"))p++; size_t n=strcspn(p,"|");if(n>=cap)return -1;
 memcpy(out,p,n);out[n]=0;return 0;}
static void app_http_error(int fd,int s,const char *m){(void)fd;(void)m;status=s;}
static void send_json(int fd,const char *s){(void)fd;(void)s;status=200;}
static long data_free_kb(void){return 999999;}
static void ww_log(const char *s,...){(void)s;}
static void ww_service_restart(void){}
''' + names + r'''
static int conf_rename(const char *a,const char *b){int r=rename(a,b);if(!r && !strcmp(fault,"config"))_exit(77);return r;}
#define rename conf_rename
''' + conf + r'''
#undef rename
static long injected_syscall(long nr, ...){
 va_list ap;va_start(ap,nr);int d1=va_arg(ap,int);const char *a=va_arg(ap,const char *);
 int d2=va_arg(ap,int);const char *b=va_arg(ap,const char *);unsigned flags=va_arg(ap,unsigned);va_end(ap);
 long r=syscall(nr,d1,a,d2,b,flags);
 if(!r && ++moves==1 && !strcmp(fault,"model"))_exit(77);
 if(!r && moves==2 && !strcmp(fault,"recordings"))_exit(77);
 return r;
}
static int injected_fstatat(int dir,const char *path,struct stat *st,int flags){
 int r=fstatat(dir,path,st,flags);
 if(!r && !strcmp(fault,"source-swap")){
  fault="none";
  if(renameat(dir,path,dir,"held") || symlinkat("../../outside",dir,path))die("swap");
 }
 return r;
}
#define syscall injected_syscall
#define fstatat injected_fstatat
''' + handlers + r'''
#undef syscall
#undef fstatat
int main(int argc,char **argv){
 if(argc!=2)return 2;fault=argv[1];h_ww_rename(0,"原来名字|新的名字");
 return status==200?0:3;
}
'''
        src = root / 'handler.c'
        src.write_text(harness, encoding='utf-8')
        cls.exe = root / 'handler'
        cc = shlex.split(os.environ.get('CC', 'gcc'))
        subprocess.run(cc + ['-std=gnu11', '-O0', '-static', str(src), '-o', str(cls.exe)], check=True)
        cls.runner = shlex.split(os.environ.get('RUNNER', ''))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def fixture(self):
        tmp = tempfile.TemporaryDirectory(dir=self.tmp.name)
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / 'data/recs/原来名字').mkdir(parents=True)
        (root / 'data/models').mkdir()
        (root / 'outside').mkdir()
        (root / 'outside/sentinel').write_bytes(b'OUTSIDE-KEEP')
        (root / 'data/recs/原来名字/voice').write_bytes(b'VOICE')
        (root / 'data/models/原来名字.lwt').write_bytes(b'MODEL')
        (root / 'data/wakeword.conf').write_text('word=原来名字|threshold=0.18|enabled=1\n', encoding='utf-8')
        return root

    def call(self, root, fault):
        return subprocess.run(self.runner + [str(self.exe), fault], cwd=root, capture_output=True, text=True)

    def assert_consistent(self, root):
        conf = (root / 'data/wakeword.conf').read_text(encoding='utf-8')
        name = '原来名字' if 'word=原来名字|' in conf else '新的名字'
        rec = root / 'data/recs' / name
        self.assertTrue(rec.is_dir() and not rec.is_symlink(), 'configured recordings absent or symlink')
        self.assertEqual((rec / 'voice').read_bytes(), b'VOICE')
        model = root / 'data/models' / (name + '.lwt')
        self.assertTrue(model.is_file() and not model.is_symlink(), 'configured model absent or symlink')
        self.assertEqual(model.read_bytes(), b'MODEL')
        self.assertEqual((root / 'outside/sentinel').read_bytes(), b'OUTSIDE-KEEP')

    def test_crash_after_model_rename_without_client_retry(self):
        root = self.fixture()
        self.assertEqual(self.call(root, 'model').returncode, 77)
        # No recovery exists at startup; inspect persisted state without another request.
        self.assert_consistent(root)

    def test_crash_after_model_rename_then_retry(self):
        root = self.fixture()
        self.assertEqual(self.call(root, 'model').returncode, 77)
        self.call(root, 'none')  # retry through the actual handler after process death
        self.assert_consistent(root)

    def test_crash_after_recordings_rename_then_retry(self):
        root = self.fixture()
        self.assertEqual(self.call(root, 'recordings').returncode, 77)
        self.call(root, 'none')
        self.assert_consistent(root)

    def test_crash_after_config_save_then_retry(self):
        root = self.fixture()
        self.assertEqual(self.call(root, 'config').returncode, 77)
        self.call(root, 'none')
        self.assert_consistent(root)

    def test_source_symlink_swap_after_validation(self):
        root = self.fixture()
        self.call(root, 'source-swap')
        self.assert_consistent(root)

    def test_config_temp_symlink_never_overwrites_other_data(self):
        root = self.fixture()
        (root / 'data/wakeword.conf.tmp').symlink_to('../outside/sentinel')
        result = self.call(root, 'none')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((root / 'data/wakeword.conf.tmp').is_symlink())
        self.assertEqual(os.readlink(root / 'data/wakeword.conf.tmp'), '../outside/sentinel')
        self.assertEqual((root / 'outside/sentinel').read_bytes(), b'OUTSIDE-KEEP')
        self.assert_consistent(root)
        self.assertFalse((root / 'data/recs/新的名字').exists())
        self.assertFalse((root / 'data/models/新的名字.lwt').exists())

    def test_existing_model_destination_survives_refusal(self):
        root = self.fixture()
        dest = root / 'data/models/新的名字.lwt'
        dest.write_bytes(b'EXISTING-MODEL')
        self.assertNotEqual(self.call(root, 'none').returncode, 0)
        self.assertEqual(dest.read_bytes(), b'EXISTING-MODEL')
        self.assert_consistent(root)

    def test_existing_recordings_destination_survives_model_rollback(self):
        root = self.fixture()
        dest = root / 'data/recs/新的名字'
        dest.mkdir()
        (dest / 'voice').write_bytes(b'EXISTING-VOICE')
        self.assertNotEqual(self.call(root, 'none').returncode, 0)
        self.assertEqual((dest / 'voice').read_bytes(), b'EXISTING-VOICE')
        self.assert_consistent(root)
        self.assertFalse((root / 'data/models/新的名字.lwt').exists())

    def test_preexisting_regular_temp_is_preserved_and_rename_rolled_back(self):
        root = self.fixture()
        tmp = root / 'data/wakeword.conf.tmp'
        tmp.write_bytes(b'PREEXISTING-KEEP')
        result = self.call(root, 'none')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(tmp.read_bytes(), b'PREEXISTING-KEEP')
        self.assert_consistent(root)
        self.assertFalse((root / 'data/recs/新的名字').exists())
        self.assertFalse((root / 'data/models/新的名字.lwt').exists())


if __name__ == '__main__':
    unittest.main()
