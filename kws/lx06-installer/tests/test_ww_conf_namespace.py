"""Offline deterministic attack against the real config writer; Linux only."""
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ConfigNamespace(unittest.TestCase):
    def test_add_and_delete_refuse_before_mutating_data(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            root = Path(d)
            (root / 'data/recs/original').mkdir(parents=True)
            (root / 'data/recs/original/voice').write_bytes(b'VOICE')
            (root / 'data/models').mkdir()
            (root / 'data/models/original.lwt').write_bytes(b'MODEL')
            web = (ROOT / 'hooks/webd/webd.c').read_text(encoding='utf-8')
            add = web[web.index('static void h_ww_add'):web.index('/* POST /api/wakeword/rename')]
            delete = web[web.index('static void h_ww_del'):web.index('/* POST /api/wakeword/update')]
            source = r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <dirent.h>
#include <sys/stat.h>
#define WWBASE "data"
#define WWRECS "data/recs"
#define WWMODEL "data/models"
#define WW_MAXWORDS 6
#define WW_RECFREE_MIN_KB 256
typedef struct {char name[24]; double th; char feature[64],model_sha256[65],link[65]; int enabled;} ww_word_t;
static int status;
static int ww_body_word(const char *body,char *name,size_t n){snprintf(name,n,"%s",body);return 0;}
static int ww_new_name_ok(const char *s){return 1;}
static int ww_read_conf(ww_word_t *w,int n){strcpy(w[0].name,"original");return 1;}
static int ww_word_find(const ww_word_t *w,int n,const char *s){return strcmp(s,"original") ? -1 : 0;}
static long data_free_kb(void){return 999999;}
static int ww_write_conf(const ww_word_t *w,int n){return -1;}
static void app_http_error(int fd,int code,const char *s){status=code;}
static void ww_log(const char *s,...){ }
static void ww_service_restart(void){ }
static void send_json(int fd,const char *s){status=200;}
''' + add + delete + r'''
int main(int argc,char **argv){
 if(argc!=2)return 8;
 if(!strcmp(argv[1],"add"))h_ww_add(0,"newword");else h_ww_del(0,"original");
 return status==503 ? 0 : 9;
}
'''
            src = root / 'guards.c'
            src.write_text(source, encoding='utf-8')
            exe = root / 'guards'
            subprocess.run(shlex.split(os.environ.get('CC', 'gcc')) + ['-std=gnu11', '-static', str(src), '-o', str(exe)], check=True)
            for action in ('add', 'delete'):
                p = subprocess.run(shlex.split(os.environ.get('RUNNER', '')) + [str(exe), action], cwd=root)
                self.assertEqual(p.returncode, 0)
            self.assertFalse((root / 'data/recs/newword').exists())
            self.assertEqual((root / 'data/recs/original/voice').read_bytes(), b'VOICE')
            self.assertEqual((root / 'data/models/original.lwt').read_bytes(), b'MODEL')

    def test_temp_replaced_after_open_never_published_or_unlinked(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            root = Path(d)
            (root / 'data').mkdir()
            (root / 'data/wakeword.conf').write_bytes(b'ORIGINAL')
            (root / 'sentinel').write_bytes(b'SENTINEL')
            web = (ROOT / 'hooks/webd/webd.c').read_text(encoding='utf-8')
            writer = web[web.index('static int ww_write_conf'):web.index('static int ww_link_missing')]
            source = r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#define WWCONF "data/wakeword.conf"
typedef struct {char name[24]; double th; char feature[64],model_sha256[65],link[65]; int enabled;} ww_word_t;
static FILE *swap_fdopen(int fd,const char *mode) {
 FILE *f=fdopen(fd,mode);
 if (!f || rename("data/wakeword.conf.tmp","data/held") || symlink("../sentinel","data/wakeword.conf.tmp")) exit(8);
 return f;
}
#define fdopen swap_fdopen
''' + writer + r'''
int main(void) { ww_word_t w={0}; strcpy(w.name,"test"); return ww_write_conf(&w,1)==0 ? 0 : 3; }
'''
            src = root / 'h.c'
            src.write_text(source, encoding='utf-8')
            exe = root / 'h'
            subprocess.run(shlex.split(os.environ.get('CC', 'gcc')) + ['-std=gnu11', '-static', str(src), '-o', str(exe)], check=True)
            p = subprocess.run(shlex.split(os.environ.get('RUNNER', '')) + [str(exe)], cwd=root)
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse((root / 'data/wakeword.conf').is_symlink())
            self.assertEqual((root / 'data/wakeword.conf').read_bytes(), b'ORIGINAL')
            self.assertEqual((root / 'sentinel').read_bytes(), b'SENTINEL')
            if (root / 'data/held').exists():
                self.assertTrue((root / 'data/wakeword.conf.tmp').is_symlink())

if __name__ == '__main__':
    unittest.main()
