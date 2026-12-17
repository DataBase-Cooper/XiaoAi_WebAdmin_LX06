/* HOST ONLY. Original official FINAL -> selected preparation reply -> original
 * continuation. No ASR attachment, WINDOW, event parser or candidate rematch.
 * Dispose this borrowed owner before closing its router. Callbacks may cancel,
 * but must not dispose this object or its router while a callback is running. */
#if !defined(LX06_RECOGNITION_MODEL_FIXTURE) || !defined(LX06_RECOGNITION_INSTRUCTION_FIXTURE)
#error "official model reply requires the original model and instruction owners"
#endif
enum {ROMR_EMPTY=0,ROMR_WAITING,ROMR_READY,ROMR_DONE,ROMR_FAILED,ROMR_OBSERVING};
struct rec_official_model_reply {
    struct oi_continuation original;
    struct rec_router *router;
    struct rm_chain *chain;
    struct pp_plan plan;
    struct rec_channel channel;
    ctl_owner_gate current;
    int (*play)(void *,const char *,uint64_t *);
    void *context;
    int *budget;
    uint64_t deadline;
    unsigned fields;
    int selected,state,busy,canceled,started,delivery_attempted,delivery_result;
    struct wake_mutation_call initial_call,prompt_call,reply_call,delivery_call;
};
static int rec_official_model_source_current(void *);
static void rec_official_model_unbind(struct rec_official_model_reply *p) {
    if(p->router&&p->router->model.reply_context==p) {
        p->router->model.reply_context=NULL;p->router->model.reply_cancel=NULL;
    }
}
static void rec_official_model_cancel(struct rec_official_model_reply *p) {
    if(!p||p->canceled)return;
    p->canceled=1;p->state=ROMR_FAILED;
    rec_official_model_unbind(p);oi_cont_cancel(&p->original);
    if(p->chain&&p->chain->source_current==rec_official_model_source_current&&p->chain->source_context==p)
        rm_cancel(p->chain);
    if(p->router)rec_router_cancel(p->router);
}
static void rec_official_model_cancel_hook(void *ctx,uint64_t now) {
    (void)now;rec_official_model_cancel(ctx);
}
static int rec_official_model_dispose(struct rec_official_model_reply *p) {
    if(!p||p->busy||p->original.busy||(p->router&&p->router->busy))return -1;
    if(p->state==ROMR_OBSERVING||p->state==ROMR_WAITING||p->state==ROMR_READY)rec_official_model_cancel(p);
    rec_official_model_unbind(p);memset(p,0,sizeof(*p));return 0;
}
static int rec_official_model_current(void *ctx) {
    struct rec_official_model_reply *p=ctx;
    return p->canceled||!p->router||!p->current||p->current(p->context)||p->canceled||
        (p->started&&(!p->chain||p->chain->io.now(p->chain->io.context)>=p->deadline));
}
static unsigned rec_official_model_fields(const struct pp_request *r) {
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
static int rec_official_model_prepare(void *ctx,const struct wt1_dispatch *d,int branch) {
    struct rec_official_model_reply *p=ctx;struct rec_router *s=p->router;
    struct rec_model_window *w=&s->model;struct pp_request *r=&w->preparation;
    if(d!=&s->delivery||branch!=s->branch||s->status!=REC_MODEL_RESULT||!w->observed||
       rec_official_model_current(p)||pp_live(r)||
       (p->started&&(!p->chain||p->chain->selected!=p->selected||
        memcmp(&p->plan,&r->plan,sizeof(r->plan)))))return -1;
    if(r->state==PP_READY)return 0;
    if(r->state!=PP_NEEDS_REPLY)return -1;
    if(p->original.state==OI_CONT_EMPTY)return OI_PREPARE_WAIT;
    if(p->started)return p->state==ROMR_WAITING?OI_PREPARE_WAIT:-1;
    if(!p->budget||*p->budget||r->reply_started||!p->play||s->target<0||
       (size_t)s->target>=s->count||w->reply_cancel||!s->model_before)return -1;
    struct rm_chain *m=s->items[s->target].policy_ctx;
    if(!m||m->busy||m->selected<0||m->selected>=m->intents_count||!m->prepared||
       strcmp(m->model_intents[m->selected].plan.script,r->plan.script)||
       memcmp(&m->prepared_plan,&r->plan,sizeof(r->plan))||
       !(p->fields=rec_official_model_fields(r))||pp_review(r,0))return -1;
    uint64_t now=m->io.now(m->io.context);
    if(now>=p->deadline||rec_router_model_before(s))return -1;
    p->chain=m;p->selected=m->selected;p->plan=r->plan;
    p->channel=s->items[s->target].record->settings.official;
    p->started=1;*p->budget=1;r->reply_started=1;p->state=ROMR_WAITING;
    w->reply_cancel=rec_official_model_cancel_hook;w->reply_context=p;
    uint64_t completed=now;r->busy=1;
    int rc=p->play(p->context,r->plan.prompt[0]?r->plan.prompt:"请补充所需信息",&completed);
    r->busy=0;
    if(rc||completed<now||completed>m->io.now(m->io.context)||
       rec_official_model_current(p)||rec_router_model_before(s)||pp_live(r))return -1;
    return OI_PREPARE_WAIT;
}
static int rec_official_model_sink(void *ctx,const struct wt1_dispatch *d) {
    struct rec_official_model_reply *p=ctx;
    if(rec_official_model_current(p)||p->delivery_attempted)return -1;
    p->delivery_attempted=1;
    p->delivery_result=rec_router_export_model(p->router,d);return p->delivery_result;
}
static int rec_official_model_source_current(void *ctx) {
    struct rec_official_model_reply *p=ctx;
    if(rec_official_model_current(p)||oi_cont_check(&p->original)) {
        rec_official_model_cancel(p);return -1;
    }
    return 0;
}
static int rec_official_model_finalize(void *ctx,const char *text) {
    struct rec_official_model_reply *p=ctx;struct rec_router *s=p->router;
    struct rm_chain *m=p->chain;struct pp_request *r=&s->model.preparation;
    if(!p->started||p->state!=ROMR_WAITING||!p->budget||*p->budget!=1||
       rec_official_model_current(p)||!m||m->selected!=p->selected||m->reply_used||
       m->text_id==UINT64_MAX||memcmp(&p->plan,&r->plan,sizeof(r->plan))||
       pp_live(r)||rec_router_model_enter(s,m))return -1;
    m->text_id++;
    m->source_current=rec_official_model_source_current;m->source_context=p;
    int rc=rm_reply(m,r,DECL_OFFICIAL,text,&p->channel,p->fields);
    if(m->source_current==rec_official_model_source_current&&m->source_context==p) {
        m->source_current=rec_router_model_current;m->source_context=s;
    }
    rec_router_model_leave(s,m);
    if(rc||rec_official_model_current(p)||r->state!=PP_READY||pp_live(r))return -1;
    p->state=ROMR_READY;return 0;
}
static int rec_official_model_begin(struct rec_official_model_reply *p,struct rec_router *s,
        const char *event,size_t size,ctl_owner_gate current,
        int (*play)(void *,const char *,uint64_t *),void *ctx,int *budget,uint64_t deadline) {
    if(!p||p->busy||(p->state!=ROMR_EMPTY&&p->state!=ROMR_OBSERVING)||!s||s->busy||s->ready!=rm_ready||
       !s->model.bound||!s->model_before||!current||!play||!budget||*budget||!deadline)return -1;
    if(p->state==ROMR_OBSERVING&&(p->router!=s||p->current!=current||p->play!=play||
       p->context!=ctx||p->budget!=budget||p->deadline!=deadline))return -1;
    p->router=s;p->current=current;p->play=play;p->context=ctx;p->budget=budget;p->deadline=deadline;p->busy=1;
    int rc=oi_instruction_run_opt(s,event,size,rec_official_model_current,
        rec_official_model_prepare,rec_official_model_sink,p,&p->original,&p->initial_call);
    if(rc||!p->initial_call.entered||p->initial_call.result||p->initial_call.release_failed||p->canceled) {
        p->busy=0;rec_official_model_cancel(p);return -1;
    }
    /* Original partial/malformed/duplicate observations have not selected a
     * request. Keep that parser history without spending the reply allowance. */
    if(!rc&&!s->final_seen&&!p->canceled) {
        (void)oi_cont_dispose(&p->original);p->state=ROMR_OBSERVING;p->busy=0;
        return OI_PREPARE_WAIT;
    }
    if(!rc&&p->original.state==OI_CONT_WAITING)
        rc=oi_cont_resume(&p->original,&p->prompt_call);
    p->busy=0;
    if(rc==OI_PREPARE_WAIT&&p->started&&!p->canceled)return OI_PREPARE_WAIT;
    if(!rc&&s->model.preparation.state==PP_CONSUMED&&p->delivery_attempted&&!p->delivery_result) {
        p->state=ROMR_DONE;rec_official_model_unbind(p);return 0;
    }
    rec_official_model_cancel(p);return -1;
}
static int rec_official_model_final(struct rec_official_model_reply *p,const char *event,size_t size) {
    if(!p||p->busy||p->state!=ROMR_WAITING||p->canceled||!p->router||p->router->busy)return -1;
    p->busy=1;
    int rc=oi_cont_final_run(&p->original,event,size,rec_official_model_finalize,p,&p->reply_call);
    if(!rc)rc=oi_cont_resume(&p->original,&p->delivery_call);
    p->busy=0;
    if(rc==OI_PREPARE_WAIT&&!p->canceled)return rc;
    if(!rc&&p->router->model.preparation.state==PP_CONSUMED) {
        p->state=ROMR_DONE;rec_official_model_unbind(p);return 0;
    }
    rec_official_model_cancel(p);return -1;
}
