/* T21/T24 HOST FIXTURE ONLY. Include after ctl-web-writer.inc and
 * ctl-request.h. Owner begins a request with its existing connection, deadline
 * and dependency gate. No HTTP registration, scheduling or timeout policy. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "web request adapter is fixture-only"
#endif
/* Returns ONLY the request-start result. On OK, *writer_status is the original
 * web_writer_run result; *managed_result is written only by that writer's
 * managed callback. Neither is a no-change/rollback/retry guarantee.
 *
 * Output pointers are mandatory and distinct; invalid pointers leave the
 * request unconsumed. Every valid attempt consumes start, then finishes after
 * original writer cleanup, including refusals. A USED start belongs to an
 * existing attempt (or is already finished); never finish someone else's run.
 * No post-commit gate: late disconnect cannot undo an actual rename/unlink.
 * All objects/callbacks are borrowed synchronously until return. */
int web_writer_request_run(struct ctl_http_request *request,int operation,
                           const char *name,const unsigned char *data,size_t length,
                           web_writer_review review,void *review_ctx,
                           int *writer_status,int *managed_result) {
    if(!writer_status||!managed_result||writer_status==managed_result)
        return CTL_REQUEST_CONTROL;
    int rc=ctl_http_request_start(request);
    if(rc==CTL_REQUEST_USED) return rc;
    if(!rc)
        *writer_status=web_writer_run(operation,name,data,length,review,review_ctx,
                                     ctl_http_request_gate,request,managed_result);
    ctl_http_request_finish(request);
    return rc;
}
