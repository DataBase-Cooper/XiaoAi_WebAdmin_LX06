/* Private composition after original model/source/entry and parameter-reply.
 * One original prompt/ASR allowance; extraction begins only after ASR close.
 * The caller retains the source and chain, and disposes reply before source. */
struct rec_model_reply {
    struct pr_reply original;
    struct rec_model_window *window;
    struct rm_chain *chain;
    struct rec_channel channel;
    int scope,has_channel;
    pr_play play;
    void *context;
};
static unsigned rec_model_reply_fields(const struct pp_request *r) {
    unsigned fields=r->values.missing_fields;
    for(size_t i=0;i<r->plan.args;i++)if((r->values.missing_args&(1U<<i))&&r->plan.arg[i].field>=0)
        fields|=1U<<r->plan.arg[i].field;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(r->roster&&r->row_status==RS_ASK)for(size_t i=0;i<r->plan.fields;i++)
        if(!strcmp(r->plan.field[i].name,r->roster->slot))fields|=1U<<i;
#endif
    for(size_t i=0;i<r->plan.fields;i++)if(!r->plan.field[i].completion)fields&=~(1U<<i);
    return fields;
}
static void rec_model_reply_unbind(struct rec_model_reply *p) {
    if(p->window&&p->window->reply_context==p) {
        p->window->reply_cancel=NULL;p->window->reply_context=NULL;
    }
}
static void rec_model_reply_abort(void *ctx) {
    struct rec_model_reply *p=ctx;struct rec_model_window *w=p->window;
    rec_model_reply_unbind(p);
    if(w&&w->chain==p->chain&&p->chain->source_current==rec_model_current&&p->chain->source_context==w)
        rm_cancel(p->chain);
}
static void rec_model_reply_cancel(void *ctx,uint64_t now) {
    struct rec_model_reply *p=ctx;pr_cancel(&p->original,now);
}
static int rec_model_reply_dispose(struct rec_model_reply *p) {
    if(!p||pr_dispose(&p->original))return -1;
    rec_model_reply_unbind(p);memset(p,0,sizeof(*p));return 0;
}
static int rec_model_reply_play(void *ctx,const char *prompt,uint64_t *at) {
    struct rec_model_reply *p=ctx;
    return rec_model_current(p->window)||p->play(p->context,prompt,at)||rec_model_current(p->window);
}
static int rec_model_reply_final(void *ctx,const char *text,struct pp_request *request) {
    struct rec_model_reply *p=ctx;struct rec_model_window *w=p->window;
    struct rm_chain *m=p->chain;
    unsigned fields=rec_model_reply_fields(request);
    if(request!=&w->preparation||rec_model_current(w)||!m||m->text_id==UINT64_MAX||
       !fields||rec_model_enter(w,m,p->scope,request->plan.script,
           request->hit.epoch,w->live,w->source))return -1;
    m->text_id++;
    int rc=rm_reply(m,request,p->scope,text,p->has_channel?&p->channel:NULL,
        fields);
    rec_model_leave(w);rec_model_reply_unbind(p);return rc;
}
static int rec_model_reply_begin(struct rec_model_reply *p,struct rec_model_window *w,
        struct rm_chain *m,int scope,const struct rec_channel *channel,int *budget,
        pr_play play,void *context,unsigned start,unsigned max,uint64_t now) {
    if(!p||p->original.state!=PR_EMPTY||p->original.busy||!w||w->busy||!w->observed||
       !w->bound||w->reply_cancel||!m||m->busy||m->selected<0||m->selected>=m->intents_count||!play||
       w->preparation.state!=PP_NEEDS_REPLY||rec_model_current(w)||
       !rec_model_reply_fields(&w->preparation)||
       strcmp(m->model_intents[m->selected].plan.script,w->preparation.plan.script))return -1;
    struct lx06_listen_asr wrapped;
    if(rec_model_asr_wrap(w,&w->original,&wrapped))return -1;
    p->window=w;p->chain=m;p->scope=scope;p->play=play;p->context=context;
    p->has_channel=channel!=NULL;if(channel)p->channel=*channel;
    w->reply_cancel=rec_model_reply_cancel;w->reply_context=p;
    int rc=pr_begin_final(&p->original,&w->preparation,budget,rec_model_reply_play,
        rec_model_reply_final,rec_model_reply_abort,p,&wrapped,start,max,now);
    if(rc)rec_model_reply_unbind(p);
    return rc;
}
static int rec_source_reply_begin(struct rec_source *s,struct rec_model_reply *reply,int *budget,
        pr_play play,void *context,uint64_t now) {
    if(!s||s->recognizing||s->status!=REC_MODEL_RESULT||s->ready!=rm_ready||rec_source_model_current(s))return -1;
    struct cfg_control timing;
    if(cfg_control_view(&s->record->cfg,s->model.preparation.plan.app,&timing))return -1;
    return rec_model_reply_begin(reply,&s->model,s->policy_ctx,DECL_CTL,NULL,budget,
        play,context,timing.start_ms,timing.max_ms,now);
}
static int rec_entry_reply_begin(struct rec_entry *s,struct rec_model_reply *reply,int *budget,
        pr_play play,void *context,uint64_t now) {
    if(!s||s->busy||s->status!=REC_MODEL_RESULT||s->ready!=rm_ready||rec_entry_model_current(s))return -1;
    unsigned start,max;cfg_channel_timing(&s->record->cfg,&start,&max);
    const struct rec_channel *channel=s->scope==DECL_OFFICIAL?&s->record->settings.official:&s->record->settings.local;
    return rec_model_reply_begin(reply,&s->model,s->policy_ctx,s->scope,channel,budget,play,context,start,max,now);
}
