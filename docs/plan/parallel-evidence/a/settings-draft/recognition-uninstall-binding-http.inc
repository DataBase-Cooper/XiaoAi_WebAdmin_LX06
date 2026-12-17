/* A-05/A-06 HOST ONLY. Reuse original HTTP/session/connection/uninstall
 * adapters and the conditional binding writer. No product route or schema.
 * All inputs, callbacks and output storage live until this synchronous return.
 * The result sink is an INTERNAL observer, not permission to disclose data. */
#if !defined(LX06_RECOGNITION_UNINSTALL_BINDING_HTTP_FIXTURE) || !defined(LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE)
#error "recognition uninstall binding HTTP is fixture-only"
#endif
struct rec_uninstall_binding_http_sink {
    struct rec_uninstall_binding_call *call;
    struct rec_uninstall_binding_receipt *receipt;
    struct web_uninstall_http_observation *observation;
    web_uninstall_http_result result;
    void *context;
};
static void rec_uninstall_binding_http_result(int fd,int rc,void *context) {
    struct rec_uninstall_binding_http_sink *s=context;
    /* Publish before the observer, while the ORIGINAL connection borrow and
     * binding scope still prevent nested operations and resource retirement.
     * Request return zero means handler returned, NOT business success. */
    if(s->observation->owner_called&&rc!=CTL_REQUEST_CONTROL&&rc!=CTL_REQUEST_USED)
        *s->receipt=s->call->receipt;
    s->result(fd,rc,s->context);
}
static int rec_conn_uninstall_binding_body_run_observed(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed,
        web_uninstall_http_result result,void *result_ctx,
        struct web_uninstall_http_observation *observation,
        const struct rec_uninstall_options *options,const char *wake,const char *locks,
        struct rec_uninstall_binding_receipt *receipt) {
    if(rec_uninstall_binding_active||rec_uninstall_options||rec_uninstall_active||
       uninstall_active||web_active||web_conn_dispatching||!c||!request||!c->buf||!body||!review||
       !removed||!sync_failed||removed==sync_failed||!result||!observation||
       !wake||!locks||!receipt||!rec_uninstall_options_valid(options))
        return CTL_REQUEST_CONTROL;
    /* Same original Cookie parser/session DB, held through every original
     * request dependency check. No new session cache or validator. */
    struct web_session_gate session={0};char cookie[512];
    const char *header=hdr_get(c->buf,"Cookie",cookie,sizeof(cookie));
    int auth=web_session_gate_begin(&session,header,dependency,dependency_ctx);
    web_session_gate_erase(cookie,sizeof(cookie));
    if(auth) {web_session_gate_end(&session);return CTL_REQUEST_DEPENDENCY;}
    struct rec_uninstall_binding_call call={.wake_path=wake,.locks=locks,.temp_fd=-1,
        .receipt={.binding_result=-1,.sync_result=-1}};
    struct rec_uninstall_binding_http_sink sink={&call,receipt,observation,result,result_ctx};
    rec_uninstall_binding_active=&call;
    int rc=rec_conn_uninstall_body_run_observed(c,request,deadline,clock,clock_ctx,
        web_session_gate_current,&session,body,review,review_ctx,removed,sync_failed,
        rec_uninstall_binding_http_result,&sink,observation,options);
    rec_uninstall_binding_active=NULL;
    web_session_gate_end(&session);
    rec_owner_wipe(&call,sizeof(call));rec_owner_wipe(&sink,sizeof(sink));
    return rc;
}
