/* Private composite review for the existing HTTP upload adapter. Include
 * after ctl-web-declaration-review.inc. No production route or caps policy. */
#if !defined(LX06_WEB_UPLOAD_DECLARATION_FIXTURE) || !defined(LX06_WEB_DECLARATION_REVIEW_FIXTURE)
#error "upload complete declaration consumer is fixture-only"
#endif
struct web_upload_declaration_owner {
    web_writer_review original;
    web_declaration_session session;
    web_declaration_review declaration;
    void *context;
    struct web_declaration_summary *summary;
};
static int upload_declaration_reviewing;
/* Pass directly as the existing mandatory web_writer_review callback. The
 * original admission/review remains mandatory, including keeper/root policy.
 * Summary is an audit observation only, NEVER a save or execution receipt.
 * Callback objects and exact candidate bytes are synchronous immutable loans. */
static int web_upload_review_declaration_full(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *context,web_declaration_header header,void *header_ctx) {
    struct web_writer_call *c=web_active;
    const struct web_upload_declaration_owner *owner=context;
    if(upload_declaration_reviewing||!owner||!c||scope!=c->scope||operation!=1||
       c->operation!=operation||name!=c->name||data!=c->data||length!=c->length||
       !owner->original||!owner->session||!owner->declaration||!owner->summary||
       web_writer_current()) return -1;
    /* Freeze callback selection before entering any external owner. */
    const struct web_upload_declaration_owner call=*owner;
    struct web_declaration_summary summary;
    upload_declaration_reviewing=1;
    int rc=-1;
    if(call.original(scope,operation,name,data,length,call.context)||
       web_writer_current()||
       web_writer_review_declaration_full(scope,header,header_ctx,call.session,call.declaration,
                                     call.context,&summary)||
       web_writer_current()) goto done;
    *call.summary=summary;
    rc=0;
done:
    { volatile unsigned char *p=(volatile unsigned char *)&summary;
      for(size_t i=0;i<sizeof(summary);i++) p[i]=0; }
    upload_declaration_reviewing=0;
    return rc;
}
int web_upload_review_declaration(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *context) {
    return web_upload_review_declaration_full(scope,operation,name,data,length,context,NULL,NULL);
}
