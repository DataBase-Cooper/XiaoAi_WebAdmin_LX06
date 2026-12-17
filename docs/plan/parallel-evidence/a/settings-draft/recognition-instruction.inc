/* HOST ONLY. Include after recognition-router.inc and the pinned generated
 * original instruction blocks. One synchronous original event owner; no new
 * service, registry/parser/matcher, model client or business executor.
 * Retained settings source must be acquired BEFORE entering wake mutation.
 * The original static parser/observation state is deliberately NOT reentrant.
 * Callbacks may revoke/cancel; never close/free the borrowed router. */
#ifndef LX06_RECOGNITION_INSTRUCTION_FIXTURE
#error "recognition instruction is fixture-only"
#endif
struct rec_flow_delivery;
typedef int (*oi_prepare_flow)(void *,struct rec_flow_delivery *);
typedef int (*oi_prepare_result)(void *,const struct wt1_dispatch *,int);
/* Explicit opt-in only. The old entry still treats every nonzero prepare
 * result as refusal. Borrowed router/context outlive this continuation. */
enum {OI_PREPARE_WAIT=1};
enum {OI_CONT_EMPTY=0,OI_CONT_WAITING,OI_CONT_DONE,OI_CONT_FAILED};
struct oi_continuation {
    struct rec_router *router;
    ctl_owner_gate current;
    oi_prepare_result prepare;
    int (*sink)(void *,const struct wt1_dispatch *);
    void *context;
    struct wt1_dispatch hit;
    struct rec_flow_delivery *flow;oi_prepare_flow flow_prepare;
    char id[96],marker[128],reply_id[96];
    int branch,state,busy,canceled,final_used;
};
struct oi_binding {
    struct rec_router *router;
    ctl_owner_gate current;
    oi_prepare_result prepare;
    int (*sink)(void *,const struct wt1_dispatch *);
    void *context;
    int has_marker,allow_flow;oi_prepare_flow flow_prepare;
    char marker[128];
    struct oi_continuation *continuation;
    void (*reply_final)(void *,const char *,const char *);
    void *reply_context;
};
static struct oi_binding oi_bound;
static void oi_cont_cancel(struct oi_continuation *p) {
    if(!p)return;
    p->canceled=1;
    if(!p->busy) {
        bound_source_erase(&p->hit,sizeof(p->hit));
        bound_source_erase(p->id,sizeof(p->id));
        bound_source_erase(p->marker,sizeof(p->marker));
        bound_source_erase(p->reply_id,sizeof(p->reply_id));
        p->router=NULL;p->current=NULL;p->prepare=NULL;p->sink=NULL;p->context=NULL;
        p->flow=NULL;p->flow_prepare=NULL;
        p->state=OI_CONT_FAILED;
    }
}
static int oi_cont_dispose(struct oi_continuation *p) {
    if(!p||p->busy)return -1;
    bound_source_erase(p,sizeof(*p));return 0;
}
static int oi_owner(void *ctx) {
    (void)ctx;struct oi_binding *b=&oi_bound;char binding[65];
    if(!b->router||!b->current||((!b->prepare||!b->sink)&&!b->allow_flow)||
       (b->continuation&&b->continuation->canceled)||
       rec_router_check(b->router)||b->current(b->context)||rec_router_check(b->router)||
       (b->continuation&&b->continuation->canceled))return -1;
    /* Original binding helper semantics: missing/open-failed means absent;
     * malformed/nonempty rejects. Strict production path owner still needed. */
    if(lx06_official_bind_read_at(LX06_OFFICIAL_BIND_PATH,binding,sizeof(binding))!=0)return -1;
    if(b->has_marker) {
        char now[128];oi_snapshot(now,sizeof(now));
        if(strcmp(now,b->marker)||!lx06_scripts_allowed()||oi_worker||!oi_gate_ready())return -1;
    }
    return 0;
}
static int oi_live(const char *marker) {
    char now[128];
    if(oi_owner(NULL)||wake_mutation_guard(wm_active,wm_gate,wm_gate_context))return -1;
    oi_snapshot(now,sizeof(now));
    return strcmp(marker,now)||!lx06_scripts_allowed()||oi_worker||!oi_gate_ready();
}
static int oi_deliver(void *ctx,const struct wt1_dispatch *d) {
    const char *marker=ctx;
    if(oi_live(marker))return -1;
    return oi_bound.sink(oi_bound.context,d);
}
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
static int oi_flow_gate(void *ctx) {return oi_live(ctx);}
#endif
static void oi_recognize(const char *id,const char *speech) {
    struct oi_binding *b=&oi_bound;struct rec_result result;
    char marker[128];if(oi_snapshot(marker,sizeof(marker))<=0)return;
    strcpy(b->marker,marker);b->has_marker=1;
    if(oi_live(marker))return;
    /* Reuse the pinned original FINAL/observation parser for the one reply.
     * This branch never rematches, starts a WINDOW or replaces the hit. */
    if(b->reply_final){b->reply_final(b->reply_context,id,speech);return;}
    if(rec_router_final(b->router,speech,&result))return;
    int typed=0;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    typed=b->allow_flow&&result.status==REC_MODEL_FLOW_RESULT;
#endif
    int hit=result.status==REC_DETERMINISTIC;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    hit=hit||result.status==REC_MODEL_RESULT;
#endif
    int reject=result.status==REC_TERMINAL_REJECT&&
        (result.match.kind==LX06_MATCH_REJECT||result.match.kind==LX06_MATCH_AMBIGUOUS);
    /* Explicit owner preparation is mandatory, including caps/parameter and
     * execution eligibility. A capture alone is not an executable operation.
     * Model/MISS/incomplete preparation never pretends to be ready here. */
    if(!hit&&!reject&&!typed)return;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(typed) {
        b->router->busy=1;
        int prepared=b->flow_prepare?b->flow_prepare(b->context,b->router->model.flow):
            rec_model_flow_check(&b->router->model);
        int invalid=(b->flow_prepare&&rec_model_flow_current(&b->router->model))||oi_live(marker);
        b->router->busy=0;if(invalid)return;
        if(prepared==OI_PREPARE_WAIT&&b->continuation){
            struct oi_dialog *d=oi_find_dialog(id,1);if(!d||d->canceled)return;d->final=1;
            struct oi_continuation *p=b->continuation;
            p->router=b->router;p->current=b->current;p->context=b->context;
            p->flow=b->router->model.flow;p->flow_prepare=b->flow_prepare;
            p->branch=result.branch;strcpy(p->id,id);strcpy(p->marker,marker);p->state=OI_CONT_WAITING;return;
        }
        if(prepared)return;
    }
#endif
    if(hit) {
        if(!b->prepare||!b->sink)return;
        b->router->busy=1;
        int prepared=b->prepare(b->context,&b->router->delivery,result.branch);
        b->router->busy=0;
        if(prepared==OI_PREPARE_WAIT&&b->continuation) {
            struct oi_continuation *p=b->continuation;
            b->router->busy=1;
            int invalid=oi_live(marker)||b->router->delivery.consumed;
            b->router->busy=0;
            if(invalid)return;
            /* Original observation dedup is distinct from the dialog ledger.
             * Reserve its original slot now, without persisting a cancel. */
            struct oi_dialog *d=oi_find_dialog(id,1);
            if(!d||d->canceled)return;
            d->final=1;
            p->router=b->router;p->current=b->current;p->prepare=b->prepare;
            p->sink=b->sink;p->context=b->context;p->hit=b->router->delivery;
            p->branch=result.branch;strcpy(p->id,id);strcpy(p->marker,marker);
            p->state=OI_CONT_WAITING;return;
        }
        if(prepared)return;
    }
    if(oi_live(marker))return;
    struct oi_dialog *d=oi_find_dialog(id,1);if(!d)return;
    d->final=1;d->canceled=1;
    if(!oi_save_canceled()) {d->canceled=0;return;}
    if(oi_live(marker))return; /* persisted cancellation cannot be rolled back */
    if(reject) {oi_note("prompt","reject");return;}
    #ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(typed) {
        (void)rec_router_take_flow(b->router,b->router->owner,b->router->epoch,oi_flow_gate,marker);return;
    }
