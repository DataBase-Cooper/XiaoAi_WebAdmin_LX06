"""Exercise the real webd recording handler in an isolated host C harness.

Run in WSL:
  LX06_TEST_SCRATCH=/mnt/c/Users/developer/AppData/Local/hermes/cache/scratch \
    python3 tests/test_wakeword_webd_busy.py
No network, firmware or device access.
"""
import os
import pathlib
import subprocess
import tempfile
import unittest

SOURCE = pathlib.Path(__file__).resolve().parents[1] / 'hooks/webd/webd.c'


class WakewordRecordingBusyTest(unittest.TestCase):
    def test_active_recording_does_not_start_second_recording(self):
        root = os.environ.get('LX06_TEST_SCRATCH', '')
        if 'hermes' not in root.lower() or 'scratch' not in root.lower():
            raise RuntimeError('explicit Hermes LX06_TEST_SCRATCH required')
        src = SOURCE.read_text(encoding='utf-8')
        start = src.index('static void h_ww_record(int fd, const char *body) {')
        end = src.index('/* POST /api/wakeword/service', start)
        handler = src[start:end]
        prefix = r'''
#include <stdio.h>
#include <unistd.h>
#include <sys/stat.h>
#include <string.h>
#include <signal.h>
#define WW_MAXWORDS 8
#define WW_MAXRECS 10
#define WW_NEW_MAXRECS 5
#define WW_MINRECS 3
#define WW_GATE_CEILING 0.25
#define WWRECS "data/recs"
#define WW_RECFREE_MIN_KB 100
#define WWHOME "/nonexistent"
#define LX06_STAT stat
#define LX06_STATBUF struct stat
typedef struct { int p05_pending; double th; } ww_word_t;
static int error_count, success_count, fork_count, err_status, recording = 1;
static int state_write_fails, fake_fork_result = 42;
static int ww_mutation_fd=-1,session_busy=0;
static int lx06_session_busy(void){return session_busy;}
static int ww_service_up(void){return 1;}
static int ww_body_word(const char *b, char *n, size_t s) { (void)b; snprintf(n,s,"test"); return 0; }
static int ww_read_conf(ww_word_t *w,int max) { (void)max;memset(w,0,sizeof(*w));return 1; }
static int ww_word_find(ww_word_t *w,int nw,const char *n) { (void)w;(void)nw;(void)n;return 0; }
static int app_json_str(const char *b,const char *k,char *out,size_t s) { (void)b;(void)k;(void)out;(void)s;return -1; }
static int ww_reccount(const char *n) { (void)n;return 0; }
static int app_json_strx(const char *b,const char *k,char *out,size_t s,int *found) {
  *found=0;return 0;
}
static void ww_feature_id(char *out,size_t n){snprintf(out,n,"valid");}
static int ww_calibration_required(const ww_word_t *w,const char *feature){return 1;}
static int ww_recording_active(void) { return recording; }
static long data_free_kb(void) { return 2000; }
static void app_http_error(int fd,int code,const char *message) { (void)fd;(void)message;error_count++;err_status=code; }
static void send_json(int fd,const char *p) { (void)fd;(void)p;success_count++; }
static void ww_state_write(const char *a,const char *b,int c,const char *d) { (void)b;(void)c;(void)d;if (!state_write_fails) recording=strcmp(a,"recording")==0; }
static int fake_fork(void) { fork_count++; return fake_fork_result; }
#define fork fake_fork
'''
        suffix = r'''
int main(void) {
  h_ww_record(0, "{}");
  printf("errors=%d status=%d forks=%d success=%d\n", error_count,err_status,fork_count,success_count);
  if (!(error_count==1 && err_status==409 && fork_count==0 && success_count==0)) return 1;
  recording=0;session_busy=1;error_count=success_count=fork_count=err_status=0;
  h_ww_record(0,"{}");
  if (!(error_count==1 && err_status==409 && fork_count==0 && success_count==0)) return 5;
  session_busy=0;
  /* The child has not yet been scheduled when the second request arrives. */
  recording=0; error_count=success_count=fork_count=err_status=0;
  h_ww_record(0, "{}");
  h_ww_record(0, "{}");
  printf("back_to_back errors=%d status=%d forks=%d success=%d\n", error_count,err_status,fork_count,success_count);
  if (!(error_count==1 && err_status==409 && fork_count==1 && success_count==1)) return 2;
  recording=0; error_count=success_count=fork_count=err_status=0; state_write_fails=1;
  h_ww_record(0, "{}");
  printf("state_write_failure errors=%d status=%d forks=%d success=%d\n",error_count,err_status,fork_count,success_count);
  if (!(error_count==1 && err_status==500 && fork_count==0 && success_count==0)) return 3;
  recording=0; error_count=success_count=fork_count=err_status=0; state_write_fails=0; fake_fork_result=-1;
  h_ww_record(0, "{}");
  printf("fork_failure errors=%d status=%d forks=%d success=%d recording=%d\n",error_count,err_status,fork_count,success_count,recording);
  return (error_count==1 && err_status==500 && fork_count==1 && success_count==0 && !recording) ? 0 : 4;
}
'''
        with tempfile.TemporaryDirectory(prefix='ww-busy-', dir=root) as tmp:
            cfile = pathlib.Path(tmp) / 'harness.c'
            exe = pathlib.Path(tmp) / 'harness'
            cfile.write_text(prefix + handler + suffix, encoding='utf-8')
            env = dict(os.environ, TMPDIR=tmp)
            build = subprocess.run(['gcc', '-std=c11', '-D_POSIX_C_SOURCE=200809L', '-O0', '-include', 'fcntl.h',
                                    '-include', 'stdlib.h', str(cfile), '-o', str(exe)],
                                   capture_output=True, text=True, env=env, timeout=30)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(exe)], capture_output=True, text=True, timeout=5)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == '__main__':
    unittest.main()
