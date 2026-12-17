/* Included in the original bound-channel.c, only in private TMP builds.
 * Keep original feed/poll/prompt/take. No second matcher or ASR lifecycle. */
#include "recognition-channel.h"
int bound_channel_preparation(struct bound_channel *b,struct wt1_dispatch *out) {
    if(!b||!out||!b->ready||current(b,0)||b->delivery.consumed||b->delivery.legacy||
       (b->delivery.match.kind!=LX06_MATCH_EXACT&&b->delivery.match.kind!=LX06_MATCH_TEMPLATE))return -1;
    *out=b->delivery;return 0;
}
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
int bound_channel_begin_preparation_reply(struct bound_channel *b,uint64_t owner,uint64_t epoch,
        int (*begin)(void *,int *),void *ctx) {
    if(!b||!b->ready||b->delivery.consumed||owner!=b->delivery.owner||epoch!=b->delivery.epoch||current(b,0))return -1;
    int rc=lx06_listen_begin_reply(b->window,begin,ctx);
    return current(b,0)?-1:rc;
}
#endif
static struct bound_channel *bound_channel_open_rec_impl(const struct cfg *c,int scope,int dispatch,
    const char *script,const char *source,const char *text,uint64_t owner,uint64_t epoch,
    bound_current guard,void *ctx,const struct lx06_listen_asr *asr,uint64_t now,
    int (*recognize)(void *,const char *,struct lx06_match_result *,int *),void *rec_ctx,cfg_startup_approve startup,void *startup_ctx) {
    if(!c||!guard||!source||!recognize||
       (scope!=DECL_OFFICIAL&&scope!=DECL_LOCAL)||(dispatch!=0&&dispatch!=1)||
       strcmp(source,scope==DECL_OFFICIAL?"official":"local")) return NULL;
    struct bound_channel *b=calloc(1,sizeof(*b));if(!b) return NULL;
    if(wt1_dispatch_legacy(&b->delivery,script,text,source,owner,epoch)) goto bad;
    strcpy(b->script,b->delivery.script);b->scope=scope;b->current=guard;b->ctx=ctx;
    if(current(b,now)) goto bad;
    const char *marker=cfg_value(c,scope==DECL_OFFICIAL?
        "LX06-OFFICIALWAKEUP":"LX06-LOCALWAKEUP");
    if(!marker||strcmp(marker,"on")) goto bad;
    if(!dispatch) {b->ready=1;return b;}
    if(!asr||(
#ifdef LX06_STARTUP_LIST_FIXTURE
        startup?decl_compile_entry_channels_startup(c,&b->table,startup,startup_ctx):
#else
        ((void)startup_ctx,startup)?CFG_INVALID:
#endif
        decl_compile_entry_channels(c,&b->table))) goto bad;
    size_t n=b->table.count[scope];
    if(n>WT1_DISPATCH_CANDIDATES) goto bad;
    for(size_t i=0;i<n;i++)
        if(decl_candidate(&b->table,scope,i,b->script,&b->candidates[i])) goto bad;
    b->table.source=NULL;
    struct lx06_listen_config config={0};
    config.asr=*asr;config.cands=b->candidates;config.cand_count=(int)n;
    config.recognize=recognize;config.recognition_ctx=rec_ctx;
    cfg_channel_timing(c,&config.start_ms,&config.max_ms);
    b->delivery.legacy=0;b->delivery.match.kind=LX06_MATCH_NONE;b->delivery.match.index=-1;
    if(current(b,now)) goto bad;
    b->window=lx06_listen_open(&config,now);
    if(!b->window||current(b,now)) goto bad;
    return b;
bad:
    bound_channel_close(b);return NULL;
}
struct bound_channel *bound_channel_open_rec(const struct cfg *c,int scope,int dispatch,
    const char *script,const char *source,const char *text,uint64_t owner,uint64_t epoch,
    bound_current guard,void *ctx,const struct lx06_listen_asr *asr,uint64_t now,
    int (*recognize)(void *,const char *,struct lx06_match_result *,int *),void *rec_ctx) {
    return bound_channel_open_rec_impl(c,scope,dispatch,script,source,text,owner,epoch,guard,ctx,asr,now,recognize,rec_ctx,NULL,NULL);
}
struct bound_channel *bound_channel_open_rec_startup(const struct cfg *c,int scope,int dispatch,
    const char *script,const char *source,const char *text,uint64_t owner,uint64_t epoch,
    bound_current guard,void *ctx,const struct lx06_listen_asr *asr,uint64_t now,
    int (*recognize)(void *,const char *,struct lx06_match_result *,int *),void *rec_ctx,cfg_startup_approve startup,void *startup_ctx) {
    return startup?bound_channel_open_rec_impl(c,scope,dispatch,script,source,text,owner,epoch,guard,ctx,asr,now,recognize,rec_ctx,startup,startup_ctx):NULL;
}
