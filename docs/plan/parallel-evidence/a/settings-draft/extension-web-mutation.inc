/* HOST ONLY / existing PROVISIONAL(P-20261113-2110-A/2205-A).
 * ORIGINAL web managed writer joins the SAME rkm/rhn admission as helper.
 * Include after original web writer; no HTTP registration or retirement. */
#ifndef LX06_EXTENSION_WEB_MUTATION_FIXTURE
#error "web mutation composition is fixture-only"
#endif
struct rkw_work {
    void *scope;
    struct web_writer_call *call;
    const struct rkm_view *view;
    struct rhn_work records;
    ctl_owner_gate owner;
    void *owner_ctx;
    int operation;
};
static struct rkw_work *rkw_active;
static int rkw_dependencies_current(void) {
    struct rkw_work *w=rkw_active;
    return !w||ctl_writer_current(w->scope)||w->call->scope!=w->scope||
        w->call->gate!=w->owner||w->call->gate_ctx!=w->owner_ctx||
        w->call->operation!=w->operation?-1:0;
}
static int rkw_owner(int dir,int lock,const char *name,void *ctx) {
    struct rkw_work *w=rkw_active;
    if(!w||ctx!=w||dir!=ctl_writer_store(w->scope)||
       lock!=ctl_writer_lock(w->scope)||strcmp(name,w->call->name)||
       rkw_dependencies_current()) return -1;
    /* Required containing owner proves semantic review dependencies,
     * cancellation/deadline AND ALL live/unrecorded responsibility.
     * Clean records alone never grant global recovery or execution. */
    return w->owner(w->owner_ctx);
}
static int rkw_guard(void *ctx) {
    struct rkw_work *w=rkw_active;
    if(!w||ctx!=w) return -1;
    return rhn_owner(ctl_writer_store(w->scope),ctl_writer_lock(w->scope),
                     w->call->name,&w->records);
}
static int rkw_current(void) {
    struct rkw_work *w=rkw_active;
    /* All dependency checks go THROUGH rkm so even a later-restored failure
     * poisons this borrow. Do not return a transient precheck refusal here. */
    return !w||!w->view?-1:rkm_current(w->view);
}
static int rkw_original(const struct rkm_view *view,void *ctx) {
    struct rkw_work *w=ctx;
    if(w!=rkw_active||view->operation!=(w->operation==1?RKM_UPLOAD:RKM_UNINSTALL)||
       strcmp(view->script,w->call->name)) return -1;
    w->view=view;
    int rc=rkw_original_mutate(w->scope,w->call);
    w->view=NULL;return rc;
}
static int rkw_mutate(void *scope,void *ctx) {
    struct web_writer_call *call=ctx;
    if(rkw_active||rkm_active||rhn_active||!call||!call->gate||
       ctl_writer_current(scope)||(call->operation!=1&&call->operation!=2)) return -1;
    struct rkw_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    char *record=calloc(1,CFG_BYTES+1);int rc=-1;
    if(!record) goto done;
    int dir=ctl_writer_store(scope),lock=ctl_writer_lock(scope);
    int present=cfg_store_read(dir,call->name,record);
    if(present<0) goto done;
    w->scope=scope;w->call=call;w->owner=call->gate;w->owner_ctx=call->gate_ctx;
    w->operation=call->operation;call->scope=scope;
    w->records.owner=rkw_owner;w->records.ctx=w;
    rkw_active=w;rhn_active=&w->records;
    struct rkm_source source={dir,lock,present,call->name,record,rkw_guard,w};
    struct rkm_receipt receipt={0};
    if(!rkm_run(&source,call->operation==1?RKM_UPLOAD:RKM_UNINSTALL,
                 rkw_original,w,&receipt)&&receipt.entered) rc=receipt.result;
    /* Preserve original partial/commit/fsync result. No final cancellation
     * check, automatic retry, rollback or success promotion after IO. */
done:
    for(size_t i=0;i<RHN_RECORDS-1;i++) wc_blob_release(&w->records.entries[i].record);
    rhn_active=NULL;rkw_active=NULL;
    if(record) {rki_wipe(record,CFG_BYTES+1);free(record);}
    rki_wipe(w,sizeof(*w));free(w);return rc;
}
/* Only the required synchronous review may supply a COMPLETE, semantically
 * audited postimage. The existing rka writer advances target-record bytes;
 * all peer records remain pinned. No HTTP edits or global permission here. */
static int rkw_save(const char *next,size_t length,struct rka_receipt *receipt) {
    struct rkw_work *w=rkw_active;
    if(!w||!w->view||web_active!=w->call) return -1;
    return rka_save(w->view,next,length,receipt);
}
