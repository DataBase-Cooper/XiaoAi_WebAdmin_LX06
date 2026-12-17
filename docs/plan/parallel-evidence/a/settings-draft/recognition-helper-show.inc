/* A-05 HOST ONLY. Original helper public view through the SAME locked preview.
 * Include after recognition-helper-save.inc. No route, stdout, exec or writer.
 * Success observes loaded bytes; it is neither a save receipt nor permission
 * to start a script. Serialize calls just like the retained original helper. */
#ifndef LX06_RECOGNITION_HELPER_SHOW_FIXTURE
#error "recognition helper show is fixture-only"
#endif
#include "helper-show.generated.h"
struct rec_helper_show_work {
    const char *field;
    char public[EXT_EVENT_CAP+1],ctl[CFG_BYTES+1],recognition[CFG_BYTES+1];
    struct rec_helper_catalog *catalog;
};
static int rec_helper_show_prepare(const struct cfg *cfg,const char *record,
        char next[CFG_BYTES+1],void *ctx) {
    (void)cfg;
    struct rec_helper_show_work *w=ctx;
    struct rec_unbind_work *op=rec_unbind_active;
    int rc=-1;rec_helper_clear();
    if(!op||ext_field_index(&schema,w->field)>=0||
       ext_field_index(&schema,CTL_RECORD_KEY)>=0||schema.nf<=0) goto done;
    if(rec_helper_catalog_load(w->catalog)) goto done;
    if(read_stored(op->owner.store,op->owner.name)<0||defaults()||
       rh_original_public(0)) goto done;
    strcpy(w->public,output);
    /* Show MUST NOT merge defaults into the saved record, even in memory:
     * downstream recognition/catalogue auditing observes the loaded record. */
    strcpy(next,record);rc=0;
done:
    rec_helper_clear();return rc;
}
static int rec_helper_show_scoped_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        char public_out[EXT_EVENT_CAP+1],char ctl_out[CFG_BYTES+1],char rec_out[CFG_BYTES+1],
        int dynamic_cache) {
    /* Refuse before touching the helper singleton or an outer call's buffers.
     * Input revision and roots are borrowed synchronously, never adopted. */
    if(rec_unbind_active||!field||!gate||!public_out||!ctl_out||!rec_out) return -1;
    struct rec_helper_show_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->field=field;
    struct rec_helper_catalog cache={.dir=-1,.gate=gate,.gate_ctx=gate_ctx};
    w->catalog=dynamic_cache?&cache:NULL;
    struct rec_unbind_receipt receipt;
    int rc=rec_unbind_apply_prepared_loaded(scripts,parent,entry,name,revision,field,
        "{}",2,NULL,0,0,1,resolve,ready,model_ctx,audit,audit_ctx,
        dynamic_cache?rec_helper_catalog_gate:gate,dynamic_cache?&cache:gate_ctx,
        wake,locks,provider,w->ctl,w->recognition,&receipt,rec_helper_show_prepare,w);
    /* The existing owner completes its guards and releases before publishing.
     * No extra callback after release can mutate the just-checked observation.
     * An eventual HTTP sender must keep its own existing disclosure gate. */
    if(!rc) {
        strcpy(public_out,w->public);strcpy(ctl_out,w->ctl);strcpy(rec_out,w->recognition);
    }
    rec_helper_catalog_release(&cache);
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
int rec_helper_show_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        char public_out[EXT_EVENT_CAP+1],char ctl_out[CFG_BYTES+1],char rec_out[CFG_BYTES+1]) {
    return rec_helper_show_scoped_loaded(scripts,parent,entry,name,revision,field,
        resolve,ready,model_ctx,audit,audit_ctx,gate,gate_ctx,wake,locks,provider,
        public_out,ctl_out,rec_out,0);
}
