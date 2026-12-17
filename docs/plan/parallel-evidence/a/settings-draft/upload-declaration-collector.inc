/* A-05 HOST ONLY. Consume existing bundle loans with their SAME retained
 * record. Include after ctl-web-review-bundle.inc; no capture/parse/lease. */
#if !defined(LX06_UPLOAD_DECLARATION_COLLECTOR_FIXTURE) || !defined(LX06_WEB_REVIEW_BUNDLE_FIXTURE)
#error "upload declaration collector is fixture-only"
#endif
typedef int (*upload_declaration_copy)(const char *,const struct cfg *,
    const struct decl_table *,const char *,size_t,void *);
struct udc_call { int failed; };
static struct udc_call *udc_active;
int upload_declaration_current(void) {
    struct web_review_bundle *b=web_bundle;
    if(!b||!web_active||b->writer!=web_active||!web_active->catalog||
       b->acquiring||b->checking||b->ending||b->failed||b->accepted||
       (udc_active&&udc_active->failed)) return -1;
    return web_writer_current();
}
/* name/cfg/table are immutable synchronous loans from bundle.consume only.
 * The trusted original consumer must pass the exact visitor objects, never
 * arbitrary pointers. Copies must be complete before this function returns. */
int upload_declaration_collect(const char *name,const struct cfg *cfg,
        const struct decl_table *table,upload_declaration_copy copy,void *ctx) {
    if(udc_active) {udc_active->failed=1;return -1;}
    if(!name||!cfg||!table||table->source!=cfg||!copy||upload_declaration_current()) return -1;
    struct udc_call call={0};udc_active=&call;
    const struct web_declaration_catalog *c=web_active->catalog;
    const struct wc_blob *record=NULL;
    if(!strcmp(name,web_active->name)) record=&c->target_record;
    else for(size_t i=0;i<c->count;i++)
        if(!strcmp(name,c->entries[i].name)) {record=&c->entries[i].record;break;}
    int rc=-1;
    if(!record||record->size>CFG_BYTES||
       (record->present&&memchr(record->bytes,0,record->size))) goto done;
    const char *raw=record->present?(const char *)record->bytes:"{}";
    size_t length=record->present?record->size:2;
    if(copy(name,cfg,table,raw,length,ctx)||upload_declaration_current()||call.failed) goto done;
    rc=0;
done:
    udc_active=NULL;return rc;
}
