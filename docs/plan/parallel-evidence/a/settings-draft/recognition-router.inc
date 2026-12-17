/* HOST ONLY. Official final text over an owner-enumerated UNBOUND snapshot.
 * Include after the existing retained source and recognition record helpers.
 * No registry scan, ASR, prompt, model request, cancellation file or execution.
 * The owner must certify the complete eligible set and the official event gate.
 * Callbacks are synchronous and must not close/free this object. */
#ifndef LX06_RECOGNITION_ROUTER_FIXTURE
#error "recognition router is fixture-only"
#endif
#define REC_ROUTER_SCRIPTS 64 /* private bound, not a new product limit */
struct rec_route_input {
    const char *script;
    void *policy_ctx;
};
typedef int (*rec_route_current)(void *,uint64_t,uint64_t);
struct rec_route_item {
    char name[65];
    struct bound_source *source;
    struct rec_record *record;
    void *policy_ctx;
};
struct rec_router {
    struct rec_route_item items[REC_ROUTER_SCRIPTS];
    size_t count;
    uint64_t owner,epoch;
    rec_route_current current;
    bound_current script_current;
    void *context;
    rec_model_ready ready;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    struct rec_model_window model;
    int (*model_before)(void *);
    void *model_before_context;
#endif
    struct wt1_dispatch delivery;
    int busy,revoked,final_seen,status,branch,target;
};
static void rec_router_cancel(struct rec_router *s);
static void rec_router_close(struct rec_router *s) {
    if(!s) return;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    /* Keep the typed callback owner allocated through its outer call. The
     * close request revokes now; explicit close after return releases it. */
    if(s->busy&&s->model.flow){rec_router_cancel(s);return;}
#endif
    s->revoked=1;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    rec_model_dispose(&s->model);
#endif
    for(size_t i=0;i<s->count;i++) {
        rec_record_close(s->items[i].record);
        bound_source_release(s->items[i].source);
    }
    bound_source_erase(s,sizeof(*s));free(s);
}
static int rec_router_check(struct rec_router *s) {
    if(s->revoked||s->current(s->context,s->owner,s->epoch)||s->revoked) goto bad;
    for(size_t i=0;i<s->count;i++) {
        struct bound_source *b=s->items[i].source;
        if(!b||bound_source_current(b,b->script->name,s->owner,s->epoch)||
           s->script_current(s->context,b->script->name,s->owner,s->epoch)||s->revoked||
           bound_source_current(b,b->script->name,s->owner,s->epoch)) goto bad;
    }
    /* A callback for a later script may change an earlier dependency. */
    if(s->current(s->context,s->owner,s->epoch)||s->revoked) goto bad;
    for(size_t i=0;i<s->count;i++) {
        struct bound_source *b=s->items[i].source;
        if(bound_source_current(b,b->script->name,s->owner,s->epoch)) goto bad;
    }
    return CFG_OK;
bad:
    s->revoked=1;return CFG_INVALID;
}
static struct rec_router *rec_router_open(void *scope,int scripts,const char *path,
    const struct rec_route_input *inputs,size_t count,uint64_t owner,uint64_t epoch,
    bound_source_review review,void *review_ctx,rec_route_current current,
    bound_current script_current,void *context,rec_resolve_prompt resolve,
    rec_model_ready ready,const char *field) {
    if(!scope||!path||!review||!current||!script_current||!owner||!epoch||
       count>REC_ROUTER_SCRIPTS||(count&&!inputs)) return NULL;
    /* Refuse duplicates rather than silently applying installation order. */
    for(size_t i=0;i<count;i++) {
        if(!inputs[i].script||!settings_name(inputs[i].script)) return NULL;
        for(size_t j=0;j<i;j++) if(!strcmp(inputs[i].script,inputs[j].script)) return NULL;
    }
    struct rec_router *s=calloc(1,sizeof(*s));if(!s) return NULL;
    s->owner=owner;s->epoch=epoch;s->current=current;s->script_current=script_current;
    s->context=context;s->ready=ready;s->busy=1;s->branch=s->target=-1;
    /* Snapshot the entire ordered input before entering any owner callback. */
    for(size_t i=0;i<count;i++) {
        strcpy(s->items[i].name,inputs[i].script);
        s->items[i].policy_ctx=inputs[i].policy_ctx;
    }
    if(rec_router_check(s)) goto bad;
    for(size_t i=0;i<count;i++) {
        struct rec_route_item *item=&s->items[s->count++];
        item->source=bound_source_acquire(scope,scripts,path,item->name,owner,epoch,
                                          review,review_ctx);
        if(!item->source) goto bad;
        struct bound_source *b=item->source;
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && (defined(LX06_ROSTER_SELECTION_FIXTURE) || defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE))
        if(ready==rm_ready) {
            struct rm_chain *m=item->policy_ctx;
            /* A retained cross-script registry is bound once to this original
             * writer scope; later items may not rebind or replace that owner. */
            if(s->model.retained_chain) {
                if(s->model.retained_chain!=m)goto bad;
            } else if(rec_model_bind_retained(&s->model,m,b))goto bad;
        }
#endif
        const char *raw=b->record.present?(const char *)b->record.bytes:"{}";
        if(rec_record_open_entry(&b->effective,raw,field,resolve,ready,
                           item->policy_ctx,&item->record)||
           memcmp(&b->effective,&item->record->cfg,sizeof(b->effective))||rec_router_check(s)) goto bad;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
        /* A shared registry cannot lend another script's permission/readiness
         * to a model-only channel in this retained source. */
        if(ready==rm_ready&&(item->record->effective.paths[DECL_OFFICIAL]&REC_MODEL_PATH)&&
           (!rm_ready_for(item->policy_ctx,DECL_OFFICIAL,item->name,&item->record->settings.official)||
            rec_router_check(s)))goto bad;
#endif
    }
    s->busy=0;return s;
