/* The original official FINAL parser and continuation own both observations,
 * wake gates and durable cancellation. Only the preparation carrier differs.
 * Borrowed router/chain outlive this owner; dispose it before closing either. */
enum {ROFR_EMPTY=0,ROFR_OBSERVING,ROFR_WAITING,ROFR_READY,ROFR_DONE,ROFR_FAILED};
struct rec_official_flow_reply {
    struct oi_continuation original;
    struct rec_router *router;struct rm_chain *chain;
    struct rec_flow_delivery *flow;struct rec_channel channel;
    ctl_owner_gate current;pr_play play;void *context;int *budget;
    uint64_t deadline;int selected,state,busy,canceled,started;
    struct wake_mutation_call initial_call,prompt_call,reply_call,delivery_call;
};
static void rec_official_flow_unbind(struct rec_official_flow_reply *p){
    if(p->router&&p->router->model.reply_context==p){
        p->router->model.reply_context=NULL;p->router->model.reply_cancel=NULL;
    }
}
static void rec_official_flow_cancel(struct rec_official_flow_reply *p){
    if(!p||p->canceled)return;p->canceled=1;p->state=ROFR_FAILED;
    rec_official_flow_unbind(p);oi_cont_cancel(&p->original);
    if(p->router)rec_router_cancel(p->router);
}
static void rec_official_flow_cancel_hook(void *ctx,uint64_t now){(void)now;rec_official_flow_cancel(ctx);}
static int rec_official_flow_dispose(struct rec_official_flow_reply *p){
    if(!p||p->busy||p->original.busy||(p->router&&p->router->busy))return -1;
    if(p->state==ROFR_OBSERVING||p->state==ROFR_WAITING||p->state==ROFR_READY)rec_official_flow_cancel(p);
    rec_official_flow_unbind(p);memset(p,0,sizeof(*p));return 0;
}
static int rec_official_flow_current(void *ctx){
    struct rec_official_flow_reply *p=ctx;
    return p->canceled||!p->router||!p->current||p->current(p->context)||p->canceled||
        (p->started&&(!p->chain||p->chain->canceled||p->chain->io.now(p->chain->io.context)>=p->deadline));
}
static int rec_official_flow_prepare(void *ctx,struct rec_flow_delivery *f){
    struct rec_official_flow_reply *p=ctx;struct rec_router *s=p->router;
    if(f!=s->model.flow||s->status!=REC_MODEL_FLOW_RESULT||rec_official_flow_current(p)||
       rec_model_flow_current(&s->model))return -1;
    if(f->ready)return rec_model_flow_check(&s->model);
    if(!f->waiting)return -1;
    if(p->original.state==OI_CONT_EMPTY)return OI_PREPARE_WAIT;
    if(p->started)return p->state==ROFR_WAITING?OI_PREPARE_WAIT:-1;
    if(s->target<0||(size_t)s->target>=s->count||s->model.reply_cancel||!s->model_before)return -1;
    struct rm_chain *m=s->items[s->target].policy_ctx;
    if(!m||!rm_flow_reply_fields(m)||m->io.now(m->io.context)>=p->deadline||rec_router_model_before(s))return -1;
    p->chain=m;p->selected=m->selected;p->flow=f;p->channel=s->items[s->target].record->settings.official;
    if(rm_flow_reply_begin(m,p->budget))return -1;
    p->started=1;p->state=ROFR_WAITING;
    s->model.reply_cancel=rec_official_flow_cancel_hook;s->model.reply_context=p;
    uint64_t now=m->io.now(m->io.context),completed=now;m->busy=1;
    int rc=p->play(p->context,m->prepared_plan.prompt[0]?m->prepared_plan.prompt:"请补充所需信息",&completed);
    m->busy=0;
    if(rc||completed<now||completed>m->io.now(m->io.context)||rec_official_flow_current(p)||
       rec_router_model_before(s)||rec_model_flow_current(&s->model))return -1;
    return OI_PREPARE_WAIT;
}
static int rec_official_flow_source_current(void *ctx){
    struct rec_official_flow_reply *p=ctx;
    if(rec_official_flow_current(p)||oi_cont_check(&p->original)){rec_official_flow_cancel(p);return -1;}
    return 0;
}
static int rec_official_flow_finalize(void *ctx,const char *text){
    struct rec_official_flow_reply *p=ctx;struct rec_router *s=p->router;struct rm_chain *m=p->chain;
    if(!p->started||p->state!=ROFR_WAITING||!p->budget||*p->budget!=1||rec_official_flow_current(p)||
       !m||m->selected!=p->selected||m->reply_used||m->text_id==UINT64_MAX||
       p->flow!=s->model.flow||!p->flow->waiting||rec_router_model_enter(s,m))return -1;
    m->text_id++;m->source_current=rec_official_flow_source_current;m->source_context=p;
    int rc=rm_flow_reply(m,&p->flow->object,DECL_OFFICIAL,text,&p->channel);
    if(m->source_current==rec_official_flow_source_current&&m->source_context==p){
        m->source_current=rec_router_model_current;m->source_context=s;
    }
    rec_router_model_leave(s,m);
    if(rc||rec_official_flow_current(p)||rec_model_flow_current(&s->model))return -1;
    p->flow->waiting=0;p->flow->ready=1;
    if(rec_model_flow_check(&s->model))return -1;p->state=ROFR_READY;return 0;
}
static int rec_official_flow_begin(struct rec_official_flow_reply *p,struct rec_router *s,
        const char *event,size_t size,ctl_owner_gate current,pr_play play,void *ctx,int *budget,uint64_t deadline){
    if(!p||p->busy||(p->state!=ROFR_EMPTY&&p->state!=ROFR_OBSERVING)||!s||s->busy||s->ready!=rm_ready||
       !s->model.flow||!s->model_before||!current||!play||!budget||*budget||!deadline)return -1;
    if(p->state==ROFR_OBSERVING&&(p->router!=s||p->current!=current||p->play!=play||
       p->context!=ctx||p->budget!=budget||p->deadline!=deadline))return -1;
    p->router=s;p->current=current;p->play=play;p->context=ctx;p->budget=budget;p->deadline=deadline;p->busy=1;
    int rc=oi_instruction_run_flow_opt(s,event,size,rec_official_flow_current,rec_official_flow_prepare,
        p,&p->original,&p->initial_call);
    if(rc||!p->initial_call.entered||p->initial_call.result||p->initial_call.release_failed||p->canceled)goto fail;
    if(!s->final_seen){(void)oi_cont_dispose(&p->original);p->state=ROFR_OBSERVING;p->busy=0;return OI_PREPARE_WAIT;}
    if(p->original.state==OI_CONT_WAITING)rc=oi_cont_resume(&p->original,&p->prompt_call);
    p->busy=0;
    if(rc==OI_PREPARE_WAIT&&p->started&&!p->canceled)return rc;
    if(!rc&&s->model.flow->consumed&&!s->model.flow->canceled){p->state=ROFR_DONE;rec_official_flow_unbind(p);return 0;}
fail:p->busy=0;rec_official_flow_cancel(p);return -1;
}
static int rec_official_flow_final(struct rec_official_flow_reply *p,const char *event,size_t size){
    if(!p||p->busy||p->state!=ROFR_WAITING||p->canceled||!p->router||p->router->busy)return -1;
    p->busy=1;int rc=oi_cont_final_run(&p->original,event,size,rec_official_flow_finalize,p,&p->reply_call);
    if(!rc)rc=oi_cont_resume(&p->original,&p->delivery_call);p->busy=0;
    if(rc==OI_PREPARE_WAIT&&!p->canceled)return rc;
    if(!rc&&p->router->model.flow->consumed&&!p->router->model.flow->canceled){
        p->state=ROFR_DONE;rec_official_flow_unbind(p);return 0;
    }
    rec_official_flow_cancel(p);return -1;
}