#endif
    (void)rec_router_take(b->router,b->router->owner,b->router->epoch,oi_deliver,marker);
}
struct oi_request {const char *text;size_t size;};
static int oi_consume(struct wake_mutation_scope *scope,void *ctx) {
    struct oi_request *q=ctx;
    if(wm_active)return -1;
    wm_active=scope;
    if(wake_mutation_guard(scope,wm_gate,wm_gate_context))return -1;
    oi_instruction(q->text,q->size);oi_bound.has_marker=0;return 0;
}
static int oi_instruction_run_impl(struct rec_router *router,const char *text,size_t size,
        ctl_owner_gate current,oi_prepare_result prepare,
        int (*sink)(void *,const struct wt1_dispatch *),void *context,
        struct oi_continuation *pending,struct wake_mutation_call *out,int allow_flow,oi_prepare_flow flow_prepare) {
    if(!out)return -1;
    *out=(struct wake_mutation_call){0,-1,0};
    if(wm_active||wm_held||oi_bound.router||!router||!text||!current||((!prepare||!sink)&&!allow_flow)||
       (pending&&(pending->busy||pending->state!=OI_CONT_EMPTY||pending->canceled)))return -1;
    if(pending)pending->busy=1;
    oi_bound=(struct oi_binding){.router=router,.current=current,.prepare=prepare,
        .sink=sink,.context=context,.continuation=pending,.allow_flow=allow_flow,.flow_prepare=flow_prepare};
    struct oi_request request={text,size};wm_gate=oi_owner;wm_gate_context=NULL;
    int rc=wake_mutation_run(WWBASE,WM_LOCK_DIRECTORY,oi_consume,&request,oi_owner,NULL,out);
    wm_active=NULL;wm_gate=NULL;
    bound_source_erase(&oi_bound,sizeof(oi_bound));
    if(pending) {
        pending->busy=0;
        if(rc||out->release_failed||pending->canceled||pending->state!=OI_CONT_WAITING)
            oi_cont_cancel(pending);
    }
    return rc;
}
static int oi_instruction_run_opt(struct rec_router *router,const char *text,size_t size,
        ctl_owner_gate current,oi_prepare_result prepare,
        int (*sink)(void *,const struct wt1_dispatch *),void *context,
        struct oi_continuation *pending,struct wake_mutation_call *out) {
    return oi_instruction_run_impl(router,text,size,current,prepare,sink,context,pending,out,0,NULL);
}
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
static int oi_instruction_run_flow_opt(struct rec_router *router,const char *text,size_t size,
        ctl_owner_gate current,oi_prepare_flow prepare,void *context,
        struct oi_continuation *pending,struct wake_mutation_call *out){
    if(!prepare)return -1;
    return oi_instruction_run_impl(router,text,size,current,NULL,NULL,context,pending,out,1,prepare);
}
/* The caller explicitly opts into this private typed carrier. The ORIGINAL
 * parser, wake gate, observation dedup and durable cancellation still own it. */
