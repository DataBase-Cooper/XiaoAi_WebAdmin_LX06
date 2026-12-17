/* Private original parameter-reply/WINDOW composition for a typed flow.
 * Dispose before closing the borrowed entry/chain. No PP hit is fabricated. */
struct rec_flow_reply {
    struct pr_reply original;
    struct rec_entry *entry;
    struct rm_chain *chain;
    struct rec_channel channel;
    pr_play play;void *context;
};
static void rec_flow_reply_unbind(struct rec_flow_reply *p){
    if(p->entry&&p->entry->model.reply_context==p){
        p->entry->model.reply_context=NULL;p->entry->model.reply_cancel=NULL;
    }
}
static int rec_flow_reply_current(void *ctx){
    struct rec_flow_reply *p=ctx;
    return !p->entry||!p->chain||p->chain->canceled||rec_entry_model_current(p->entry)||
        rec_model_flow_current(&p->entry->model);
}
static void rec_flow_reply_abort(void *ctx){
    struct rec_flow_reply *p=ctx;rec_flow_reply_unbind(p);
    if(p->entry)rec_entry_cancel(p->entry,0);
}
static void rec_flow_reply_cancel_hook(void *ctx,uint64_t now){
    struct rec_flow_reply *p=ctx;pr_cancel(&p->original,now);
}
static int rec_flow_reply_consume(void *ctx,int *budget){
    struct rec_flow_reply *p=ctx;
    return rec_flow_reply_current(p)||rm_flow_reply_begin(p->chain,budget)?-1:0;
}
static int rec_flow_reply_ready(void *ctx){
    struct rec_flow_reply *p=ctx;
    return rec_flow_reply_current(p)||rec_model_flow_check(&p->entry->model);
}
static int rec_flow_reply_play(void *ctx,const char *prompt,uint64_t *at){
    struct rec_flow_reply *p=ctx;
    return rec_flow_reply_current(p)||p->play(p->context,prompt,at)||rec_flow_reply_current(p);
}
static int rec_flow_reply_final(void *ctx,const char *text,struct pp_request *unused){
    struct rec_flow_reply *p=ctx;struct rec_entry *s=p->entry;struct rm_chain *m=p->chain;
    struct rec_flow_delivery *f=s->model.flow;
    if(unused||!s->busy||rec_flow_reply_current(p)||!f->waiting||m->text_id==UINT64_MAX||
       rec_model_enter(&s->model,m,s->scope,f->script,f->epoch,rec_entry_model_current,s))return -1;
    m->text_id++;
    int rc=rm_flow_reply(m,&f->object,s->scope,text,&p->channel);
    rec_model_leave(&s->model);
    if(rc||rec_flow_reply_current(p))return -1;
    f->waiting=0;f->ready=1;
    if(rec_model_flow_check(&s->model))return -1;
    rec_flow_reply_unbind(p);return 0;
}
static int rec_entry_flow_reply_begin(struct rec_entry *s,struct rec_flow_reply *p,int *budget,
        pr_play play,void *context,uint64_t now){
    if(!s||s->busy||!p||p->original.busy||p->original.state!=PR_EMPTY||!play||
       s->status!=REC_MODEL_FLOW_RESULT||s->ready!=rm_ready||!s->model.flow||
       !s->model.flow->waiting||s->model.reply_cancel||s->model.busy||rec_entry_model_current(s))return -1;
    struct rm_chain *m=s->policy_ctx;if(!rm_flow_reply_fields(m))return -1;
    struct lx06_listen_asr asr;
    if(rec_model_asr_wrap(&s->model,&s->model.original,&asr))return -1;
    p->entry=s;p->chain=m;p->play=play;p->context=context;
    p->channel=s->scope==DECL_OFFICIAL?s->record->settings.official:s->record->settings.local;
    s->model.reply_cancel=rec_flow_reply_cancel_hook;s->model.reply_context=p;
    struct pr_typed_owner owner={rec_flow_reply_current,rec_flow_reply_consume,
        rec_flow_reply_ready,m->prepared_plan.prompt};
    unsigned start,max;cfg_channel_timing(&s->record->cfg,&start,&max);
    s->busy=1;
    int rc=pr_begin_typed(&p->original,&owner,budget,rec_flow_reply_play,rec_flow_reply_final,
        rec_flow_reply_abort,p,&asr,start,max,now);
    s->busy=0;if(rc)rec_flow_reply_unbind(p);return rc;
}
static int rec_flow_reply_poll(struct rec_flow_reply *p,uint64_t now){
    if(!p||!p->entry||p->entry->busy)return -1;
    struct rec_entry *s=p->entry;s->busy=1;int rc=pr_poll(&p->original,now);s->busy=0;return rc;
}
static int rec_flow_reply_feed(struct rec_flow_reply *p,const void *pcm,size_t bytes,uint64_t now){
    if(!p||!p->entry||p->entry->busy)return -1;
    struct rec_entry *s=p->entry;s->busy=1;int rc=pr_feed(&p->original,pcm,bytes,now);s->busy=0;return rc;
}
static void rec_flow_reply_cancel(struct rec_flow_reply *p,uint64_t now){
    if(!p)return;pr_cancel(&p->original,now);
}
static int rec_flow_reply_dispose(struct rec_flow_reply *p){
    if(!p||p->original.busy||(p->entry&&p->entry->busy)||pr_dispose(&p->original))return -1;
    rec_flow_reply_unbind(p);memset(p,0,sizeof(*p));return 0;
}
