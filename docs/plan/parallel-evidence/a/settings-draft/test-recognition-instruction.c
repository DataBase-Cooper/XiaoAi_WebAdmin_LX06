/* HOST ONLY. Synthetic owner/preparation/sink around the private coordinator.
 * Real original event/dedup/cancellation and real TMP sources/flock. */
#include "recognition-instruction.generated.h"
static int64_t oi_clock=1000;
static int oi_enabled=1,oi_session=1,oi_calls,oi_prompts,oi_deliveries,oi_status;
static int oi_failure,oi_reenter,oi_nested,oi_rename_seen,oi_prepares,oi_prepare_rc;
static int oi_prepare_change,oi_missing,oi_prepared_branch;
static struct wt1_dispatch oi_saved,oi_prepared;
static struct wake_mutation_call oi_call;
static int64_t oi_lk_now_ms(void) {return oi_clock;}
static void oi_note(const char *event,const char *value) {
    (void)value;if(!strcmp(event,"prompt"))oi_prompts++;
}
#include "recognition-instruction.inc"
static int oi_current(void *ctx) {
    (void)ctx;
    if(!oi_enabled||!oi_session)return -1;
    if(wm_rename_calls>oi_rename_seen) {
        oi_rename_seen=wm_rename_calls;
        if(oi_failure==1) {rr_valid=0;return -1;}
        if(oi_failure==2) {es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);return -1;}
        if(oi_failure==3) {unlink(OR_GATE_PID);return -1;}
        if(oi_failure==4) {es_write(OR_NATIVE,"official 2 0\n",O_TRUNC);return -1;}
        if(oi_failure==5) {es_write(LX06_OFFICIAL_BIND_PATH,"demo.sh\n",O_TRUNC);return -1;}
    }
    return 0;
}
static int oi_prepare(void *ctx,const struct wt1_dispatch *d,int branch) {
    (void)ctx;oi_prepared=*d;oi_prepared_branch=branch;oi_prepares++;
    if(oi_prepare_change==1)es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);
    else if(oi_prepare_change==2)rec_router_cancel(rr);
    else if(oi_prepare_change==3)es_write(OR_NATIVE,"official 2 0\n",O_TRUNC);
    else if(oi_prepare_change==4)es_write(LX06_OFFICIAL_BIND_PATH,"demo.sh\n",O_TRUNC);
    else if(oi_prepare_change==5)oi_enabled=0;
    else if(oi_prepare_change==6)unlink(OR_GATE_PID);
    else if(oi_prepare_change==7)oi_nested=rec_router_take(rr,3,4,rr_sink,NULL);
    return oi_prepare_rc;
}
static int oi_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;oi_saved=*d;oi_deliveries++;
    if(oi_reenter) {oi_reenter=0;oi_nested=rec_router_take(rr,3,4,oi_sink,NULL);}
    return es_sink_rc;
}
int oi_run(const char *text,size_t size) {
    struct wake_mutation_call receipt;
    int rc=oi_instruction_run(rr,text,size,oi_missing==1?NULL:oi_current,
        oi_missing==2?NULL:oi_prepare,oi_missing==3?NULL:oi_sink,NULL,&receipt);
    oi_call=receipt;oi_calls+=receipt.entered;
    if(rr&&rr->final_seen)oi_status=rr->status;
    return rc;
}
void oi_reset(void) {
    memset(oi_routes,0,sizeof(oi_routes));oi_route_count=0;
    memset(oi_templates,0,sizeof(oi_templates));oi_template_count=0;
    oi_matched_name[0]=oi_prompt_kind[0]=0;
    memset(oi_dialogs,0,sizeof(oi_dialogs));oi_dialog_count=0;
    memset(oi_observations,0,sizeof(oi_observations));oi_observation_next=0;
    oi_enabled=oi_session=1;oi_worker=0;oi_clock=1000;
    oi_calls=oi_prompts=oi_deliveries=oi_status=0;
    oi_failure=oi_reenter=oi_nested=oi_rename_seen=0;
    oi_prepares=oi_prepare_rc=oi_prepare_change=oi_missing=0;
    oi_prepared_branch=-2;memset(&oi_prepared,0,sizeof(oi_prepared));
    memset(&oi_saved,0,sizeof(oi_saved));memset(&oi_call,0,sizeof(oi_call));
}
int oi_gate_file(void) {
    FILE *f=fopen(OR_GATE_PID,"w");if(!f)return -1;
    int n=fprintf(f,"%u %llu",(unsigned)getpid(),
        (unsigned long long)oi_lx06_process_ticks(getpid()));
    return fclose(f)||n<=0?-1:0;
}
void oi_option(int key,int value) {
    if(key==0)oi_enabled=value;
    else if(key==1)oi_session=value;
    else if(key==2)oi_worker=value;
    else if(key==3)oi_clock=value;
    else if(key==4)oi_failure=value;
    else if(key==5)oi_reenter=value;
    else if(key==6)oi_prepare_rc=value;
    else if(key==7)oi_prepare_change=value;
    else if(key==8)oi_missing=value;
}
int oi_stat(int key) {
    int v[]={oi_calls,oi_deliveries,oi_prompts,oi_status,oi_nested,
        oi_call.entered,oi_call.result,oi_call.release_failed,oi_dialog_count,oi_prepares,oi_prepared_branch};
    return key<0||key>=11?-1:v[key];
}
void oi_saved_copy(struct wt1_dispatch *d) {*d=oi_saved;}
void oi_prepared_copy(struct wt1_dispatch *d) {*d=oi_prepared;}
int oi_dialog_state(const char *id) {
    struct oi_dialog *d=oi_find_dialog(id,0);return d?d->final+2*d->canceled:0;
}
void oi_reload(void) {
    memset(oi_dialogs,0,sizeof(oi_dialogs));oi_dialog_count=0;oi_load_canceled();
}
#ifdef REC_INSTRUCTION_RUNNER
static int oi_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=oi_fds();const char *names[]={"demo.sh","other.sh"};
    const char *event="{\"header\":{\"namespace\":\"SpeechRecognizer\",\"name\":\"RecognizeResult\","
        "\"dialog_id\":\"fixture\"},\"payload\":{\"is_final\":true,\"results\":[{\"text\":\"点播 A B，C！\"}]}}";
    for(int i=0;i<30;i++)for(int fail=0;fail<2;fail++) {
        uh_init();rr_reset();oi_reset();wm_config(0,1,0,0);
        unlink(OR_CANCELED);unlink(OR_CANCELED ".new");
        es_write(APPPERSIST "/demo.sh","# 小爱通道唤醒词: 固定,(播放 OR 点播){query}\nexit 2\n",O_TRUNC);
        es_write(APPPERSIST "/other.sh","# 小爱通道唤醒词: 其它\nexit 2\n",O_CREAT|O_TRUNC);
        es_write(LX06_OFFICIAL_BIND_PATH,"",O_TRUNC);
        es_write(OR_NATIVE,"official 1 0\n",O_CREAT|O_TRUNC);assert(!oi_gate_file());
        assert(!rr_prepare(APPPERSIST,names,2));oi_failure=fail;
        assert(!oi_run(event,strlen(event)));
        assert(oi_deliveries==!fail&&es_matches==1&&oi_dialog_state("fixture")==(!fail?3:1));
        assert(oi_prepares==1&&oi_prepared_branch==1);
        if(!fail) {
            assert(oi_saved.match.index==1&&!strcmp(oi_saved.match.vars[0].value,"A B，C"));
            oi_reload();assert(oi_dialog_state("fixture")==3);
            assert(!oi_run(event,strlen(event))&&oi_deliveries==1&&es_matches==1);
        }
        rr_release();assert(oi_fds()==before&&!es_active&&!es_opens&&!es_closes);
    }
    rr_reset();puts("instruction success=30 duplicate=30 reload=30 cancel_guard_refusal=30 FD_stable=1 no_ASR=1");
    return 0;
}
#endif