static int oi_instruction_run_flow(struct rec_router *router,const char *text,size_t size,
        ctl_owner_gate current,oi_prepare_result prepare,
        int (*sink)(void *,const struct wt1_dispatch *),void *context,struct wake_mutation_call *out) {
    return oi_instruction_run_impl(router,text,size,current,prepare,sink,context,NULL,out,1,NULL);
}
#endif
static int oi_instruction_run(struct rec_router *router,const char *text,size_t size,
        ctl_owner_gate current,oi_prepare_result prepare,
        int (*sink)(void *,const struct wt1_dispatch *),void *context,
        struct wake_mutation_call *out) {
    return oi_instruction_run_opt(router,text,size,current,prepare,sink,context,NULL,out);
}
/* Resume the ORIGINAL result under a fresh original wake mutation scope.
 * No event parse, rematch, new request, ASR attach or prompt occurs here.
 * A still-pending owner may return WAIT; all other failures are terminal.
 * dispose/cancel does not close borrowed reply/request/source objects. */
static int oi_cont_check(struct oi_continuation *p) {
    if(p->canceled||!p->router||p->router->branch!=p->branch||oi_live(p->marker))return -1;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(p->flow){if(p->flow!=p->router->model.flow||p->flow->consumed||rec_model_flow_current(&p->router->model))return -1;}
    else
#endif
    if(memcmp(&p->hit,&p->router->delivery,sizeof(p->hit)))return -1;
    struct oi_dialog *d=oi_find_dialog(p->id,0);
    if(!d||!d->final||d->canceled)return -1;
    if(p->reply_id[0]) {
        d=oi_find_dialog(p->reply_id,0);
        if(!d||!d->final||d->canceled)return -1;
    }
    return 0;
}
struct oi_resume_call {struct oi_continuation *pending;int waiting;};
static int oi_cont_commit(struct wake_mutation_scope *scope,void *ctx) {
    struct oi_resume_call *call=ctx;struct oi_continuation *p=call->pending;
    if(wm_active)return -1;
    wm_active=scope;
    if(oi_cont_check(p))return -1;
    int rc=p->flow?p->flow_prepare(p->context,p->flow):p->prepare(p->context,&p->router->delivery,p->branch);
    if(oi_cont_check(p))return -1;
    if(rc==OI_PREPARE_WAIT) {call->waiting=1;return OI_PREPARE_WAIT;}
    if(rc)return -1;
    struct oi_dialog *d=oi_find_dialog(p->id,0);
    struct oi_dialog *answer=p->reply_id[0]?oi_find_dialog(p->reply_id,0):NULL;
    if(p->reply_id[0]&&(!answer||!answer->final||answer->canceled))return -1;
    d->canceled=1;if(answer)answer->canceled=1;
    if(!oi_save_canceled()) {d->canceled=0;if(answer)answer->canceled=0;return -1;}
    if(oi_live(p->marker))return -1; /* original persisted cancel stays */
    p->router->busy=0; /* original take immediately sets busy before callbacks */
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(p->flow)return rec_router_take_flow(p->router,p->flow->owner,p->flow->epoch,oi_flow_gate,p->marker);
#endif
    return rec_router_take(p->router,p->hit.owner,p->hit.epoch,oi_deliver,p->marker);
}
static int oi_cont_resume(struct oi_continuation *p,struct wake_mutation_call *out) {
    if(!out)return -1;
    *out=(struct wake_mutation_call){0,-1,0};
    if(!p||p->busy||p->state!=OI_CONT_WAITING||p->canceled||
       wm_active||wm_held||oi_bound.router||!p->router||p->router->busy)return -1;
    struct rec_router *router=p->router;p->busy=router->busy=1;
    oi_bound=(struct oi_binding){.router=p->router,.current=p->current,.prepare=p->prepare,
        .sink=p->sink,.context=p->context,.has_marker=1,.continuation=p,.allow_flow=p->flow!=NULL,.flow_prepare=p->flow_prepare};
    strcpy(oi_bound.marker,p->marker);wm_gate=oi_owner;wm_gate_context=NULL;
    struct oi_resume_call call={p,0};
    int rc=wake_mutation_run(WWBASE,WM_LOCK_DIRECTORY,oi_cont_commit,&call,oi_owner,NULL,out);
    wm_active=NULL;wm_gate=NULL;bound_source_erase(&oi_bound,sizeof(oi_bound));
    p->busy=router->busy=0;
    if(!rc&&out->entered&&call.waiting&&!out->release_failed&&!p->canceled)
        return OI_PREPARE_WAIT;
    int done=!rc&&out->entered&&!out->result&&!out->release_failed&&!p->canceled;
    oi_cont_cancel(p);p->state=done?OI_CONT_DONE:OI_CONT_FAILED;
    return done?0:-1;
}

