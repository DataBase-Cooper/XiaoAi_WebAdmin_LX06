/* HOST ONLY. Natural table observations share the retained cancellation
 * record. They never prove exit, completion, persistence or file ownership. */
#ifndef LX06_EXTENSION_OBSERVATION_FIXTURE
#error "natural observation is fixture-only"
#endif
extern int rko_running_sample(const struct lk_request *,const struct lk_job_info *);
extern int rko_source_failed(int);
/* The original synchronous phase owns the borrow. No new owner, lookup by
 * name, background poller, second START or independent cleanup deadline. */
int rkn_observe(const struct rec_extension_running *view) {
    struct rxr_work *w=rxr_active;
    /* Reject alien/stale pointers without dereferencing them or changing the
     * current owner's observation. Reentry must not close an in-flight owner. */
    if(!w||!w->borrowing||view!=&w->view||w->checking) {
        errno=EACCES;return -1;
    }
    if(w->phase!=RXR_RUNNING) {errno=EALREADY;return -1;}
    w->checking=1;
    int rc,error;
    if(rxr_source(w)||rec_extension_admission_active!=w->admission||
       rxr_original_scopes()) rc=rko_source_failed(ESTALE);
    else {
        rc=rko_running_sample(&w->canonical_request,&w->canonical);
        /* A successful table read cannot refresh a revoked source. */
        if(rxr_source(w)||rec_extension_admission_active!=w->admission||
           rxr_original_scopes()) rc=rko_source_failed(ESTALE);
    }
    error=errno;w->checking=0;
    if(rc!=1) {
        w->natural_closed=1;
        rxr_close(w); /* ABSENT/UNKNOWN end business use, not responsibility. */
    }
    if(rc<0) errno=error;
    return rc;
}