bad:
    rec_router_close(s);return NULL;
}
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
static int rec_router_model_current(void *ctx);
static void rec_router_cancel(struct rec_router *s) {
    if(!s)return;
    s->revoked=1;
    if(s->ready==rm_ready)for(size_t i=0;i<s->count;i++) {
        struct rm_chain *m=s->items[i].policy_ctx;
        /* Cancel only this router's in-flight invocation. Notify the existing
         * adapter synchronously; checking provenance after return is too late
         * to request cancellation. Idle/shared successor chains are untouched. */
        if(m&&m->epoch==s->epoch&&m->source_current==rec_router_model_current&&m->source_context==s)
            rm_cancel(m);
    }
    rec_model_cancel(&s->model);
}
#else
static void rec_router_cancel(struct rec_router *s) {if(s) s->revoked=1;}
#endif
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
static int rec_router_model_current(void *ctx) {return rec_router_check(ctx);}
/* Bind the original preparation/caps owner before FINAL. The original
 * official delivery callback still owns its cancellation/event gate; it calls
 * rec_router_export_model only from that authorized consumed delivery. */
static int rec_router_bind_model(struct rec_router *s,pp_current current,pp_validate validate,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *),void *ctx) {
    if(!s||s->busy||s->final_seen||s->ready!=rm_ready)return -1;
    s->busy=1;int rc=-1;
    if(!rec_router_check(s)) {
        s->model.live=rec_router_model_current;s->model.source=s;
        rc=rec_model_bind(&s->model,current,validate,sink,ctx);
    }
    s->busy=0;return rc;
}
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int rec_router_bind_model_rows(struct rec_router *s,pp_current current,pp_validate validate,
        pp_rows_validate validate_rows,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *,const struct rs_values *),void *ctx) {
    if(!s||s->busy||s->final_seen||s->ready!=rm_ready)return -1;
    s->busy=1;int rc=-1;
    if(!rec_router_check(s)) {
        s->model.live=rec_router_model_current;s->model.source=s;
        rc=rec_model_bind_rows(&s->model,current,validate,validate_rows,sink,ctx);
    }
    s->busy=0;return rc;
}
#endif
static int rec_router_export_model(struct rec_router *s,const struct wt1_dispatch *d) {
    if(!s||!s->busy||d!=&s->delivery||!d->consumed||s->status!=REC_MODEL_RESULT||
       !s->model.bound||!s->model.observed||rec_router_check(s))return -1;
    return rec_model_sink(&s->model,d);
}
/* The original official owner explicitly supplies its reader-release/check
 * gate. A FINAL event alone does not attest that audio readers are absent. */
