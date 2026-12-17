/* A-05/A-06 HOST ONLY. Original helper forget and SAME conditional unbind.
 * Include after recognition-helper-save.inc. No product route, new parser,
 * store, cache writer, execution or automatic retry. Caller serializes. */
#ifndef LX06_RECOGNITION_HELPER_FORGET_FIXTURE
#error "recognition helper forget is fixture-only"
#endif
struct rec_helper_forget_receipt {
    struct rec_unbind_receipt joint;
    int helper_result,unlinked,sync_failed;
};
static int rh_forget_unlink(int dir,const char *name,int flags) {
    struct rec_unbind_work *w=rec_unbind_active;
    struct rec_helper_forget_receipt *r=w?w->prepare_ctx:NULL;
    char expected[80];
    if(!w||!r||dir!=w->owner.store||flags) {errno=ECANCELED;return -1;}
    snprintf(expected,sizeof(expected),"%s.json",w->owner.name);
    if(strcmp(name,expected)||ctl_owner_guard(&w->owner)||ctl_writer_current(w->scope)) {
        errno=ECANCELED;return -1;
    }
    int rc=unlinkat(dir,name,flags);if(!rc) r->unlinked=1;return rc;
}
static int rh_forget_sync(int dir) {
    struct rec_unbind_work *w=rec_unbind_active;
    struct rec_helper_forget_receipt *r=w->prepare_ctx;
    int rc=fsync(dir);if(rc) r->sync_failed=1;return rc;
}
#include "helper-forget.generated.h"
static int rec_helper_forget_prepare(const struct cfg *defaults,const char *record,
        char next[CFG_BYTES+1],void *ctx) {
    (void)record;(void)ctx;
    struct rec_unbind_work *w=rec_unbind_active;
    int rc=-1;rec_helper_clear();
    if(!w||schema.nf<=0||ext_field_index(&schema,w->recognition.field)>=0||
       ext_field_index(&schema,CTL_RECORD_KEY)>=0) goto done;
    /* Original forget skips read_stored/defaults and does not require a fresh
     * dynamic catalogue. Restored CTL AND recognition use the absent record. */
    struct ctl_map *map=calloc(1,sizeof(*map));struct cfg *cfg=calloc(1,sizeof(*cfg));
    if(map&&cfg&&!ctl_stored_map("{}",map)&&!ctl_effective(defaults,map,cfg)&&
       !ctl_public(cfg,map,w->owner.edit.public_json)) {strcpy(next,"{}");rc=0;}
    if(map) {rec_owner_wipe(map,sizeof(*map));free(map);}
    if(cfg) {rec_owner_wipe(cfg,sizeof(*cfg));free(cfg);}
done:
    rec_helper_clear();return rc;
}
static int rec_helper_forget_commit(struct rec_unbind_work *w) {
    struct ctl_owner_edit *o=&w->owner;
    struct rec_helper_forget_receipt *r=w->prepare_ctx;
    /* All original loaded/source/catalog/gate checks precede unlink. Retain
     * the original record only for its comparison; never materialize {}. */
    char *current=calloc(CFG_BYTES+1,1),*next=calloc(CFG_BYTES+1,1);int rc=-1;
    if(!current||!next||cfg_store_read(o->store,o->name,current)<0||
       ctl_owner_edit_record(current,next,o)||ctl_owner_guard(o)||ctl_writer_current(w->scope)) goto done;
    if(w->transform.preview) {rc=0;goto done;}
    r->helper_result=rh_original_forget(o->store,o->name);
    if(r->helper_result) goto done;
    /* Ignore cancellation after deletion, including already-absent success.
     * The shared owner preserves post-commit/partial results and invalidates. */
    rc=r->sync_failed?1:0;
done:
    if(current) {rec_owner_wipe(current,CFG_BYTES+1);free(current);}
    if(next) {rec_owner_wipe(next,CFG_BYTES+1);free(next);}return rc;
}
static int rec_helper_forget_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,int preview,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        char ctl_out[CFG_BYTES+1],char rec_out[CFG_BYTES+1],struct rec_helper_forget_receipt *receipt) {
    if(!receipt||rec_unbind_active) return -1;
    struct rec_helper_forget_receipt result={.joint={-1,0,0,-1,0},.helper_result=-1};
    int rc=rec_unbind_apply_operation_loaded(scripts,parent,entry,name,revision,field,
        "{}",2,NULL,0,0,preview,resolve,ready,model_ctx,audit,audit_ctx,gate,gate_ctx,
        wake,locks,provider,ctl_out,rec_out,&result.joint,rec_helper_forget_prepare,&result,
        rec_helper_forget_commit);
    /* Whole-record forget publishes a receipt only for nonnegative outcomes;
     * refusals retain the caller's sentinel. Preview claims no helper run. */
    if(rc>=0) *receipt=result;
    return rc;
}
