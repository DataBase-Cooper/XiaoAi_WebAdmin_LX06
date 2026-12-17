/* Synthetic host ASR only; observe the original matcher implementation entry. */
#define _GNU_SOURCE
static int expr_match_calls;
void expr_test_note_match(void) { expr_match_calls++; }
int expr_test_matches(void) { return expr_match_calls; }
static int expr_alloc_at, expr_alloc_seen;
void expr_test_alloc_fault(int at) { expr_alloc_at=at; expr_alloc_seen=0; }
int expr_test_fail_alloc(void) {
    expr_alloc_seen++;
    return expr_alloc_at && expr_alloc_seen==expr_alloc_at;
}
#include "test-declaration-reader.c"
#include "expression-window.h"
#include <assert.h>
#include <dirent.h>
struct expr_fake {
    int active, opens, closes, polls, fail_open, fail_poll, extra_readers;
    const char *text;
    uint64_t speech;
    int speech_set;
};
static int expr_fake_open(void *p) {
    struct expr_fake *f=p; assert(!f->active); f->opens++;
    if(f->fail_open) return -1;
    f->active=1; return 0;
}
static void expr_fake_close(void *p) {
    struct expr_fake *f=p; assert(f->active); f->active=0; f->closes++;
}
static int expr_fake_feed(void *p, const void *pcm, size_t bytes, uint64_t now) {
    struct expr_fake *f=p; (void)pcm; assert(f->active);
    if(bytes && !f->speech_set) { f->speech_set=1; f->speech=now; }
    return 0;
}
static int expr_fake_poll(void *p, char *text, size_t cap, uint64_t now) {
    struct expr_fake *f=p; (void)now; assert(f->active); f->polls++;
    if(f->fail_poll) return -1;
    if(!f->text) return 0;
    if(strlen(f->text)>=cap) return -1;
    strcpy(text,f->text); f->text=NULL; return 1;
}
static int expr_fake_readers(void *p) {
    struct expr_fake *f=p; return f->active+f->extra_readers;
}
static int expr_fake_speech(void *p, uint64_t *now) {
    struct expr_fake *f=p; *now=f->speech; return f->speech_set;
}
static struct lx06_listen_asr expr_fake_asr(struct expr_fake *f) {
    return (struct lx06_listen_asr){.ctx=f,.open=expr_fake_open,.close=expr_fake_close,
        .feed=expr_fake_feed,.poll=expr_fake_poll,.readers=expr_fake_readers,
        .speech_seen=expr_fake_speech};
}
struct decl_expr_window *expr_test_open(const struct cfg *c, const char *app,
    const char *script, struct expr_fake *f, uint64_t now) {
    struct lx06_listen_asr asr=expr_fake_asr(f);
    return decl_expr_window_open(c,app,script,&asr,now);
}
struct lx06_listen_window *expr_test_bare_open(const struct lx06_match_candidate *c,
    int count, struct expr_fake *f) {
    struct lx06_listen_config cfg={0};
    cfg.cands=c; cfg.cand_count=count; cfg.asr=expr_fake_asr(f);
    return lx06_listen_open(&cfg,0);
}
#ifdef EXPR_WINDOW_RUNNER
static int expr_fd_count(void) {
    DIR *d=opendir("/proc/self/fd"); assert(d);
    int n=0; while(readdir(d)) n++;
    assert(!closedir(d)); return n;
}
int main(void) {
    const char *header="# LX06-PHONE-APPS: demo\n"
        "# LX06-DEMO-CTL: (播放 OR 我要听){query}|点播{query} => play value={query}\n"
        "# LX06-DEMO-CTL: 精确 => exact mode=示例\n";
    struct cfg *c=malloc(sizeof(*c));
    struct decl_expr_control *prepared=malloc(sizeof(*prepared));
    assert(c && prepared);
    int initial=expr_fd_count();
    for(int i=0;i<100;i++) {
        assert(!cfg_parse(header,strlen(header),c));
        struct expr_fake f={0};
        struct decl_expr_window *w=expr_test_open(c,"demo","demo.sh",&f,0); assert(w);
        /* Source lifetime ends after open; no raw cfg pointer is retained. */
        memset(c,0,sizeof(*c));
        f.text="我要听 A B，C！";
        struct lx06_listen_outcome out;
        int before=expr_test_matches();
        assert(decl_expr_window_poll(w,10,&out)==1 && out.status==LX06_LISTEN_HIT);
        assert(out.branch==1 && !strcmp(out.match.vars[0].value,"A B，C"));
        assert(!f.active && !decl_expr_window_take(w,prepared));
        assert(prepared->branch==1 && !strcmp(prepared->op,"play"));
        assert(prepared->count==1 && !strcmp(prepared->params[0].value,"A B，C"));
        for(int j=0;j<3;j++) assert(decl_expr_window_poll(w,20,&out)==1);
        assert(expr_test_matches()==before+1);
        assert(decl_expr_window_take(w,prepared)<0);
        decl_expr_window_close(w); assert(f.opens==1 && f.closes==1);
        assert(!cfg_parse(header,strlen(header),c)); f=(struct expr_fake){0};
        w=expr_test_open(c,"demo","demo.sh",&f,0); assert(w);
        f.text="播放";
        assert(!decl_expr_window_poll(w,10,&out) && out.prompt_pending && !f.active);
        assert(!decl_expr_window_prompt_done(w,1,20)); f.text="点播 示例";
        before=expr_test_matches();
        assert(decl_expr_window_poll(w,30,&out)==1 && out.branch==0 && out.match.index==1);
        assert(!decl_expr_window_take(w,prepared) && !strcmp(prepared->params[0].value,"示例"));
        assert(expr_test_matches()==before+1);
        decl_expr_window_close(w); assert(f.opens==2 && f.closes==2);
        w=expr_test_open(c,"demo","demo.sh",&f,0); assert(w);
        decl_expr_window_cancel(w,1); decl_expr_window_cancel(w,2);
        assert(decl_expr_window_take(w,prepared)<0);
        decl_expr_window_close(w); assert(f.opens==3 && f.closes==3);
        assert(expr_fd_count()==initial);
    }
    /* Fail each declaration-TU allocation in open, including partially
     * copied rows. A refusal must not attach ASR; ASan checks the cleanup. */
    int refusals=0;
    assert(!cfg_parse(header,strlen(header),c));
    for(int at=1;at<100;at++) {
        struct expr_fake f={0}; expr_test_alloc_fault(at);
        struct decl_expr_window *w=expr_test_open(c,"demo","demo.sh",&f,0);
        expr_test_alloc_fault(0);
        if(w) { decl_expr_window_close(w); break; }
        assert(!f.opens && !f.closes); refusals++;
    }
    assert(refusals>2 && refusals<99 && expr_fd_count()==initial);
    memset(prepared,0,sizeof(*prepared)); free(prepared); free(c);
    puts("100 snapshot/WINDOW/map/once/reask/cancel cycles; 400 reader opens/closes; FD stable");
    printf("%d pre-ASR allocation refusal sites; no attachment; cleanup checked\n",refusals);
    return 0;
}
#endif
