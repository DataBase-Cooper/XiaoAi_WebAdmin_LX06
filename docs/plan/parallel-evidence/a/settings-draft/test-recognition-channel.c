/* Synthetic owner/ASR/model; real retained source and original bound WINDOW. */
static int ce_fail_at,ce_allocations;
static void *ce_calloc(size_t n,size_t m) {return ++ce_allocations==ce_fail_at?NULL:calloc(n,m);}
#define calloc ce_calloc
#include "recognition-channel-source.inc"
#undef calloc
static struct rec_entry *ce;
static int ce_nested,ce_reenter,ce_cancel_ready,ce_extra_readers;
static struct wt1_dispatch ce_saved;
static int ce_owner(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    if(ce&&ce_reenter) {
        ce_reenter=0;struct lx06_listen_outcome out;
        ce_nested=rec_entry_poll(ce,10,&out);
    }
    return es_current(ctx,name,owner,epoch);
}
static int ce_ready(void *ctx,int scope,const struct rec_channel *ch) {
    if(ce&&ce_cancel_ready) {ce_cancel_ready=0;rec_entry_cancel(ce,0);}
    return rw_ready(ctx,scope,ch);
}
static void ce_close_asr(void *ctx) {
    if(ce) assert(ce->record&&ce->retained.source&&
        fcntl(ce->retained.source->lock,F_GETFD)>=0);
    es_asr_close(ctx);
}
static int ce_readers(void *ctx) {return es_readers(ctx)+ce_extra_readers;}
static int ce_capture(void *scope,void *ctx) {
    struct es_request *q=ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,ce_close_asr,es_asr_feed,
        es_asr_poll,ce_readers,es_speech};
    ce=rec_entry_open(scope,q->fd,q->path,q->app,"demo.sh",q->source,"唤醒",3,4,
        es_review,NULL,ce_owner,NULL,rw_resolve_prompt,ce_ready,NULL,"fixture_rec",&asr,0);
    return ce?0:-1;
}
int ce_prepare(const char *path,const char *app,const char *source) {
    if(ce||wm_active) return -1;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;
    if(fd<0) return -1;
    struct es_request q={fd,path,app,source};
    int rc=ctl_writer_run(ce_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
void ce_release(void) {rec_entry_close(ce);ce=NULL;}
void ce_reset(void) {
    ce_release();rw_reset();ce_fail_at=ce_allocations=ce_reenter=ce_cancel_ready=0;
    ce_nested=ce_extra_readers=0;memset(&ce_saved,0,sizeof(ce_saved));
}
int ce_poll(const char *text,uint64_t now,struct lx06_listen_outcome *out) {
    es_text=text;int rc=rec_entry_poll(ce,now,out);es_text=NULL;return rc;
}
int ce_feed(void) {return rec_entry_feed(ce,"x",1,10);}
int ce_prompt(int played,uint64_t owner,uint64_t epoch) {
    return rec_entry_prompt_done(ce,played,20,owner,epoch);
}
static int ce_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;es_sinks++;ce_saved=*d;
    if(ce_reenter==2) {
        ce_reenter=0;ce_nested=rec_entry_take(ce,3,4,ce_sink,NULL);
        rec_entry_cancel(ce,0);
    }
    return es_sink_rc;
}
int ce_take(uint64_t owner,uint64_t epoch) {return rec_entry_take(ce,owner,epoch,ce_sink,NULL);}
void ce_saved_copy(struct wt1_dispatch *d) {*d=ce_saved;}
void ce_option(int kind,int value) {
    if(kind==0) ce_reenter=value;
    else if(kind==1) ce_cancel_ready=value;
    else if(kind==2) {ce_fail_at=value;ce_allocations=0;}
    else if(kind==3) rec_entry_cancel(ce,10);
    else if(kind==4) ce_extra_readers=value;
}
int ce_stat(int n) {
    int v[]={ce?ce->status:-1,ce?ce->branch:-1,ce_nested,ce_allocations};
    return n<0||n>=4?-1:v[n];
}
#ifdef REC_CHANNEL_RUNNER
static int ce_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=ce_fds();
    const char *raw="# LX06-PHONE-APPS: demo\n# LX06-OFFICIALWAKEUP: on\n"
        "# LX06-LOCALWAKEUP: on\n# 小爱通道唤醒词: (官方 OR 官用){query}\n"
        "# LX06-LOCAL-CHANNEL: (本地 OR 本用){query}\nexit 2\n";
    for(int i=0;i<60;i++) {
        uh_init();ce_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
        assert(!ce_prepare(APPPERSIST,"demo",i%2?"local":"official"));
        struct lx06_listen_outcome out;
        assert(ce_poll(i%2?"本地":"官方",10,&out)==0&&out.prompt_pending&&!es_active);
        assert(!ce_prompt(1,3,4));
        assert(ce_poll(i%2?"本用 A B，C！":"官用 A B，C！",21,&out)==1);
        assert(out.status==LX06_LISTEN_HIT&&out.branch==1);
        assert(!ce_take(3,4)&&ce_take(3,4)<0&&es_sinks==1&&es_matches==2);
        assert(!strcmp(ce_saved.match.vars[0].value,"A B，C"));
        ce_release();assert(!es_active&&es_opens==es_closes&&ce_fds()==before);
        ce_reset();assert(!ce_prepare(APPPERSIST,"demo","local"));
        es_config(3,1,0,0);
        assert(ce_poll("本地示例",10,&out)==1&&out.status==LX06_LISTEN_CANCELLED);
        assert(ce_take(3,4)<0&&!es_sinks&&!es_active);ce_release();assert(ce_fds()==before);
        ce_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json",
            "{\"fixture_rec\":\"{\\\"channels\\\":{\\\"local\\\":{\\\"mode\\\":\\\"off\\\","
            "\\\"wake_dispatch\\\":\\\"listen\\\"},\\\"official\\\":{\\\"mode\\\":\\\"off\\\"}}}\"}",O_TRUNC);
        assert(!ce_prepare(APPPERSIST,"demo","local")&&!es_opens&&!es_active&&!es_matches);
        assert(!ce_take(3,4)&&ce_take(3,4)<0&&ce_saved.legacy&&es_sinks==1);
        assert(!strcmp(ce_saved.source,"local")&&!strcmp(ce_saved.text,"唤醒"));
        ce_release();assert(ce_fds()==before);
        ce_reset();assert(ce_prepare(APPPERSIST,"demo","official")<0);
        assert(!es_opens&&!es_active&&!es_sinks&&!es_matches);
        ce_release();assert(ce_fds()==before);
    }
    ce_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
    es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_TRUNC);
    assert(!ce_prepare(APPPERSIST,"demo","local"));int count=ce_allocations;ce_release();
    for(int i=1;i<=count;i++) {
        ce_reset();ce_option(2,i);assert(ce_prepare(APPPERSIST,"demo","local")<0);
        assert(!es_active&&!es_opens);ce_release();assert(ce_fds()==before);
    }
    ce_reset();assert(!ce_prepare(APPPERSIST,"demo","local"));ce_extra_readers=1;
    struct lx06_listen_outcome out;
    assert(ce_poll("本地示例",10,&out)==1&&out.status==LX06_LISTEN_CANCELLED);
    assert(ce_take(3,4)<0&&!es_sinks);ce_extra_readers=0;ce_release();assert(ce_fds()==before);
    ce_reset();puts("channel cycles=60 sink=60 revoke=60 fd_stable=1");
    puts("derived direct=60 official off refusal=60 no_ASR=1 no_matcher=1");
    puts("new entry allocation failures refused before ASR");return 0;
}
#endif
