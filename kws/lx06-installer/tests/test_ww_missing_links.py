"""Missing scripts reset all aliases without touching calibration; training owns its lock."""
from pathlib import Path
import subprocess, tempfile, unittest

ROOT = Path(__file__).resolve().parents[1]

class MissingLinks(unittest.TestCase):
    def test_repair_and_training_lock(self):
        s = (ROOT/'hooks/webd/webd.c').read_text()
        s = s[s.index('static int ww_read_conf('):s.index('static int ww_model_exists(')]
        s = s.replace('/tmp/lx06-ww-mutate.lock', 'mutation.lock')
        harness = r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <sys/file.h>
#include <assert.h>
#define APPPERSIST "."
#define WWCONF "words.conf"
#define WW_MAXWORDS 6
typedef struct {char name[24];double th;char link[65];int enabled;char feature[80];char model_sha256[65];} ww_word_t;
static int ww_name_ok(const char *s){return *s!=0;}
static int app_name_safe(const char *s){return *s && !strchr(s,'/');}
static void ww_log(const char *s,...){(void)s;}
'''+s+r'''
int main(void){
  ww_word_t w[3]={{"alias1",.221230,"missing.sh",1,"mfcc",""},{"alias2",.190000,"missing.sh",0,"mfcc",""},{"keep",.200000,"installed.sh",1,"mfcc",""}},r[3];
  memset(w[0].model_sha256,'a',64);
  FILE *f=fopen("installed.sh","w");assert(f);fclose(f);
  assert(ww_write_conf(w,3)==0);
  int lock=open("mutation.lock",O_CREAT|O_RDWR,0600);assert(flock(lock,LOCK_EX)==0);
  ww_repair_missing_links();assert(ww_read_conf(r,3)==3);assert(!strcmp(r[0].link,"missing.sh"));
  close(lock);ww_repair_missing_links();assert(ww_read_conf(r,3)==3);
  assert(!r[0].link[0]&&!r[1].link[0]);assert(!strcmp(r[2].link,"installed.sh"));
  assert(r[0].th==w[0].th && r[1].enabled==0);
  assert(!strcmp(r[0].model_sha256,w[0].model_sha256));assert(!strcmp(r[0].feature,"mfcc"));
  f=fopen("missing.sh","w");assert(f);fclose(f);
  ww_repair_missing_links();ww_read_conf(r,3);assert(!r[0].link[0]);
}
'''
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'test.c').write_text(harness)
            subprocess.run(['gcc','-Wall','-Wextra',str(p/'test.c'),'-o',str(p/'test')],check=True)
            subprocess.run([str(p/'test')],cwd=t,check=True)

if __name__=='__main__':unittest.main()
