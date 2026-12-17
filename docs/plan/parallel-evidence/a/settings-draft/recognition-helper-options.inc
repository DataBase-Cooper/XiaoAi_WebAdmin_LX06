/* A-05 HOST ONLY. Dynamic has-options observation through the SAME preview
 * owner. No defaults, saved-value overlay, action, cache write or permission.
 * Include after recognition-helper-save.inc. Calls must be serialized. */
#ifndef LX06_RECOGNITION_HELPER_OPTIONS_FIXTURE
#error "recognition helper options is fixture-only"
#endif
#include "helper-options.generated.h"
struct rec_helper_options_work {
    const char *field;
    struct rec_helper_catalog *catalog;
    int helper_result;
    char ctl[CFG_BYTES+1],recognition[CFG_BYTES+1];
};
static int rec_helper_options_prepare(const struct cfg *cfg,const char *record,
        char next[CFG_BYTES+1],void *ctx) {
    (void)cfg;
    struct rec_helper_options_work *w=ctx;
    int rc=-1;rec_helper_clear();
    if(!rec_unbind_active||!ext_has_dynamic(&schema)||
       ext_field_index(&schema,w->field)>=0||ext_field_index(&schema,CTL_RECORD_KEY)>=0)
        goto done;
    if(rec_helper_catalog_load(w->catalog)) goto done;
    w->helper_result=rh_original_has_options(w->catalog->result);
    if(w->helper_result!=0&&w->helper_result!=1) goto done;
    /* Original has-options exits before reading saved values or defaults.
     * Keep the retained record byte-for-byte for the joint policy audit. */
    strcpy(next,record);rc=0;
done:
    rec_helper_clear();return rc;
}
static int rec_helper_options_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        int *helper_result) {
    if(rec_unbind_active||!field||!gate||!helper_result) return -1;
    struct rec_helper_options_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    struct rec_helper_catalog cache={.dir=-1,.gate=gate,.gate_ctx=gate_ctx};
    w->field=field;w->catalog=&cache;w->helper_result=-1;
    struct rec_unbind_receipt receipt;
    int rc=rec_unbind_apply_prepared_loaded(scripts,parent,entry,name,revision,field,
        "{}",2,NULL,0,0,1,resolve,ready,model_ctx,audit,audit_ctx,
        rec_helper_catalog_gate,&cache,wake,locks,provider,w->ctl,w->recognition,&receipt,
        rec_helper_options_prepare,w);
    /* 0 means the locked observation completed, not catalogue availability.
     * The separate ORIGINAL helper result is 0=available, 1=missing/stale.
     * Any refusal keeps the caller's sentinel. No catalogue bytes are exposed. */
    if(!rc) *helper_result=w->helper_result;
    rec_helper_catalog_release(&cache);
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
