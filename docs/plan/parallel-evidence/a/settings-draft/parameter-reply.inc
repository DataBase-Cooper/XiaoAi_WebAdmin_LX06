/* Include after the one scalar preparation implementation, in A owner TU.
 * Original WINDOW handles VAD/finals/deadlines and reader close. Recognition
 * stays at original owner interface. No new matcher/ASR/TTS/caps runtime. */
#include "parameter-reply.h"
static int pr_live(struct pr_reply *p) {
    struct pp_request *r=p->request;
    if(p->typed.current)return p->canceled||p->typed.current(p->context);
    return p->canceled||!r||r->state!=PP_NEEDS_REPLY||!r->reply_started||pp_live(r);
}
static int pr_fail(struct pr_reply *p,uint64_t now) {
    if(p->window)lx06_listen_cancel(p->window,now);
    if(p->request)(void)pp_fail(p->request);
    if(p->typed.current&&!p->canceled){p->canceled=1;if(p->abort)p->abort(p->context);}
    memset(&p->answer,0,sizeof(p->answer));memset(p->final_text,0,sizeof(p->final_text));
    p->final_seen=0;p->state=PR_FAILED;return -1;
}
static int pr_match(void *ctx,const char *text,struct lx06_match_result *out,int *branch) {
    struct pr_reply *p=ctx;
    if(pr_live(p))return -1;
    if(p->finalize) {
        if(p->final_seen||!pp_text(text,sizeof(p->final_text),0))return -1;
        strcpy(p->final_text,text);p->final_seen=1;
        *out=(struct lx06_match_result){.kind=LX06_MATCH_NONE,.index=-1};*branch=-1;
        return 0; /* Original WINDOW closes with MISS; no synthetic regex hit. */
    }
    memset(&p->answer,0,sizeof(p->answer));p->answer.branch=-1;
    if(p->recognize(p->context,text,p->request,&p->answer)||pr_live(p))return -1;
    *out=p->answer.match;*branch=p->answer.branch;
    /* A previous recognition/default/missing-field question already consumed
     * the request's ONE allowance. Original WINDOW must not ask a second time. */
    if(out->kind==LX06_MATCH_INCOMPLETE)out->kind=LX06_MATCH_NONE;
    return 0;
}
static int pr_apply(struct pr_reply *p) {
    struct pp_request *r=p->request;const struct pr_answer *a=&p->answer;
    if(pr_live(p)||!a->count||a->count>PP_FIELDS)return -1;
    unsigned seen=0;
    for(size_t i=0;i<a->count;i++) {
        if(!pp_name(a->field[i].name)||!pp_text(a->field[i].value,sizeof(a->field[i].value),0))return -1;
        size_t j;
        for(j=0;j<r->plan.fields;j++)if(!strcmp(a->field[i].name,r->plan.field[j].name))break;
        if(j==r->plan.fields||!r->plan.field[j].completion||(seen&(1u<<j)))return -1;
        seen|=1u<<j;
    }
    for(size_t i=0;i<a->count;i++)for(size_t j=0;j<r->plan.fields;j++)
        if(!strcmp(a->field[i].name,r->plan.field[j].name))
            strcpy(r->field_values[j],a->field[i].value);
    pp_build_values(r);
    if(r->values.missing_fields||r->values.missing_args||pp_review(r,1))return -1;
    r->state=PP_READY;return 0;
}
static int pr_begin_impl(struct pr_reply *p,struct pp_request *r,int *budget,
    pr_play play,pr_recognize recognize,pr_finalize finalize,pr_abort abort,void *ctx,const struct lx06_listen_asr *asr,
    unsigned start,unsigned max,uint64_t now) {
    int typed=p&&p->typed.current;
    if(!p||p->busy||p->state!=PR_EMPTY||
       (!typed&&(!r||r->busy||r->state!=PP_NEEDS_REPLY||r->reply_started))||
       (typed&&(r||recognize||!p->typed.consume||!p->typed.ready))||
       !budget||*budget!=0||!play||(!recognize==!finalize)||(finalize&&!abort)||!asr||
       !asr->open||!asr->close||!asr->poll||!asr->readers)return -1;
    p->request=r;p->asr=*asr;p->recognize=recognize;p->finalize=finalize;p->abort=abort;p->context=ctx;p->busy=1;if(r)r->busy=1;
    int rc=-1;
    if(typed){if(p->typed.consume(ctx,budget))goto done;}
    else {r->reply_started=1;*budget=1;}
    uint64_t completed=now;
    const char *prompt=typed?p->typed.prompt:r->plan.prompt;
    if(!prompt||!*prompt)prompt="请补充所需信息";
    /* No WINDOW reader while the owner plays the question. */
    if(pr_live(p)||(!typed&&pp_review(r,0))||p->asr.readers(p->asr.ctx)!=0||pr_live(p)||
       play(ctx,prompt,&completed)||completed<now||pr_live(p)||
       p->asr.readers(p->asr.ctx)!=0||pr_live(p))goto fail;
    struct lx06_listen_config config={0};
    config.asr=p->asr;config.start_ms=start;config.max_ms=max;
    config.recognize=pr_match;config.recognition_ctx=p;
    p->window=lx06_listen_open(&config,completed);
    if(!p->window||pr_live(p))goto fail;
    /* Failed attach returns a finished WINDOW, never a listening success. */
    if(!lx06_listen_busy(p->window))goto fail;
    p->state=PR_LISTENING;rc=0;goto done;
fail:
    (void)pr_fail(p,completed);
done:
    p->busy=0;if(r)r->busy=0;return rc;
}
static int pr_begin(struct pr_reply *p,struct pp_request *r,int *budget,
        pr_play play,pr_recognize recognize,void *ctx,const struct lx06_listen_asr *asr,
        unsigned start,unsigned max,uint64_t now) {
    return pr_begin_impl(p,r,budget,play,recognize,NULL,NULL,ctx,asr,start,max,now);
}
static int pr_begin_final(struct pr_reply *p,struct pp_request *r,int *budget,
        pr_play play,pr_finalize finalize,pr_abort abort,void *ctx,const struct lx06_listen_asr *asr,
        unsigned start,unsigned max,uint64_t now) {
    return pr_begin_impl(p,r,budget,play,NULL,finalize,abort,ctx,asr,start,max,now);
}
static int pr_begin_typed(struct pr_reply *p,const struct pr_typed_owner *owner,int *budget,
        pr_play play,pr_finalize finalize,pr_abort abort,void *ctx,const struct lx06_listen_asr *asr,
        unsigned start,unsigned max,uint64_t now){
    if(!p||p->busy||p->state!=PR_EMPTY||!owner||!owner->current||!owner->consume||!owner->ready)return -1;
    p->typed=*owner;return pr_begin_impl(p,NULL,budget,play,NULL,finalize,abort,ctx,asr,start,max,now);
}
static int pr_enter(struct pr_reply *p) {
    if(!p||p->busy||p->state!=PR_LISTENING||
       (!p->typed.current&&(!p->request||p->request->busy)))return -1;
    p->busy=1;if(p->request)p->request->busy=1;return 0;
}
static int pr_feed(struct pr_reply *p,const void *pcm,size_t bytes,uint64_t now) {
    if(pr_enter(p))return -1;
    int rc=-1;
    if(!pr_live(p))rc=lx06_listen_feed(p->window,pcm,bytes,now);
    if(rc||pr_live(p))rc=pr_fail(p,now);
    p->busy=0;if(p->request)p->request->busy=0;return rc;
}
static int pr_poll(struct pr_reply *p,uint64_t now) {
    if(pr_enter(p))return -1;
    int rc=-1;struct lx06_listen_outcome out={0};
    if(pr_live(p))goto fail;
    rc=lx06_listen_poll(p->window,now,&out);
    if(rc<0||pr_live(p))goto fail;
    if(!rc)goto done;
    if(p->finalize) {
        if(out.status!=LX06_LISTEN_MISS||!p->final_seen||out.readers_after_close!=0||
           p->asr.readers(p->asr.ctx)!=0||pr_live(p))goto fail;
        /* Keep the reply owner busy while its original request owner prepares
         * the final text. The callback may cancel, never dispose the request. */
        if(p->request)p->request->busy=0;
        int prepared=p->finalize(p->context,p->final_text,p->request);
        if(p->request)p->request->busy=1;
        if(prepared||p->canceled||p->asr.readers(p->asr.ctx)!=0||
           (p->typed.current?(p->typed.current(p->context)||p->typed.ready(p->context)):
            (p->request->state!=PP_READY||pp_live(p->request)||pp_review(p->request,1))))goto fail;
        memset(p->final_text,0,sizeof(p->final_text));p->final_seen=0;
        p->state=PR_READY;goto done;
    }
    if(out.status!=LX06_LISTEN_HIT||out.readers_after_close!=0||
       (p->answer.match.kind!=LX06_MATCH_EXACT&&p->answer.match.kind!=LX06_MATCH_TEMPLATE)||
       memcmp(&out.match,&p->answer.match,sizeof(out.match))||out.branch!=p->answer.branch||
       pr_apply(p))goto fail;
    memset(&p->answer,0,sizeof(p->answer));p->state=PR_READY;goto done;
fail:
    rc=pr_fail(p,now);
done:
    p->busy=0;if(p->request)p->request->busy=0;return rc;
}
static void pr_cancel(struct pr_reply *p,uint64_t now) {
    if(!p)return;
    int first=!p->canceled;p->canceled=1;
    if(p->request)pp_cancel(p->request);
    if(first&&p->abort)p->abort(p->context);
    if(!p->busy) {
        p->busy=1;if(p->request)p->request->busy=1;
        (void)pr_fail(p,now);
        if(p->request)p->request->busy=0;
        p->busy=0;
    }
}
static int pr_dispose(struct pr_reply *p) {
    if(!p||p->busy||(p->request&&p->request->busy))return -1;
    if(p->state==PR_LISTENING)pr_cancel(p,0);
    lx06_listen_close(p->window);memset(p,0,sizeof(*p));return 0;
}