/* Consume an optional reply through the ORIGINAL official parser and gate.
 * Only the first eligible decoded FINAL reaches the selected request owner.
 * Partials, duplicate observations and unrelated protocols remain waiting.
 * Caller resumes the preserved original hit after this mutation scope exits. */
struct oi_final_call {
    struct oi_continuation *pending;
    int (*finalize)(void *,const char *);
    void *context;
    int seen,failed;
};
static void oi_cont_receive(void *ctx,const char *id,const char *text) {
    struct oi_final_call *call=ctx;struct oi_continuation *p=call->pending;
    if(call->seen||p->final_used||oi_cont_check(p)) {call->failed=1;return;}
    struct oi_dialog *d=oi_find_dialog(id,1);
    if(!d||d->final||d->canceled||!strcmp(id,p->id)){call->failed=1;return;}
    call->seen=1;p->final_used=1;d->final=1;strcpy(p->reply_id,id);
    if(call->finalize(call->context,text)||oi_cont_check(p))call->failed=1;
}
static int oi_cont_final_run(struct oi_continuation *p,const char *text,size_t size,
        int (*finalize)(void *,const char *),void *ctx,struct wake_mutation_call *out) {
    if(!out)return -1;
    *out=(struct wake_mutation_call){0,-1,0};
    if(!p||p->busy||p->state!=OI_CONT_WAITING||p->canceled||p->final_used||
       wm_active||wm_held||oi_bound.router||!p->router||p->router->busy||!text||!finalize)return -1;
    struct rec_router *router=p->router;p->busy=router->busy=1;
    struct oi_final_call call={p,finalize,ctx,0,0};
    oi_bound=(struct oi_binding){.router=router,.current=p->current,.prepare=p->prepare,
        .sink=p->sink,.context=p->context,.has_marker=1,.continuation=p,.allow_flow=p->flow!=NULL,.flow_prepare=p->flow_prepare,
        .reply_final=oi_cont_receive,.reply_context=&call};
    strcpy(oi_bound.marker,p->marker);wm_gate=oi_owner;wm_gate_context=NULL;
    struct oi_request request={text,size};
    int rc=wake_mutation_run(WWBASE,WM_LOCK_DIRECTORY,oi_consume,&request,oi_owner,NULL,out);
    wm_active=NULL;wm_gate=NULL;bound_source_erase(&oi_bound,sizeof(oi_bound));
    p->busy=router->busy=0;
    if(rc||!out->entered||out->result||out->release_failed||p->canceled||call.failed) {
        oi_cont_cancel(p);return -1;
    }
    return call.seen?0:OI_PREPARE_WAIT;
}
