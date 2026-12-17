/* Full header admission within the ORIGINAL writer scope. Private host only.
 * Include after original marker constants and upload-header.generated.h. */
#if !defined(LX06_UPLOAD_HEADER_FIXTURE) || !defined(LX06_WEB_UPLOAD_DECLARATION_FIXTURE)
#error "complete upload header admission is fixture-only"
#endif
typedef int (*upload_header_official)(void *scope,int *enabled,void *ctx);
typedef int (*upload_header_policy)(void *scope,const char *name,
    const unsigned char *data,size_t length,size_t header_bytes,unsigned flags,void *ctx);
struct web_upload_header_owner {
    struct web_upload_declaration_owner base;
    upload_header_official official;
    upload_header_policy policy;
};
static int upload_full_header(void *scope,const char *name,const unsigned char *data,
        size_t length,size_t extent,const struct cfg *defaults,void *context) {
    const struct web_upload_header_owner *owner=context;
    (void)defaults; /* unique cfg parse already established extent and validity */
    if(!owner||!owner->official||!owner->policy||extent>length||extent>CFG_DECL_BYTES||
       web_writer_current()) return -1;
    const struct web_upload_header_owner call=*owner;
    int enabled=-1;
    if(call.official(scope,&enabled,call.base.context)||web_writer_current()||
       (enabled!=0&&enabled!=1)) return -1;
    /* Preserve original line/value/marker semantics. These renamed original
     * functions receive only the validated comment/blank header, never body.
     * The legacy preflight and original review remain mandatory and unchanged. */
    unsigned flags=upload_header_marker_flags(data,extent);
    const char *why=NULL;
    if(upload_header_exit_ok((const char *)data,extent,enabled,&why)||web_writer_current()) return -1;
    return call.policy(scope,name,data,length,extent,flags,call.base.context)||web_writer_current()?-1:0;
}
int web_upload_review_header(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *context) {
    const struct web_upload_header_owner *owner=context;
    if(!owner||!owner->official||!owner->policy) return -1;
    /* Snapshot ALL selections before the original owner can run. Reentrant
     * calls are rejected by the existing composite; snapshot is synchronous. */
    struct web_upload_header_owner call=*owner;
    return web_upload_review_declaration_full(scope,operation,name,data,length,&call.base,upload_full_header,&call);
}
