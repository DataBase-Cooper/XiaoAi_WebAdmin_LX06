/* A-05 HOST ONLY. Ordinary extension action PRECHECK in the same joint owner.
 * No input file, state/cache write, job, keeper call, execution or grant.
 * Include after recognition-helper-save.inc. Synchronous serialized callers. */
#ifndef LX06_RECOGNITION_EXTENSION_REQUEST_FIXTURE
#error "extension request observation is fixture-only"
#endif
#include "extension-request.generated.h"
struct rec_extension_request_work {
    const char *raw,*field;size_t length;
    struct rec_helper_catalog *catalog;
    /* Optional synchronous private retention for a locked runtime consumer.
     * Never called by the existing preflight-only entry. No second parser. */
    int (*retain)(const struct ext_schema *,const char *,size_t,void *);
    void *retain_ctx;
    char action[33],ctl[CFG_BYTES+1],recognition[CFG_BYTES+1];
};
static int rec_extension_request_prepare(const struct cfg *cfg,const char *record,
        char next[CFG_BYTES+1],void *ctx) {
    (void)cfg;
    struct rec_extension_request_work *w=ctx;
    int rc=-1;char *raw=NULL;rec_helper_clear();
    if(!rec_unbind_active||!w->raw||!w->length||w->length>EXT_CAP||
       memchr(w->raw,0,w->length)||!cfg_utf8_valid(w->raw,w->length)||
       ext_field_index(&schema,w->field)>=0||ext_field_index(&schema,CTL_RECORD_KEY)>=0)
        goto done;
    if(rec_helper_catalog_load(w->catalog)) goto done;
    raw=calloc(w->length+1,1);if(!raw) goto done;
    memcpy(raw,w->raw,w->length);
    if(ra_original_request(&schema,raw,rec_unbind_active->owner.name,w->action)) goto done;
    if(w->retain&&w->retain(&schema,raw,w->length,w->retain_ctx)) goto done;
    /* Match original handler preflight: no ordinary saved-value/default overlay.
     * Its later launcher/run stage remains a separate, unimplemented handoff. */
    strcpy(next,record);rc=0;
done:
    if(raw) {rec_owner_wipe(raw,w->length+1);free(raw);}
    rec_helper_clear();return rc;
}
static int rec_extension_request_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,const char *raw,size_t length,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        char action[33],int dynamic_cache) {
    if(rec_unbind_active||!field||!raw||!length||length>EXT_CAP||!gate||!action||
       (dynamic_cache!=0&&dynamic_cache!=1)) return -1;
    struct rec_extension_request_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    struct rec_helper_catalog cache={.dir=-1,.gate=gate,.gate_ctx=gate_ctx};
    w->raw=raw;w->length=length;w->field=field;w->catalog=dynamic_cache?&cache:NULL;
    struct rec_unbind_receipt receipt;
    int rc=rec_unbind_apply_prepared_loaded(scripts,parent,entry,name,revision,field,
        "{}",2,NULL,0,0,1,resolve,ready,model_ctx,audit,audit_ctx,
        dynamic_cache?rec_helper_catalog_gate:gate,dynamic_cache?&cache:gate_ctx,
        wake,locks,provider,w->ctl,w->recognition,&receipt,rec_extension_request_prepare,w);
    /* Only the declared identifier survives a completed locked observation.
     * Never cache/use it as permission to execute after this call. */
    if(!rc) memcpy(action,w->action,33);
    rec_helper_catalog_release(&cache);
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
