/* Synthetic host owner, resolver, ASR and sink. No settings lease/audio. */
#include "test-expression-window.c"
#include "expression-guard.h"
struct eg_fixture {
    struct expr_fake asr;
    struct decl_expr_guard *guard;
    struct bound_channel *bound;
    const struct cfg *cfg;
    int valid, guards, resolves, sinks, resolve_mode, revoke_event, revoke_guard;
    int reenter_guard, reenter_sink, cancel_sink, cancel_event, sink_result, nested;
    struct wt1_dispatch saved;
    struct decl_expr_control params;
};
static int eg_take_sink(void *,const struct wt1_dispatch *,const struct decl_expr_control *);
static int eg_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    struct eg_fixture *f=ctx; f->guards++;
    if(f->revoke_guard==f->guards) f->valid=0;
    if(f->reenter_guard && f->guard) {
        f->reenter_guard=0;
        f->nested=decl_expr_guard_poll(f->guard,1,NULL);
    }
    return !f->valid || strcmp(name,"demo.sh") || owner!=3 || epoch!=4;
}
static int eg_resolve(void *ctx,const char *name,uint64_t owner,uint64_t epoch,const struct cfg **out) {
    struct eg_fixture *f=ctx; f->resolves++;
    if(strcmp(name,"demo.sh") || owner!=3 || epoch!=4 || f->resolve_mode==1) return -1;
    if(f->resolve_mode==3) f->valid=0;
    *out=f->resolve_mode==2?NULL:f->cfg; return 0;
}
static void eg_event(struct eg_fixture *f,int event) {
    if(f->revoke_event==event) f->valid=0;
    if(f->cancel_event==event && f->guard) decl_expr_guard_cancel(f->guard,2);
}
static int eg_asr_open(void *p) {
    struct eg_fixture *f=p; eg_event(f,1); return expr_fake_open(&f->asr);
}
static void eg_asr_close(void *p) {
    struct eg_fixture *f=p; eg_event(f,4); expr_fake_close(&f->asr);
}
static int eg_asr_feed(void *p,const void *pcm,size_t n,uint64_t now) {
    struct eg_fixture *f=p; eg_event(f,2); return expr_fake_feed(&f->asr,pcm,n,now);
}
static int eg_asr_poll(void *p,char *text,size_t cap,uint64_t now) {
    struct eg_fixture *f=p; eg_event(f,3); return expr_fake_poll(&f->asr,text,cap,now);
}
static int eg_asr_readers(void *p) {
    struct eg_fixture *f=p; eg_event(f,5); return expr_fake_readers(&f->asr);
}
static int eg_asr_speech(void *p,uint64_t *now) {
    struct eg_fixture *f=p; eg_event(f,6); return expr_fake_speech(&f->asr,now);
}
struct eg_fixture *eg_new(const struct cfg *c) {
    struct eg_fixture *f=calloc(1,sizeof(*f)); if(f) {f->cfg=c;f->valid=1;} return f;
}
int eg_open(struct eg_fixture *f,const char *app,const char *script,const char *source,
            uint64_t owner,uint64_t epoch,int bound) {
    struct lx06_listen_asr asr={f,eg_asr_open,eg_asr_close,eg_asr_feed,
                               eg_asr_poll,eg_asr_readers,eg_asr_speech};
    if(bound) {
        f->bound=bound_channel_resolve_open(eg_resolve,f,script,source,"唤醒",
            owner,epoch,eg_current,f,&asr,0); return f->bound?0:-1;
    }
    f->guard=decl_expr_guard_open(eg_resolve,f,app,script,source,"唤醒",
        owner,epoch,eg_current,f,&asr,0); return f->guard?0:-1;
}
void eg_free(struct eg_fixture *f) {
    if(!f) return;
    decl_expr_guard_close(f->guard); bound_channel_close(f->bound); free(f);
}
void eg_option(struct eg_fixture *f,int key,int value) {
    switch(key) {
    case 0:f->valid=value;break; case 1:f->resolve_mode=value;break;
    case 2:f->revoke_event=value;break; case 3:f->revoke_guard=value;break;
    case 4:f->reenter_guard=value;break; case 5:f->reenter_sink=value;break;
    case 6:f->cancel_sink=value;break; case 7:f->sink_result=value;break;
    case 8:f->asr.fail_open=value;break; case 9:f->asr.fail_poll=value;break;
    case 10:f->asr.extra_readers=value;break;case 11:f->cancel_event=value;break;
    }
}
int eg_stat(struct eg_fixture *f,int key) {
    switch(key) {
    case 0:return f->asr.active; case 1:return f->asr.opens;case 2:return f->asr.closes;
    case 3:return f->guards;case 4:return f->resolves;case 5:return f->sinks;
    case 6:return f->nested;case 7:return f->asr.polls;
    default:return -1;
    }
}
int eg_poll(struct eg_fixture *f,const char *text,uint64_t now,struct lx06_listen_outcome *out) {
    f->asr.text=text;
    int rc=f->bound?bound_channel_poll(f->bound,now,out):decl_expr_guard_poll(f->guard,now,out);
    f->asr.text=NULL;return rc;
}
int eg_feed(struct eg_fixture *f,uint64_t now) {
    return decl_expr_guard_feed(f->guard,"x",1,now);
}
int eg_prompt(struct eg_fixture *f,int played,uint64_t now,uint64_t owner,uint64_t epoch) {
    return decl_expr_guard_prompt_done(f->guard,played,now,owner,epoch);
}
static int eg_take_sink(void *p,const struct wt1_dispatch *d,const struct decl_expr_control *c) {
    struct eg_fixture *f=p; f->sinks++; f->saved=*d; f->params=*c;
    if(f->reenter_sink) f->nested=decl_expr_guard_take(f->guard,3,4,eg_take_sink,f);
    if(f->cancel_sink) {
        decl_expr_guard_cancel(f->guard,1);
        /* Borrowed arguments must survive until this callback returns. */
        assert(!memcmp(c,&f->params,sizeof(*c)) && !memcmp(d,&f->saved,sizeof(*d)));
    }
    return f->sink_result;
}
int eg_take(struct eg_fixture *f,uint64_t owner,uint64_t epoch,int null_sink) {
    return decl_expr_guard_take(f->guard,owner,epoch,null_sink?NULL:eg_take_sink,f);
}
void eg_saved(struct eg_fixture *f,struct wt1_dispatch *d,struct decl_expr_control *c) {
    *d=f->saved; *c=f->params;
}
void eg_cancel(struct eg_fixture *f,uint64_t now) {decl_expr_guard_cancel(f->guard,now);}
#ifdef EXPR_GUARD_RUNNER
static int eg_fds(void) {
    DIR *d=opendir("/proc/self/fd"); assert(d); int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    const char *header="# LX06-PHONE-APPS: demo\n"
        "# LX06-LOCALWAKEUP: on\n# LX06-OFFICIALWAKEUP: on\n"
        "# LX06-LOCAL-CHANNEL: (播放 OR 我要听){query}\n"
        "# LX06-DEMO-CTL: (播放 OR 我要听){query} => play value={query}\n";
    struct cfg *c=malloc(sizeof(*c));assert(c);
    assert(!cfg_parse(header,strlen(header),c)); int before=eg_fds();
    for(int i=0;i<100;i++) {
        struct eg_fixture *f=eg_new(c);assert(f && !eg_open(f,"demo","demo.sh","official",3,4,0));
        struct lx06_listen_outcome out;int matches=expr_test_matches();
        assert(eg_poll(f,"我要听 A B，C！",10,&out)==1 && out.branch==1);
        eg_option(f,5,1);eg_option(f,6,1);
        assert(!eg_take(f,3,4,0) && f->nested<0 && f->sinks==1);
        assert(f->params.branch==1 && !strcmp(f->params.params[0].value,"A B，C"));
        assert(eg_take(f,3,4,0)<0 && expr_test_matches()==matches+1);
        eg_free(f);
        f=eg_new(c);assert(f && !eg_open(f,"demo","demo.sh","local",3,4,0));
        assert(!eg_poll(f,"播放",10,&out) && out.prompt_pending && !f->asr.active);
        assert(!eg_prompt(f,1,20,3,4));eg_option(f,2,3);
        assert(eg_poll(f,"我要听示例",30,&out)==1 && out.status==LX06_LISTEN_CANCELLED);
        assert(eg_take(f,3,4,0)<0 && !f->asr.active && f->asr.opens==f->asr.closes);
        eg_free(f);
        f=eg_new(c);assert(f && !eg_open(f,"demo","demo.sh","official",3,4,1));
        assert(eg_poll(f,"我要听示例",10,&out)==1 && out.branch==1);
        assert(!strcmp(out.match.vars[0].value,"示例"));eg_free(f);
        assert(eg_fds()==before);
    }
    int refusals=0;
    for(int at=1;at<100;at++) {
        struct eg_fixture *f=eg_new(c);assert(f);
        expr_test_alloc_fault(at);
        int rc=eg_open(f,"demo","demo.sh","official",3,4,0);
        expr_test_alloc_fault(0);
        if(rc) {assert(!f->asr.opens && !f->asr.closes);refusals++;}
        eg_free(f);assert(eg_fds()==before);
        if(!rc) break;
    }
    assert(refusals>3 && refusals<99);
    free(c);puts("100 guarded WINDOW/sink/reentry/cancel, reask/revoke and original bound-channel cycles; FD stable");
    puts("guard/declaration-TU allocation refusal sites cleaned up before ASR");
    return 0;
}
#endif
