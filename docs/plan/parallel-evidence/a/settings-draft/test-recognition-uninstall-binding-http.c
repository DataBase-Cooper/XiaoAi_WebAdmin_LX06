/* Original receive/route/auth/JSON/handler/writers, private TMP.
 * Response capture, keeper, model and permissions are explicit host stubs. */
static char ubh_locks[4096];
static struct rec_uninstall_binding_receipt ubh_receipt;
static struct web_uninstall_http_observation ubh_observation;
static int ubh_sinks,ubh_errors,ubh_revoke_at,ubh_in_sink;
static uninstall_test_event ubh_extra;
static const struct rec_uninstall_options ubh_options={"fixture_rec",rr_resolve,rr_ready,NULL};
static void ubh_event(int stage) {
    /* Original review #1 and binding wrapper used the same fixture stage.
     * Keep distinct injection points; no product event numbers are added. */
    if(rec_uninstall_binding_active&&rec_uninstall_binding_active->committing&&stage>=2000&&stage<3000)
        stage+=2000;
    if(ubh_extra) ubh_extra(stage);
    if(stage==5000&&stage==uc_at&&uc_action>=1&&uc_action<=4) {
        /* The original owner has FINISHED its request before the result sink.
         * Retire the original connection without expecting that completed
         * request to acquire a new cancellation reason (uc_inject assumes a
         * running request at its older managed-step injection points). */
        conn_t *c=uc_current;int fd=c->fd;char *buffer=c->buf;uc_seen++;
        if(uc_action==1) conn_close(c);
        if(uc_action==2) conn_reset(c);
        if(uc_action==3) conn_expire_idle(c->last_act+CONN_IDLE_TIMEOUT+1);
        if(uc_action==4) {conn_reset(c);conn_close(c);conn_reset(c);}
        if(c->fd!=fd||c->buf!=buffer||fcntl(fd,F_GETFD)<0||!web_conn_owner_for(c)->borrowed)
            ubh_errors++;
        return;
    }
    uc_inject(stage);
}
static void ubh_result(int fd,int rc,void *ctx) {
    (void)ctx;ubh_sinks++;ubh_in_sink=1;
    struct web_conn_owner *o=web_conn_owner_for(uc_current);
    if(!o||!o->borrowed||!web_conn_dispatching||o->borrowed_request!=uc_running||
       fd!=uc_current->fd||fcntl(fd,F_GETFD)<0||!uc_current->buf||
       rec_uninstall_active||uninstall_active||!rec_uninstall_binding_active||
       rec_uninstall_options!=&ubh_options||ro_memory(1)||ro_memory(2)||
       !ubh_observation.owner_called) ubh_errors++;
    if(rc!=CTL_REQUEST_CONTROL&&rc!=CTL_REQUEST_USED&&
       memcmp(&ubh_receipt,&rec_uninstall_binding_active->receipt,sizeof(ubh_receipt))) ubh_errors++;
    struct ctl_http_request nested={0};int a=777,b=888;
    struct rec_uninstall_binding_receipt receipt={777,777,777,777,777,777,777};
    struct web_uninstall_http_observation observation={.owner_called=777};
    int nested_rc=rec_conn_uninstall_binding_body_run_observed(uc_current,&nested,&uc_deadline,
        uc_clock,NULL,NULL,NULL,"{\"name\":\"uninstall.sh\"}",u_review,NULL,&a,&b,
        ubh_result,NULL,&observation,&ubh_options,ub_wake,ubh_locks,&receipt);
    if(nested_rc!=CTL_REQUEST_CONTROL||nested.state||a!=777||b!=888||receipt.snapshots!=777||
       observation.owner_called!=777||!o->borrowed||o->borrowed_request!=uc_running) ubh_errors++;
    ubh_event(5000); /* original close/reset/expiry while sink still borrows */
    if(!o->borrowed||!uc_current->buf||fcntl(fd,F_GETFD)<0) ubh_errors++;
    ubh_in_sink=0;
}
static int ubh_review(void *scope,int op,const char *name,const unsigned char *data,size_t size,void *ctx) {
    int rc=uc_review(scope,op,name,data,size,ctx);
    if(uc_review_count==ubh_revoke_at&&u_write(SESSFILE,"offline-session-b\n",0600)) abort();
    return rc;
}
static int ubh_http_run(conn_t *c,struct ctl_http_request *r,const struct timespec *deadline,
        ctl_request_clock clock,void *clock_ctx,ctl_request_dependency dependency,void *dependency_ctx,
        const char *body,web_writer_review review,void *review_ctx,int *removed,int *sync) {
    return rec_conn_uninstall_binding_body_run_observed(c,r,deadline,clock,clock_ctx,
        dependency,dependency_ctx,body,review,review_ctx,removed,sync,ubh_result,NULL,
        &ubh_observation,&ubh_options,ub_wake,ubh_locks,&ubh_receipt);
}
#define web_conn_uninstall_body_run ubh_http_run
#define uc_review ubh_review
#define WEB_UNINSTALL_HTTP_NO_MAIN
#include "test-web-uninstall-http.c"
#undef WEB_UNINSTALL_HTTP_NO_MAIN
#undef uc_review
#undef web_conn_uninstall_body_run
void ubh_init(const char *wake,const char *locks,int mode) {
    http_init();rr_config(1,0,0);ro_fault(0);wo_fault(0);ru_unlink_fault(0);
    ub_config(wake,mode);assert(strlen(locks)<sizeof(ubh_locks));strcpy(ubh_locks,locks);
    ubh_receipt=(struct rec_uninstall_binding_receipt){77,77,77,77,77,77,77};
    memset(&ubh_observation,0,sizeof(ubh_observation));
    ubh_sinks=ubh_errors=ubh_revoke_at=ubh_in_sink=0;ubh_extra=NULL;u_event=ubh_event;
}
void ubh_revoke(int at) {ubh_revoke_at=at;}
void ubh_events(uninstall_test_event event) {ubh_extra=event;}
int ubh_value(int key) {
    int v[]={ubh_receipt.snapshots,ubh_receipt.required,ubh_receipt.attempted,ubh_receipt.renamed,
        ubh_receipt.binding_result,ubh_receipt.sync_result,ubh_receipt.release_failed,
        ubh_sinks,ubh_errors,ubh_observation.owner_called,ubh_observation.handler_returned,
        ubh_observation.settings_removed,ubh_observation.settings_sync_failed,
        ubh_observation.marker_release_refused,rec_uninstall_binding_active!=NULL,ubh_in_sink};
    return key<0||key>=16?-999:v[key];
}
int ubh_invalid(void) {
    int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
    const char head[]="POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\n\r\n";
    conns[0].buf=strdup(head);assert(conns[0].buf);conns[0].buflen=sizeof(head);
    struct ctl_http_request old={0},next={0};int a=777,b=888;
    assert(!ctl_http_request_begin(&old,&web_conn_owners[0].slot,sv[0],&uc_deadline,uc_clock,NULL,NULL,NULL));
    struct rec_uninstall_binding_receipt receipt={777,777,777,777,777,777,777};
    struct web_uninstall_http_observation observation={.owner_called=777};
    for(int bad=0;bad<9;bad++) {
        web_conn_dispatching=bad==6;
        assert(rec_conn_uninstall_binding_body_run_observed(&conns[0],bad==8?NULL:&next,
            &uc_deadline,uc_clock,NULL,NULL,NULL,"{\"name\":\"uninstall.sh\"}",u_review,NULL,
            &a,bad==7?&a:&b,bad==4?NULL:ubh_result,NULL,bad==3?NULL:&observation,
            bad==5?NULL:&ubh_options,bad==0?NULL:ub_wake,bad==1?NULL:ubh_locks,
            bad==2?NULL:&receipt)==CTL_REQUEST_CONTROL);
        /* bad #6 simulates another synchronous connection consumer. */
        assert(!next.state&&a==777&&b==888&&receipt.snapshots==777&&observation.owner_called==777&&
            web_conn_owners[0].slot.active==&old&&!rec_uninstall_binding_active);
    }
    web_conn_dispatching=0;
    ctl_http_request_finish(&old);conn_close(&conns[0]);close(sv[1]);return 0;
}
#ifdef UNINSTALL_BINDING_HTTP_RUNNER
static void ubh_cycle(const char *wake,const char *locks,const char *binding,int mode,int at,int action) {
    ubh_init(wake,locks,mode);assert(!u_seed());assert(!u_write(binding,"uninstall.sh\n",0600));
    assert(!u_write(SESSFILE,"offline-session-a\noffline-session-b\n",0600));
    int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
    const char wire[]="POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\n"
        "Content-Length: 23\r\n\r\n{\"name\":\"uninstall.sh\"}";
    assert(write(sv[1],wire,sizeof(wire)-1)==sizeof(wire)-1);uc_config(at,action,0);uc_receive(0);
    assert(ubh_sinks==1&&!ubh_errors&&!uc_errors&&!u_lock_errors&&!rec_test_calls());
    assert(!web_conn_dispatching&&!rec_uninstall_binding_active&&!rec_uninstall_options&&!ru_live());
    assert(!ro_memory(1)&&!ro_memory(2)&&conns[0].fd==-1&&!conns[0].buf);
    assert(ubh_observation.handler_returned&&ubh_observation.settings_removed&&!ubh_observation.settings_sync_failed);
    if(!at) assert(u_status==(mode?503:200));
    if(at==4001) assert(u_status==503&&ubh_receipt.renamed&&ubh_receipt.sync_result==0);
    if(at==5000) assert(u_status==200&&ubh_receipt.renamed&&ubh_receipt.sync_result==0);
    if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    close(sv[1]);
}
int main(void) {
    uc_first_init();char wake[4096],locks[4096],binding[4200],lock[4200];
    snprintf(wake,sizeof(wake),"%s/http-wake",BKDIR);snprintf(locks,sizeof(locks),"%s/http-locks",BKDIR);
    assert(!mkdir(wake,0700));assert(!mkdir(locks,0700));
    snprintf(binding,sizeof(binding),"%s/official_bind",wake);snprintf(lock,sizeof(lock),"%s/lx06-ww-mutate.lock",locks);
    assert(!u_write(lock,"",0600));int before=u_fdcount(),cases=0;
    for(int round=0;round<20;round++) {
        for(int mode=0;mode<4;mode++) {ubh_cycle(wake,locks,binding,mode,0,0);cases++;assert(u_fdcount()==before);}
        ubh_cycle(wake,locks,binding,0,4001,10);cases++;assert(u_fdcount()==before);
        for(int action=1;action<=4;action++) {ubh_cycle(wake,locks,binding,0,5000,action);cases++;assert(u_fdcount()==before);}
    }
    http_init();printf("20 binding HTTP cycles; %d commit/failure/retirement cases; FD stable; no matcher\n",cases);
    return 0;
}
#endif
