/* A-owned synchronous HOST ONLY. Compose the existing full catalog, full
 * header/plan reviewer and EXTERNAL dependency lease under the original lock.
 * No dependency provider, parser, matcher, caps validator or product route.
 * Include after ctl-web-upload-plan.inc and ctl-web-declaration-catalog.inc. */
#if !defined(LX06_WEB_REVIEW_BUNDLE_FIXTURE) || !defined(LX06_UPLOAD_PLAN_FIXTURE) || !defined(LX06_WEB_DECLARATION_CATALOG_FIXTURE)
#error "complete review bundle is fixture-only"
#endif
struct web_review_bundle_receipt {
    int audit_accepted, managed_result, release_failed;
};
struct web_review_bundle_owner {
    struct web_upload_plan_owner plan;
    web_catalog_session peer_session;
    /* consume sees EVERY peer and target App, in native declaration order.
     * Copies only; all pointers are immutable synchronous loans. */
    web_declaration_review consume;
    void *(*acquire)(void *scope,void *ctx);
    int (*current)(void *lease,void *ctx); /* zero ONLY while the lease is valid */
    int (*release)(void *lease,void *ctx); /* once for every non-NULL acquire */
    int (*finish)(void *scope,void *lease,void *ctx); /* one aggregate analysis */
    void *context;
    struct web_catalog_summary *catalog;
    struct web_review_bundle_receipt *receipt;
};
struct web_review_bundle {
    struct web_writer_call *writer;
    struct web_review_bundle_owner owner;
    void *lease;
    int acquiring,checking,ending,failed,accepted,original_done;
};
static int web_review_bundle_current(void) {
    struct web_review_bundle *b=web_bundle;
    if(!b) return 0;
    if(!web_active||b->writer!=web_active||b->ending||b->failed||b->checking) {
        b->failed=1;return -1;
    }
    /* acquire must clean up its own partially acquired resources on NULL.
     * No lease callback may recurse into native writer/current/close. */
    if(b->acquiring) return 0;
    if(!b->lease) { b->failed=1;return -1; }
    b->checking=1;
    int rc=b->owner.current(b->lease,b->owner.context);
    b->checking=0;
    if(rc||b->failed) { b->failed=1;return -1; }
    return 0;
}
static int web_review_bundle_ready(void) {
    if(!web_active) return -1;
    if(web_active->operation!=1) return 0;
    return !web_bundle||!web_bundle->accepted||web_review_bundle_current()?-1:0;
}
static void web_review_bundle_end(int managed) {
    struct web_review_bundle *b=web_bundle;
    if(!b) return;
    b->ending=1;
    int failed=b->lease?b->owner.release(b->lease,b->owner.context):0;
    /* No post-commit current(): cancellation/release cannot undo a rename.
     * A separate receipt preserves the real managed result, including partial
     * failure, even if cleanup failed. The caller MUST inspect both. */
    *b->owner.receipt=(struct web_review_bundle_receipt){b->accepted,managed,failed!=0};
    upload_plan_erase(b,sizeof(*b));free(b);web_bundle=NULL;
}
static int bundle_peer_session(const char *script,const char *app,
        enum cfg_session_kind *kind,void *ctx) {
    struct web_review_bundle *b=ctx;
    if(web_writer_current()) return -1;
    int rc=b->owner.peer_session(script,app,kind,b->owner.context);
    return rc||web_writer_current()?-1:0;
}
static int bundle_consume(const char *name,const struct cfg *defaults,
        const struct cfg *effective,const struct cfg_metadata *metadata,
        const struct cfg_bridge_app *app,const struct decl_table *table,void *ctx) {
    struct web_review_bundle *b=ctx;
    if(web_writer_current()) return -1;
    int rc=b->owner.consume(name,defaults,effective,metadata,app,table,b->owner.context);
    return rc||web_writer_current()?-1:0;
}
static int bundle_target_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    struct web_review_bundle *b=ctx;
    if(web_writer_current()) return -1;
    int rc=b->owner.plan.header.base.session(app,kind,b->owner.plan.header.base.context);
    return rc||web_writer_current()?-1:0;
}
static int bundle_target_review(const char *name,const struct cfg *defaults,
        const struct cfg *effective,const struct cfg_metadata *metadata,
        const struct cfg_bridge_app *app,const struct decl_table *table,void *ctx) {
    struct web_review_bundle *b=ctx;
    /* Preserve the required original per-App owner as well as the common
     * report consumer. Neither callback is a runtime authorization. */
    if(web_writer_current()||b->owner.plan.header.base.declaration(name,defaults,effective,
            metadata,app,table,b->owner.plan.header.base.context)||web_writer_current()) return -1;
    return bundle_consume(name,defaults,effective,metadata,app,table,b);
}
static int bundle_original(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *ctx) {
    struct web_review_bundle *b=ctx;
    return !b->original_done||operation!=1||
        upload_plan_current(scope,name,data,length)?-1:0;
}
static int bundle_official(void *scope,int *enabled,void *ctx) {
    struct web_review_bundle *b=ctx;
    return b->owner.plan.header.official(scope,enabled,b->owner.plan.header.base.context);
}
static int bundle_policy(void *scope,const char *name,const unsigned char *data,
        size_t length,size_t extent,unsigned flags,void *ctx) {
    struct web_review_bundle *b=ctx;
    return b->owner.plan.header.policy(scope,name,data,length,extent,flags,
                                     b->owner.plan.header.base.context);
}
int web_upload_review_bundle(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *context) {
    const struct web_review_bundle_owner *o=context;
    struct web_writer_call *c=web_active;
    if(web_bundle||!c||operation!=1||scope!=c->scope||c->catalog||
       !o||!o->peer_session||!o->consume||!o->acquire||!o->current||!o->release||
       !o->finish||!o->catalog||!o->receipt||!o->plan.observation||
       !o->plan.header.base.original||!o->plan.header.base.session||
       !o->plan.header.base.declaration||!o->plan.header.base.summary||
       !o->plan.header.official||!o->plan.header.policy||
       upload_plan_current(scope,name,data,length)) return -1;
    struct web_review_bundle *b=calloc(1,sizeof(*b));if(!b) return -1;
    b->writer=c;b->owner=*o;b->acquiring=1;web_bundle=b;
    b->lease=b->owner.acquire(scope,b->owner.context);b->acquiring=0;
    if(web_writer_current()||b->owner.plan.header.base.original(scope,operation,
            name,data,length,b->owner.plan.header.base.context)||web_writer_current()) return -1;
    b->original_done=1;
    if(web_catalog_begin(scope)) return -1;
    struct web_catalog_summary catalog;
    if(web_catalog_visit(scope,bundle_peer_session,bundle_consume,b,&catalog)) return -1;
    struct web_declaration_summary summary;
    struct web_upload_plan_observation observed;
    struct web_upload_plan_owner plan=b->owner.plan;
    plan.header.base.original=bundle_original;plan.header.base.session=bundle_target_session;
    plan.header.base.declaration=bundle_target_review;plan.header.base.context=b;
    plan.header.base.summary=&summary;plan.observation=&observed;
    plan.header.official=bundle_official;plan.header.policy=bundle_policy;
    int rc=web_upload_review_plan(scope,operation,name,data,length,&plan);
    if(!rc) rc=b->owner.finish(scope,b->lease,b->owner.context);
    if(!rc) rc=web_writer_current();
    if(!rc) {
        b->accepted=1;
        *b->owner.plan.header.base.summary=summary;
        *b->owner.plan.observation=observed;
        *b->owner.catalog=catalog;
    }
    upload_plan_erase(&summary,sizeof(summary));
    upload_plan_erase(&observed,sizeof(observed));
    upload_plan_erase(&plan,sizeof(plan));
    return rc?-1:0;
}
