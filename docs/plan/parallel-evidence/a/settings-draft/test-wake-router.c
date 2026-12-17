/* Same wake participant, exact original instruction/registry under OR_TEST.
 * No dispatch, fork worker, script, audio, playback gate server or device I/O. */
#ifndef LX06_WAKE_ROUTER_FIXTURE
#error "wake router tests are fixture-only"
#endif
#include "wake-router.generated.h"
static int rr_notes,rr_matches,rr_prompts,rr_calls;
static int64_t rr_clock=1000;
static char rr_last_event[40],rr_last_value[128];
static int64_t rr_lk_now_ms(void) {return rr_clock;}
static void rr_note(const char *event,const char *value) {
    /* A failed original save logs AFTER its guard rejected a replaced path.
     * Check the borrowed original lock fd, never claim the replacement is held. */
    if(wm_active&&wm_active->failed) {
        char path[64];snprintf(path,sizeof(path),"/proc/self/fd/%d",wm_active->lock);
        int fd=open(path,O_RDWR|O_CLOEXEC);
        if(fd<0||flock(fd,LOCK_EX|LOCK_NB)==0||errno!=EWOULDBLOCK) wm_lock_errors++;
        if(fd>=0) close(fd);
    } else wm_check_lock();
    rr_notes++;
    if(!strcmp(event,"matched")) rr_matches++;
    if(!strcmp(event,"prompt")) rr_prompts++;
    snprintf(rr_last_event,sizeof(rr_last_event),"%s",event);
    snprintf(rr_last_value,sizeof(rr_last_value),"%s",value);
}
struct rr_request {const char *text;size_t length;};
static int rr_consume(struct wake_mutation_scope *scope,void *context) {
    struct rr_request *q=context;
    if(wm_active) return -90;
    wm_active=scope;wm_check_lock();
    if((wm_inside&&wm_inside(wm_inside_context))||
       wake_mutation_guard(scope,wm_gate,wm_gate_context)) return -91;
    rr_calls++;rr_registry();rr_instruction(q->text,q->length);return 0;
}
int rr_run(const char *text,size_t length,ctl_owner_gate gate,void *gate_context,
        ctl_owner_gate inside,void *inside_context,struct wake_mutation_call *out) {
    if(!out) return -1;
    *out=(struct wake_mutation_call){0,-1,0};
    if(wm_active||wm_held||!text) return -1;
    struct rr_request q={text,length};
    wm_gate=gate;wm_gate_context=gate_context;wm_inside=inside;wm_inside_context=inside_context;
    int rc=wake_mutation_run(WWBASE,WM_LOCK_DIRECTORY,rr_consume,&q,gate,gate_context,out);
    wm_active=NULL;wm_gate=wm_inside=NULL;wm_gate_context=wm_inside_context=NULL;return rc;
}
void rr_reset(void) {
    memset(rr_routes,0,sizeof(rr_routes));rr_route_count=0;
    memset(rr_templates,0,sizeof(rr_templates));rr_template_count=0;
    memset(rr_dialogs,0,sizeof(rr_dialogs));rr_dialog_count=0;
    memset(rr_observations,0,sizeof(rr_observations));rr_observation_next=0;
    rr_matched_name[0]=rr_prompt_kind[0]=rr_last_event[0]=rr_last_value[0]=0;
    rr_worker=0;rr_clock=1000;rr_notes=rr_matches=rr_prompts=rr_calls=0;
}
void rr_config(int busy,int64_t now) {rr_worker=busy;rr_clock=now;}
int rr_value(int key) {
    switch(key) {case 0:return rr_calls;case 1:return rr_dialog_count;
    case 2:return rr_matches;case 3:return rr_prompts;case 4:return rr_notes;
    case 5:return rr_route_count;case 6:return rr_template_count;default:return -1;}
}
int rr_dialog_state(const char *id) {
    struct rr_dialog *d=rr_find_dialog(id,0);return d?d->final+2*d->canceled:0;
}
const char *rr_text(int key) {
    return key==0?rr_last_event:key==1?rr_last_value:key==2?rr_matched_name:rr_prompt_kind;
}
int rr_gate_file(void) {
    FILE *f=fopen(OR_GATE_PID,"w");if(!f) return -1;
    int n=fprintf(f,"%u %llu",(unsigned)getpid(),
        (unsigned long long)rr_lx06_process_ticks((unsigned)getpid()));
    return fclose(f)||n<=0?-1:0;
}
void rr_reload_canceled(void) {
    memset(rr_dialogs,0,sizeof(rr_dialogs));rr_dialog_count=0;rr_load_canceled();
}
#ifdef WAKE_ROUTER_RUNNER
static int rr_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    uh_first_init();rr_reset();int before=rr_fds();
    const char *event="{\"header\":{\"namespace\":\"SpeechRecognizer\",\"name\":\"RecognizeResult\","
        "\"dialog_id\":\"runner\"},\"payload\":{\"is_final\":true,\"results\":[{\"text\":\"hello\"}]}}";
    if(argc==2&&!strcmp(argv[1],"--blocked")) {
        struct wake_mutation_call out;
        if(rr_run(event,strlen(event),NULL,NULL,NULL,NULL,&out)!=-1||out.entered||
           out.result!=-1||out.release_failed||rr_calls||rr_notes||rr_fds()!=before) return 1;
        puts("blocked original router calls=0 effects=0 fd_stable=1");return 0;
    }
    if(argc!=1) return 2;
    for(int round=0;round<30;round++) {
        uh_init();wm_config(0,1,0,0);rr_reset();
        FILE *f=fopen(OR_APPS "/demo.sh","w");if(!f) return 3;
        fputs("#!/bin/sh\n# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n"
              "# LX06-LOCAL-CHANNEL: hello\n# 小爱通道唤醒词=hello\n",f);
        if(fclose(f)||chmod(OR_APPS "/demo.sh",0600)||rr_gate_file()) return 4;
        f=fopen(LX06_OFFICIAL_BIND_PATH,"w");if(!f) return 5;
        fputs("demo.sh\n",f);if(fclose(f)) return 6;
#ifdef LX06_WAKE_ROUTER_SCOPE_FIXTURE
        /* Equal exact aliases would poison the original global aggregation.
         * Two unrelated equal templates must also stay outside this scope. */
        const char *peers[]={"scope-peer.sh","scope-other.sh"};
        for(unsigned i=0;i<2;i++) {
            char path[320];snprintf(path,sizeof(path),OR_APPS "/%s",peers[i]);
            f=fopen(path,"w");if(!f) return 9;
            fputs("#!/bin/sh\n# LX06-LOCALWAKEUP: on\n"
                  "# 小爱通道唤醒词=hello,播放{query}\n",f);
            if(fclose(f)||chmod(path,0600)) return 10;
        }
#endif
        struct wake_mutation_call out;
        for(int duplicate=0;duplicate<2;duplicate++) {
            if(rr_run(event,strlen(event),NULL,NULL,NULL,NULL,&out)||!out.entered||out.result||
               out.release_failed||wm_value(2)||wm_value(4)||rr_matches!=1||
               rr_dialog_state("runner")!=3||rr_fds()!=before) return 7;
        }
        rr_reload_canceled();if(rr_dialog_state("runner")!=3||rr_fds()!=before) return 8;
    }
    puts("original router rounds=30 instruction_calls=60 accepted=30 duplicates=30 reload=30 fd_stable=1");
    return 0;
}
#endif
