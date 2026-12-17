/* HOST ONLY / PROVISIONAL(P-20261113-2110-A/2205-A).
 * Original ordinary save participant; same owner binding as forget. */
#ifndef LX06_EXTENSION_HELPER_SAVE_FIXTURE
#error "helper save integration is fixture-only"
#endif
struct rhs_work {
    struct rhf_work owner;
    const char *expected,*known;
    const struct rkm_view *view;
};
static int rhs_current(void *opaque) {
    struct rhs_work *w=opaque;
    return !w->view?-1:w->view->current(w->view);
}
static int rhs_edit(const char *current,char next[CFG_BYTES+1],void *opaque) {
    struct rhs_work *w=opaque;
    /* The original transaction's own read must still be the borrowed record.
     * The original merge owns encoding, retained fields and the 8192B limit. */
    if(strcmp(current,w->expected)||rhs_current(w)) return -1;
    return ctl_legacy_edit(current,next,(void *)w->known);
}
static int rhs_commit(const struct rkm_view *view,void *opaque) {
    struct rhs_work *w=opaque;
    if(view->operation!=RKM_SAVE||strcmp(view->script,w->owner.name)||view->current(view)) return -1;
    w->view=view;
    /* The original writer invokes current immediately before its rename (or
     * no-op return). Its post-rename fsync result is preserved, never retried. */
    int rc=cfg_store_guarded_locked(w->owner.dir,w->owner.lock,w->owner.name,
                                   rhs_edit,rhs_current,w);
    w->view=NULL;return rc;
}
static int rhs_save(int dir,int lock,const char *name,const char *known) {
    if(!rhf_owner||dir<0||lock<0||!name||!settings_name(name)||!known) {errno=EPERM;return -1;}
    char *record=calloc(1,CFG_BYTES+1);if(!record) return -1;
    int rc=-1;
    if(cfg_store_lock_valid(dir,lock)) goto done;
    int present=cfg_store_read(dir,name,record);if(present<0) goto done;
    struct rhs_work work={{dir,lock,name,rhf_owner,rhf_owner_ctx},record,known,NULL};
    struct rkm_source source={dir,lock,present,name,record,rhf_guard,&work.owner};
    struct rkm_receipt receipt={0};
    if(!rkm_run(&source,RKM_SAVE,rhs_commit,&work,&receipt)&&receipt.entered)
        rc=receipt.result;
done:
    rki_wipe(record,CFG_BYTES+1);free(record);return rc;
}
