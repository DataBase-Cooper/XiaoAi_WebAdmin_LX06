/* A-05 HOST ONLY. Original runtime admission in the SAME locked handoff.
 * Include after recognition-extension-handoff.inc. No start/stop, writer,
 * transport, second parser or permission surviving the synchronous borrow. */
#ifndef LX06_RECOGNITION_EXTENSION_ADMISSION_FIXTURE
#error "extension admission is fixture-only"
#endif
#include "extension-admission.generated.h"
struct rec_extension_admission {
    char name[65];
    ctl_owner_gate gate;
    void *ctx;
    int failed,checking;
    /* Optional HOST phase owner. Default preserves exact idle admission.
     * Installed only by the scoped running rehearsal; released after unwind. */
    int (*phase_gate)(const char *,void *);
    void (*phase_release)(void *);
    void *phase_ctx;
};
static int rec_extension_admission_check(struct rec_extension_admission *w) {
    return w->phase_gate?w->phase_gate(w->name,w->phase_ctx):rex_original_admission(w->name);
}
static struct rec_extension_admission *rec_extension_admission_active;
static int rec_extension_admission_gate(void *ctx) {
    struct rec_extension_admission *w=ctx;
    if(w!=rec_extension_admission_active||w->failed||w->checking) return -1;
    w->checking=1;
    /* The original switch/deploy/forced-keeper checks surround the external
     * callback too. One observed refusal permanently closes this attempt.
     * Original status failure NEVER uses keeper_last as an idle admission. */
    int rc=rec_extension_admission_check(w)||w->gate(w->ctx)||
        rec_extension_admission_check(w);
    w->checking=0;
    if(rc) w->failed=1;
    return rc?-1:0;
}
static int rec_extension_admission_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,const char *raw,size_t length,int preview,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        rec_extension_consume consume,void *consume_ctx,
        struct rec_extension_handoff_receipt *receipt,int dynamic_cache) {
    if(rec_extension_admission_active||rec_unbind_active||!gate||!app_name_safe(name)) return -1;
    struct rec_extension_admission w={.gate=gate,.ctx=gate_ctx};
    strcpy(w.name,name);rec_extension_admission_active=&w;
    int rc=rec_extension_handoff_loaded(scripts,parent,entry,w.name,revision,field,raw,length,preview,
        resolve,ready,model_ctx,audit,audit_ctx,rec_extension_admission_gate,&w,
        wake,locks,provider,consume,consume_ctx,receipt,dynamic_cache);
    if(w.phase_release) w.phase_release(w.phase_ctx);
    rec_extension_admission_active=NULL;
    rec_owner_wipe(&w,sizeof(w));return rc;
}
