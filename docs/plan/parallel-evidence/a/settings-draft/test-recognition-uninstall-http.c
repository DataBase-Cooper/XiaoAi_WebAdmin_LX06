/* Synthetic model/external owners; actual extracted route/auth/JSON/receive. */
static struct web_uninstall_http_observation rh_observation;
static int rh_mode,rh_sink_calls,rh_sink_errors,rh_nested,rh_changed;
static int rh_ready(void *ctx,int scope,const struct rec_channel *channel) {
    if(rh_mode==3&&uc_review_count&&uc_current)
        ctl_http_slot_cancel(&web_conn_owner_for(uc_current)->slot);
    return rr_ready(ctx,scope,channel);
}
static const struct rec_uninstall_options rh_options={"fixture_rec",rr_resolve,rh_ready,NULL};
static int rh_seed(void) {
    if(u_seed()) return -1;
    return u_write(APPPERSIST "/peer.sh",
        "# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n"
        "# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n",0755);
}
static void rh_result(int fd,int rc,void *ctx) {
    (void)rc;(void)ctx;rh_sink_calls++;
    struct web_conn_owner *o=web_conn_owner_for(uc_current);
    if(!o||!o->borrowed||!web_conn_dispatching||rec_uninstall_options!=&rh_options||
       rec_uninstall_active||uninstall_active||fd!=uc_current->fd||fcntl(fd,F_GETFD)<0||
       !uc_current->buf||ro_memory(1)||ro_memory(2)) rh_sink_errors++;
    struct ctl_http_request nested={0};int a=777,b=888;
    struct web_uninstall_http_observation obs={.owner_called=777};
    int result=rec_conn_uninstall_body_run_observed(uc_current,&nested,&uc_deadline,uc_clock,NULL,
        NULL,NULL,"{\"name\":\"uninstall.sh\"}",u_review,NULL,&a,&b,NULL,NULL,&obs,&rh_options);
    if(result!=CTL_REQUEST_CONTROL||nested.state||a!=777||b!=888||obs.owner_called!=777||
       o->borrowed_request!=uc_running||!o->borrowed) rh_sink_errors++;
    rh_nested++;
}
static int rh_review(void *s,int op,const char *n,const unsigned char *data,size_t size,void *ctx) {
    int rc=uc_review(s,op,n,data,size,ctx);
    if(rh_mode==1) rr_config(0,0,0);
    if(rh_mode==2&&!rh_changed) {
        rh_changed=1;
        if(u_write(LX06_SETTINGS_DIR "/peer.sh.json","{\"opaque\":\"changed\"}",0600)) abort();
    }
    return rc;
}
static int rh_http_run(conn_t *c,struct ctl_http_request *r,const struct timespec *deadline,
        ctl_request_clock clock,void *clock_ctx,ctl_request_dependency dep,void *dep_ctx,
        const char *body,web_writer_review review,void *review_ctx,int *removed,int *sync) {
    return rec_conn_uninstall_body_run_observed(c,r,deadline,clock,clock_ctx,dep,dep_ctx,body,
        review,review_ctx,removed,sync,rh_result,NULL,&rh_observation,&rh_options);
}
#define web_conn_uninstall_body_run rh_http_run
#define uc_review rh_review
#define u_seed rh_seed
#define main rh_original_matrix
#include "test-web-uninstall-http.c"
#undef main
#undef u_seed
#undef uc_review
#undef web_conn_uninstall_body_run
void rh_init(void) {
    http_init();rr_config(1,0,0);ro_fault(0);wo_fault(0);ru_unlink_fault(0);
    rh_mode=rh_sink_calls=rh_sink_errors=rh_nested=rh_changed=0;
    memset(&rh_observation,0,sizeof(rh_observation));
}
void rh_config(int mode) {rh_mode=mode;}
int rh_value(int key) {
    int values[]={rh_sink_calls,rh_sink_errors,rh_nested,rh_observation.owner_called,
        rh_observation.handler_returned,rh_observation.settings_removed,
        rh_observation.settings_sync_failed,rh_observation.marker_release_refused,ru_live()};
    return key<0||key>=9?-999:values[key];
}
int rh_invalid(void) {
    int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
    struct ctl_http_request old={0},next={0};
    assert(!ctl_http_request_begin(&old,&web_conn_owners[0].slot,sv[0],&uc_deadline,uc_clock,NULL,NULL,NULL));
    struct web_uninstall_http_observation obs={.owner_called=777};int a=777,b=888;
    const struct rec_uninstall_options bad[]={ {0}, {CTL_RECORD_KEY,rr_resolve,rr_ready,NULL},
        {"bad field",rr_resolve,rr_ready,NULL}, {"fixture_rec",NULL,rr_ready,NULL},
        {"fixture_rec",rr_resolve,NULL,NULL} };
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);i++) {
        assert(rec_conn_uninstall_body_run_observed(&conns[0],&next,&uc_deadline,uc_clock,NULL,NULL,NULL,
            "{}",u_review,NULL,&a,&b,NULL,NULL,&obs,&bad[i])==CTL_REQUEST_CONTROL);
        assert(!next.state&&web_conn_owners[0].slot.active==&old&&a==777&&b==888&&obs.owner_called==777&&!ru_live());
    }
    ctl_http_request_finish(&old);conn_close(&conns[0]);close(sv[1]);return 0;
}
#ifndef WEB_UNINSTALL_HTTP_NO_MAIN
int main(void) {
    rr_config(1,0,0);ro_fault(0);wo_fault(0);
    int rc=rh_original_matrix();if(rc) return rc;
    int before=u_fdcount(),cases=0;const char *body="{\"name\":\"uninstall.sh\"}";
    for(int round=0;round<10;round++) {
        rh_init();assert(!http_cycle("/api/apps/uninstall","webd=offline-session-a",body,200,1,1,0,0,0));
        int allocations=ro_memory(0);assert(allocations>12);
        assert(rh_sink_calls==1&&rh_nested==1&&!rh_sink_errors&&!ru_live());cases++;
        for(int at=1;at<=allocations;at++) {
            rh_init();ro_fault(at);
            assert(!http_cycle("/api/apps/uninstall","webd=offline-session-a",body,503,1,1,0,0,0));
            assert(!ro_memory(1)&&!ro_memory(2)&&!ru_live()&&!rh_sink_errors&&u_fdcount()==before);cases++;
        }
        rh_init();assert(!rh_invalid());assert(u_fdcount()==before);cases++;
    }
    rh_init();printf("recognition HTTP rounds=10 cases=%d fd_stable=1 wiped=1\n",cases);return 0;
}
#endif
