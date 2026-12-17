/* OWNER/caps/TTS/ASR stubs, original final/dedup/cancel/locks and matcher. */
static struct oi_continuation oc;
static int oc_mode,oc_prepares,oc_sinks,oc_nested,oc_sink_rc;
static struct wake_mutation_call oc_receipt;
static int oc_prepare(void *ctx,const struct wt1_dispatch *d,int branch) {
    (void)ctx;oc_prepares++;
    if(oc_mode==1)oi_cont_cancel(&oc);
    if(oc_mode==2) {
        struct wake_mutation_call receipt;
        oc_nested=oi_cont_resume(&oc,&receipt);
    }
    if(oc_mode==3)oc_nested=oi_cont_dispose(&oc);
    if(ps.state==PP_EMPTY&&pp_start(&ps,&ps_plan,d,branch,ps_current,ps_validate,NULL))return -1;
    if(ps.state==PP_NEEDS_REPLY)return OI_PREPARE_WAIT;
    if(ps.state!=PP_READY||es_active||pt_extra)return -1;
    return pp_review(&ps,1)?-1:0;
}
static int oc_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;
    if(oc_mode==4) {
        struct wake_mutation_call receipt;oc_nested=oi_cont_resume(&oc,&receipt);
    }
    if(oc_mode==5)oi_cont_cancel(&oc);
    int rc=ps_sink(NULL,d);if(rc)return rc;
    oc_sinks++;return oc_sink_rc;
}
static int oc_current(void *ctx) {
    if(oc_mode==6)oc_nested=rec_router_take(rr,3,4,rr_sink,NULL);
    /* The original rename counter increments BEFORE its guarded syscall.
     * Observe the committed file for this separate post-rename fault. */
    if(oc_mode==7&&access(OR_CANCELED,F_OK)==0)return -1;
    return oi_current(ctx);
}
void oc_reset(void) {
    assert(!oi_cont_dispose(&oc));oc_mode=oc_prepares=oc_sinks=oc_nested=oc_sink_rc=0;
    memset(&oc_receipt,0,sizeof(oc_receipt));
}
int oc_event(const char *text,size_t n) {
    return oi_instruction_run_opt(rr,text,n,oc_current,oc_prepare,oc_sink,NULL,&oc,&oc_receipt);
}
int oc_resume(void) {return oi_cont_resume(&oc,&oc_receipt);}
void oc_cancel(void) {
    pr_cancel(&pt,60002);pp_cancel(&ps);oi_cont_cancel(&oc);
}
int oc_dispose(void) {return oi_cont_dispose(&oc);}
void oc_option(int key,int value) {
    if(key==0)oc_mode=value;
    if(key==1)oc_sink_rc=value;
    if(key==2)oc.branch=value;
    if(key==3)oc.hit.line=value;
}
int oc_stat(int key) {
    int v[]={oc.state,oc_prepares,oc_sinks,oc_nested,oc_receipt.entered,
        oc_receipt.result,oc_receipt.release_failed,oc.busy};
    return key<0||key>=8?-1:v[key];
}
int oc_erased(void) {
    struct wt1_dispatch zero={0};
    return !oc.router&&!oc.current&&!oc.prepare&&!oc.sink&&!oc.context&&
        !memcmp(&zero,&oc.hit,sizeof(zero))&&!oc.id[0]&&!oc.marker[0];
}
#ifdef OFFICIAL_CONTINUATION_RUNNER
static int oc_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=oc_fds();const char *names[]={"demo.sh","other.sh"};
    const char *event="{\"header\":{\"namespace\":\"SpeechRecognizer\",\"name\":\"RecognizeResult\","
        "\"dialog_id\":\"fixture\"},\"payload\":{\"is_final\":true,\"results\":[{\"text\":\"点播 A B，C！\"}]}}";
    for(int loop=0;loop<30;loop++)for(int fail=0;fail<6;fail++) {
        uh_init();rr_reset();oi_reset();pt_reset();px_reset();oc_reset();wm_config(0,1,0,0);
        unlink(OR_CANCELED);unlink(OR_CANCELED ".new");
        es_write(APPPERSIST "/demo.sh","# 小爱通道唤醒词: (播放 OR 点播){query},"
            "(从{from} OR 出发{who})\nexit 2\n",O_TRUNC);
        es_write(APPPERSIST "/other.sh","# 小爱通道唤醒词: 其它\nexit 2\n",O_CREAT|O_TRUNC);
        es_write(LX06_OFFICIAL_BIND_PATH,"",O_TRUNC);
        es_write(OR_NATIVE,"official 1 0\n",O_CREAT|O_TRUNC);assert(!oi_gate_file());
        strcpy(ps_plan.script,"demo.sh");strcpy(ps_plan.app,"demo");strcpy(ps_plan.op,"perform");
        ps_plan.branch=1;ps_plan.fields=2;ps_plan.args=2;
        strcpy(ps_plan.field[0].name,"query");ps_plan.field[0].captured=1;
        strcpy(ps_plan.field[1].name,"from");ps_plan.field[1].completion=1;
        strcpy(ps_plan.arg[0].key,"value");ps_plan.arg[0].field=0;ps_plan.arg[0].required=1;
        strcpy(ps_plan.arg[1].key,"origin");ps_plan.arg[1].field=1;ps_plan.arg[1].required=1;
        if(fail==5)wm_config(0,1,0,1);
        assert(!rr_prepare(APPPERSIST,names,2)&&!oc_event(event,strlen(event)));
        if(fail==5) {
            assert(oc.state==OI_CONT_FAILED&&oc_receipt.release_failed&&oc_erased());
            assert(!oc_sinks&&oi_dialog_state("fixture")==1&&!es_active);
            oc_cancel();assert(!pt_dispose()&&!px_dispose()&&!ps_dispose()&&!oc_dispose());
            rr_release();assert(oc_fds()==before);continue;
        }
        assert(oc.state==OI_CONT_WAITING&&oi_dialog_state("fixture")==1&&!oc_sinks);
        assert(oc_event(event,strlen(event))<0); /* active object rejects new run */
        assert(oc_resume()==OI_PREPARE_WAIT&&!es_active);
        assert(!px_rule(1,1,0,"from","from","")&&!px_rule(1,1,1,"from","who",""));
        assert(!px_prepare()&&!px_begin());
        assert(pt_poll("出发示例地点",60001)==1&&!es_active&&es_matches==2);
        if(fail==1)es_write(OR_NATIVE,"official 2 0\n",O_TRUNC);
        if(fail==2)ps_mode=9;
        if(fail==3)oc_cancel();
        if(fail==4)oc_sink_rc=1;
        int rc=oc_resume();assert((rc==0)==(fail==0));
        assert(oc_sinks==(fail==0||fail==4));
        assert(oi_dialog_state("fixture")==((fail==0||fail==4)?3:1));
        assert(oc_resume()<0&&es_matches==2);
        if(!fail) {oi_reload();assert(oi_dialog_state("fixture")==3);}
        oc_cancel();assert(!pt_dispose()&&!px_dispose()&&!ps_dispose()&&!oc_dispose());
        rr_release();assert(oc_fds()==before&&!es_active&&es_opens==es_closes);
    }
    puts("continuation cycles=30 success/marker/caps/cancel/positive_sink; FD_stable=1 original_match_count=2");
    puts("initial_release_refusal=30 no_prompt_or_business=1");
    return 0;
}
#endif
