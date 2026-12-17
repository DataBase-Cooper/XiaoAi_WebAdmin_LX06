/* HOST FIXTURE ONLY. A consumer boundary, not a keeper/lease implementation.
 * No production registration, fork, exec, RPC or resident-file writer. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "postrun adapter is fixture-only"
#endif
struct upload_post_result {
    long pid;
    unsigned run_flags;
    int status,refused,resident_attempted,resident_result;
    const char *error; /* original static diagnostic, private observation only */
};
struct upload_post_ops {
    /* acquire must establish CURRENT candidate/settings/auth/session ownership
     * and serialize against replacement until release. No stale writer scope
     * is a credential. All callbacks are synchronous; tests use a fake lease.
     * Failed acquire cleans its own partial state; successful acquire releases
     * exactly once even if its token is NULL. */
    int (*acquire)(void *,const struct web_upload_outcome *,void **);
    int (*current)(void *,void *);
    void (*release)(void *,void *);
    int (*allowed)(void *,void *);
    long (*run)(void *,void *,const char *,unsigned,ctl_owner_gate,void *);
    int (*resident)(void *,void *,const char *,ctl_owner_gate,void *);
};
struct upload_post_call {
    const struct upload_post_ops *ops;
    void *ctx,*lease;
    struct ctl_http_request request;
    struct upload_post_result *out;
};
static int upload_post_busy;
/* Only web_conn_upload_run may publish this stack receipt, and only while
 * delivering its synchronous result sink. The caller-visible outcome is an
 * observation, not a mutable execution credential. No raw body is retained. */
struct upload_post_receipt {
    conn_t *connection;
    const struct ctl_http_request *request;
    const struct web_upload_outcome *source;
    struct web_upload_outcome saved;
};
static const struct upload_post_receipt *upload_post_receipt;
static int upload_post_gate(void *ctx) {
    struct upload_post_call *call=ctx;
    if(call->out->refused) return call->out->refused;
    int rc=ctl_http_request_gate(&call->request);
    if(!rc) {
        int stale=call->ops->current(call->ctx,call->lease);
        rc=ctl_http_request_gate(&call->request);
        if(!rc&&stale) rc=CTL_REQUEST_DEPENDENCY;
    }
    if(rc) call->out->refused=rc;
    return rc;
}
static int upload_post_allowed(struct upload_post_call *call) {
    if(upload_post_gate(call)) return 0;
    int allowed=call->ops->allowed(call->ctx,call->lease);
    if(upload_post_gate(call)) return 0;
    if(allowed<0) { call->out->refused=CTL_REQUEST_DEPENDENCY;return 0; }
    return allowed>0;
}
static long upload_post_run(struct upload_post_call *call,const char *name,unsigned flags) {
    if(upload_post_gate(call)) return -1;
    /* The executor MUST consume this same gate immediately before its own
     * action. A positive pid remains observed even if cancellation follows. */
    return call->ops->run(call->ctx,call->lease,name,flags,upload_post_gate,call);
}
static int upload_post_resident(struct upload_post_call *call,const char *name) {
    if(upload_post_gate(call)) return -1;
    call->out->resident_attempted=1;
    call->out->resident_result=call->ops->resident(call->ctx,call->lease,name,upload_post_gate,call);
    return call->out->resident_result;
}
#include "web-upload-postrun.generated.h"
/* Invoke only from the result sink while the ORIGINAL connection/body borrow
 * remains live and its writer/request have finished. Reuse the original
 * absolute deadline; never extend it. A second request occupies the same slot
 * so original close/reset cancels it. It never reopens or rolls back a save.
 * committed must be this sink's ORIGINAL outcome object; all decisions use
 * the private receipt captured before the sink. Copies are not credentials.
 * Returns -1 on invalid context (out untouched), otherwise 0 with a separate
 * result. This is not a product status or HTTP mapping. */
static int web_upload_postrun(conn_t *c,const struct ctl_http_request *saved,
        const struct web_upload_outcome *committed,const struct upload_post_ops *ops,
        void *ctx,struct upload_post_result *out) {
    struct web_conn_owner *owner=web_conn_owner_for(c);
    const struct upload_post_receipt *receipt=upload_post_receipt;
    if(upload_post_busy||!receipt||receipt->connection!=c||receipt->request!=saved||receipt->source!=committed||
       !owner||!owner->borrowed||!web_conn_dispatching||owner->slot.active||owner->upload_postrun_used||
       saved!=owner->borrowed_request||!ctl_http_request_finished(saved)||saved->slot!=&owner->slot||saved->fd!=c->fd||
       !committed||receipt->saved.start_status||receipt->saved.writer_status||receipt->saved.managed_result||
       !memchr(receipt->saved.name,0,sizeof(receipt->saved.name))||!app_name_safe(receipt->saved.name)||
       (receipt->saved.run_requested!=0&&receipt->saved.run_requested!=1)||
       !ops||!ops->acquire||!ops->current||!ops->release||!ops->allowed||!ops->run||!ops->resident||!out)
        return -1;
    struct web_upload_outcome fixed=receipt->saved;
    struct upload_post_ops fixed_ops=*ops;
    struct upload_post_result result={0};
    struct upload_post_call call={.ops=&fixed_ops,.ctx=ctx,.out=&result};
    int acquired=0;
    owner->upload_postrun_used=1;
    upload_post_busy=1;
    if(!fixed.run_requested) goto done;
    if(!fixed.commit.valid) { result.refused=CTL_REQUEST_DEPENDENCY;goto done; }
    if(owner->pending||saved->reason) { result.refused=CTL_REQUEST_CANCELLED;goto done; }
    struct stat connection;
    if(fstat(c->fd,&connection)||connection.st_dev!=saved->device||connection.st_ino!=saved->inode||
       connection.st_mode!=saved->mode) { result.refused=CTL_REQUEST_CANCELLED;goto done; }
    result.refused=ctl_http_request_begin(&call.request,&owner->slot,c->fd,&saved->deadline,
        saved->clock,saved->clock_ctx,saved->dependency,saved->dependency_ctx);
    if(result.refused) goto done;
    result.refused=ctl_http_request_start(&call.request);
    if(result.refused) goto done;
    result.refused=ctl_http_request_gate(&call.request);
    if(result.refused) goto done;
    if(fixed_ops.acquire(ctx,&fixed,&call.lease)) { result.refused=CTL_REQUEST_DEPENDENCY;goto done; }
    acquired=1;
    if(upload_post_gate(&call)) goto done;
    (void)upload_original_postrun(&call,fixed.name,fixed.run_requested,fixed.run_flags,fixed.marker_flags,&result);
    /* Observe cancellation after run without pretending an observed pid or
     * successful save disappeared. Never compensate by killing/retrying. */
    (void)upload_post_gate(&call);
done:
    if(acquired) fixed_ops.release(ctx,call.lease);
    ctl_http_request_finish(&call.request);
    upload_post_busy=0; *out=result; return 0;
}
