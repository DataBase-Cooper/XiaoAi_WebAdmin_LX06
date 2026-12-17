"""Exercise the real Web dispatcher with controlled detector/owner boundaries."""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class HandoffTest(unittest.TestCase):
    def _run_handoff(self, fail_closed):
        source=(ROOT/'hooks/webd/webd.c').read_text()
        start = source.index('static char ww_event_seen[128];')
        end = source.index('/* ---- web88 端点 ---- */', start)
        source = source[start:end]
        stub=r'''
#define _GNU_SOURCE
static int lx06_scripts_allowed(void);
#include "channel-route.h"
#include "official-bind.h"
#include <assert.h>
#include <sys/wait.h>
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <utime.h>
#include <unistd.h>
#define LX06_STATBUF struct stat
#define LX06_STAT stat
#define LX06_FSTAT fstat
#define WWEVENT "event"
#define WW_MAXWORDS 6
#define LX06_SESSION_NAME_SIZE 64
#define APP_LOCAL_WAKEWORD 1
#define APP_RUN_ROOT 2
#define LK_ROOT 2
struct lx06_session_record {uint32_t magic,supervisor,group,reserved;uint64_t supervisor_ticks,group_ticks;};
typedef struct {char name[24];double th;char link[65];int enabled,p05_pending;} ww_word_t;
static ww_word_t conf[]={ {"小智小智",.25,"xz_watch.sh",1,0},{"豆包豆包",.25,"doubao_watch.sh",1,0},{"贾维斯",.25,"xz_watch.sh",1,0} };
static int busy,official,recording,preemptions,dispatches,model=1,calibration,available=1,resident;
static int scripts_allowed=1;
static int lx06_scripts_allowed(void){return scripts_allowed;}
static int missing_script;
static int ww_link_missing(const char *name){(void)name;return missing_script;}
static int64_t clock_ms=100000;
static char route[64],dispatched[65];
static unsigned unfenced;
static struct lx06_session_record active={1,2,3,4,5,6};
static int64_t lk_now_ms(void){return clock_ms;}
static void ww_log(const char *fmt,...){
  if(!strcmp(fmt,"TRIGGER-SUPPRESS-UNFENCED label=%s"))unfenced++;
}
static int ww_official_read(void){return 1;}
static int official_wake_recent(int n){(void)n;return official;}
static int ww_read_conf(ww_word_t *out,int max){(void)max;memcpy(out,conf,sizeof(conf));return 3;}
static int ww_model_exists(const char *name){(void)name;return model;}
static void ww_feature_id(char *out,size_t size){snprintf(out,size,"fixture");}
static int ww_calibration_required(const ww_word_t *word,const char *f){(void)word;(void)f;return calibration;}
static unsigned app_file_marker_flags(const char *name){return available && strstr(name,"_watch.sh") ? 1:0;}
static int app_phone_sender(const char *name){(void)name;return 0;}
static int app_running(const char *name){(void)name;return resident;}
static long run_app_profile(const char *name,const char *args,unsigned flags){
  (void)args;(void)flags;assert(!busy);dispatches++;snprintf(dispatched,sizeof(dispatched),"%s",name);return 123;
}
static int lx06_session_read(struct lx06_session_record *out){*out=active;return busy;}
static __attribute__((unused)) int lx06_session_identity(struct lx06_session_record *out,char *name){*out=active;strcpy(name,route);return busy;}
static __attribute__((unused)) int lx06_session_preempt_expected(const struct lx06_session_record *owner){assert(!memcmp(owner,&active,sizeof(active)));preemptions++;return 1;}
static int ww_recording_active(void){return recording;}
static int ww_name_ok(const char *word){return strlen(word)>=6;}
'''
        main=r'''
static void event(const char *name,double score,double age){
  clock_ms+=10; FILE *f=fopen(WWEVENT,"w");assert(f);
  fprintf(f,"%s %.6f %.3f\n",name,score,clock_ms/1000.0-age);fclose(f);ww_event_poll();
}
int main(void){
  /* Local words never preempt a third-party owner, regardless of route. */
  busy=1;strcpy(route,"xz_watch.sh");
  event("小智小智",.1,0);event("贾维斯",.1,0);event("豆包豆包",.1,0);
  conf[2].link[0]=0;event("贾维斯",.1,0);strcpy(conf[2].link,"xz_watch.sh");
  route[0]=0;event("豆包豆包",.1,0);
  assert(!preemptions && !dispatches && !ww_handoff.active);
  assert(access("./lx06-native-request",F_OK)!=0);
  busy=0;ww_event_poll();assert(!dispatches);
  /* An event produced during a session but polled only after it ends. */
  busy=1;clock_ms+=10;FILE *queued=fopen(WWEVENT,"w");assert(queued);
  fprintf(queued,"豆包豆包 .1 %.3f\n",clock_ms/1000.0);fclose(queued);
  busy=0;ww_event_poll();assert(!dispatches);
  /* Three aliases for official must all work even while stock WuW/log markers
   * from a previous LOCAL alias are fresh. No one-alias-per-route restriction. */
  FILE *marker=fopen("./lx06-native-wake","w");assert(marker);
  fputs("local 10 1\n",marker);fclose(marker);
  marker=fopen("./lx06-official-wake","w");assert(marker);fclose(marker);
  official=1;busy=0;
  for(int i=0;i<3;i++) {
    conf[i].link[0]=0;unlink("./lx06-native-request");
    event(conf[i].name,.1,0);
    assert(access("./lx06-native-request",F_OK)==0);
  }
  /* Stock can refresh its legacy marker long after a local alias began.
   * The real callback origin remains local until a genuine keyword replaces it. */
  struct utimbuf old_marker={time(NULL)-30,time(NULL)-30};
  assert(!utime("./lx06-native-wake",&old_marker));
  unlink("./lx06-native-request");event(conf[1].name,.1,0);
  assert(access("./lx06-native-request",F_OK)==0);
  /* The same aliases can all select the same running or stopped script. */
  for(int i=0;i<3;i++)strcpy(conf[i].link,"xz_watch.sh");
  int before=dispatches;
  for(int i=0;i<3;i++)event(conf[i].name,.1,0);
  assert(dispatches==before+3);
  resident=1;
  for(int i=0;i<3;i++) {
    unlink("./lx06-wake-xz_watch.sh.event");event(conf[i].name,.1,0);
    FILE *mail=fopen("./lx06-wake-xz_watch.sh.event","r");assert(mail);
    char label[24];assert(fscanf(mail,"%23s",label)==1);fclose(mail);
    assert(!strcmp(label,conf[i].name));
  }
  /* A subsequent genuine official callback still overrides every route. */
  marker=fopen("./lx06-native-wake","w");assert(marker);
  fputs("official 11 1\n",marker);fclose(marker);
  before=dispatches;resident=0;
  event(conf[0].name,.1,0);assert(dispatches==before);
  unlink("./lx06-native-wake");
  event(conf[1].name,.1,0);assert(dispatches==before); /* legacy fallback */
  return 0;
}
'''
        if fail_closed:
            main=r'''
static void event(const char *name) {
  clock_ms+=10; FILE *f=fopen(WWEVENT,"w");assert(f);
  fprintf(f,"%s .1 %.3f\n",name,clock_ms/1000.0);fclose(f);ww_event_poll();
  assert(access(WWEVENT,F_OK)!=0);
  assert(!preemptions && !dispatches && !ww_handoff.active);
  assert(access("./lx06-native-request",F_OK)!=0);
  assert(access("./lx06-wake-xz_watch.sh.event",F_OK)!=0);
}
int main(void) {
  /* Test both idle and busy, linked, official-destination and resident routes. */
  for(int b=0;b<2;b++) for(int r=0;r<2;r++) for(int i=0;i<3;i++) {
    busy=b;resident=r;strcpy(route,"xz_watch.sh");
    strcpy(conf[i].link,"xz_watch.sh");event(conf[i].name);
    conf[i].link[0]=0;event(conf[i].name);
  }
  /* A queued event consumed after its session ends is also suppressed. */
  busy=1;clock_ms+=10;FILE *f=fopen(WWEVENT,"w");assert(f);
  fprintf(f,"豆包豆包 .1 %.3f\n",clock_ms/1000.0);fclose(f);
  busy=0;ww_event_poll();
  assert(!dispatches && !preemptions && access(WWEVENT,F_OK)!=0);
  assert(access("./lx06-native-request",F_OK)!=0);
  /* A valid idle official target reaches the provenance guard, not a
   * model, threshold, official-priority or session-owner rejection. */
  conf[0].link[0]=0;
  unsigned before=unfenced;
  event(conf[0].name);
  assert(unfenced==before+1);
  return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            # Sandbox absolute marker/mailbox paths used by the real functions.
            (path/'check.c').write_text(stub+source.replace('/tmp/','./')+main)
            subprocess.run(['gcc','-O2','-Wall','-Wextra','-Werror','-I'+str(ROOT/'hooks/xiaoai'),
                            '-DLX06_OFFICIAL_BIND_PATH="'+str(path/'official-bind')+'"',
                            '-DLX06_OFFICIAL_BIND_EVENT="'+str(path/'bind-wake')+'"',
                            '-DLX06_OFFICIAL_SWITCH_PATH="'+str(path/'official-switch')+'"',
                            '-DLX06_BIND_APPS="'+str(path/'apps')+'"',
                            '-DLX06_SCRIPTS_ALLOWED_EXTERNAL=1',
                            '-DLX06_SCRIPT_POLICY_DIR="'+str(path/'policy')+'"',
                            '-DLX06_LISTEN_RESULT="'+str(path/'listen-result')+'"',
                            str(path/'check.c'),'-o',str(path/'check')],check=True)
            subprocess.run([str(path/'check')],cwd=path,check=True,timeout=5)

    def test_unfenced_local_routes_fail_closed(self):
        self._run_handoff(True)

    @unittest.expectedFailure
    def test_local_routing_requires_capture_provenance(self):
        # Desired functionality is intentionally unavailable until capture-time
        # provenance and atomic session admission are established.
        self._run_handoff(False)

if __name__=='__main__':unittest.main()
