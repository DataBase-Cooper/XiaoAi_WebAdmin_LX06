/* Private synchronous consumer of the ORIGINAL web writer review hook.
 * Include after ctl-web-writer.inc. No production route, permission or caps
 * implementation. All translation units must use the same widened cfg ABI. */
#if !defined(LX06_WEB_DECLARATION_REVIEW_FIXTURE) || !defined(LX06_REV11_UPLOAD_FIXTURE) || !defined(LX06_REV11_TEMPLATE_FIXTURE)
#error "complete declaration review is fixture-only"
#endif
#include "declaration-reader.h"

struct web_declaration_summary {
    size_t header_bytes, apps_reviewed;
    size_t max_candidates[DECL_SCOPES];
};
/* Session kind MUST come from the owner; never infer it from App/audio.
 * Both callbacks borrow immutable objects only for this synchronous call.
 * Review must consume the complete table, including original CTL rows, and
 * use the existing caps/conflict boundaries. Zero alone grants no runtime
 * authority. No pointers or secret-bearing objects escape in the summary. */
typedef int (*web_declaration_session)(const char *app, enum cfg_session_kind *kind, void *ctx);
typedef int (*web_declaration_review)(const char *script, const struct cfg *defaults,
    const struct cfg *effective, const struct cfg_metadata *metadata,
    const struct cfg_bridge_app *app, const struct decl_table *table, void *ctx);
/* Optional synchronous admission of the SAME parsed header extent. No second
 * cfg parse; callback must not retain or mutate the borrowed bytes/object. */
typedef int (*web_declaration_header)(void *scope,const char *script,
    const unsigned char *data,size_t length,size_t header_bytes,
    const struct cfg *defaults,void *ctx);
static int web_declaration_reviewing;

static int web_writer_review_declaration_full(void *scope,web_declaration_header header,void *header_ctx,
        web_declaration_session session,
        web_declaration_review review, void *ctx, struct web_declaration_summary *out) {
    struct web_writer_call *c=web_active;
    if(web_declaration_reviewing||!c||scope!=c->scope||c->operation!=1||
       !session||!review||!out||web_writer_current()) return -1;
    struct declaration_review_state {
        struct cfg defaults,effective;
        struct ctl_map overrides;
        struct decl_table table;
        struct cfg_metadata metadata;
        struct cfg_bridge_app app;
        char record[CFG_BYTES+1],current[CFG_BYTES+1];
        struct web_declaration_summary summary;
    } *s=calloc(1,sizeof(*s));
    if(!s) return -1;
    web_declaration_reviewing=1;
    int rc=-1,store=ctl_writer_store(scope);
    /* c->data is already the original writer's CR-normalized exact candidate.
     * Parse ONCE, then use that same cfg for every App and overlay. ELF stays
     * outside this bridge declaration consumer; legacy upload is unchanged. */
    if(store<0||(c->length>=4&&!memcmp(c->data,"\177ELF",4))||
       cfg_parse_script((const char *)c->data,c->length,&s->defaults,&s->summary.header_bytes)||
       (header&&(header(scope,c->name,c->data,c->length,s->summary.header_bytes,&s->defaults,header_ctx)||
                 web_writer_current()))||
       cfg_store_read(store,c->name,s->record)<0||ctl_stored_map(s->record,&s->overrides)||
       ctl_effective(&s->defaults,&s->overrides,&s->effective)||
       cfg_metadata_view(&s->effective,&s->metadata)||
#ifndef LX06_RECOGNITION_UPLOAD_FIXTURE
       !s->effective.app_count||
#endif
       web_writer_current()) goto done;
#ifdef LX06_RECOGNITION_UPLOAD_FIXTURE
    if(!s->effective.app_count) {
        if(decl_compile_channels(&s->effective,&s->table)||
           review(c->name,&s->defaults,&s->effective,&s->metadata,NULL,&s->table,ctx)||
           web_writer_current()) goto done;
        for(int j=0;j<DECL_SCOPES;j++) s->summary.max_candidates[j]=s->table.count[j];
    }
#endif
    for(size_t i=0;i<s->effective.app_count;i++) {
        const char *app=cfg_bridge_app_name(&s->effective,i);
        enum cfg_session_kind kind=(enum cfg_session_kind)-1;
        if(!app||session(app,&kind,ctx)||web_writer_current()||
           cfg_bridge_app_view(&s->effective,app,kind,&s->app)||
           decl_compile(&s->effective,app,&s->table)||web_writer_current()||
           review(c->name,&s->defaults,&s->effective,&s->metadata,&s->app,&s->table,ctx)||
           web_writer_current()) goto done;
        for(int j=0;j<DECL_SCOPES;j++)
            if(s->table.count[j]>s->summary.max_candidates[j])
                s->summary.max_candidates[j]=s->table.count[j];
        s->summary.apps_reviewed++;
    }
    /* A callback must not change the borrowed record behind the same lock.
     * Detect observed edits and recheck the original scope after reading.
     * This is not an identity lease or a final-syscall race guarantee. */
    if(cfg_store_read(store,c->name,s->current)<0||strcmp(s->record,s->current)||
       web_writer_current()) goto done;
    *out=s->summary; rc=0;
done:
    { volatile unsigned char *p=(volatile unsigned char *)s;
      for(size_t i=0;i<sizeof(*s);i++) p[i]=0; }
    free(s); web_declaration_reviewing=0;
    return rc;
}
int web_writer_review_declaration(void *scope,web_declaration_session session,
        web_declaration_review review,void *ctx,struct web_declaration_summary *out) {
    return web_writer_review_declaration_full(scope,NULL,NULL,session,review,ctx,out);
}
