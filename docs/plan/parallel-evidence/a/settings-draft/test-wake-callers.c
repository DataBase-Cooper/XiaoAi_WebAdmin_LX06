/* Private host consumer: original poll/intercept under the existing participant.
 * Hooks observe requests only; no launch, audio, session preemption or syslog. */
#ifndef LX06_WAKE_CALLER_FIXTURE
#error "wake caller tests are fixture-only"
#endif
static int cr_launches,cr_listens,cr_records,cr_preempts,cr_logs,cr_busy,cr_fail;
static int official_pending,stream_allowed=1;
static const char *lx06_dispatch_source="local";
static char cr_id[65],cr_source[16];
static int cr_official_kws_enabled(void) {
    return lx06_official_kws_enabled_at(WWBASE "/official_xiaoai");
}
static int lx06_launch_script(const char *id,const char *text) {
    wm_check_lock();cr_launches++;
    if(strcmp(text,"小爱同学")) abort();
    snprintf(cr_id,sizeof(cr_id),"%s",id);
    snprintf(cr_source,sizeof(cr_source),"%s",lx06_dispatch_source);return cr_fail?-1:0;
}
static int lx06_listen_spawn(const char *id,const char *source) {
    wm_check_lock();cr_listens++;
    snprintf(cr_id,sizeof(cr_id),"%s",id);
    snprintf(cr_source,sizeof(cr_source),"%s",source);return cr_fail?-1:0;
}
static void record_wake(const char *kind,unsigned event,float angle) {
    wm_check_lock();if(strcmp(kind,"official")||event!=1||angle!=0) abort();cr_records++;
}
static int lx06_session_busy(void) {return cr_busy;}
static int lx06_session_preempt(void) {wm_check_lock();cr_preempts++;return 0;}
/* Match syslog's call shape without linking/using a device logging service. */
static void cr_syslog(int priority,const char *fmt,...) {(void)priority;(void)fmt;cr_logs++;}
#define LOG_ERR 3
#define LOG_WARNING 4
#define syslog cr_syslog
#define lx06_official_kws_enabled cr_official_kws_enabled
#include "wake-callers.generated.h"
#undef lx06_official_kws_enabled
#undef syslog
struct cr_request {int kind;unsigned event;};
static int cr_dispatch(struct wake_mutation_scope *scope,void *ctx) {
    struct cr_request *q=ctx;
    if(wm_active) return -90;
    wm_active=scope;wm_check_lock();
    if((wm_inside&&wm_inside(wm_inside_context))||
       wake_mutation_guard(scope,wm_gate,wm_gate_context)) return -91;
    if(q->kind==1) {lx06_bind_poll();return 0;}
    if(q->kind==2) return bind_intercept(q->event,0);
    return -92;
}
int cr_run(int kind,unsigned event,ctl_owner_gate gate,void *gate_ctx,
        ctl_owner_gate inside,void *inside_ctx,struct wake_mutation_call *out) {
    if(!out) return -1;
    *out=(struct wake_mutation_call){0,-1,0};
    if(wm_active||wm_held) return -1;
    struct cr_request request={kind,event};
    wm_gate=gate;wm_gate_context=gate_ctx;wm_inside=inside;wm_inside_context=inside_ctx;
    int rc=wake_mutation_run(WWBASE,WM_LOCK_DIRECTORY,cr_dispatch,&request,gate,gate_ctx,out);
    wm_active=NULL;wm_gate=wm_inside=NULL;wm_gate_context=wm_inside_context=NULL;return rc;
}
void cr_config(int busy,int pending,int fail) {
    cr_busy=busy;official_pending=pending;cr_fail=fail;stream_allowed=1;
    cr_launches=cr_listens=cr_records=cr_preempts=cr_logs=0;
    cr_id[0]=cr_source[0]=0;lx06_dispatch_source="local";
}
int cr_value(int key) {
    switch(key) {case 0:return cr_launches;case 1:return cr_listens;case 2:return cr_records;
    case 3:return cr_preempts;case 4:return cr_logs;case 5:return stream_allowed;
    case 6:return !strcmp(lx06_dispatch_source,"local");default:return -1;}
}
const char *cr_text(int source) {return source?cr_source:cr_id;}
#ifdef WAKE_CALLER_RUNNER
static int cr_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    uh_first_init();int before=cr_fds(),cases=0;
    if(argc==2&&!strcmp(argv[1],"--blocked")) {
        for(int kind=1;kind<=2;kind++) {
            struct wake_mutation_call out;
            if(cr_run(kind,1,NULL,NULL,NULL,NULL,&out)!=-1||out.entered||out.result!=-1||
               out.release_failed||cr_launches||cr_listens||cr_records||cr_preempts||
               cr_fds()!=before) return 1;
        }
        puts("blocked original callers=2 effects=0 fd_stable=1");return 0;
    }
    if(argc!=1) return 2;
    for(int round=0;round<30;round++) for(int kind=1;kind<=2;kind++) {
        uh_init();wm_config(0,1,0,0);cr_config(0,0,0);
        int fd=open(LX06_OFFICIAL_BIND_PATH,O_WRONLY|O_TRUNC);
        if(fd<0||write(fd,"missing.sh\n",11)!=11||close(fd)) return 3;
        if(kind==1) {
            fd=open(LX06_OFFICIAL_BIND_EVENT,O_WRONLY|O_CREAT|O_TRUNC,0600);
            if(fd<0||write(fd,"demo.sh\n",8)!=8||close(fd)) return 4;
        }
        struct wake_mutation_call out;
        if(cr_run(kind,1,NULL,NULL,NULL,NULL,&out)||!out.entered||out.result||out.release_failed||
           wm_value(2)||wm_value(4)||cr_records||cr_preempts||cr_launches||cr_listens||
           cr_fds()!=before) return 5;
        char id[80];if(lx06_official_bind_read_at(LX06_OFFICIAL_BIND_PATH,id,sizeof(id))) return 6;
        cases++;
    }
    puts("original caller rounds=30 cases=60 stale_cleanup=60 fd_stable=1");return 0;
}
#endif