static int rec_router_bind_model_before(struct rec_router *s,int (*before)(void *),void *ctx) {
    if(!s||s->busy||s->final_seen||s->model_before||s->ready!=rm_ready||!before)return -1;
    s->busy=1;int rc=-1;
    if(!rec_router_check(s)){s->model_before=before;s->model_before_context=ctx;rc=0;}
    s->busy=0;return rc;
}
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
static int rec_router_bind_flow(struct rec_router *s,rec_flow_current current,rec_flow_sink sink,void *ctx) {
    if(!s||s->busy||s->final_seen||s->ready!=rm_ready)return -1;
    s->busy=1;int rc=-1;
    if(!rec_router_check(s)) {
        s->model.live=rec_router_model_current;s->model.source=s;
        rc=rec_model_bind_flow(&s->model,current,sink,ctx);
    }
    s->busy=0;return rc;
}
/* Only the original official consumed event may call this typed take. It is
 * deliberately separate from the raw EXACT/TEMPLATE dispatch carrier. */
static int rec_router_take_flow(struct rec_router *s,uint64_t owner,uint64_t epoch,ctl_owner_gate gate,void *ctx) {
    if(!s||s->busy||!gate||s->status!=REC_MODEL_FLOW_RESULT||owner!=s->owner||epoch!=s->epoch)return -1;
    s->busy=1;int rc=-1;
    if(!rec_router_check(s))rc=rec_model_flow_take_gated(&s->model,owner,epoch,gate,ctx);
    s->busy=0;return rc;
}
#endif
static int rec_router_model_before(void *ctx) {
    struct rec_router *s=ctx;
    if(rec_router_check(s)||!s->model_before||s->model_before(s->model_before_context)||rec_router_check(s)) {
        rec_router_cancel(s);return -1;
    }
    return 0;
}
static int rec_router_model_enter(struct rec_router *s,struct rm_chain *m) {
    if(!m||m->epoch!=s->epoch||m->busy||m->source_current||m->before_invoke)return -1;
    m->source_current=rec_router_model_current;m->source_context=s;
    if(s->model_before){m->before_invoke=rec_router_model_before;m->before_context=s;}
    return 0;
}
static void rec_router_model_leave(struct rec_router *s,struct rm_chain *m) {
    if(m&&m->source_current==rec_router_model_current&&m->source_context==s) {
        m->source_current=NULL;m->source_context=NULL;
        if(m->before_invoke==rec_router_model_before&&m->before_context==s) {
            m->before_invoke=NULL;m->before_context=NULL;
        }
    }
}
#endif
/* Exactly one official FINAL per object. Provenance/dedup/event eligibility
 * stay with the original official owner, never inferred from text here.
 * Failure is terminal and leaves the caller's output untouched. */
