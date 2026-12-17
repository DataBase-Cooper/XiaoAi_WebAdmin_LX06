/* Synthetic host callbacks only. No microphone, device or execution sink. */
#define _GNU_SOURCE
#include "declaration-reader.c"
#include "listen-window.h"
#include <assert.h>
#include <dirent.h>
static int fd_count(void) {
    DIR *d=opendir("/proc/self/fd"); assert(d);
    int n=0; while(readdir(d)) n++;
    assert(!closedir(d)); return n;
}
struct fake { int active, opens, closes; const char *text; };
static int asr_open(void *p) {
    struct fake *f=p; assert(!f->active); f->active=1; f->opens++; return 0;
}
static void asr_close(void *p) {
    struct fake *f=p; assert(f->active); f->active=0; f->closes++;
}
static int asr_poll(void *p,char *text,size_t cap,uint64_t now) {
    (void)now; struct fake *f=p; assert(f->active);
    if(!f->text) return 0;
    assert(strlen(f->text)<cap); strcpy(text,f->text); f->text=NULL; return 1;
}
static int readers(void *p) { return ((struct fake *)p)->active; }
int main(void) {
    const char *header="# LX06-PHONE-APPS: demo\n"
        "# 小爱通道唤醒词: (播放 OR 我要听){query}\n"
        "# LX06-LOCAL-CHANNEL: (播放 OR 我要听){query}\n"
        "# LX06-DEMO-PLAY-TPL: (播放 OR 我要听){query}\n"
        "# LX06-DEMO-CTL: (播放 OR 我要听){query} => play value={query}\n";
    struct cfg *c=malloc(sizeof(*c)), *effective=malloc(sizeof(*effective));
    struct decl_table *t=malloc(sizeof(*t));
    struct decl_expr_control *prepared=malloc(sizeof(*prepared));
    assert(c && effective && t && prepared);
    int initial=fd_count();
    for(int i=0;i<100;i++) {
        assert(!cfg_parse(header,strlen(header),c));
        const struct cfg_override edit={"LX06-DEMO-CTL",
            "(播放 OR 我要听){query} => search query={query} mode=示例"};
        assert(!cfg_effective(c,&edit,1,effective));
        assert(!decl_compile(effective,"demo",t) && t->source==effective);
        assert(!decl_expr_prepare_control(t,"demo.sh","我要听 A B，C！",prepared));
        assert(prepared->branch==1 && !strcmp(prepared->op,"search"));
        assert(prepared->count==2 && !strcmp(prepared->params[0].value,"A B，C"));
        struct lx06_match_candidate candidate;
        assert(!decl_candidate(t,DECL_LOCAL,0,"demo.sh",&candidate));
        struct fake f={0};
        struct lx06_listen_config config={0};
        config.cands=&candidate; config.cand_count=1;
        config.asr=(struct lx06_listen_asr){.ctx=&f,.open=asr_open,.close=asr_close,
            .poll=asr_poll,.readers=readers};
        struct lx06_listen_window *w=lx06_listen_open(&config,0); assert(w);
        f.text="我要听 A B，C！";
        struct lx06_listen_outcome out;
        assert(lx06_listen_poll(w,10,&out)==1 && out.status==LX06_LISTEN_HIT);
        assert(out.match.kind==LX06_MATCH_TEMPLATE && out.match.var_count==1);
        assert(!strcmp(out.match.vars[0].value,"A B，C"));
        assert(!f.active && out.readers_after_close==0);
        lx06_listen_close(w); assert(f.opens==1 && f.closes==1);
        /* Original incomplete/reask/reader drain semantics still apply. */
        w=lx06_listen_open(&config,0); assert(w); f.text="播放";
        assert(!lx06_listen_poll(w,10,&out) && out.prompt_pending && !f.active);
        assert(!lx06_listen_prompt_done(w,1,20)); f.text="播放";
        assert(lx06_listen_poll(w,30,&out)==1 && out.status==LX06_LISTEN_MISS);
        lx06_listen_close(w); assert(f.opens==3 && f.closes==3 && !f.active);
        assert(fd_count()==initial);
    }
    memset(prepared,0,sizeof(*prepared)); free(prepared); free(t); free(effective); free(c);
    puts("100 cfg/override/projection/map/window cycles; FD stable; 300 reader opens/closes");
    return 0;
}
