/* OWNER/ASR/TTS stubs; original parser, policy, matcher, WINDOW and router. */
#include "parameter-reply.inc"
static struct pr_reply pt;
static struct cfg pt_cfg;
static struct decl_table pt_table;
static struct rec_settings pt_policy;
static int pt_budget,pt_mode,pt_plays,pt_recognitions,pt_nested,pt_extra,pt_speech;
static uint64_t pt_at;
static char pt_prompt[257];
static int pt_play(void *ctx,const char *prompt,uint64_t *at) {
    (void)ctx;pt_plays++;assert(!es_active);strcpy(pt_prompt,prompt);*at=60000;
    if(pt_mode==1)return -1;
    if(pt_mode==2)pr_cancel(&pt,0);
    if(pt_mode==3)es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);
    if(pt_mode==4)pt_nested=pr_dispose(&pt);
    if(pt_mode==13)*at=0;
    if(pt_mode==16) {
        struct wt1_dispatch delivery=ps.hit;delivery.consumed=1;
        struct pp_values output;pt_nested=pp_export(&ps,&delivery,&output);
    }
    if(pt_mode==22)pt_extra=1;
    return 0;
}
static int pt_recognize(void *ctx,const char *text,const struct pp_request *r,struct pr_answer *a) {
    (void)ctx;pt_recognitions++;assert(r==&ps&&r->busy);
    struct rec_result result;
    if(pt_mode==5)return -1;
    int rc=rec_match(&pt_table,&pt_policy,NULL,NULL,DECL_LOCAL,"demo.sh",text,&result);
    if(rc)return rc;
    a->match=result.match;a->branch=result.branch;
    if(result.status==REC_DETERMINISTIC) {
        for(int i=0;i<result.match.var_count;i++) {
            strcpy(a->field[a->count].name,result.match.vars[i].name);
            strcpy(a->field[a->count++].value,result.match.vars[i].value);
        }
        if(result.match.kind==LX06_MATCH_EXACT) {
            a->count=1;strcpy(a->field[0].name,"from");strcpy(a->field[0].value,"示例固定选项");
        }
        if(pt_mode==6)strcpy(a->field[0].name,"unknown");
        if(pt_mode==7) {a->field[1]=a->field[0];a->count=2;}
        if(pt_mode==8)strcpy(a->field[0].value,"INVALID");
        if(pt_mode==17)strcpy(a->field[0].name,"query");
        if(pt_mode==18)a->count=9;
        if(pt_mode==19)memset(a->field[0].value,'x',sizeof(a->field[0].value));
        if(pt_mode==20)a->field[0].value[0]=(char)0xff;
    }
    if(pt_mode==9)pr_cancel(&pt,0);
    if(pt_mode==10)es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);
    if(pt_mode==14)pt_nested=pr_poll(&pt,60002);
    if(pt_mode==15)pt_nested=pp_dispose(&ps);
    return 0;
}
static int pt_readers(void *ctx) {return es_readers(ctx)+pt_extra;}
static int pt_open_asr(void *ctx) {return pt_mode==12?-1:es_asr_open(ctx);}
static void pt_close_asr(void *ctx) {
    es_asr_close(ctx);
    if(pt_mode==21)pt_nested=pr_dispose(&pt);
}
static int pt_seen(void *ctx,uint64_t *at) {(void)ctx;*at=pt_at;return pt_speech;}
int pt_config(const char *text,int fixed,int regex) {
    if(cfg_parse(text,strlen(text),&pt_cfg)||decl_compile_entry_channels(&pt_cfg,&pt_table))return -1;
    rec_defaults(&pt_policy);pt_policy.fixed_enabled=fixed;pt_policy.regex_enabled=regex;
    return 0;
}
int pt_begin(void) {
    struct lx06_listen_asr asr={NULL,pt_open_asr,pt_close_asr,es_asr_feed,
        es_asr_poll,pt_readers,pt_seen};
    return pr_begin(&pt,&ps,&pt_budget,pt_play,pt_recognize,NULL,&asr,0,0,100);
}
void pt_reset(void) {
    assert(!pr_dispose(&pt));ps_reset();pt_budget=pt_mode=pt_plays=pt_recognitions=pt_nested=0;
    pt_extra=pt_speech=0;pt_at=0;memset(pt_prompt,0,sizeof(pt_prompt));
    assert(!pt_config("# LX06-LOCAL-CHANNEL: 选项甲|(从 OR 出发){from}|从{from}走{channel}\n",1,1));
}
int pt_dispose(void) {return pr_dispose(&pt);}
int pt_poll(const char *text,uint64_t now) {es_text=text;int rc=pr_poll(&pt,now);es_text=NULL;return rc;}
int pt_feed(uint64_t now) {return pr_feed(&pt,"x",1,now);}
void pt_cancel(void) {pr_cancel(&pt,60001);}
void pt_option(int key,int value) {
    if(key==0)pt_mode=value;
    else if(key==1)pt_budget=value;
    else if(key==2)pt_extra=value;
    else if(key==3) {pt_speech=1;pt_at=(uint64_t)value;}
}
int pt_stat(int key) {
    int values[]={pt.state,pt_budget,pt_plays,pt_recognitions,pt_nested,ps.reply_started};
    return key<0||key>=6?-1:values[key];
}
const char *pt_question(void) {return pt_prompt;}
int pt_data_erased(void) {
    char zero[sizeof(ps.field_values)]={0};struct pr_answer a={0};
    return !memcmp(zero,ps.field_values,sizeof(zero))&&!memcmp(&a,&pt.answer,sizeof(a));
}
#ifdef PARAMETER_REPLY_RUNNER
static int pt_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=pt_fds();const char *names[]={"demo.sh","other.sh"};
    for(int loop=0;loop<60;loop++)for(int fail=0;fail<5;fail++) {
        uh_init();rr_reset();oi_reset();pt_reset();wm_config(0,1,0,0);
        es_write(APPPERSIST "/demo.sh","# 小爱通道唤醒词: (播放 OR 点播){query}\nexit 2\n",O_TRUNC);
        es_write(APPPERSIST "/other.sh","# 小爱通道唤醒词: 其它\nexit 2\n",O_CREAT|O_TRUNC);
        assert(!rr_prepare(APPPERSIST,names,2)&&!rr_final("点播 A B，C！"));
        strcpy(ps_plan.script,"demo.sh");strcpy(ps_plan.app,"demo");strcpy(ps_plan.op,"perform");
        ps_plan.index=ps_plan.line=0;ps_plan.branch=1;ps_plan.fields=2;ps_plan.args=2;
        strcpy(ps_plan.field[0].name,"query");ps_plan.field[0].captured=1;
        strcpy(ps_plan.field[1].name,"from");ps_plan.field[1].completion=1;
        strcpy(ps_plan.arg[0].key,"value");ps_plan.arg[0].field=0;ps_plan.arg[0].required=1;
        strcpy(ps_plan.arg[1].key,"origin");ps_plan.arg[1].field=1;ps_plan.arg[1].required=1;
        assert(!ps_start()&&ps.state==PP_NEEDS_REPLY&&!pt_begin()&&es_active);
        if(fail==1)pt_cancel();
        if(fail==2)es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);
        if(fail==3)ps_mode=9;
        int rc=pt_poll(fail==4?"出发":"出发示例地点",60001);
        if(!fail)assert(rc==1&&ps.state==PP_READY&&!ps_take()&&ps_exports==1&&es_matches==2);
        else {
            assert(rc<0||fail==3);
            assert(ps_take()<0&&!ps_exports);
        }
        assert(!es_active&&es_opens==es_closes&&pt_budget==1&&pt_plays==1);
        assert(pt_begin()<0&&!pt_dispose()&&pt_data_erased());
        assert(!ps_dispose());rr_release();assert(pt_fds()==before);
    }
    puts("reply cycles=60 success/revoke/source/caps/incomplete; one_question=1 FD_stable=1");
    return 0;
}
#endif
