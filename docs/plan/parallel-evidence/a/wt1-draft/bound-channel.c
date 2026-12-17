#include "bound-channel.h"
#include <stdlib.h>
#include <string.h>
struct bound_channel {
    struct decl_table table;
    struct lx06_match_candidate candidates[CFG_CANDIDATES];
    struct lx06_listen_window *window;
    struct wt1_dispatch delivery;
    char script[65];
    bound_current current;
    void *ctx;
    int ready, cancelled;
};
struct bound_channel *bound_channel_resolve_open(bound_resolve resolve, void *resolve_ctx,
    const char *script, const char *source, const char *text,
    uint64_t owner, uint64_t epoch, bound_current guard, void *ctx,
    const struct lx06_listen_asr *asr, uint64_t now) {
    struct wt1_dispatch selection;
    const struct cfg *effective=NULL;
    if(!resolve || !guard || wt1_dispatch_legacy(&selection,script,text,source,owner,epoch))
        return NULL;
    /* Snapshot entry identity before callbacks; do not retain caller strings.
     * A refusal never retries lookup, selects another script or falls through
     * to the raw-header channel/legacy launch. */
    if(guard(ctx,selection.script,owner,epoch) ||
       resolve(resolve_ctx,selection.script,owner,epoch,&effective) || !effective ||
       guard(ctx,selection.script,owner,epoch)) return NULL;
    return bound_channel_open(effective,selection.script,selection.source,selection.text,
                              owner,epoch,guard,ctx,asr,now);
}
static int current(struct bound_channel *b, uint64_t now) {
    if(!b || b->cancelled) return -1;
    if(b->current(b->ctx,b->script,b->delivery.owner,b->delivery.epoch)) {
        bound_channel_cancel(b,now);return -1;
    }
    return 0;
}
struct bound_channel *bound_channel_open(const struct cfg *c,
    const char *script, const char *source, const char *text,
    uint64_t owner, uint64_t epoch, bound_current guard, void *ctx,
    const struct lx06_listen_asr *asr, uint64_t now) {
    if(!c || !guard) return NULL;
    struct bound_channel *b=calloc(1,sizeof(*b));if(!b) return NULL;
    /* Reuse original script/source/text validation without inventing a hit. */
    if(wt1_dispatch_legacy(&b->delivery,script,text,source,owner,epoch)) goto bad;
    strcpy(b->script,b->delivery.script);
    b->current=guard;b->ctx=ctx;
    if(current(b,now)) goto bad;
    const char *marker=cfg_value(c,!strcmp(source,"official")?
        "LX06-OFFICIALWAKEUP":"LX06-LOCALWAKEUP");
    if(!marker || strcmp(marker,"on")) goto bad;
    const char *local=cfg_value(c,"LX06-LOCAL-CHANNEL");
    if(!local || !*local) {
        if(current(b,now)) goto bad;
        b->ready=1;return b;
    }
    /* Only the local channel projection controls bound listening. Even an
     * old official alias mismatch remains visible to the settings reviewer;
     * it must not alter the candidate set or implicitly rewrite either key. */
    if(decl_compile_entry_channels(c,&b->table)) goto bad;
    b->table.source=NULL; /* channel candidates own all needed phrase bytes */
    size_t n=b->table.count[DECL_LOCAL];
    if(!n || n>WT1_DISPATCH_CANDIDATES) goto bad;
    for(size_t i=0;i<n;i++)
        if(decl_candidate(&b->table,DECL_LOCAL,i,b->script,&b->candidates[i])) goto bad;
    struct lx06_listen_config config={0};
    if(!asr) goto bad;
    config.asr=*asr;config.cands=b->candidates;config.cand_count=(int)n;
    cfg_channel_timing(c,&config.start_ms,&config.max_ms);
    b->delivery.legacy=0;b->delivery.match.kind=LX06_MATCH_NONE;
    b->delivery.match.index=-1;
    if(current(b,now)) goto bad;
    b->window=lx06_listen_open(&config,now);
    if(!b->window) goto bad;
    if(current(b,now)) goto bad;
    return b;
bad:
    bound_channel_close(b);return NULL;
}
int bound_channel_feed(struct bound_channel *b,const void *pcm,size_t n,uint64_t now) {
    if(current(b,now)) return -1;
    int rc=b->window?lx06_listen_feed(b->window,pcm,n,now):0;
    return current(b,now)?-1:rc;
}
int bound_channel_poll(struct bound_channel *b,uint64_t now,struct lx06_listen_outcome *out) {
    if(!b) return -1;
    if(current(b,now)) {
        if(out) { memset(out,0,sizeof(*out));out->status=LX06_LISTEN_CANCELLED;out->match.index=-1; }
        return 1;
    }
    if(!b->window) return 1;
    struct lx06_listen_outcome value;
    int done=lx06_listen_poll(b->window,now,&value);
    /* A synchronous ASR callback may revoke the owner's selection. */
    if(current(b,now)) {
        if(out) { memset(out,0,sizeof(*out));out->status=LX06_LISTEN_CANCELLED;out->match.index=-1; }
        return 1;
    }
    if(done && value.status==LX06_LISTEN_HIT && !b->ready) {
        /* Snapshot the original result. Never match/parse the final again.
         * dispatch_result supports in-place delivery and restores script. */
        if(wt1_dispatch_result(&b->delivery,value.text,b->candidates,
              (int)b->table.count[DECL_LOCAL],&value.match,b->delivery.source,
              b->delivery.owner,b->delivery.epoch)) {
            bound_channel_cancel(b,now);return -1;
        }
        b->ready=1;
    }
    if(out) *out=value;
    return done;
}
int bound_channel_prompt_done(struct bound_channel *b,int played,uint64_t now,
                              uint64_t owner,uint64_t epoch) {
    if(!b || b->delivery.owner!=owner || b->delivery.epoch!=epoch || current(b,now) || !b->window)
        return -1;
    int rc=lx06_listen_prompt_done(b->window,played,now);
    if(current(b,now)) return -1;
    return rc;
}
int bound_channel_take(struct bound_channel *b,uint64_t owner,uint64_t epoch,
                       int (*execute)(void *,const struct wt1_dispatch *),void *ctx) {
    if(!b || !b->ready || owner!=b->delivery.owner || epoch!=b->delivery.epoch || current(b,0)) return -1;
    return wt1_dispatch_take(&b->delivery,owner,epoch,execute,ctx);
}
void bound_channel_cancel(struct bound_channel *b,uint64_t now) {
    if(!b || b->cancelled) return;
    b->cancelled=1;b->ready=0;
    if(b->window) lx06_listen_cancel(b->window,now);
}
void bound_channel_close(struct bound_channel *b) {
    if(!b) return;
    lx06_listen_close(b->window);
    /* These are public candidate values; no full effective cfg retained. */
    free(b);
}
