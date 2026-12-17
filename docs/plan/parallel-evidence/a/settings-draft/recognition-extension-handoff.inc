/* A-05 HOST ONLY. Synchronous trusted runtime-owner handoff, inside the SAME
 * audited preview transaction. Include after recognition-extension-request.inc.
 * No executor, keeper/IPC call, route, writer or future execution capability.
 * Serialize callers. All callback arguments are borrowed ONLY during consume. */
#ifndef LX06_RECOGNITION_EXTENSION_HANDOFF_FIXTURE
#error "extension runtime handoff is fixture-only"
#endif
struct rec_extension_handoff {
    const char *name,*action,*raw;
    size_t length;
    const struct ext_schema *schema;
    int scripts; /* borrowed source-directory fd, never close or mutate */
    int (*current)(const struct rec_extension_handoff *);
};
typedef int (*rec_extension_consume)(const struct rec_extension_handoff *,void *);
struct rec_extension_handoff_receipt {
    int entered,consumer_result,current_failed,release_failed;
};
struct rec_extension_handoff_work {
    struct rec_extension_request_work request;
    struct rec_helper_catalog cache;
    struct ext_schema retained;
    char raw[EXT_CAP+1];
    struct rec_extension_handoff view;
    struct rec_extension_handoff_receipt receipt;
    rec_extension_consume consume;
    void *consume_ctx;
    int preview,checking,active;
};
static struct rec_extension_handoff_work *rec_extension_handoff_active;
static int rec_extension_handoff_retain(const struct ext_schema *s,const char *raw,
        size_t size,void *ctx) {
    struct rec_extension_handoff_work *w=ctx;
    /* Both tokenizer documents contain fixed token arrays and a single source
     * pointer. Rebase these pointers into the private copy; never borrow the
     * helper singleton which must be scrubbed before external audits run. */
    if(size>EXT_CAP||s->doc.source!=s->json||
       (s->options_doc.source&&s->options_doc.source!=s->options_json)) return -1;
    memcpy(&w->retained,s,sizeof(*s));
    w->retained.doc.source=w->retained.json;
    if(s->options_doc.source) w->retained.options_doc.source=w->retained.options_json;
    memcpy(w->raw,raw,size);w->raw[size]=0;
    return 0;
}
static int rec_extension_handoff_current(const struct rec_extension_handoff *view) {
    struct rec_extension_handoff_work *w=rec_extension_handoff_active;
    struct rec_unbind_work *op=rec_unbind_active;
    /* Compare identities before dereferencing the borrowed view. No callback
     * may retain it. This is a lifetime check, not a general ABA capability. */
    if(!w||!w->active||view!=&w->view||!op||op->prepare_ctx!=&w->request||
       w->checking||w->receipt.current_failed)
        return -1;
    w->checking=1;
    int rc=ctl_owner_guard(&op->owner)||ctl_writer_current(op->scope)||
        rec_helper_catalog_current(&w->cache);
    w->checking=0;
    if(rc) w->receipt.current_failed=1;
    return rc?-1:0;
}
static int rec_extension_handoff_complete(struct rec_unbind_work *op) {
    struct rec_extension_handoff_work *w=rec_extension_handoff_active;
    if(!w||op->prepare_ctx!=&w->request) return -1;
    w->view=(struct rec_extension_handoff){op->owner.name,w->request.action,w->raw,
        w->request.length,&w->retained,op->owner.scripts,rec_extension_handoff_current};
    w->active=1;
    if(rec_extension_handoff_current(&w->view)) {w->active=0;return -1;}
    if(w->preview) {w->active=0;return 0;}
    /* Entry is the irreversible reporting boundary: a consumer may have sent
     * or started work before returning ANY error. Never retry or call it twice.
     * The original runtime owner owns its own stop/cleanup and busy/UID gates. */
    w->receipt.entered=1;
    w->receipt.consumer_result=w->consume(&w->view,w->consume_ctx);
    int current=rec_extension_handoff_current(&w->view);
    w->active=0;
    op->owner.compare_loaded->record_ready=0; /* explicit reload, even on error */
    return w->receipt.consumer_result||current||w->receipt.current_failed?1:0;
}
static int rec_extension_handoff_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,const char *raw,size_t length,int preview,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        rec_extension_consume consume,void *consume_ctx,
        struct rec_extension_handoff_receipt *receipt,int dynamic_cache) {
    if(rec_unbind_active||rec_extension_handoff_active||!field||!raw||!length||length>EXT_CAP||
       !gate||!receipt||!consume||(preview!=0&&preview!=1)||
       (dynamic_cache!=0&&dynamic_cache!=1)) return -1;
    struct rec_extension_handoff_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->cache=(struct rec_helper_catalog){.dir=-1,.gate=gate,.gate_ctx=gate_ctx};
    /* Copy caller input before any gate/model/provider callback. Preparation
     * validates exactly this immutable byte sequence via the original parser. */
    memcpy(w->raw,raw,length);w->raw[length]=0;
    w->request=(struct rec_extension_request_work){.raw=w->raw,.length=length,.field=field,
        .catalog=dynamic_cache?&w->cache:NULL,
        .retain=rec_extension_handoff_retain,.retain_ctx=w};
    w->preview=preview;w->consume=consume;w->consume_ctx=consume_ctx;
    w->receipt.consumer_result=-1;
    struct rec_unbind_receipt joint;
    rec_extension_handoff_active=w;
    int rc=rec_unbind_apply_core_loaded(scripts,parent,entry,name,revision,field,
        "{}",2,NULL,0,0,1,resolve,ready,model_ctx,audit,audit_ctx,
        dynamic_cache?rec_helper_catalog_gate:gate,dynamic_cache?&w->cache:gate_ctx,
        wake,locks,provider,w->request.ctl,w->request.recognition,&joint,
        rec_extension_request_prepare,&w->request,NULL,rec_extension_handoff_complete);
    w->active=0;
    if(rc>=0) {w->receipt.release_failed=joint.release_failed;*receipt=w->receipt;}
    /* Provider release is outside the locked observation; it never receives
     * request/schema and cannot call the consumer or resurrect its view. */
    rec_extension_handoff_active=NULL;
    rec_helper_catalog_release(&w->cache);
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
