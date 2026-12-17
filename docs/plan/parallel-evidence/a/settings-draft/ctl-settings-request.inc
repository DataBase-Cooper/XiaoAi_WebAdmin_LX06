/* T21/T24 fixture only. Include after ctl-owner.inc and ctl-request.h.
 * Consume the EXISTING request gate and native transaction, no HTTP route.
 * The synchronous caller owns the original web_session_gate (if used), all
 * dependency/audit contexts, revision and borrowed fd until this returns.
 * End that session scope only AFTER native audit/lock cleanup has returned. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "settings request adapter is fixture-only"
#endif
/* Return only request admission status. On OK, *owner_status is the original
 * native rc (including 1 after rename with unconfirmed directory fsync).
 * On admission refusal it and out are untouched. Never reload, retry or
 * perform a post-commit gate that could disguise an actual commit.
 *
 * A valid attempt consumes start and finishes after native cleanup, even on
 * refusal. USED belongs to an existing/finished attempt: do not finish it.
 * Output storage must be valid, distinct, and live through synchronous calls.
 * A caller abandoning a begun request without calling here must finish it.
 * Request/session gates do not replace the owners' locked candidate audit,
 * declaration review or wake/session/caps lease. */
int ctl_settings_request_apply(struct ctl_http_request *request,
        int scripts,int parent,const char *entry,const char *name,
        const struct ctl_revision *revision,const char *body,size_t length,
        int restoring,ctl_scoped_audit audit,void *audit_ctx,
        ctl_declaration_audit declarations,void *declarations_ctx,
        int *owner_status,char out[CFG_BYTES+1]) {
    if(!owner_status||!out) return CTL_REQUEST_CONTROL;
    int rc=ctl_http_request_start(request);
    if(rc==CTL_REQUEST_USED) return rc;
    /* start checks the connection/deadline. Check original session/dependency
     * BEFORE the native writer can open/create its existing lock file. */
    if(!rc) rc=ctl_http_request_gate(request);
    if(!rc)
        *owner_status=ctl_owner_apply_anchored(scripts,parent,entry,name,revision,
            body,length,restoring,audit,audit_ctx,ctl_http_request_gate,request,
            declarations,declarations_ctx,out);
    ctl_http_request_finish(request);
    return rc;
}
