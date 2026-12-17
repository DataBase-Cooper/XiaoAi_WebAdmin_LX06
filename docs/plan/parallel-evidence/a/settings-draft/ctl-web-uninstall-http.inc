/* T21/T24 HOST FIXTURE ONLY. Include after original JSON parser, connection
 * borrowing and uninstall owner. No production handler registration. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "uninstall HTTP adapter is fixture-only"
#endif
/* Optional result sink runs before borrowed resources retire. It must not
 * retry the mutation or infer durability from a response/send result. */
typedef void (*web_uninstall_http_result)(int,int,void *);
/* Per-call host observations, separate from the original HTTP response. Unknown
 * progress stays zero; handler_returned is required before reading settings
 * flags. A release refusal is independent of send success and cancellation. */
struct web_uninstall_http_observation {
    int owner_called,handler_returned;
    int settings_removed,settings_sync_failed,marker_release_refused;
};
static int web_conn_uninstall_body_run_observed(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed,
        web_uninstall_http_result result,void *result_ctx,
        struct web_uninstall_http_observation *observation) {
    if(observation) memset(observation,0,sizeof(*observation));
    if(uninstall_active||web_active||!c||!body||!review||!removed||!sync_failed||
       removed==sync_failed) return CTL_REQUEST_CONTROL;
    char name[65];
    /* Same original parser/name predicate as h_apps_uninstall. Validate before
     * replacing a slot or preparing settings. Handler validates again from
     * the same body while the connection resources remain borrowed. */
    if(app_json_str(body,"name",name,sizeof(name))!=0||!app_name_safe(name)) {
        errno=EINVAL;app_http_error(c->fd,400,"名称不合法");
        return CTL_REQUEST_CONTROL;
    }
    int rc=web_conn_borrow_begin(c,request,deadline,clock,clock_ctx,dependency,dependency_ctx);
    if(rc) return rc;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    /* start can reject before the owner resets its legacy test observation.
     * Clear only after this synchronous call owns the connection borrow. */
    uninstall_paths_last_release_refused=0;
#endif
    rc=web_uninstall_request_run_body_fd(request,result?c->fd:-1,name,body,
                                       review,review_ctx,removed,sync_failed);
    if(observation) {
        observation->owner_called=1;
        observation->handler_returned=rc==0;
        if(!rc) {
            observation->settings_removed=*removed;
            observation->settings_sync_failed=*sync_failed;
        }
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
        observation->marker_release_refused=uninstall_paths_last_release_refused;
#endif
    }
    if(result) { int saved=errno;result(c->fd,rc,result_ctx);errno=saved; }
    web_conn_borrow_end(c,request);
    return rc;
}
static int web_conn_uninstall_body_run_response(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed,
        web_uninstall_http_result result,void *result_ctx) {
    return web_conn_uninstall_body_run_observed(c,request,deadline,clock,clock_ctx,
        dependency,dependency_ctx,body,review,review_ctx,removed,sync_failed,result,result_ctx,NULL);
}
static int web_conn_uninstall_body_run(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed) {
    return web_conn_uninstall_body_run_response(c,request,deadline,clock,clock_ctx,
        dependency,dependency_ctx,body,review,review_ctx,removed,sync_failed,NULL,NULL);
}
