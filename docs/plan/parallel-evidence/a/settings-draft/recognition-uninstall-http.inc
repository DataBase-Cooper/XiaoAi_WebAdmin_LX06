/* A-05 HOST ONLY. After original HTTP adapter and recognition-uninstall.
 * Borrow one immutable recognition contract for the entire original HTTP
 * operation, including preparation, per-step locks, response and retirement.
 * The original parser/auth/connection owner and result conventions remain.
 * Caller owns dependency/review leases; this supplies no model/binding lease. */
#if !defined(LX06_RECOGNITION_UNINSTALL_HTTP_FIXTURE) || !defined(LX06_RECOGNITION_UNINSTALL_FIXTURE)
#error "recognition uninstall HTTP is fixture-only"
#endif
static int rec_conn_uninstall_body_run_observed(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed,
        web_uninstall_http_result result,void *result_ctx,
        struct web_uninstall_http_observation *observation,
        const struct rec_uninstall_options *options) {
    /* Refuse before touching an existing slot, observation or output sentinel.
     * In particular a nested result callback cannot retire its outer borrow. */
    if(rec_uninstall_options||rec_uninstall_active||!rec_uninstall_options_valid(options))
        return CTL_REQUEST_CONTROL;
    rec_uninstall_options=options;
    int rc=web_conn_uninstall_body_run_observed(c,request,deadline,clock,clock_ctx,
        dependency,dependency_ctx,body,review,review_ctx,removed,sync_failed,
        result,result_ctx,observation);
    rec_uninstall_options=NULL;
    return rc;
}
