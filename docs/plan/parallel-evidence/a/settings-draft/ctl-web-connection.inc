/* T21/T24 HOST FIXTURE ONLY, after original connections and web-request.
 * Fixed sidecars for original conns[]. No per-connection fd/heap/thread.
 * Synchronous owner only; never dispatch the event loop recursively. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "web connection adapter is fixture-only"
#endif
struct web_conn_owner {
    struct ctl_http_slot slot;
    struct ctl_http_request *borrowed_request;
    int borrowed,pending; /* 0 none, 1 reset, 2 close (dominates reset) */
    int upload_postrun_used; /* at most one optional continuation per borrow */
};
static struct web_conn_owner web_conn_owners[MAXCONN];
static int web_conn_dispatching,web_conn_looping;
static struct web_conn_owner *web_conn_owner_for(conn_t *c) {
    for(size_t i=0;i<MAXCONN;i++) if(c==&conns[i]) return &web_conn_owners[i];
    return NULL;
}
/* Both hooks cancel BEFORE any original close/free/reset. During the actual
 * synchronous writer, retain its borrowed HTTP body/name/socket until cleanup.
 * This is deferred resource retirement, NOT a new async request/keepalive path.
 * Original reset deliberately does not close c->fd; preserve that behavior. */
static int web_conn_retire(conn_t *c,int closing) {
    struct web_conn_owner *o=web_conn_owner_for(c);
    if(!o) return 0;
    ctl_http_slot_cancel(&o->slot);
    if(!o->borrowed) return 0;
    int pending=closing?2:1;
    if(pending>o->pending) o->pending=pending;
    return 1;
}
/* One borrowing boundary for every isolated synchronous connection consumer.
 * Validate operation-specific arguments before entering. Once entered, leave
 * always finishes our request, even when a consumer refuses before start. */
static int web_conn_borrow_begin(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx) {
    struct web_conn_owner *o=web_conn_owner_for(c);
    if(!o||o->borrowed||web_conn_dispatching) return CTL_REQUEST_CONTROL;
    int rc=ctl_http_request_begin(request,&o->slot,c->fd,deadline,clock,clock_ctx,
                                  dependency,dependency_ctx);
    if(rc) return rc;
    o->upload_postrun_used=0;
    o->borrowed_request=request;
    o->borrowed=1; web_conn_dispatching=1;
    return 0;
}
static void web_conn_borrow_end(conn_t *c,struct ctl_http_request *request) {
    struct web_conn_owner *o=web_conn_owner_for(c);
    ctl_http_request_finish(request);
    web_conn_dispatching=0; o->borrowed=0;
    o->borrowed_request=NULL;
    int pending=o->pending; o->pending=0;
    if(pending==2) conn_close(c);
    else if(pending==1) conn_reset(c);
}
/* Owner supplies the absolute monotonic deadline and existing dependency gate;
 * no derivation from last_act, no new product timeout or second validator.
 * Request and both result outputs have the previous adapter's conventions.
 * Body/name are borrowed only until return, including original writer cleanup.
 * Invalid/reentrant calls leave the request and output sentinels untouched. */
static int web_conn_writer_run(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,int operation,
        const char *name,const unsigned char *data,size_t length,
        web_writer_review review,void *review_ctx,int *status,int *managed) {
    if(!status||!managed||status==managed)
        return CTL_REQUEST_CONTROL;
    int rc=web_conn_borrow_begin(c,request,deadline,clock,clock_ctx,dependency,dependency_ctx);
    if(rc) return rc;
    rc=web_writer_request_run(request,operation,name,data,length,review,review_ctx,status,managed);
    web_conn_borrow_end(c,request);
    return rc;
}
/* Existing loop is called exactly once when permitted. Slow synchronous
 * callbacks are not interrupted and this does not promise dispatch fairness. */
static int web_conn_loop_once(int lfd,const webd_loop_callbacks *callbacks) {
    if(web_conn_dispatching||web_conn_looping||!callbacks||!callbacks->ext_reap_idle||
       !callbacks->deploy_watchdog||!callbacks->log_sweep||!callbacks->ww_event_poll||
       lfd<0||lfd>=FD_SETSIZE) return CTL_REQUEST_CONTROL;
    for(size_t i=0;i<MAXCONN;i++)
        if(conns[i].fd>=FD_SETSIZE) return CTL_REQUEST_CONTROL;
    web_conn_looping=1;
    webd_loop_step(lfd,callbacks);
    web_conn_looping=0; return 0;
}
