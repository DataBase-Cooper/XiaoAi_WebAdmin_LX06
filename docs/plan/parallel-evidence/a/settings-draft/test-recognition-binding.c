/* Actual extracted native/poll bodies; synthetic ASR/session/permission owner. */
static int rbc_fail,rbc_allocations;
static void *rbc_calloc(size_t n,size_t size) {
    return ++rbc_allocations==rbc_fail?NULL:calloc(n,size);
}
#define calloc rbc_calloc
#include "recognition-binding.inc"
#undef calloc
static struct rec_binding *rbc;
static int rbc_busy,rbc_state,rbc_nested,rbc_reenter,rbc_cancel,rbc_starts,rbc_pause,rbc_model;
static struct wt1_dispatch rbc_saved;
static int rbc_run(int kind,unsigned event);
static int rbc_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    if(rbc_pause) {rbc_pause=0;wm_allowed=0;}
    if(rbc&&rbc_reenter) {rbc_reenter=0;rbc_nested=rbc_run(2,1);}
    if(rbc&&rbc_cancel) {rbc_cancel=0;rec_binding_cancel(rbc,10);}
    return es_current(ctx,name,owner,epoch);
}
static int cr_recognition_bind_decide_at(const char *path,const char *apps,char *id,size_t cap) {
    assert(!strcmp(path,LX06_OFFICIAL_BIND_PATH)&&!strcmp(apps,APPPERSIST));
    rbc_state=rec_binding_decide(rbc,id,cap,0);return rbc_state;
}
static int cr_recognition_handoff(const char *id) {
    rbc_starts++;
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,
                              es_asr_poll,es_readers,es_speech};
    return rec_binding_start(rbc,id,&asr,0);
}
static int rbc_capture(void *scope,void *ctx) {
    struct cr_request *q=ctx;
    int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(fd<0) return 0; /* native keeps its stock path on unavailable source */
    rbc=rec_binding_capture(scope,fd,APPPERSIST,WWBASE,WM_LOCK_DIRECTORY,3,4,
        es_review,NULL,rbc_current,NULL,rw_resolve_prompt,rw_ready,NULL,"fixture_rec",0);
    close(fd);
    if(!rbc) return 0;
    if(rbc_model) {
        assert(rbc->state==LX06_BIND_ARMED&&rbc->entry&&rw_available==1);
        rbc_model=0;rw_available=0;
    }
    int rc=cr_dispatch(rbc->wake->mutation,q);
    wm_active=NULL;
    if(q->kind==2||!rbc->entry||!rbc->entry->started) {
        rec_binding_close(rbc);rbc=NULL;
    }
    return rc;
}
static int rbc_run(int kind,unsigned event) {
    if(rbc_busy||rbc||wm_active||wm_held) return -1;
    rbc_busy=1;rbc_state=-1;
    struct cr_request q={kind,event};int result=-1;
    int rc=ctl_writer_run(rbc_capture,&q,NULL,NULL,&result);
    rbc_busy=0;return rc?rc:result;
}
int rb_run(int kind,unsigned event) {return rbc_run(kind,event);}
void rb_release(void) {rec_binding_close(rbc);rbc=NULL;}
void rb_reset(void) {
    rb_release();ce_reset();rbc_state=-1;rbc_nested=rbc_reenter=rbc_cancel=rbc_starts=0;
    rbc_fail=rbc_allocations=rbc_pause=rbc_model=0;
    memset(&rbc_saved,0,sizeof(rbc_saved));
}
int rb_poll(const char *text,struct lx06_listen_outcome *out) {
    if(!rbc||rbc_busy) return CFG_INVALID;
    rbc_busy=1;es_text=text;int rc=rec_entry_poll(rbc->entry,10,out);es_text=NULL;
    rbc_busy=0;return rc;
}
static int rbc_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;es_sinks++;rbc_saved=*d;return es_sink_rc;
}
int rb_take(uint64_t owner,uint64_t epoch) {
    if(!rbc||rbc_busy) return CFG_INVALID;
    rbc_busy=1;int rc=rec_entry_take(rbc->entry,owner,epoch,rbc_sink,NULL);
    rbc_busy=0;return rc;
}
void rb_saved(struct wt1_dispatch *out) {*out=rbc_saved;}
void rb_option(int key,int value) {
    if(key==0) rbc_reenter=value;
    if(key==1) rbc_cancel=value;
    if(key==2&&rbc) rec_binding_cancel(rbc,0);
    if(key==3) {rbc_fail=value;rbc_allocations=0;}
    if(key==4) rbc_pause=value;
    if(key==5) rbc_model=value;
}
int rb_stat(int key) {
    int v[]={rbc_state,rbc_starts,rbc_nested,rbc!=NULL,rbc_allocations};
    return key>=0&&key<5?v[key]:-1;
}
#ifdef REC_BINDING_RUNNER
static int rbc_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=rbc_fds();
    const char *script="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n"
        "# 小爱通道唤醒词: 官方{query}\n# LX06-LOCAL-CHANNEL: 本地{query}\nexit 2\n";
    for(int i=0;i<20;i++) {
        uh_init();rb_reset();wm_config(0,1,0,0);cr_config(0,0,0);
        es_write(APPPERSIST "/demo.sh",script,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
        assert(rb_run(2,1)==1&&!es_opens&&!es_sinks&&!es_matches);
        assert(rb_run(1,1)==0&&es_opens==1&&es_active&&rbc_starts==1);
        struct lx06_listen_outcome out;
        assert(rb_poll("官方 A B，C！",&out)==1&&out.status==LX06_LISTEN_HIT&&!es_active);
        assert(rb_take(3,4)==0&&rb_take(3,4)<0&&es_sinks==1);
        assert(!strcmp(rbc_saved.source,"official")&&!strcmp(rbc_saved.match.vars[0].value,"A B，C"));
        rb_release();assert(rbc_fds()==before);
        rb_reset();es_write(LX06_SETTINGS_DIR "/demo.sh.json",
            "{\"fixture_rec\":\"{\\\"channels\\\":{\\\"official\\\":{\\\"mode\\\":\\\"off\\\"}}}\"}",O_TRUNC);
        cr_config(1,1,0);assert(rb_run(2,1)==0&&!es_opens&&!es_sinks&&!es_matches);
        assert(!cr_value(2)&&!cr_value(3)&&cr_value(5)==1&&rbc_fds()==before);
        rb_reset();wm_allowed=1;cr_config(1,1,0);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json",
            "{\"fixture_rec\":\"{\\\"model_understanding\\\":{\\\"enabled\\\":true},"
            "\\\"channels\\\":{\\\"local\\\":{\\\"mode\\\":\\\"off\\\"},"
            "\\\"official\\\":{\\\"mode\\\":\\\"model\\\",\\\"connection_id\\\":\\\"example\\\"}}}\"}",O_TRUNC);
        rb_option(5,1);assert(rb_run(2,1)==0&&!es_opens&&!es_sinks&&!es_matches);
        assert(!cr_value(2)&&!cr_value(3)&&cr_value(5)==1&&rbc_fds()==before);
        rb_reset();es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_TRUNC);
        wm_allowed=1;rb_option(4,1);cr_config(1,1,0);
        assert(rb_run(2,1)==0&&!es_opens&&!es_sinks&&!es_matches);
        assert(!cr_value(2)&&!cr_value(3)&&cr_value(5)==1&&rbc_fds()==before);
    }
    rb_reset();puts("binding rounds=20 native=80 poll=20 sink=20 off_stock=20 pause_owner=20 fd_stable=1");
    puts("model readiness revoked after capture=20 no_native_effects=1");return 0;
}
#endif