static int rec_router_final(struct rec_router *s,const char *text,struct rec_result *out) {
    if(!s||s->busy||s->final_seen||!out) return CFG_INVALID;
    s->busy=1;s->final_seen=1;int rc=CFG_INVALID;
    struct lx06_match_candidate *candidates=NULL;
    struct rec_result result={.status=REC_UNRECOGNIZED,.branch=-1,.match={.index=-1}};
    struct wt1_dispatch delivery={0};
    int indices[CFG_CANDIDATES],targets[CFG_CANDIDATES],n=0,model=0;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    unsigned char model_paths[REC_ROUTER_SCRIPTS]={0};
#endif
    if(!text||strnlen(text,513)>512) {rc=CFG_CAPACITY;goto done;}
    if(!cfg_utf8_valid(text,strlen(text))||rec_router_check(s)) goto done;
    candidates=calloc(CFG_CANDIDATES,sizeof(*candidates));
    if(!candidates) {rc=CFG_CAPACITY;goto done;}
    for(size_t i=0;i<s->count;i++) {
        struct rec_route_item *item=&s->items[i];struct rec_record *r=item->record;
        struct rec_effective effective;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
        if(s->ready==rm_ready&&s->model_before) {
            struct rm_chain *m=item->policy_ctx;
            if(rec_router_model_enter(s,m)) {rc=CFG_INVALID;goto done;}
            rc=rec_validate(&r->table,&r->settings,rm_final_declared,m,&effective);
            rec_router_model_leave(s,m);
        } else
#endif
        rc=rec_validate(&r->table,&r->settings,s->ready,item->policy_ctx,&effective);
        if(rec_router_check(s)) {rc=CFG_INVALID;goto done;}
        if(rc) goto done;
        unsigned paths=effective.paths[DECL_OFFICIAL];
        model|=!!(paths&REC_MODEL_PATH);
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
        model_paths[i]=!!(paths&REC_MODEL_PATH);
#endif
        if(!(paths&(REC_FIXED_PATH|REC_REGEX_PATH))) continue;
        unsigned char kinds[CFG_CANDIDATES];unsigned inventory;
        rc=rec_inventory(&r->table,DECL_OFFICIAL,kinds,&inventory);if(rc) goto done;
        for(size_t j=0;j<r->table.count[DECL_OFFICIAL];j++) if(paths&kinds[j]) {
            if(n==CFG_CANDIDATES) {rc=CFG_CAPACITY;goto done;}
            rc=decl_candidate(&r->table,DECL_OFFICIAL,j,item->source->script->name,&candidates[n]);
            if(rc) goto done;
            indices[n]=(int)j;targets[n++]=(int)i;
        }
    }
    rc=CFG_OK;
    /* Aggregate BEFORE arbitration. Per-script matching would lose cross-script
     * exact/template priority and conflict rejection. Original matcher once. */
    if(n) rc=lx06_expr_template_match(text,candidates,n,&result.match,&result.branch,EXPR_MATCH_STEPS);
    if(rec_router_check(s)) {rc=CFG_INVALID;goto done;}
    if(rc) goto done;
    if(result.match.kind==LX06_MATCH_EXACT||result.match.kind==LX06_MATCH_TEMPLATE) {
        int k=result.match.index;
        if(k<0||k>=n||wt1_dispatch_result(&delivery,text,candidates,n,&result.match,
                                         "official",s->owner,s->epoch)) {rc=CFG_INVALID;goto done;}
        s->target=targets[k];result.match.index=indices[k];
        delivery.match.index=indices[k];result.status=REC_DETERMINISTIC;
    } else if(result.match.kind!=LX06_MATCH_NONE) result.status=REC_TERMINAL_REJECT;
    else if(model) result.status=REC_MODEL_PENDING;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    if(result.status==REC_MODEL_PENDING&&s->ready==rm_ready) {
        /* One retained registry, one arbitration, one budget. Only the sources
         * whose effective official channel permits model recognition enter the
         * request. Conflicting channel prompts/connections have no implicit
         * winner; refuse that owner configuration before any invocation. */
        struct rm_chain *m=NULL;const struct rec_channel *channel=NULL;
        unsigned allowed=0;
        for(size_t j=0;j<s->count;j++)if(model_paths[j]) {
            struct rm_chain *candidate=s->items[j].policy_ctx;
            const struct rec_channel *ch=&s->items[j].record->settings.official;
            if(!candidate||(m&&m!=candidate)){rc=CFG_INVALID;goto done;}
            if(channel&&(strcmp(channel->connection_id?channel->connection_id:"",ch->connection_id?ch->connection_id:"")||
                         strcmp(channel->prompt?channel->prompt:"",ch->prompt?ch->prompt:""))) {rc=CFG_INVALID;goto done;}
            m=candidate;channel=ch;
            for(int i=0;i<m->intents_count;i++)
                if(!strcmp(m->model_intents[i].plan.script,s->items[j].name))allowed|=1u<<i;
        }
        if((!s->model.bound
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
            &&!s->model.flow
#endif
           )||rec_router_model_enter(s,m)){rc=CFG_INVALID;goto done;}
        int hit=rm_recognize_subset(m,DECL_OFFICIAL,NULL,text,channel,allowed);
        if(hit>0) {
            s->model.chain=m;
            int prepared=rec_model_prepare(&s->model,text,"official",s->owner);
            if(prepared<0)hit=-1;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
            else if(prepared&&(!s->model.flow||!s->model.flow->waiting))hit=-1;
#else
            else if(prepared)hit=-1;
#endif
            s->model.chain=NULL;
        }
        rec_router_model_leave(s,m);
        if(hit<0){rc=CFG_INVALID;goto done;}
        result.status=hit?REC_MODEL_RESULT:REC_UNRECOGNIZED;
        if(hit) {
            #ifdef LX06_RECOGNITION_FLOW_FIXTURE
            if(s->model.flow&&(s->model.flow->ready||s->model.flow->waiting)) {
                result.status=REC_MODEL_FLOW_RESULT;result.branch=-1;
                result.match=(struct lx06_match_result){.kind=LX06_MATCH_NONE,.index=-1};s->target=-1;
                for(size_t j=0;j<s->count;j++)if(model_paths[j]&&!strcmp(s->model.flow->script,s->items[j].name))s->target=(int)j;
                if(s->target<0){rc=CFG_INVALID;goto done;}
            } else
#endif
            {
            if(rm_delivery(m,text,"official",s->owner,&delivery,&result.branch)){rc=CFG_INVALID;goto done;}
            result.match=(struct lx06_match_result){.kind=LX06_MATCH_NONE,.index=-1};s->target=-1;
            for(size_t j=0;j<s->count;j++)if(model_paths[j]&&!strcmp(delivery.script,s->items[j].name))s->target=(int)j;
            if(s->target<0){rc=CFG_INVALID;goto done;}
            }
        }
    }
#endif
    if(rec_router_check(s)) {rc=CFG_INVALID;goto done;}
    s->delivery=delivery;s->status=result.status;s->branch=result.branch;*out=result;
done:
    free(candidates);
    if(rc) {rec_router_cancel(s);memset(&s->delivery,0,sizeof(s->delivery));s->branch=s->target=-1;}
    s->busy=0;return rc;
}
static int rec_router_take(struct rec_router *s,uint64_t owner,uint64_t epoch,
    int (*sink)(void *,const struct wt1_dispatch *),void *ctx) {
    if(!s||s->busy||!sink||owner!=s->owner||epoch!=s->epoch||
       (s->status!=REC_DETERMINISTIC
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
        &&s->status!=REC_MODEL_RESULT
#endif
       )) return CFG_INVALID;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    if(s->status==REC_MODEL_RESULT&&(!s->model.bound||!s->model.observed||
       s->model.preparation.state!=PP_READY))return CFG_INVALID;
#endif
    s->busy=1;int rc=CFG_INVALID;
    if(!rec_router_check(s)) rc=wt1_dispatch_take(&s->delivery,owner,epoch,sink,ctx);
    /* No automatic retry or rollback after entering the sink. */
    s->busy=0;return rc;
}
