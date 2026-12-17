/* HOST ONLY, existing PROVISIONAL(P-20261113-2110-A/2205-A).
 * Original uninstall locks/checkpoints consume the original rkm/rhn codecs.
 * External callbacks still run OUTSIDE the settings lock. No retirement,
 * recovery, business execution, new parser, writer, lock or product route. */
#ifndef LX06_EXTENSION_UNINSTALL_FIXTURE
#error "extension uninstall composition is fixture-only"
#endif
struct rkn_options { cfg_record_guard owner; void *ctx; };
struct rkn_work {
    struct web_uninstall_call *call;
    const struct rkn_options *options;
    struct rhn_work records;
    struct wc_blob target;
    const struct rkm_view *view;
    void *scope;
    char expected[CFG_BYTES+1];
    int present,captured,failed,checking,admitting;
};
static const struct rkn_options *rkn_options;
static struct rkn_work *rkn_active;
static int rkn_dependencies_current(void) {
    struct rkn_work *w=rkn_active;
    if(!w||w->failed||!w->scope||w->call!=uninstall_active||
       w->options!=rkn_options||!w->options||!w->options->owner||
       ctl_writer_current(w->scope)||ctl_http_request_gate(w->call->request)) return -1;
    for(size_t i=0;i<4;i++)
        if(ctl_store_root_current(w->call->roots[i],w->call->dirs[i])) return -1;
    char file[80];snprintf(file,sizeof(file),"%s.json",w->call->name);
    return wc_blob_current(ctl_writer_store(w->scope),file,&w->target);
}
static int rkn_owner(int dir,int lock,const char *name,void *ctx) {
    struct rkn_work *w=rkn_active;
    if(!w||ctx!=w||rkn_dependencies_current()||
       dir!=ctl_writer_store(w->scope)||lock!=ctl_writer_lock(w->scope)||
       strcmp(name,w->call->name)) return -1;
    /* Mandatory trusted owner proves ALL live/unrecorded responsibility and
     * semantic permission. A clean settings namespace is not that evidence. */
    return w->options->owner(w->options->ctx);
}
static int rkn_guard(void *ctx) {
    struct rkn_work *w=rkn_active;
    return !w||ctx!=w?-1:rhn_owner(ctl_writer_store(w->scope),
        ctl_writer_lock(w->scope),w->call->name,&w->records);
}
static int rkn_current(void) {
    struct rkn_work *w=rkn_active;
    if(!w||!w->view) return -1;
    int rc=rkm_current(w->view);
    if(rc) w->failed=1;
    return rc;
}
static int rkn_original(const struct rkm_view *view,void *ctx) {
    struct rkn_work *w=rkn_active;
    if(!w||ctx!=w||view->operation!=RKM_UNINSTALL||strcmp(view->script,w->call->name)) return -1;
    w->view=view;
    int rc=w->admitting?0:rkn_original_scoped(w->scope,w->call);
    w->view=NULL;return rc;
}
static int rkn_scoped(void *scope,void *ctx) {
    struct rkn_work *w=rkn_active;
    if(!w||ctx!=w->call||w->scope||w->failed||rkm_active||rhn_active) return -1;
    w->scope=scope;rhn_active=&w->records;
    struct rkm_source source={ctl_writer_store(scope),ctl_writer_lock(scope),
        w->present,w->call->name,w->expected,rkn_guard,w};
    struct rkm_receipt receipt={0};
    int rc=rkm_run(&source,RKM_UNINSTALL,rkn_original,w,&receipt);
    /* Preserve original handler partial/uncertain return; never post-check a
     * committed result, retry, or promote failure to success. */
    rhn_active=NULL;w->scope=NULL;w->view=NULL;
    if(rc||!receipt.entered) {w->failed=1;return -1;}
    return receipt.result;
}
static int rkn_probe(void *scope,void *ctx) {
    struct rkn_work *w=rkn_active;
    if(!w||ctx!=w->call) return -1;
    if(!w->captured) {
        if(ctl_writer_current(scope)||
           (w->present=cfg_store_read(ctl_writer_store(scope),w->call->name,w->expected))<0)
            return -1;
        char file[80];snprintf(file,sizeof(file),"%s.json",w->call->name);
        if(wc_blob_capture(ctl_writer_store(scope),file,CFG_BYTES,&w->target)||
           w->target.present!=w->present||
           (w->present&&(w->target.size!=strlen(w->expected)||
             memcmp(w->target.bytes,w->expected,w->target.size)))) return -1;
        w->captured=1;
    }
    w->admitting=1;int rc=rkn_scoped(scope,ctx);w->admitting=0;return rc;
}
static int rkn_checkpoint(void) {
    struct rkn_work *w=rkn_active;
    if(!w) return 0; /* Original preparation, before the handler is admitted. */
    if(w->failed||w->checking) {w->failed=1;return -1;}
    if(w->scope) return rkn_current();
    w->checking=1;int result=-1;
    int rc=ctl_writer_run(rkn_probe,w->call,ctl_http_request_gate,w->call->request,&result);
    w->checking=0;
    if(rc||result) {w->failed=1;return -1;}
    return 0;
}
static int rkn_begin(struct web_uninstall_call *call) {
    if(rkn_active||!rkn_options||!rkn_options->owner||!call) return -1;
    struct rkn_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->call=call;w->options=rkn_options;
    w->records.owner=rkn_owner;w->records.ctx=w;rkn_active=w;
    /* Capture only under the ORIGINAL settings lock, before any external
     * forget/stop/cleanup. Subsequent probes reuse these exact peer snapshots. */
    return rkn_checkpoint();
}
static void rkn_end(void) {
    struct rkn_work *w=rkn_active;if(!w) return;
    for(size_t i=0;i<RHN_RECORDS-1;i++) wc_blob_release(&w->records.entries[i].record);
    wc_blob_release(&w->target);
    rkn_active=NULL;rki_wipe(w,sizeof(*w));free(w);
}
/* ONLY the original final forget unlink may advance the target to absence.
 * A failed unlink, unexpected readback, or any other path never grants a new
 * source. Peer records remain fixed through all unlocked external callbacks. */
