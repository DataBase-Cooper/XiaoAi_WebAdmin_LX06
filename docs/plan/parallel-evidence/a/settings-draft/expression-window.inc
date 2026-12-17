/* Included only in the original declaration-reader TU, after its one mapper. */
#include "expression-window.h"
struct decl_expr_window {
    struct decl_table table;
    struct lx06_match_candidate candidates[CFG_CANDIDATES];
    char *rows[CFG_CANDIDATES]; /* unique ORIGINAL CTL rows, indexed by line */
    char script[65];
    struct lx06_listen_window *window;
    struct decl_expr_control prepared;
    int processed, ready, cancelled, failed;
};
static void expr_window_wipe(void *p, size_t n) {
    volatile unsigned char *s=p;
    while(n--) *s++=0;
}
struct decl_expr_window *decl_expr_window_open(const struct cfg *c, const char *app,
    const char *script, const struct lx06_listen_asr *asr, uint64_t now) {
    if(!c || !app || !script || !asr) return NULL;
    size_t length=strnlen(script,65);
    if(!length || length>64 || !cfg_utf8_valid(script,length)) return NULL;
    struct cfg_control control;
    if(cfg_control_view(c,app,&control) || !control.enabled) return NULL;
    struct decl_expr_window *w=calloc(1,sizeof(*w));
    if(!w) return NULL;
    strcpy(w->script,script);
    if(decl_compile(c,app,&w->table)) goto bad;
    size_t count=w->table.count[DECL_CTL], bytes=0;
    if(!count || count>CFG_CANDIDATES) goto bad;
    for(size_t i=0;i<count;i++) {
        if(decl_candidate(&w->table,DECL_CTL,i,w->script,&w->candidates[i])) goto bad;
        int line=w->table.items[DECL_CTL][i].line;
        if(line<0 || line>=CFG_CANDIDATES) goto bad;
        if(!w->rows[line]) {
            const char *raw=decl_ctl_row(&w->table,i);
            if(!raw) goto bad;
            size_t n=strlen(raw)+1;
            if(n>CFG_DECL_BYTES-bytes) goto bad;
            w->rows[line]=malloc(n);
            if(!w->rows[line]) goto bad;
            memcpy(w->rows[line],raw,n); bytes+=n;
        }
    }
    /* No borrowed cfg/transport pointer survives open. The rows and phrases
     * above came together from the one effective object, before any ASR call. */
    w->table.source=NULL;
    struct lx06_listen_config config={0};
    config.cands=w->candidates; config.cand_count=(int)count; config.asr=*asr;
    config.start_ms=control.start_ms; config.max_ms=control.max_ms;
    w->window=lx06_listen_open(&config,now);
    if(!w->window) goto bad;
    return w;
bad:
    decl_expr_window_close(w); return NULL;
}
int decl_expr_window_feed(struct decl_expr_window *w, const void *pcm, size_t bytes, uint64_t now) {
    if(!w || w->cancelled || w->failed) return CFG_INVALID;
    return lx06_listen_feed(w->window,pcm,bytes,now);
}
int decl_expr_window_poll(struct decl_expr_window *w, uint64_t now, struct lx06_listen_outcome *out) {
    if(!w || w->failed) return CFG_INVALID;
    if(w->cancelled) {
        if(out) {
            memset(out,0,sizeof(*out)); out->status=LX06_LISTEN_CANCELLED;
            out->match.index=-1; out->branch=-1;
        }
        return 1;
    }
    struct lx06_listen_outcome value;
    int done=lx06_listen_poll(w->window,now,&value);
    if(done<0) return CFG_INVALID;
    if(done && !w->processed) {
        w->processed=1;
        if(value.status==LX06_LISTEN_HIT) {
            if(value.readers_after_close!=0) goto failed;
            int index=value.match.index;
            if(index<0 || (size_t)index>=w->table.count[DECL_CTL]) goto failed;
            int line=w->table.items[DECL_CTL][index].line;
            if(line<0 || line>=CFG_CANDIDATES || !w->rows[line]) goto failed;
            w->prepared.match=value.match; w->prepared.branch=value.branch;
            if(decl_expr_map_control(w->rows[line],&w->prepared)) goto failed;
            w->ready=1;
        }
    }
    if(out) *out=value;
    return done;
failed:
    w->failed=1; w->ready=0;
    expr_window_wipe(&w->prepared,sizeof(w->prepared));
    return CFG_INVALID;
}
int decl_expr_window_prompt_done(struct decl_expr_window *w, int played, uint64_t now) {
    if(!w || w->cancelled || w->failed) return CFG_INVALID;
    return lx06_listen_prompt_done(w->window,played,now);
}
int decl_expr_window_take(struct decl_expr_window *w, struct decl_expr_control *out) {
    if(!w || !out || !w->ready || w->cancelled || w->failed) return CFG_INVALID;
    *out=w->prepared; w->ready=0;
    expr_window_wipe(&w->prepared,sizeof(w->prepared));
    return CFG_OK;
}
void decl_expr_window_cancel(struct decl_expr_window *w, uint64_t now) {
    if(!w || w->cancelled) return;
    w->cancelled=1; w->ready=0;
    lx06_listen_cancel(w->window,now);
    expr_window_wipe(&w->prepared,sizeof(w->prepared));
}
void decl_expr_window_close(struct decl_expr_window *w) {
    if(!w) return;
    lx06_listen_close(w->window);
    for(size_t i=0;i<CFG_CANDIDATES;i++) if(w->rows[i]) {
        expr_window_wipe(w->rows[i],strlen(w->rows[i])); free(w->rows[i]);
    }
    expr_window_wipe(w,sizeof(*w)); free(w);
}
