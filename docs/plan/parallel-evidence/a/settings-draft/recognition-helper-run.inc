/* A-05/A-06 HOST ONLY. Private environment projection through the SAME preview
 * owner. No environment mutation, exec, stdout, route or runtime permission.
 * Include after recognition-helper-save.inc; serialize just like the helper. */
#ifndef LX06_RECOGNITION_HELPER_RUN_FIXTURE
#error "recognition helper run projection is fixture-only"
#endif
/* Decoded saved values fit the original encoded record. At most 24 env names
 * (64 bytes + NUL) replace its keys; value NULs fit its existing JSON framing.
 * This is a private projection budget, NEVER a larger settings record limit. */
#define REC_HELPER_OVERLAY_CAP (CFG_BYTES+EXT_FIELDS*65+1)
struct rec_helper_overlay {
    size_t size,count;
    char bytes[REC_HELPER_OVERLAY_CAP];
};
static int rec_helper_overlay_add(struct rec_helper_overlay *out,const char *env,const char *value) {
    size_t a=strlen(env)+1,b=strlen(value)+1;
    if(out->count>=EXT_FIELDS||a>sizeof(out->bytes)-out->size||
       b>sizeof(out->bytes)-out->size-a) return -1;
    memcpy(out->bytes+out->size,env,a);out->size+=a;
    memcpy(out->bytes+out->size,value,b);out->size+=b;out->count++;
    return 0;
}
#include "helper-run.generated.h"
struct rec_helper_run_work {
    const char *field;
    struct rec_helper_catalog *catalog;
    struct rec_helper_overlay overlay;
    char ctl[CFG_BYTES+1],recognition[CFG_BYTES+1];
};
static int rec_helper_run_prepare(const struct cfg *cfg,const char *record,
        char next[CFG_BYTES+1],void *ctx) {
    (void)cfg;
    struct rec_helper_run_work *w=ctx;
    struct rec_unbind_work *op=rec_unbind_active;
    int rc=-1;rec_helper_clear();
    if(!op||ext_field_index(&schema,w->field)>=0||
       ext_field_index(&schema,CTL_RECORD_KEY)>=0||schema.nf<=0) goto done;
    if(rec_helper_catalog_load(w->catalog)||read_stored(op->owner.store,op->owner.name)<0||
       rh_original_overlay(&w->overlay)) goto done;
    /* Original run deliberately skips defaults(): script/environment defaults
     * remain the launcher's responsibility. Missing is distinct from empty. */
    strcpy(next,record);rc=0;
done:
    rec_helper_clear();return rc;
}
static int rec_helper_run_project_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        struct rec_helper_overlay *out,int dynamic_cache) {
    if(rec_unbind_active||!field||!gate||!out||(dynamic_cache!=0&&dynamic_cache!=1)) return -1;
    struct rec_helper_run_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->field=field;
    struct rec_helper_catalog cache={.dir=-1,.gate=gate,.gate_ctx=gate_ctx};
    w->catalog=dynamic_cache?&cache:NULL;
    struct rec_unbind_receipt receipt;
    int rc=rec_unbind_apply_prepared_loaded(scripts,parent,entry,name,revision,field,
        "{}",2,NULL,0,0,1,resolve,ready,model_ctx,audit,audit_ctx,
        dynamic_cache?rec_helper_catalog_gate:gate,dynamic_cache?&cache:gate_ctx,
        wake,locks,provider,w->ctl,w->recognition,&receipt,rec_helper_run_prepare,w);
    /* Only an observation, including secrets, to a trusted local consumer.
     * NEVER hand this to public show/HTTP/logs or treat it as an exec grant.
     * As with show, provider release is outside the locked observation. */
    if(!rc) memcpy(out,&w->overlay,sizeof(*out));
    rec_helper_catalog_release(&cache);
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
