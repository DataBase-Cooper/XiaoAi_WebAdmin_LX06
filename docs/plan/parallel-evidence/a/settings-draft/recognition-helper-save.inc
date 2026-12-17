/* A-05 HOST ONLY. Original helper values -> SAME joint settings/wake owner.
 * No CLI/route registration, exec, helper subprocess, second parser or writer.
 * Include after the retained helper and recognition-unbind.inc. */
#ifndef LX06_RECOGNITION_HELPER_SAVE_FIXTURE
#error "recognition helper save is fixture-only"
#endif
#include "helper-save.generated.h"
#include "recognition-helper-catalog.inc"
struct rec_helper_request {
    const char *raw;size_t length;const char *field;
    struct rec_helper_catalog *catalog;
};
static void rec_helper_clear(void) {
    rec_owner_wipe(values,sizeof(values));rec_owner_wipe(present,sizeof(present));
    rec_owner_wipe(output,sizeof(output));used=0;
    rec_owner_wipe(schema.options_json,sizeof(schema.options_json));
    rec_owner_wipe(schema.current_json,sizeof(schema.current_json));
    rec_owner_wipe(&schema.options_doc,sizeof(schema.options_doc));
    rec_owner_wipe(schema.current,sizeof(schema.current));schema.current_mask=0;
}
static int rec_helper_prepare(const struct cfg *cfg,const char *record,
        char next[CFG_BYTES+1],void *ctx) {
    (void)cfg;
    struct rec_helper_request *request=ctx;
    struct rec_unbind_work *w=rec_unbind_active;
    int rc=-1;char *raw=NULL;rec_helper_clear();
    /* The current schema is loaded by the original locked target owner.
     * Reserved policy and CTL are edited only through their existing paths,
     * never through a user-declared ordinary field, including via defaults. */
    if(!w||!request||!request->raw||!request->length||request->length>EXT_CAP||
       memchr(request->raw,0,request->length)||!cfg_utf8_valid(request->raw,request->length)||
       ext_field_index(&schema,request->field)>=0||ext_field_index(&schema,CTL_RECORD_KEY)>=0||
       schema.nf<=0) goto done;
    /* Legacy consumers still refuse dynamic fields. Explicit cache consumers
     * load the original bounded catalogue INSIDE this same critical section. */
    if(rec_helper_catalog_load(request->catalog)) goto done;
    raw=calloc(request->length+1,1);if(!raw) goto done;
    memcpy(raw,request->raw,request->length);
    if(read_stored(w->owner.store,w->owner.name)<0||defaults()||
       rh_original_values(raw,request->length)) goto done;
    /* Existing raw-token merge retains every undeclared/removed field and
     * reserved override byte. Password blank handling is the original loop. */
    rc=ctl_legacy_edit(record,next,output);
done:
    if(raw) {rec_owner_wipe(raw,request->length+1);free(raw);}
    rec_helper_clear();return rc;
}
static int rec_helper_save_scoped_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,const char *request,size_t request_size,
        const char *changes,size_t changes_size,const char *ctl,size_t ctl_size,int restoring,int preview,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        char ctl_out[CFG_BYTES+1],char rec_out[CFG_BYTES+1],struct rec_unbind_receipt *receipt,
        int dynamic_cache) {
    struct rec_helper_catalog cache={.dir=-1,.gate=gate,.gate_ctx=gate_ctx};
    struct rec_helper_request input={request,request_size,field,dynamic_cache?&cache:NULL};
    /* Validate pointers before borrowing the singleton. All request bytes and
     * callbacks belong to the synchronous caller until the original return. */
    if(rec_unbind_active||!gate||!request||!request_size||request_size>EXT_CAP) return -1;
    int rc=rec_unbind_apply_prepared_loaded(scripts,parent,entry,name,revision,field,
        changes,changes_size,ctl,ctl_size,restoring,preview,resolve,ready,model_ctx,
        audit,audit_ctx,dynamic_cache?rec_helper_catalog_gate:gate,dynamic_cache?&cache:gate_ctx,
        wake,locks,provider,ctl_out,rec_out,receipt,
        rec_helper_prepare,&input);
    rec_helper_catalog_release(&cache);return rc;
}
int rec_helper_save_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,const char *request,size_t request_size,
        const char *changes,size_t changes_size,const char *ctl,size_t ctl_size,int restoring,int preview,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        char ctl_out[CFG_BYTES+1],char rec_out[CFG_BYTES+1],struct rec_unbind_receipt *receipt) {
    return rec_helper_save_scoped_loaded(scripts,parent,entry,name,revision,field,request,request_size,
        changes,changes_size,ctl,ctl_size,restoring,preview,resolve,ready,model_ctx,
        audit,audit_ctx,gate,gate_ctx,wake,locks,provider,ctl_out,rec_out,receipt,0);
}
