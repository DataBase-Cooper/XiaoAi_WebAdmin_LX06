/* Included after expression-window.inc in the ONE declaration-reader TU. */
#include "expression-guard.h"
struct decl_expr_guard {
    struct decl_expr_window *inner;
    struct wt1_dispatch delivery;
    struct decl_expr_control control;
    bound_current current;
    void *context;
    int busy, cancelled, ready, processed, failed;
};
static void expr_guard_revoke(struct decl_expr_guard *g, uint64_t now) {
    g->cancelled=1; g->ready=0;
    decl_expr_window_cancel(g->inner,now);
    expr_window_wipe(&g->control,sizeof(g->control));
}
static int expr_guard_check(struct decl_expr_guard *g, uint64_t now) {
    if(g->cancelled) { expr_guard_revoke(g,now); return -1; }
    /* busy is already held over the callback and its synchronous reentry. */
    if(g->current(g->context,g->delivery.script,g->delivery.owner,g->delivery.epoch) ||
       g->cancelled) { expr_guard_revoke(g,now); return -1; }
    return 0;
}
static void expr_guard_cancelled_out(struct lx06_listen_outcome *out) {
    if(out) {
        memset(out,0,sizeof(*out)); out->status=LX06_LISTEN_CANCELLED;
        out->match.index=-1; out->branch=-1;
    }
}
struct decl_expr_guard *decl_expr_guard_open(bound_resolve resolve, void *resolve_ctx,
    const char *app, const char *script, const char *source, const char *wake_text,
    uint64_t owner, uint64_t epoch, bound_current current, void *ctx,
    const struct lx06_listen_asr *asr, uint64_t now) {
    if(!resolve || !current || !app || !asr) return NULL;
    size_t n=strnlen(app,81);
    if(!n || n>80) return NULL;
    char selected_app[81]; memcpy(selected_app,app,n+1);
    struct decl_expr_guard *g=calloc(1,sizeof(*g)); if(!g) return NULL;
    if(wt1_dispatch_legacy(&g->delivery,script,wake_text,source,owner,epoch)) goto bad;
    g->current=current; g->context=ctx; g->busy=1;
    const struct cfg *effective=NULL;
    if(expr_guard_check(g,now) ||
       resolve(resolve_ctx,g->delivery.script,owner,epoch,&effective) || !effective ||
       expr_guard_check(g,now)) goto bad;
    g->inner=decl_expr_window_open(effective,selected_app,g->delivery.script,asr,now);
    if(!g->inner || expr_guard_check(g,now)) goto bad;
    g->delivery.legacy=0; g->delivery.match.kind=LX06_MATCH_NONE;
    g->delivery.match.index=-1; g->busy=0; return g;
bad:
    decl_expr_guard_close(g); return NULL;
}
int decl_expr_guard_feed(struct decl_expr_guard *g,const void *pcm,size_t bytes,uint64_t now) {
    if(!g || g->busy || g->failed) return CFG_INVALID;
    g->busy=1; int rc=CFG_INVALID;
    if(!expr_guard_check(g,now)) {
        rc=decl_expr_window_feed(g->inner,pcm,bytes,now);
        if(expr_guard_check(g,now)) rc=CFG_INVALID;
    }
    g->busy=0; return rc;
}
int decl_expr_guard_poll(struct decl_expr_guard *g,uint64_t now,struct lx06_listen_outcome *out) {
    if(!g || g->busy || g->failed) return CFG_INVALID;
    g->busy=1;
    if(expr_guard_check(g,now)) {
        g->busy=0; expr_guard_cancelled_out(out); return 1;
    }
    struct lx06_listen_outcome value;
    int rc=decl_expr_window_poll(g->inner,now,&value);
    /* ASR open/feed/poll/close/readers can invalidate the retained source. */
    if(expr_guard_check(g,now)) {
        g->busy=0; expr_guard_cancelled_out(out); return 1;
    }
    if(rc<0) goto failed;
    if(rc && !g->processed) {
        g->processed=1;
        if(value.status==LX06_LISTEN_HIT) {
            if(decl_expr_window_take(g->inner,&g->control) ||
               wt1_dispatch_result(&g->delivery,value.text,g->inner->candidates,
                 (int)g->inner->table.count[DECL_CTL],&value.match,g->delivery.source,
                 g->delivery.owner,g->delivery.epoch)) goto failed;
            g->ready=1;
        }
    }
    g->busy=0; if(out) *out=value; return rc;
failed:
    g->failed=1; expr_guard_revoke(g,now); g->busy=0; return CFG_INVALID;
}
int decl_expr_guard_prompt_done(struct decl_expr_guard *g,int played,uint64_t now,
                                uint64_t owner,uint64_t epoch) {
    if(!g || g->busy || g->failed || owner!=g->delivery.owner || epoch!=g->delivery.epoch)
        return CFG_INVALID;
    g->busy=1; int rc=CFG_INVALID;
    if(!expr_guard_check(g,now)) {
        rc=decl_expr_window_prompt_done(g->inner,played,now);
        if(expr_guard_check(g,now)) rc=CFG_INVALID;
    }
    g->busy=0; return rc;
}
struct expr_guard_sink {
    struct decl_expr_guard *guard;
    int (*sink)(void *,const struct wt1_dispatch *,const struct decl_expr_control *);
    void *context;
};
static int expr_guard_dispatch(void *ctx,const struct wt1_dispatch *delivery) {
    struct expr_guard_sink *call=ctx;
    return call->sink(call->context,delivery,&call->guard->control);
}
int decl_expr_guard_take(struct decl_expr_guard *g,uint64_t owner,uint64_t epoch,
    int (*sink)(void *,const struct wt1_dispatch *,const struct decl_expr_control *),void *ctx) {
    if(!g || g->busy || g->failed || !g->ready || !sink ||
       owner!=g->delivery.owner || epoch!=g->delivery.epoch) return CFG_INVALID;
    g->busy=1; int rc=CFG_INVALID;
    if(!expr_guard_check(g,0)) {
        struct expr_guard_sink call={g,sink,ctx};
        g->ready=0;
        rc=wt1_dispatch_take(&g->delivery,owner,epoch,expr_guard_dispatch,&call);
        /* Do not revoke/wipe borrowed params until sink has returned. A sink
         * result is reported as-is: later cancellation cannot undo execution. */
        expr_window_wipe(&g->control,sizeof(g->control));
        if(g->cancelled) expr_guard_revoke(g,0);
    }
    g->busy=0; return rc;
}
void decl_expr_guard_cancel(struct decl_expr_guard *g,uint64_t now) {
    if(!g) return;
    g->cancelled=1;
    if(!g->busy) expr_guard_revoke(g,now);
}
void decl_expr_guard_close(struct decl_expr_guard *g) {
    if(!g) return;
    decl_expr_window_close(g->inner);
    expr_window_wipe(g,sizeof(*g)); free(g);
}
