/* T21/T24 HOST FIXTURE ONLY. Include after connection and uninstall adapters.
 * No route registration, authentication, JSON parser or product deadline.
 * Consume the same connection borrowing boundary as managed upload/delete. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "uninstall connection adapter is fixture-only"
#endif
static int web_conn_uninstall_run(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *name,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed) {
    if(uninstall_active||web_active||!name||!app_name_safe(name)||!review||
       !removed||!sync_failed||removed==sync_failed) return CTL_REQUEST_CONTROL;
    int rc=web_conn_borrow_begin(c,request,deadline,clock,clock_ctx,dependency,dependency_ctx);
    if(rc) return rc;
    rc=web_uninstall_request_run(request,name,review,review_ctx,removed,sync_failed);
    /* Original uninstall cleanup and output capture complete before the
     * original connection may close/free/reset its borrowed resources. */
    web_conn_borrow_end(c,request);
    return rc;
}
