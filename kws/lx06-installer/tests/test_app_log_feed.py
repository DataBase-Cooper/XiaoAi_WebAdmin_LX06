"""Run the production batch reader against isolated files; never execute scripts."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FeedTest(unittest.TestCase):
    def test_append_restart_rewrite_utf8_and_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root/'apps').mkdir()
            web = (ROOT/'hooks/webd/webd.c').read_text()
            escape = web[web.index('static size_t json_escape('):web.index('/* --- 路由处理 --- */')]
            name = web[web.index('static int app_name_safe('):web.index('static void log_path_for(')]
            src = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <dirent.h>
#include <sys/stat.h>
#define APPPERSIST "apps"
#define LX06_STATBUF struct stat
#define LX06_FSTAT fstat
#define APP_COPY_CODES 1
static unsigned app_file_marker_flags(const char *name){(void)name;return 1;}
static void send_json(int fd,const char *s){(void)fd;puts(s);}
static void send_err(int fd,int code,const char *m,const char *s){(void)code;(void)m;send_json(fd,s);}
static int app_log_open(const char *p,int f){return open(p,f|O_NOFOLLOW|O_NONBLOCK);}
static void log_path_for(const char *n,char *p,size_t z){snprintf(p,z,"%s.log",n);}
static int app_runlog_path(const char *n,char *p,size_t z){snprintf(p,z,"%s.custom",n);return 1;}
/* Test transport: compact JSON string values, restricted safe cursor alphabet. */
static int app_json_str(const char *b,const char *key,char *out,size_t z){
 char k[100];snprintf(k,sizeof(k),"\"%s\":\"",key);const char *p=strstr(b,k);
 if(!p){out[0]=0;return 0;}p+=strlen(k);size_t n=strcspn(p,"\"");
 if(n>=z)return -1;memcpy(out,p,n);out[n]=0;return 0;
}
'''+name+escape+'\n#include "app-log-feed.h"\nint main(int argc,char **argv){h_apps_log_feed(1,argc>1?argv[1]:"{}");}\n'
            (root/'test.c').write_text(src)
            subprocess.run(['gcc','-Wall','-I'+str(ROOT/'hooks/webd'),str(root/'test.c'),'-o',str(root/'test')],check=True,capture_output=True)
            cursors = {}
            def poll():
                result=json.loads(subprocess.check_output([str(root/'test'),json.dumps(cursors,separators=(',',':'))],cwd=root))
                for e in result['entries']: cursors[e['key']]=e['cursor']
                return {e['key']:e for e in result['entries']}
            (root/'apps/door.sh').write_text('# not executed')
            log=root/'door.sh.log';log.write_text('first\n')
            self.assertEqual(poll()['door.sh:0']['data'],'first\n')
            self.assertEqual(poll()['door.sh:0']['data'],'')
            with log.open('a') as f:f.write('second\n')
            self.assertEqual(poll()['door.sh:0']['data'],'second\n')
            log.write_text('replacement longer than previous log\n')
            e=poll()['door.sh:0'];self.assertEqual(e['reset'],1);self.assertTrue(e['data'].startswith('replacement'))
            log.unlink();log.write_text('restart\n')
            self.assertEqual(poll()['door.sh:0']['data'],'restart\n')
            custom=root/'door.sh.custom';custom.write_text('linked\n')
            self.assertEqual(poll()['door.sh:1']['data'],'linked\n')
            custom.write_text('中'*1500)
            first=poll()['door.sh:1']['data'];second=poll()['door.sh:1']['data'];third=poll()['door.sh:1']['data']
            self.assertEqual(first+second+third,'中'*1500)
            self.assertEqual(poll()['door.sh:1']['data'],'')


if __name__=='__main__': unittest.main()
