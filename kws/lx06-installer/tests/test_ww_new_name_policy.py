import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WakeNamePolicyTest(unittest.TestCase):
    def test_production_add_and_rename_handlers(self):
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
#define WWBASE "/never"
#define WWMODEL "/never/model"
#define WWRECS "/never/recs"
typedef struct {char name[24]; double th; char feature[64],model_sha256[65],link[65]; int enabled;} ww_word_t;
static int status;
static int app_json_str(const char *body,const char *key,char *out,size_t cap) {
 const char *p = !strcmp(key,"old") ? body : strchr(body,'|');
 if (!p) return -1;
 if (strcmp(key,"old")) p++;
 size_t n=strcspn(p,"|"); if(n>=cap) return -1;
 memcpy(out,p,n);out[n]=0;return 0;
}
static void app_http_error(int fd,int code,const char *msg){(void)fd;(void)msg;status=code;}
static void send_json(int fd,const char *s){(void)fd;(void)s;status=200;}
static int ww_read_conf(ww_word_t *w,int max){(void)max;strcpy(w[0].name,"小爱小爱同学");return 1;}
static int ww_write_conf(ww_word_t *w,int n){(void)w;(void)n;return 0;}
static long data_free_kb(void){return 0;}
static void ww_log(const char *s,...){(void)s;}
static void ww_service_restart(void){}
''' + names + handlers + r'''
static void check(const char *what, int got, int want) {
 if(got != want){fprintf(stderr,"%s got %d expected %d\n",what,got,want);exit(1);}
}
int main(void) {
 const char *valid[]={"马斯克","奥特曼","小智小智","豆包豆包",0};
 const char *invalid[]={"豆包","小爱小爱同学","小", "小智a", "小智小智小", "",0};
 char body[128];
 for(int i=0;valid[i];i++) {
  check("valid proposed name policy",ww_new_name_ok(valid[i]),1);
  snprintf(body,sizeof body,"x|%s",valid[i]); status=0;h_ww_add(0,body);check("add disabled",status,503);
  snprintf(body,sizeof body,"小爱小爱同学|%s",valid[i]);status=0;h_ww_rename(0,body);check("rename disabled",status,503);
  snprintf(body,sizeof body,"豆包|%s",valid[i]);status=0;h_ww_rename(0,body);check("legacy rename disabled",status,503);
 }
 for(int i=0;invalid[i];i++) {
  check("invalid proposed name policy",ww_new_name_ok(invalid[i]),0);
  snprintf(body,sizeof body,"x|%s",invalid[i]);status=0;h_ww_add(0,body);check("invalid add also fails closed",status,503);
  snprintf(body,sizeof body,"小爱小爱同学|%s",invalid[i]);status=0;h_ww_rename(0,body);check("invalid rename also fails closed",status,503);
 }
 check("legacy 2 retained",ww_name_ok("豆包"),1);
 check("legacy 6 retained",ww_name_ok("小爱小爱同学"),1);
 return 0;
}
'''
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            src = Path(tmp) / 'test.c'
            exe = Path(tmp) / 'test'
            src.write_text(harness, encoding='utf-8')
            subprocess.run(['gcc', '-std=gnu11', '-Wall', '-Wextra', '-Werror', str(src), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
