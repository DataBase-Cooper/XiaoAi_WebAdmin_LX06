/* Synthetic owner/model/ASR, real retained script/settings lock and WINDOW. */
#include "recognition-policy.inc"
static int rw_fail_at,rw_allocations;
static void *rw_malloc(size_t n) {return ++rw_allocations==rw_fail_at?NULL:malloc(n);}
static void *rw_calloc(size_t n,size_t m) {return ++rw_allocations==rw_fail_at?NULL:calloc(n,m);}
#define malloc rw_malloc
#define calloc rw_calloc
#include "recognition-record.inc"
#include "recognition-source.inc"
#undef malloc
#undef calloc
static struct rec_source *rw;
static int rw_available=1,rw_policy_event,rw_ready_calls;
static int rw_ready(void *ctx,int scope,const struct rec_channel *ch) {
    (void)ctx;(void)scope;(void)ch;rw_ready_calls++;
    if(rw_policy_event) {es_event=9;es_change(9);rw_policy_event=0;}
    return rw_available;
}
static int rw_resolve_prompt(void *ctx,int scope,const char *connection,const char *override,
                              char out[CFG_BYTES+1]) {
    (void)ctx;(void)scope;
    if(strcmp(connection,"example"))return -1;
    strcpy(out,rec_content(override)?override:"Example connection prompt");return 0;
}
static void rw_asr_close(void *ctx) {
    if(rw)assert(rw->record&&rw->retained.source&&
                 fcntl(rw->retained.source->lock,F_GETFD)>=0);
    es_asr_close(ctx);
}
static int rw_capture(void *scope,void *ctx) {
    struct es_request *q=ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,rw_asr_close,es_asr_feed,
        es_asr_poll,es_readers,es_speech};
    rw=rec_source_open(scope,q->fd,q->path,q->app,"demo.sh",q->source,"唤醒",3,4,
        es_review,NULL,es_current,NULL,rw_resolve_prompt,rw_ready,NULL,"fixture_rec",&asr,0);
    return rw?0:-1;
}
int rw_prepare(const char *path,const char *app,const char *source) {
    if(rw||wm_active)return -1;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;
    if(fd<0)return -1;
    struct es_request q={fd,path,app,source};
    int rc=ctl_writer_run(rw_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
void rw_release(void) {rec_source_close(rw);rw=NULL;}
void rw_reset(void) {
    rw_release();es_reset();rw_available=1;rw_policy_event=rw_ready_calls=0;
    rw_fail_at=rw_allocations=0;
}
void rw_fault(int n) {rw_fail_at=n;rw_allocations=0;}
void rw_policy(int available,int mutation) {rw_available=available;rw_policy_event=mutation;}
int rw_stat(int n) {
    int v[]={rw?rw->status:-1,rw_allocations,rw_ready_calls};
    return n<0||n>=3?-1:v[n];
}
int rw_poll(const char *text,uint64_t now,struct lx06_listen_outcome *out) {
    es_text=text;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    int rc=rec_source_poll(rw,now,out);
#else
    int rc=decl_expr_guard_poll(rw?rw->retained.window:NULL,now,out);
#endif
    es_text=NULL;return rc;
}
int rw_feed(void) {return decl_expr_guard_feed(rw?rw->retained.window:NULL,"x",1,10);}
int rw_prompt(int played) {
    return decl_expr_guard_prompt_done(rw?rw->retained.window:NULL,played,20,3,4);
}
int rw_take(uint64_t owner,uint64_t epoch) {
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    return rec_source_take(rw,owner,epoch,es_sink,NULL);
#else
    return decl_expr_guard_take(rw?rw->retained.window:NULL,owner,epoch,es_sink,NULL);
#endif
}
#ifdef REC_SOURCE_RUNNER
static int rw_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=rw_fds();
    const char *raw="# LX06-PHONE-APPS: demo\n"
        "# LX06-DEMO-CTL: 暂停 => pause\n"
        "# LX06-DEMO-CTL: (播放 OR 我要听){query} => play value={query}\nexit 2\n";
    const char *record="{\"fixture_rec\":\"{\\\"recognition\\\":{\\\"fixed_enabled\\\":false}}\"}";
    for(int i=0;i<60;i++) {
        uh_init();rw_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json",record,O_CREAT|O_TRUNC);
        assert(!rw_prepare(APPPERSIST,"demo","official"));
        struct lx06_listen_outcome out;
        assert(rw_poll("播放",10,&out)==0&&out.prompt_pending&&!es_active);
        assert(!rw_prompt(1));
        assert(rw_poll("我要听 A B，C！",21,&out)==1&&out.branch==1&&out.match.index==1);
        assert(!rw_take(3,4)&&rw_take(3,4)<0&&es_sinks==1&&es_matches==2);
        assert(es_params.branch==1&&!strcmp(es_params.params[0].value,"A B，C"));
        rw_release();assert(es_opens==es_closes&&!es_active&&rw_fds()==before);
        rw_reset();assert(!rw_prepare(APPPERSIST,"demo","local"));
        es_config(3,1,0,0);
        assert(rw_poll("我要听示例",10,&out)==1&&out.status==LX06_LISTEN_CANCELLED);
        assert(rw_take(3,4)<0&&!es_sinks&&!es_active);
        rw_release();assert(rw_fds()==before);
        rw_reset();
        es_write(LX06_SETTINGS_DIR "/demo.sh.json",
            "{\"fixture_rec\":\"{\\\"recognition\\\":{\\\"regex_enabled\\\":false}}\"}",O_TRUNC);
        assert(!rw_prepare(APPPERSIST,"demo","local"));
        assert(rw_poll("暂停",10,&out)==1&&out.match.index==0&&out.branch==-1);
        assert(!rw_take(3,4)&&!strcmp(es_params.op,"pause")&&es_matches==1);
        rw_release();assert(rw_fds()==before);
        rw_reset();
        es_write(LX06_SETTINGS_DIR "/demo.sh.json",
            "{\"fixture_rec\":\"{\\\"recognition\\\":{\\\"fixed_enabled\\\":false,"
            "\\\"regex_enabled\\\":false},\\\"model_understanding\\\":{\\\"enabled\\\":true}}\"}",O_TRUNC);
        assert(!rw_prepare(APPPERSIST,"demo","local"));
        assert(rw_poll("播放示例",10,&out)==1&&out.status==LX06_LISTEN_ASR_FAIL);
        assert(rw->status==REC_MODEL_PENDING&&!es_active&&!es_sinks&&!es_matches);
        rw_release();assert(rw_fds()==before);
    }
    rw_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
    es_write(LX06_SETTINGS_DIR "/demo.sh.json",record,O_TRUNC);
    assert(!rw_prepare(APPPERSIST,"demo","official"));int allocations=rw_allocations;rw_release();
    for(int i=1;i<=allocations;i++) {
        rw_reset();rw_fault(i);assert(rw_prepare(APPPERSIST,"demo","official")<0);
        assert(!es_active&&!es_opens);rw_release();assert(rw_fds()==before);
    }
    rw_reset();puts("recognition cycles=60 sink=60 revoke=60 fd_stable=1");
    puts("new source/record TU allocation failures refused before ASR");return 0;
}
#endif
