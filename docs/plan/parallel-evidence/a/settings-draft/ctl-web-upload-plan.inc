/* Original raw 8KiB plan vs normalized 8KiB scan vs unique full header.
 * Private synchronous host experiment; NEVER grants execution or changes the
 * original plan. Include after ctl-web-upload-header.inc and original helpers. */
#if !defined(LX06_UPLOAD_PLAN_FIXTURE) || !defined(LX06_UPLOAD_HEADER_FIXTURE)
#error "upload plan comparison is fixture-only"
#endif
struct web_upload_plan_observation {
    unsigned raw_flags,normalized_flags,header_flags;
    unsigned original_marker_flags,original_profile_flags,query_added_flags;
    int run_requested;
};
struct web_upload_plan_owner {
    struct web_upload_header_owner header;
    struct web_upload_plan_observation *observation;
};
static struct {
    char name[65];
    unsigned char *normalized;
    size_t length;
    struct web_upload_plan_observation observed;
    int active,reviewing,approved;
} upload_plan;

static void upload_plan_erase(void *p,size_t n) {
    volatile unsigned char *v=p;while(n--) *v++=0;
}
static int web_upload_plan_begin(const struct web_upload_candidate *candidate,
        const unsigned char *snapshot) {
    if(upload_plan.active||!candidate||!snapshot||!candidate->length||
       !app_name_safe(candidate->name)||
       (candidate->length>=4&&!memcmp(snapshot,"\177ELF",4))) return -1;
    /* The original preflight is the sole source of query/run/profile choices.
     * Difference with its raw marker scan records query-added root bits;
     * compare the raw/normalized/header layers separately so query cannot
     * conceal a declaration disagreement. No second query parser. */
    unsigned raw=app_marker_flags(snapshot,candidate->length);
    unsigned added=candidate->marker_flags&~raw;
    if((candidate->marker_flags&raw)!=raw||
       (added&~(APP_RUN_ROOT|APP_INSTALL_ROOT))||
       (candidate->run_flags&~APP_RESIDENT)||
       (candidate->run_requested!=0&&candidate->run_requested!=1)) return -1;
    size_t length=0;
    unsigned char *normalized=app_upload_crstrip(snapshot,candidate->length,&length);
    if(!normalized||!length) { free(normalized);return -1; }
    strcpy(upload_plan.name,candidate->name);
    upload_plan.normalized=normalized;upload_plan.length=length;
    upload_plan.observed=(struct web_upload_plan_observation){
        .raw_flags=raw,.normalized_flags=app_marker_flags(normalized,length),
        .original_marker_flags=candidate->marker_flags,
        .original_profile_flags=candidate->run_flags,.query_added_flags=added,
        .run_requested=candidate->run_requested};
    upload_plan.active=1;return 0;
}
static void web_upload_plan_end(void) {
    if(upload_plan.normalized) {
        upload_plan_erase(upload_plan.normalized,upload_plan.length);
        free(upload_plan.normalized);
    }
    upload_plan_erase(&upload_plan,sizeof(upload_plan));
}
static int upload_plan_current(void *scope,const char *name,
        const unsigned char *data,size_t length) {
    struct web_writer_call *c=web_active;
    return !upload_plan.active||!c||scope!=c->scope||c->operation!=1||
        name!=c->name||data!=c->data||length!=c->length||
        strcmp(name,upload_plan.name)||length!=upload_plan.length||
        memcmp(data,upload_plan.normalized,length)||web_writer_current()?-1:0;
}
struct upload_plan_review_call {
    struct web_upload_plan_owner owner;
    struct web_upload_plan_observation observed;
    int compared;
};
static int web_upload_plan_ready(void *scope,const char *name,
        const unsigned char *data,size_t length) {
    return !upload_plan.approved||upload_plan_current(scope,name,data,length)?-1:0;
}
static int upload_plan_header(void *scope,const char *name,const unsigned char *data,
        size_t length,size_t extent,const struct cfg *defaults,void *context) {
    struct upload_plan_review_call *call=context;
    if(!call||extent>length||extent>CFG_DECL_BYTES||
       upload_plan_current(scope,name,data,length)) return -1;
    call->observed=upload_plan.observed;
    call->observed.header_flags=upload_header_marker_flags(data,extent);
    /* Refuse BOTH directions of disagreement, including body-only flags,
     * partial-line matches at 8192, CR normalization and a late full-header
     * declaration. Never silently upgrade root/session/resident policy. */
    if(call->observed.raw_flags!=call->observed.normalized_flags||
       call->observed.normalized_flags!=call->observed.header_flags) return -1;
    if(upload_full_header(scope,name,data,length,extent,defaults,&call->owner.header)||
       upload_plan_current(scope,name,data,length)) return -1;
    call->compared=1;return 0;
}
int web_upload_review_plan(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *context) {
    const struct web_upload_plan_owner *owner=context;
    if(upload_plan.reviewing||upload_plan.approved||!owner||!owner->observation||operation!=1||
       !owner->header.official||!owner->header.policy||
       upload_plan_current(scope,name,data,length)) return -1;
    struct upload_plan_review_call call={.owner=*owner};
    struct web_declaration_summary summary;
    if(!call.owner.header.base.summary) return -1;
    /* Publish both audit outputs only after the entire original/declaration
     * owner chain succeeds. The actual save outcome is still independent. */
    struct web_declaration_summary *out=call.owner.header.base.summary;
    call.owner.header.base.summary=&summary;
    upload_plan.reviewing=1;
    int rc=web_upload_review_declaration_full(scope,operation,name,data,length,
        &call.owner.header.base,upload_plan_header,&call);
    if(!rc&&call.compared&&!upload_plan_current(scope,name,data,length)) {
        upload_plan.approved=1;
        *out=summary;*call.owner.observation=call.observed;
    } else rc=-1;
    upload_plan_erase(&summary,sizeof(summary));
    upload_plan_erase(&call,sizeof(call));
    upload_plan.reviewing=0;return rc;
}
