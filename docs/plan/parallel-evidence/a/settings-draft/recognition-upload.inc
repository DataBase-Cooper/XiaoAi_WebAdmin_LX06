/* A-05 HOST ONLY. Original HTTP bundle/lock/catalog, already parsed defaults,
 * original record/recognition validator. No new store/parser/permission owner.
 * Include after recognition-owner.inc and ctl-web-review-bundle.inc. */
#if !defined(LX06_RECOGNITION_UPLOAD_FIXTURE) || !defined(LX06_WEB_REVIEW_BUNDLE_FIXTURE)
#error "recognition upload is fixture-only"
#endif
struct rec_upload_owner {
    struct web_review_bundle_owner bundle;
    const char *field;
    rec_resolve_prompt resolve;
    rec_model_ready ready;
    void *model_ctx;
};
struct rec_upload_lease {
    struct rec_upload_owner owner;
    void *external;
};
/* ext_read's sole input operation is redirected to the exact retained source.
 * The generated function body is pinned, not a rewritten schema parser. */
static const unsigned char *rec_upload_bytes;
static size_t rec_upload_size;
static ssize_t rec_upload_pread(int fd,void *out,size_t n,off_t offset) {
    if(fd!=-1||offset||!rec_upload_bytes) return -1;
    if(n>rec_upload_size) n=rec_upload_size;
    memcpy(out,rec_upload_bytes,n);return (ssize_t)n;
}
#include "recognition-upload-schema.generated.h"
static void *rec_upload_acquire(void *scope,void *ctx) {
    const struct rec_upload_owner *owner=ctx;
    struct rec_upload_lease *s=calloc(1,sizeof(*s));
    if(!s) return NULL;
    s->owner=*owner;
    s->external=owner->bundle.acquire(scope,owner->bundle.context);
    if(!s->external) {rec_owner_wipe(s,sizeof(*s));free(s);return NULL;}
    return s;
}
/* The ORIGINAL external lease MUST include the model/config/permission/wake
 * dependencies used by resolve/ready. It remains mandatory through every
 * guarded rename. This adapter does not mint a model readiness lease. */
static int rec_upload_current(void *lease,void *ctx) {
    (void)ctx;struct rec_upload_lease *s=lease;
    return s->owner.bundle.current(s->external,s->owner.bundle.context);
}
static int rec_upload_release(void *lease,void *ctx) {
    (void)ctx;struct rec_upload_lease *s=lease;
    int rc=s->owner.bundle.release(s->external,s->owner.bundle.context);
    rec_owner_wipe(s,sizeof(*s));free(s);return rc;
}
static struct rec_upload_lease *rec_upload_active(void) {
    return web_bundle?web_bundle->lease:NULL;
}
static int rec_upload_session(const char *name,const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;struct rec_upload_lease *s=rec_upload_active();
    return s?s->owner.bundle.peer_session(name,app,kind,s->owner.bundle.context):-1;
}
static int rec_upload_consume(const char *name,const struct cfg *defaults,
        const struct cfg *effective,const struct cfg_metadata *metadata,
        const struct cfg_bridge_app *app,const struct decl_table *table,void *ctx) {
    (void)ctx;struct rec_upload_lease *s=rec_upload_active();
    struct web_writer_call *o=web_active;
    if(!s||!o||!o->catalog||rec_upload_bytes||web_writer_current()) return -1;
    const unsigned char *bytes=NULL;size_t length=0;
    const struct wc_blob *record=NULL;
    if(!strcmp(name,o->name)) {
        bytes=o->data;length=o->length;record=&o->catalog->target_record;
    } else for(size_t i=0;i<o->catalog->count;i++) {
        const struct wc_entry *e=&o->catalog->entries[i];
        if(strcmp(name,e->name)) continue;
        const struct ctl_revision *r=e->copies[0]?e->copies[0]:e->copies[1];
        bytes=(const unsigned char *)r->bytes;length=r->size;record=&e->record;break;
    }
    if(!bytes||!record||record->size>CFG_BYTES||
       (record->present&&memchr(record->bytes,0,record->size))) return -1;
    struct rec_upload_work {
        struct ext_schema saved;
        char before[CFG_BYTES+1],after[CFG_BYTES+1];
    } *w=calloc(1,sizeof(*w));
    if(!w) return -1;
    memcpy(&w->saved,&schema,sizeof(schema));memset(&schema,0,sizeof(schema));
    rec_upload_bytes=bytes;rec_upload_size=length;
    int ext=rec_upload_ext_read(-1,&schema);
    rec_upload_bytes=NULL;rec_upload_size=0;
    int rc=-1;
    const char *raw=record->present?(const char *)record->bytes:"{}";
    /* NULL is the script-wide entry check AND every App, never a guessed App.
     * Reuse the SAME full cfg supplied by the original declaration visitor. */
    if(ext<0||rec_owner_project(defaults,raw,s->owner.field,NULL,
            s->owner.resolve,s->owner.ready,s->owner.model_ctx,w->before)||
       web_writer_current()) goto done;
    /* Restore singleton before handing control to another existing consumer. */
    memcpy(&schema,&w->saved,sizeof(schema));
    if(s->owner.bundle.consume(name,defaults,effective,metadata,app,table,s->owner.bundle.context)||
       web_writer_current()) goto done;
    memset(&schema,0,sizeof(schema));rec_upload_bytes=bytes;rec_upload_size=length;
    ext=rec_upload_ext_read(-1,&schema);rec_upload_bytes=NULL;rec_upload_size=0;
    if(ext<0||rec_owner_project(defaults,raw,s->owner.field,NULL,
            s->owner.resolve,s->owner.ready,s->owner.model_ctx,w->after)||
       strcmp(w->before,w->after)||web_writer_current()) goto done;
    rc=0;
done:
    memcpy(&schema,&w->saved,sizeof(schema));rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
static int rec_upload_finish(void *scope,void *lease,void *ctx) {
    (void)ctx;struct rec_upload_lease *s=lease;
    return s->owner.bundle.finish(scope,s->external,s->owner.bundle.context);
}
int rec_web_upload_review(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *context) {
    const struct rec_upload_owner *owner=context;
    if(!owner||!owner->field||!ext_ident(owner->field)||!strcmp(owner->field,CTL_RECORD_KEY)||
       !owner->bundle.acquire||!owner->bundle.current||!owner->bundle.release||
       !owner->bundle.peer_session||!owner->bundle.consume||!owner->bundle.finish) return -1;
    struct web_review_bundle_owner bundle=owner->bundle;
    bundle.acquire=rec_upload_acquire;bundle.current=rec_upload_current;bundle.release=rec_upload_release;
    bundle.peer_session=rec_upload_session;bundle.consume=rec_upload_consume;bundle.finish=rec_upload_finish;
    bundle.context=context;
    return web_upload_review_bundle(scope,operation,name,data,length,&bundle);
}
