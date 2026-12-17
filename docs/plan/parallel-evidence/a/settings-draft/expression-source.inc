/* A-owned HOST ONLY. Compose the existing retained source and guarded WINDOW.
 * Include after ctl-bound-source.inc. No new parser, lock or lease service. */
#ifndef LX06_EXPRESSION_SOURCE_FIXTURE
#error "expression retained source is fixture-only"
#endif
#include "expression-guard.h"
struct expr_source {
    struct bound_source *source;
    struct decl_expr_guard *window;
    bound_current current;
    void *context;
    int revoked;
};
static int expr_source_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    struct expr_source *s=ctx;
    if(s->revoked || bound_source_current(s->source,name,owner,epoch)) goto bad;
    if(s->current(s->context,name,owner,epoch) || s->revoked ||
       bound_source_current(s->source,name,owner,epoch)) goto bad;
    return 0;
bad:
    s->revoked=1; return -1;
}
static void expr_source_close(struct expr_source *s) {
    if(!s) return;
    /* Reader callbacks may still consult source: this order is mandatory. */
    decl_expr_guard_close(s->window);
    bound_source_release(s->source);
    bound_source_erase(s,sizeof(*s));free(s);
}
/* Caller enters the ORIGINAL settings writer scope before any wake lock.
 * The original reviewer must accept the same effective cfg. Owner callbacks
 * and ASR contexts outlive s. Single-threaded; close after calls return only. */
static struct expr_source *expr_source_open(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current,void *context,const struct lx06_listen_asr *asr,uint64_t now) {
    if(!current) return NULL;
    struct expr_source *s=calloc(1,sizeof(*s));if(!s) return NULL;
    s->current=current;s->context=context;
    s->source=bound_source_acquire(scope,scripts,path,name,owner,epoch,review,review_ctx);
    if(!s->source) goto bad;
    s->window=decl_expr_guard_open(bound_source_resolve,s->source,app,name,source,wake_text,
        owner,epoch,expr_source_current,s,asr,now);
    if(!s->window) goto bad;
    return s;
bad:
    expr_source_close(s);return NULL;
}
