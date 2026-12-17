"""Expected RED: real upload handler lacks truthful greeting-preparation status.

Offline only. Compiles the production h_apps_upload body with synthetic storage
and dependency boundaries; no uploaded fixture is executed. A successful upload
must not imply audio was prepared when the unified core and provider identity
contract do not support it. Proposed response field is a contract requirement,
not an existing API; no scheduler or cache functionality is asserted here.
Run on Linux/WSL with TMPDIR set to Hermes scratch.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

PREFIX = r'''
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <unistd.h>
#define APPDIR "tmp"
#define APPPERSIST "persist"
#define APPLOGDIR "logs"
#define MAXHDR 8192
#define MIN_DATA_FREE_KB 1024
#define APP_RESIDENT 1
#define APP_RUN_ROOT 2
#define APP_INSTALL_ROOT 4
#define LK_ROOT 8
#define LX06_STATBUF struct stat
#define LX06_STATAT fstatat
static char response[2048];
static int status;
static void hdr_get(const char *h,const char *k,char *o,size_t n){(void)h;(void)k;snprintf(o,n,"multipart/form-data; boundary=testboundary");}
static void app_http_error(int fd,int code,const char *s){(void)fd;(void)s;status=code;}
static void send_json(int fd,const char *s){(void)fd;status=200;snprintf(response,sizeof response,"%s",s);}
static int app_name_safe(const char *s){return strcmp(s,"fixture.sh")==0;}
static int ext_running(const char *s){(void)s;return 0;}
static unsigned app_marker_flags(const unsigned char *s,size_t n){(void)s;(void)n;return 0;}
static int fs_space_kb(const char *p,void *a,void *b,long *v){(void)p;(void)a;(void)b;*v=100000;return 0;}
static long data_free_kb(void){return 100000;}
static int app_trusted_dir(const char *p,int mode,int create){if(create && mkdir(p,mode) && errno!=EEXIST)return -1;return open(p,O_RDONLY|O_DIRECTORY);}
static int deploy_lock_active(char *s,size_t n){(void)s;(void)n;return 0;}
static int deploy_lock_take(const char *s){(void)s;return 0;}
static void deploy_lock_release(const char *s){(void)s;}
static int app_legacy(const char *s){(void)s;return 0;}
static int keeper_status_read(int n){(void)n;return 1;}
static int app_running(const char *s){(void)s;return 0;}
static int app_atomic(int d,const char *n,const char *s,size_t len,int mode){int f=openat(d,n,O_WRONLY|O_CREAT|O_TRUNC,mode);if(f<0)return -1;ssize_t r=write(f,s,len);close(f);return r==(ssize_t)len?0:-1;}
static int app_copy_from_tmp(int d,const char *n,size_t len){char b[256];int f=openat(AT_FDCWD,"tmp/fixture.sh",O_RDONLY);if(f<0||len>sizeof b)return -1;ssize_t r=read(f,b,len);close(f);return r==(ssize_t)len?app_atomic(d,n,b,len,0755):-1;}
static int appmeta_append(const char *s){(void)s;return 0;}
static int app_remove_at(const char *d,int mode,const char *n){(void)mode;int f=open(d,O_RDONLY|O_DIRECTORY);int r=unlinkat(f,n,0);close(f);return r;}
static int lx06_scripts_allowed(void){return 0;}
static long run_app_profile(const char *n,void *p,unsigned f){(void)n;(void)p;(void)f;abort();}
static void resident_sync(const char *s,int n){(void)s;(void)n;abort();}
static unsigned char *app_upload_crstrip(const unsigned char *data,size_t len,size_t *out){unsigned char *p=malloc(len);if(!p)return NULL;memcpy(p,data,len);*out=len;return p;}
'''
SUFFIX = r'''
int main(void) {
 const char body[]="--testboundary\r\nContent-Disposition: form-data; name=\"file\"; filename=\"fixture.sh\"\r\n\r\n#!/bin/sh\nexit 0\n\r\n--testboundary--\r\n";
 h_apps_upload(0,"",body,sizeof(body)-1,"");
 if(status!=200){fprintf(stderr,"fixture upload unexpectedly failed: %d\n",status);return 2;}
 FILE *f=fopen("persist/fixture.sh","rb");char data[32]={0};
 if(!f){perror("installed fixture");return 2;}size_t n=fread(data,1,sizeof data,f);fclose(f);
 if(n!=17||memcmp(data,"#!/bin/sh\nexit 0\n",17)){fprintf(stderr,"incorrect installed fixture\n");return 2;}
 if(!strstr(response,"\"greeting_preparation\":\"unavailable\"")) {
   fprintf(stderr,"RED: successful production upload has no explicit unavailable greeting-preparation status: %s\n",response);return 1;
 }
 return 0;
}
'''


class GreetingUploadContract(unittest.TestCase):
    def test_upload_explicitly_reports_preparation_unavailable(self):
        scratch = os.environ.get('TMPDIR', '')
        if 'hermes' not in scratch.lower() or 'scratch' not in scratch.lower():
            raise RuntimeError('TMPDIR must point to Hermes scratch')
        source = (ROOT / 'hooks/webd/webd.c').read_text(encoding='utf-8')
        handler = source[source.index('static void h_apps_upload('):source.index('static int app_log_open(')]
        with tempfile.TemporaryDirectory(prefix='greeting-upload-red-', dir=scratch) as tmp:
            root = Path(tmp)
            c = root / 'harness.c'
            exe = root / 'harness'
            c.write_text(PREFIX + handler + SUFFIX, encoding='utf-8')
            subprocess.run(['gcc', '-std=gnu11', '-Wall', '-Wextra', '-Werror', str(c), '-o', str(exe)], check=True, timeout=30)
            p = subprocess.run([str(exe)], cwd=root, capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == '__main__':
    unittest.main()
