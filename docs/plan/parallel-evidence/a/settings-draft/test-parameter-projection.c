/* Synthetic mapping/caps/TTS owner; real retained record/policy/matcher/WINDOW. */
static int px_fail_at,px_allocations;
static void *px_malloc(size_t n){return ++px_allocations==px_fail_at?NULL:malloc(n);}
static void *px_calloc(size_t n,size_t m){return ++px_allocations==px_fail_at?NULL:calloc(n,m);}
#define malloc px_malloc
#define calloc px_calloc
#include "parameter-projection.inc"
#undef malloc
#undef calloc
static struct prp_projection *px;
static struct prp_rule px_rules[8];
static size_t px_count;
static int px_mode,px_calls,px_nested;
static const struct rec_record *px_resolve(void *ctx,const struct pp_request *r,int *scope) {
    (void)ctx;px_calls++;
    if(px_mode==1)return NULL;
    if(px_mode==2)pp_cancel(&ps);
    if(px_mode==3)es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);
    if(px_mode==4)px_nested=prp_close(px);
    if(px_mode==5)strcpy(px_rules[0].fields[0].constant,"mutated");
    if(!rr||rr->target<0||(size_t)rr->target>=rr->count||r!=&ps||
       memcmp(&r->hit,&rr->delivery,sizeof(r->hit))||r->plan.branch!=rr->branch)return NULL;
    *scope=px_mode==6?DECL_LOCAL:DECL_OFFICIAL;
    if(px_mode==7&&px_calls>4)*scope=DECL_LOCAL;
    size_t target=(size_t)rr->target;
    if(px_mode==8&&px_calls>4)target=target?0:1;
    return rr->items[target].record;
}
static void px_clear(void) {
    assert(!prp_close(px));px=NULL;
    memset(px_rules,0,sizeof(px_rules));px_count=0;
    px_mode=px_calls=px_nested=px_fail_at=px_allocations=0;
}
void px_reset(void){px_clear();}
int px_dispose(void){int rc=prp_close(px);if(!rc)px=NULL;return rc;}
int px_rule(int index,int line,int branch,const char *target,const char *capture,const char *constant) {
    if(px_count==8)return -1;
    struct prp_rule *r=&px_rules[px_count++];r->index=index;r->line=line;r->branch=branch;r->count=1;
    snprintf(r->fields[0].target,sizeof(r->fields[0].target),"%s",target);
    snprintf(r->fields[0].capture,sizeof(r->fields[0].capture),"%s",capture);
    snprintf(r->fields[0].constant,sizeof(r->fields[0].constant),"%s",constant);return 0;
}
int px_extra(const char *target,const char *capture,const char *constant) {
    if(!px_count||px_rules[px_count-1].count==PP_FIELDS)return -1;
    struct prp_rule *r=&px_rules[px_count-1];struct prp_binding *b=&r->fields[r->count++];
    snprintf(b->target,sizeof(b->target),"%s",target);
    snprintf(b->capture,sizeof(b->capture),"%s",capture);
    snprintf(b->constant,sizeof(b->constant),"%s",constant);return 0;
}
int px_prepare(void) {
    if(px)return -1;
    px=prp_open(&ps,px_rules,px_count,px_resolve,NULL,rr_ready,NULL);return px?0:-1;
}
int px_begin(void) {
    struct lx06_listen_asr asr={NULL,pt_open_asr,pt_close_asr,es_asr_feed,
        es_asr_poll,pt_readers,pt_seen};
    return prp_begin(px,&pt,&pt_budget,pt_play,NULL,&asr,0,0,100);
}
void px_option(int key,int value) {
    if(key==0)px_mode=value;
    if(key==1){px_fail_at=value;px_allocations=0;}
    if(key==2)px_rules[0].branch=value;
    if(key==3&&rr)rr->items[rr->target].record->table.source=NULL;
}
int px_stat(int key) {int v[]={px_calls,px_nested,px_allocations,px!=NULL};return key<0||key>3?-1:v[key];}
#ifdef PARAMETER_PROJECTION_RUNNER
static int px_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=px_fds();const char *names[]={"demo.sh","other.sh"};
    for(int loop=0;loop<60;loop++)for(int fail=0;fail<6;fail++) {
        uh_init();rr_reset();oi_reset();pt_reset();px_reset();wm_config(0,1,0,0);
        es_write(APPPERSIST "/demo.sh","# 小爱通道唤醒词: (播放 OR 点播){query},"
            "(从{from} OR 出发{who}),选项甲\nexit 2\n",O_TRUNC);
        es_write(APPPERSIST "/other.sh","# 小爱通道唤醒词: 其它\nexit 2\n",O_CREAT|O_TRUNC);
        assert(!rr_prepare(APPPERSIST,names,2)&&!rr_final("点播 A B，C！"));
        strcpy(ps_plan.script,"demo.sh");strcpy(ps_plan.app,"demo");strcpy(ps_plan.op,"perform");
        ps_plan.branch=1;ps_plan.fields=2;ps_plan.args=2;
        strcpy(ps_plan.field[0].name,"query");ps_plan.field[0].captured=1;
        strcpy(ps_plan.field[1].name,"from");ps_plan.field[1].completion=1;
        strcpy(ps_plan.arg[0].key,"value");ps_plan.arg[0].field=0;ps_plan.arg[0].required=1;
        strcpy(ps_plan.arg[1].key,"origin");ps_plan.arg[1].field=1;ps_plan.arg[1].required=1;
        assert(!ps_start()&&ps.state==PP_NEEDS_REPLY);
        assert(!px_rule(1,1,0,"from","from","")&&!px_rule(1,1,1,"from","who",""));
        assert(!px_rule(2,2,-1,"from","","示例固定出发地"));
        if(fail==5) {
            /* Deliberately invalid scope supplied by the synthetic owner:
             * source table still exists, but this policy enables no reply. */
            struct rec_record *record=rr->items[rr->target].record;
            record->settings.channels_present=1;record->settings.official.mode=REC_OFF;
            assert(px_prepare()<0&&ps.state==PP_FAILED&&!es_opens&&!pt_plays);
            assert(!pt_dispose()&&!px_dispose()&&!ps_dispose());rr_release();
            assert(px_fds()==before);continue;
        }
        assert(!px_prepare()&&!px_begin()&&es_active);
        if(fail==1)pt_cancel();
        if(fail==2)es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);
        if(fail==3)ps_mode=9;
        int rc=pt_poll(fail==4?"点播新任务":loop%2?"出发 A => B，C！":"选项甲",60001);
        if(!fail)assert(rc==1&&!ps_take()&&ps_exports==1&&es_matches==2);
        else assert(rc<0&&ps_take()<0&&!ps_exports);
        assert(!es_active&&es_opens==es_closes&&pt_budget==1&&pt_plays==1);
        assert(!pt_dispose()&&!px_dispose()&&!ps_dispose());rr_release();assert(px_fds()==before);
    }
    puts("projection cycles=60 raw/fixed/revoke/source/caps/unbound; one_match_per_final=1 FD_stable=1");
    puts("disabled_scope_refused_before_prompt=60");
    return 0;
}
#endif