static int rkn_forget_unlink(int dir,const char *name,int flags) {
    struct rkn_work *w=rkn_active;char expected[80];
    if(!w||!w->scope||!w->call->finalizing||flags||
       dir!=ctl_writer_store(w->scope)||
       snprintf(expected,sizeof(expected),"%s.json",w->call->name)<0||strcmp(name,expected)||
       rkn_current()) {errno=ECANCELED;return -1;}
    int rc=unlinkat(dir,name,flags);
    if(!rc) {
        char record[CFG_BYTES+1];int present=cfg_store_read(dir,w->call->name,record);
        int bad=present!=0||strcmp(record,"{}");rki_wipe(record,sizeof(record));
        if(bad) {w->failed=1;rkm_active->failed=1;return rc;}
        w->present=0;strcpy(w->expected,"{}");
        wc_blob_release(&w->target); /* ONLY the just-proved deletion to absence. */
        rkm_active->source.present=0;strcpy(rkm_active->expected,"{}");
    }
    return rc;
}
/* Same original auth/route/request/binding/result chain. A separate mandatory
 * owner is supplied explicitly; no synthetic cleanliness-to-permission path. */
static int rkn_conn_run(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed,
        web_uninstall_http_result result,void *result_ctx,
        struct web_uninstall_http_observation *observation,
        const struct rec_uninstall_options *options,const char *wake,const char *locks,
        struct rec_uninstall_binding_receipt *receipt,cfg_record_guard owner,void *owner_ctx) {
    if(rkn_options||rkn_active||!owner) return CTL_REQUEST_CONTROL;
    struct rkn_options scoped={owner,owner_ctx};rkn_options=&scoped;
    int rc=rec_conn_uninstall_binding_body_run_observed(c,request,deadline,clock,clock_ctx,
        dependency,dependency_ctx,body,review,review_ctx,removed,sync_failed,result,result_ctx,
        observation,options,wake,locks,receipt);
    rkn_options=NULL;return rc;
}
