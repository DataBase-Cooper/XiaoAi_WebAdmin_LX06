/* Synthetic serialized host issues epochs; real retained source/WINDOW/matcher.
 * This harness deliberately replaces its current slot, never calls freed memory.
 * No production owner, callback registration or new epoch allocator is supplied. */
static struct rec_entry *re;
static uint64_t re_epoch;
static int re_feeds,re_polls,re_checks,re_peak,re_nested,re_reenter;
static struct wt1_dispatch re_saved;
static int re_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    (void)ctx;re_checks++;es_change(7);
    if(re&&re_reenter) {
        re_reenter=0;struct lx06_listen_outcome out;
        re_nested=rec_entry_poll_for(re,owner,epoch,10,&out);
    }
    return !es_valid||strcmp(name,"demo.sh")||owner!=3||epoch!=re_epoch;
}
static int re_open_asr(void *ctx) {
    assert(!es_active);int rc=es_asr_open(ctx);
    if(es_active>re_peak) re_peak=es_active;
    return rc;
}
static int re_feed_asr(void *ctx,const void *pcm,size_t bytes,uint64_t now) {
    re_feeds++;return es_asr_feed(ctx,pcm,bytes,now);
}
static int re_poll_asr(void *ctx,char *out,size_t cap,uint64_t now) {
    re_polls++;return es_asr_poll(ctx,out,cap,now);
}
struct re_request {int fd;const char *path,*source;};
static int re_capture(void *scope,void *ctx) {
    struct re_request *q=ctx;
    struct lx06_listen_asr asr={NULL,re_open_asr,es_asr_close,re_feed_asr,
        re_poll_asr,es_readers,es_speech};
    re=rec_entry_open_script(scope,q->fd,q->path,"demo.sh",q->source,"唤醒",3,re_epoch,
        es_review,NULL,re_current,NULL,rw_resolve_prompt,rw_ready,NULL,"fixture_rec",&asr,0);
    return re?0:-1;
}
void re_release(void) {rec_entry_cancel(re,0);rec_entry_close(re);re=NULL;}
void re_reset(void) {
    re_release();ce_reset();re_epoch=0;
    re_feeds=re_polls=re_checks=re_peak=re_nested=re_reenter=0;
    memset(&re_saved,0,sizeof(re_saved));
}
/* Explicit owner action in the harness, NOT an inferred wake or retry. Invalid
 * identity requests preserve the live entry; an accepted replacement retires
 * the predecessor before reacquiring the existing settings writer scope. */
int re_prepare(const char *path,const char *source,uint64_t epoch) {
    if(!epoch||epoch==re_epoch||wm_active||(re&&re->busy)) return -1;
    re_release();re_epoch=epoch;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;
    if(fd<0) return -1;
    struct re_request q={fd,path,source};
    int rc=ctl_writer_run(re_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
int re_feed(uint64_t owner,uint64_t epoch,uint64_t now) {
    return rec_entry_feed_for(re,owner,epoch,"x",1,now);
}
int re_poll(uint64_t owner,uint64_t epoch,const char *text,uint64_t now,
             struct lx06_listen_outcome *out) {
    es_text=text;int rc=rec_entry_poll_for(re,owner,epoch,now,out);es_text=NULL;return rc;
}
int re_poll_legacy(const char *text,struct lx06_listen_outcome *out) {
    es_text=text;int rc=rec_entry_poll(re,10,out);es_text=NULL;return rc;
}
int re_cancel(uint64_t owner,uint64_t epoch) {return rec_entry_cancel_for(re,owner,epoch,10);}
int re_prompt(uint64_t owner,uint64_t epoch) {return rec_entry_prompt_done(re,1,20,owner,epoch);}
static int re_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;es_sinks++;re_saved=*d;return es_sink_rc;
}
int re_take(uint64_t owner,uint64_t epoch) {return rec_entry_take(re,owner,epoch,re_sink,NULL);}
void re_saved_copy(struct wt1_dispatch *out) {*out=re_saved;}
void re_option(int key) {
    if(key==1) re_reenter=1;
    if(key==2) re_epoch++; /* external owner revocation, not a new window */
}
int re_stat(int key) {
    int v[]={re_feeds,re_polls,re_checks,re_peak,re_nested,re!=NULL};
    return key>=0&&key<6?v[key]:-1;
}
#ifdef REC_EPOCH_RUNNER
static int re_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=re_fds();
    const char *script="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n"
        "# 小爱通道唤醒词: 官方{query}\n# LX06-LOCAL-CHANNEL: 本地{query}\nexit 2\n";
    for(int round=0;round<20;round++) {
        uh_init();re_reset();es_write(APPPERSIST "/demo.sh",script,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
        assert(!re_prepare(APPPERSIST,"official",4)&&es_active==1);
        assert(!re_prepare(APPPERSIST,"official",5)&&es_active==1&&es_closes==1);
        struct lx06_listen_outcome out;memset(&out,0x5a,sizeof(out));
        struct lx06_listen_outcome sentinel=out;int checks=re_checks;
        assert(re_feed(3,4,UINT64_MAX)<0);
        assert(re_poll(3,4,"官方旧内容",UINT64_MAX,&out)<0&&!memcmp(&out,&sentinel,sizeof(out)));
        assert(re_cancel(3,4)<0&&re_prompt(3,4)<0&&re_take(3,4)<0);
        assert(!re_feeds&&!re_polls&&re_checks==checks&&es_active==1&&!es_sinks);
        assert(re_poll(3,5,"官方新内容",10,&out)==1&&out.status==LX06_LISTEN_HIT);
        assert(!re_take(3,5)&&re_take(3,5)<0&&es_sinks==1&&es_matches==1);
        assert(re_saved.epoch==5&&!strcmp(re_saved.match.vars[0].value,"新内容"));
        re_release();assert(!es_active&&es_opens==es_closes&&re_peak==1&&re_fds()==before);
    }
    re_reset();puts("epoch rounds=20 replaced=20 stale_callbacks=100 successor_sink=20 fd_stable=1 peak_reader=1");
    return 0;
}
#endif
