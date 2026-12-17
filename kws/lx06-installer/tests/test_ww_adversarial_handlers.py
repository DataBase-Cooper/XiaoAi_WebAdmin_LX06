"""Offline production-handler adversarial tests; all filesystem fixtures are synthetic."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HandlerAdversarialTest(unittest.TestCase):
    def test_production_handlers(self):
        web = (ROOT / 'hooks/webd/webd.c').read_text(encoding='utf-8')
        names = web[web.index('static int ww_cjk3'):web.index('/* A compatible feature')]
        handlers = web[web.index('static int ww_body_word'):web.index('/* POST /api/wakeword/del')]
        harness = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <errno.h>
#include <unistd.h>
#define LX06_STATBUF struct stat
#define LX06_STATAT(fd, p, st, flags) fstatat((fd), (p), (st), (flags))
#define WW_MAXWORDS 6
#define WW_RECFREE_MIN_KB 256
#define WWBASE "data"
#define WWMODEL "data/models"
#define WWRECS "data/recs"
typedef struct {char name[24]; double th; char feature[64],model_sha256[65],link[65]; int enabled;} ww_word_t;
static int status, writes, fail_write;
static int app_json_str(const char *body,const char *key,char *out,size_t cap) {
 const char *p = !strcmp(key,"old") ? body : strchr(body,'|');
 if (!p) return -1;
 if (strcmp(key,"old")) p++;
 size_t n=strcspn(p,"|"); if(n>=cap) return -1;
 memcpy(out,p,n);out[n]=0;return 0;
}
static void app_http_error(int fd,int code,const char *msg){(void)fd;(void)msg;status=code;}
static void send_json(int fd,const char *s){(void)fd;(void)s;status=200;}
static int ww_read_conf(ww_word_t *w,int max){(void)max;memset(w,0,sizeof(*w));strcpy(w[0].name,"原来名字");return 1;}
static int ww_write_conf(ww_word_t *w,int n){(void)w;(void)n;writes++;return fail_write ? -1 : 0;}
static long data_free_kb(void){return 999999;}
static void ww_log(const char *s,...){(void)s;}
static void ww_service_restart(void){}
''' + names + handlers + r'''
static void check(const char *what, int got, int want) {
 if(got != want){fprintf(stderr,"%s got %d expected %d\n",what,got,want);exit(1);}
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"validation")) {
  const char *bad[]={"x|../逃逸","x|中\xff文", "x|\xe4\xb8\xad\xe6\x96", "x|小智a",0};
  for(int i=0;bad[i];i++){status=0;h_ww_add(0,bad[i]);check("invalid add",status,400);}
  status=0;h_ww_add(0,"x|原来名字");check("duplicate",status,409);
  status=0;h_ww_rename(0,"原来名字|../逃逸");check("traversal rename",status,400);
  check("no writes",writes,0);return 0;
 }
 if(!strcmp(argv[1],"absent")) {
  h_ww_rename(0,"不存在词|不存在词");check("rename absent to itself",status,404);return 0;
 }
 if(!strcmp(argv[1],"symlink")) {
  mkdir("data",0700);mkdir("data/models",0700);mkdir("data/recs",0700);mkdir("external",0700);
  if(symlink("../../external","data/recs/新的名字") != 0) {perror("symlink fixture");return 2;}
  h_ww_add(0,"x|新的名字");
  if(status == 200) {fprintf(stderr,"accepted existing symlink as enrollment directory\n");return 1;}
  return 0;
 }
 if(!strcmp(argv[1],"normal") || !strcmp(argv[1],"rollback") || !strcmp(argv[1],"rec_collision")) {
  mkdir("data",0700);mkdir("data/models",0700);mkdir("data/recs",0700);mkdir("data/recs/原来名字",0700);
  FILE *f=fopen("data/models/原来名字.lwt","w");fputs("old model",f);fclose(f);
  f=fopen("data/recs/原来名字/old.wav","w");fputs("old recording",f);fclose(f);
  fail_write=!strcmp(argv[1],"rollback");
  if(!strcmp(argv[1],"rec_collision")) mkdir("data/recs/新的名字",0700);
  h_ww_rename(0,"原来名字|新的名字");
  int success=!strcmp(argv[1],"normal");
  check("rename status",status,success ? 200 : 500);
  const char *model=success ? "data/models/新的名字.lwt" : "data/models/原来名字.lwt";
  const char *recording=success ? "data/recs/新的名字/old.wav" : "data/recs/原来名字/old.wav";
  char b[32]={0};f=fopen(model,"r");if(!f)return 1;fread(b,1,31,f);fclose(f);
  if(strcmp(b,"old model"))return 1;
  memset(b,0,sizeof(b));f=fopen(recording,"r");if(!f)return 1;fread(b,1,31,f);fclose(f);
  if(strcmp(b,"old recording"))return 1;
  return 0;
 }
 if(!strcmp(argv[1],"model_collision")) {
  mkdir("data",0700);mkdir("data/models",0700);mkdir("data/recs",0700);mkdir("data/recs/原来名字",0700);
  FILE *f=fopen("data/models/原来名字.lwt","w");fputs("source",f);fclose(f);
  f=fopen("data/models/新的名字.lwt","w");fputs("KEEP",f);fclose(f);
  h_ww_rename(0,"原来名字|新的名字");
  f=fopen("data/models/新的名字.lwt","r");char b[16]={0};fread(b,1,15,f);fclose(f);
  if(strcmp(b,"KEEP")){fprintf(stderr,"destination model overwritten: %s status=%d\n",b,status);return 1;}
  return 0;
 }
 return 2;
}
'''
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            src, exe = root / 'test.c', root / 'test'
            src.write_text(harness, encoding='utf-8')
            subprocess.run(['gcc', '-std=gnu11', '-Wall', '-Wextra', '-Werror', str(src), '-o', str(exe)], check=True)
            for case in ('validation', 'absent', 'model_collision', 'symlink', 'normal', 'rollback', 'rec_collision'):
                with self.subTest(case=case):
                    case_dir = root / case
                    case_dir.mkdir()
                    result = subprocess.run([str(exe), case], cwd=case_dir, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
