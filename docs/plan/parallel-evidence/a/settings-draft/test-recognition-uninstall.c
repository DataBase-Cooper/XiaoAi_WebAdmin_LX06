/* All paths and external owners are private synthetic host fixtures. */
static int ru_cancel_ready;
void ru_model_cancel(int on) {ru_cancel_ready=on;}
static int ru_ready(void *ctx,int scope,const struct rec_channel *channel) {
    if(ru_cancel_ready) uninst_cancel();
    return rr_ready(ctx,scope,channel);
}
int ru_run(const char *name,web_writer_review review,int *removed,int *sync) {
    const struct rec_uninstall_options options={"fixture_rec",rr_resolve,ru_ready,NULL};
    return rec_uninstall_request_run_body_fd(&u_request,-1,name,name,review,NULL,removed,sync,&options);
}
int ru_live(void) {return rec_uninstall_active!=NULL||rec_uninstall_options!=NULL;}
static int ru_unlink_error;
void ru_unlink_fault(int error) {ru_unlink_error=error;}
int __real_unlinkat(int,const char *,int);
int __wrap_unlinkat(int dir,const char *name,int flags) {
    if(ru_unlink_error&&!strcmp(name,"uninstall.sh.json")) {errno=ru_unlink_error;return -1;}
    return __real_unlinkat(dir,name,flags);
}
int ru_trace(int index) {
    struct uninstall_report_summary s=uninstall_report_describe(&uninstall_report_last);
    int values[]={s.complete,s.changed,s.sync_uncertain,s.needs_reread,
        uninstall_report_last.steps[DR_SETTINGS].removed,uninstall_report_last.steps[DR_META].published};
    return index<0||index>5?-1:values[index];
}
static int ru_review_calls;
static int ru_review(void *scope,int op,const char *name,const unsigned char *data,size_t size,void *ctx) {
    ru_review_calls++;return u_review(scope,op,name,data,size,ctx);
}
#ifdef REC_UNINSTALL_RUNNER
static int ru_case(int stage,int fault,int failure,int *syncs) {
    assert(!u_seed());
    assert(!u_write(APPPERSIST "/peer.sh",
        "# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n"
        "# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n",0755));
    int sock[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sock));
    uninst_config(0,0,1,0,0,fault);rr_config(1,0,0);ro_fault(failure);ru_review_calls=0;
    u_event=u_cancel_event;u_cancel_stage=stage;
    assert(!uninst_begin(sock[0]));int removed=777,sync=888;
    int rc=ru_run("uninstall.sh",ru_review,&removed,&sync);
    u_event=NULL;close(sock[0]);close(sock[1]);
    assert(!ru_live()&&!uninst_active()&&!u_lock_errors&&!ro_memory(1)&&!ro_memory(2));
    assert(rc==0||rc==-1);assert(access(WEB_META_DIR "/.deploy.lock",F_OK));
    if(!stage&&!fault&&!failure) assert(!rc&&removed==1&&!sync&&u_status==200&&ru_review_calls==6);
    if(failure) assert(u_status!=200);
    *syncs=u_syncs;return ro_memory(0);
}
int main(void) {
    assert(!mkdir(APPDIR,0700));assert(!mkdir(APPPERSIST,0755));assert(!mkdir(WEB_META_DIR,0755));
    assert(!mkdir(APPLOGDIR,0755));assert(!mkdir(LOGDIR,0755));assert(!mkdir(BKDIR,0700));
    int fds=u_fdcount(),cases=0;size_t peak=0;
    for(int cycle=0;cycle<20;cycle++) {
        int syncs=0,ignored=0,allocations=ru_case(0,0,0,&syncs);cases++;
        if((size_t)ro_memory(3)>peak) peak=(size_t)ro_memory(3);
        for(int at=1;at<=allocations;at++) {ru_case(0,0,at,&ignored);assert(u_fdcount()==fds);cases++;}
        for(int stage=1;stage<=12;stage++) {ru_case(stage,0,0,&ignored);assert(u_fdcount()==fds);cases++;}
        for(int at=1;at<=syncs;at++) {
            ru_case(1000+at,0,0,&ignored);assert(u_fdcount()==fds);cases++;
            ru_case(0,at,0,&ignored);assert(u_fdcount()==fds);cases++;
        }
        assert(!rec_test_calls()&&u_fdcount()==fds);
    }
    printf("20 retained recognition uninstall cycles; %d boundary cases; observed allocations wiped; no matcher; FD stable; tracked_peak_bytes=%zu\n",cases,peak);
    return 0;
}
#endif
