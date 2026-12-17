/* Include after the original helper, retained source and recognition record.
 * Only explicit declared CTL; channel off never disables a declared CTL entry.
 * Source record/settings/deployment are retained through the one reply. */
#ifndef LX06_RECOGNITION_SOURCE_FIXTURE
#error "recognition retained source is fixture-only"
#endif
#include "recognition-window.h"
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
#include "caps.h"
#endif
#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
#if !defined(LX06_PARAMETER_COMPLETION_FIXTURE) || !defined(LX06_PARAMETER_PROJECTION_FIXTURE)
#error "deterministic reply requires original preparation and projection composition"
#endif
#include "parameter-projection.h"
#endif
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
#if !defined(LX06_ROSTER_SELECTION_FIXTURE) || !defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE)
#error "typed CTL WINDOW requires original retained model/roster source composition"
#endif
static int rm_effective_list_approve(void *,const char *,const char *,const struct cfg_row *,unsigned);
#endif
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
static int rm_effective_bind_owner(struct rm_chain *,int,int);
#endif

#ifdef LX06_RECOGNITION_MODEL_FIXTURE
/* The original WINDOW retains this adapter, which closes its own attachment
 * once before inference. A residual reader is refusal, never readiness. */
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
#include "recognition-flow-delivery.h"
#endif
struct rec_model_window {
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    struct rec_flow_delivery *flow;
#endif
    struct lx06_listen_asr original;
    int attached,busy,bound,observed;
    struct rm_chain *chain;
    struct wt1_dispatch delivery;
    struct pp_request preparation;
    pp_current current;
    pp_validate validate;
    int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *);
    struct rm_chain *retained_chain; /* owns dup locks until this request closes */
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    pp_rows_validate rows_validate;
    int (*rows_sink)(void *,const struct wt1_dispatch *,const struct pp_values *,const struct rs_values *);
#endif
    void *owner_context;
    int (*live)(void *);
    void *source;
    void (*reply_cancel)(void *,uint64_t);
    void *reply_context; /* borrowed original reply, disposed before source */
};
static int rec_model_asr_open(void *ctx) {
    struct rec_model_window *w=ctx;
    if(w->attached)return -1;
    int rc=w->original.open(w->original.ctx);if(!rc)w->attached=1;return rc;
}
static void rec_model_asr_close(void *ctx) {
    struct rec_model_window *w=ctx;
    if(w->attached){w->attached=0;w->original.close(w->original.ctx);}
}
static int rec_model_asr_feed(void *ctx,const void *pcm,size_t bytes,uint64_t now) {
    struct rec_model_window *w=ctx;
    return !w->attached?-1:w->original.feed?w->original.feed(w->original.ctx,pcm,bytes,now):0;
}
static int rec_model_asr_poll(void *ctx,char *out,size_t cap,uint64_t now) {
    struct rec_model_window *w=ctx;
    return w->attached?w->original.poll(w->original.ctx,out,cap,now):-1;
}
static int rec_model_asr_readers(void *ctx) {
    struct rec_model_window *w=ctx;return w->original.readers(w->original.ctx);
}
static int rec_model_asr_speech(void *ctx,uint64_t *at) {
    struct rec_model_window *w=ctx;
    return w->attached&&w->original.speech_seen?w->original.speech_seen(w->original.ctx,at):0;
}
static int rec_model_asr_wrap(struct rec_model_window *w,const struct lx06_listen_asr *in,
                              struct lx06_listen_asr *out) {
    if(!in||!in->open||!in->close||!in->poll||!in->readers||w->attached)return -1;
    w->original=*in;
    *out=(struct lx06_listen_asr){w,rec_model_asr_open,rec_model_asr_close,rec_model_asr_feed,
        rec_model_asr_poll,rec_model_asr_readers,rec_model_asr_speech};return 0;
}
static int rec_model_current(void *ctx) {
    struct rec_model_window *w=ctx;return !w->live||w->live(w->source);
}
static int rec_model_before(void *ctx) {
    struct rec_model_window *w=ctx;
    if((!w->bound
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
        &&!w->flow
#endif
       )||rec_model_current(w))goto bad;
    rec_model_asr_close(w);
    if(rec_model_asr_readers(w)!=0||rec_model_current(w))goto bad;
    return 0;
bad:rm_cancel(w->chain);return -1;
}
static void rec_model_cancel(struct rec_model_window *w) {
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    rec_model_flow_cancel(w);
#endif
    if(w->chain&&w->chain->source_current==rec_model_current&&w->chain->source_context==w)
        rm_cancel(w->chain);
    if(w->retained_chain){rm_cancel(w->retained_chain);w->retained_chain=NULL;}
    if(w->reply_cancel) {
        void (*cancel)(void *,uint64_t)=w->reply_cancel;void *ctx=w->reply_context;
        w->reply_cancel=NULL;w->reply_context=NULL;cancel(ctx,0);
    }
    if(w->observed)pp_cancel(&w->preparation);
}
static void rec_model_dispose(struct rec_model_window *w) {
    rec_model_cancel(w);rec_model_asr_close(w);pp_dispose(&w->preparation);
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    rec_model_flow_dispose(w);
#endif
    if(w->retained_chain){rm_cancel(w->retained_chain);w->retained_chain=NULL;}
}
static int rec_model_bind(struct rec_model_window *w,pp_current current,pp_validate validate,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *),void *context) {
    if(w->busy||w->bound||w->observed||!current||!validate||!sink)return -1;
    w->current=current;w->validate=validate;w->sink=sink;w->owner_context=context;w->bound=1;return 0;
}
#if defined(LX06_ROSTER_SELECTION_FIXTURE) || defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE)
/* Every retained model input shares this ORIGINAL settings description. The
 * existing script/record/schema checks still run; no competing SH reopen. */
static int rec_model_bind_retained(struct rec_model_window *w,struct rm_chain *m,const struct bound_source *b) {
    if(!m||!b)return -1;
    int any=0;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    for(int i=0;i<m->intents_count;i++)if(m->model_intents[i].roster)any=1;
#endif
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
    if(m->effective_count)any=1;
#endif
    if(!any)return 0; /* Unavailable model cannot block unrelated deterministic paths. */
    if(m->busy||m->canceled||m->epoch!=b->epoch||w->retained_chain)return -1;
    w->retained_chain=m; /* Own partial attachments too, including failed readiness. */
#ifndef LX06_PARAMETER_COMPLETION_FIXTURE
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
    #ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(m->effective_count&&rec_flow_bind_retained(m,b))return -1;
#else
    if(m->effective_count&&rm_effective_bind_owner(m,b->store,b->lock))return -1;
#endif
#endif
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    for(int i=0;i<m->intents_count;i++)if(m->model_intents[i].roster) {
        if(
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
           rec_flow_bind_roster(m,i,b)
#else
           ext_settings_bind_owner(&m->model_intents[i].roster->saved,b->store,b->lock)
#endif
          ) {
            rm_cancel(m);return -1;
        }
    }
#endif
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
    #ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(m->effective_count&&rec_flow_bind_retained(m,b))return -1;
#else
    if(m->effective_count&&rm_effective_bind_owner(m,b->store,b->lock))return -1;
#endif
#endif
#endif
    return 0;
}
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int rec_model_bind_rows(struct rec_model_window *w,pp_current current,pp_validate validate,
        pp_rows_validate validate_rows,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *,const struct rs_values *),void *context) {
    if(w->busy||w->bound||w->observed||!current||!validate||!validate_rows||!sink)return -1;
    w->current=current;w->validate=validate;w->rows_validate=validate_rows;w->rows_sink=sink;
    w->owner_context=context;w->bound=1;return 0;
}
static int rec_model_pp_rows_validate(void *ctx,const struct pp_plan *p,const struct pp_values *v,const struct rs_values *r) {
    struct rec_model_window *w=ctx;
    return rec_model_current(w)||!w->rows_validate||
        w->rows_validate(w->owner_context,p,v,r)||rec_model_current(w);
}
#endif
static int rec_model_pp_current(void *ctx,const struct wt1_dispatch *d,int branch) {
    struct rec_model_window *w=ctx;
    return rec_model_current(w)||!w->current||w->current(w->owner_context,d,branch)||rec_model_current(w);
}
static int rec_model_pp_validate(void *ctx,const struct pp_plan *p,const struct pp_values *v,int complete) {
    struct rec_model_window *w=ctx;
    return rec_model_current(w)||!w->validate||w->validate(w->owner_context,p,v,complete)||rec_model_current(w);
}
static int rec_model_enter(struct rec_model_window *w,struct rm_chain *m,int scope,const char *script,
        uint64_t epoch,int (*live)(void *),void *source) {
    if(!m||w->busy||m->epoch!=epoch||m->source_current||m->before_invoke)return -1;
    (void)scope;(void)script; /* rm_recognize scopes the actual model candidate. */
    w->chain=m;w->live=live;w->source=source;w->busy=1;
    m->source_current=rec_model_current;m->source_context=w;
    m->before_invoke=rec_model_before;m->before_context=w;return 0;
}
static void rec_model_leave(struct rec_model_window *w) {
    struct rm_chain *m=w->chain;
    if(m&&m->source_current==rec_model_current&&m->source_context==w) {
        m->source_current=NULL;m->source_context=NULL;m->before_invoke=NULL;m->before_context=NULL;
    }w->busy=0;w->chain=NULL;
}
static int rec_model_prepare(struct rec_model_window *w,const char *text,const char *source,uint64_t owner) {
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(w->chain&&w->chain->result.intent>=0&&w->chain->result.intent<w->chain->intents_count&&
       w->chain->model_intents[w->chain->result.intent].mapping_kind==RM_MAPPING_FLOW)
        return rec_model_flow_prepare(w,text,source,owner);
#endif
    int branch;
    if(w->observed||rec_model_current(w)||rm_delivery(w->chain,text,source,owner,&w->delivery,&branch))return -1;
    w->observed=1;
    return rm_prepare(w->chain,&w->preparation,text,source,owner,rec_model_pp_current,rec_model_pp_validate,w);
}
static int rec_model_sink(void *ctx,const struct wt1_dispatch *delivery) {
    struct rec_model_window *w=ctx;struct pp_values values;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(w->rows_sink) {
        struct rs_values rows;
        if(rec_model_current(w)||pp_export_typed(&w->preparation,delivery,&values,&rows,
            rec_model_pp_rows_validate,w)||rec_model_current(w))return -1;
        return w->rows_sink(w->owner_context,delivery,&values,rows.array||rows.count?&rows:NULL);
    }
#endif
    if(rec_model_current(w)||pp_export(&w->preparation,delivery,&values)||rec_model_current(w))return -1;
    return w->sink(w->owner_context,delivery,&values);
}
static int rec_model_take(struct rec_model_window *w,uint64_t owner,uint64_t epoch) {
    if(w->busy||!w->observed||w->preparation.state!=PP_READY||rec_model_current(w))return -1;
    w->busy=1;int rc=wt1_dispatch_take(&w->delivery,owner,epoch,rec_model_sink,w);w->busy=0;return rc;
}
#endif

struct rec_source {
    struct expr_source retained;
    struct rec_record *record;
    rec_model_ready ready;
    void *policy_ctx;
    char name[65];
    int recognizing, status;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    int prepare_deterministic,preparation_polling,closing;
    struct rct_source *ctl_preparation; /* original CTL view, no model registry */
#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
    struct pr_reply preparation_reply;
    struct prp_projection *preparation_projection;
#endif
#endif
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
    struct rs_source *typed_source; /* owned proof survives model cancellation */
    char typed_app[81];
#endif
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    struct rec_model_window model;
    char model_source[9];
#endif
};
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
#include "recognition-ctl-preparation.inc"
#endif
static void rec_source_close(struct rec_source *s) {
    if(!s) return;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(s->closing)return;
    s->closing=1;
    /* A callback can revoke an active owner, but cannot free its active frame. */
    if(s->recognizing||s->preparation_polling) {
        s->retained.revoked=1;rec_model_cancel(&s->model);
        decl_expr_guard_cancel(s->retained.window,0);s->closing=0;return;
    }
#endif
#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
    /* Reply borrows PP and retained record; close it before either owner. */
    (void)pr_dispose(&s->preparation_reply);
    (void)prp_close(s->preparation_projection);s->preparation_projection=NULL;
    s->model.reply_cancel=NULL;s->model.reply_context=NULL;
#endif
    /* ASR close/current can still consult BOTH owned dependencies. */
    decl_expr_guard_close(s->retained.window);
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    rec_model_dispose(&s->model);
#endif
    rec_record_close(s->record);
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
    if(s->typed_source){rs_close(s->typed_source);free(s->typed_source);}
#endif
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    rct_close(s->ctl_preparation);s->ctl_preparation=NULL;
#endif
    bound_source_release(s->retained.source);
    bound_source_erase(s,sizeof(*s));free(s);
}
static int rec_source_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    struct rec_source *s=ctx;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(s->closing)return -1;
#endif
    if(expr_source_current(&s->retained,name,owner,epoch))return -1;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(s->ctl_preparation&&rct_current(s->ctl_preparation))return -1;
#endif
    return 0;
}
static int rec_source_resolve(void *ctx,const char *name,uint64_t owner,uint64_t epoch,
                               const struct cfg **out) {
    struct rec_source *s=ctx;
    if(!out||rec_source_current(s,name,owner,epoch)) return -1;
    *out=&s->record->cfg;return 0;
}
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
static int rec_source_model_current(void *ctx) {
    struct rec_source *s=ctx;struct bound_source *b=s->retained.source;
    return !b||rec_source_current(s,s->name,b->owner,b->epoch);
}
#endif
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
static int rec_source_list_approve(void *ctx,const char *key,const char *raw,const struct cfg_row *row,unsigned lists) {
    struct rec_source *s=ctx;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(s->ctl_preparation)return s->ctl_preparation->extension?
        rm_effective_list_approve(&s->ctl_preparation->saved,key,raw,row,lists):-1;
#endif
    return s->typed_source?rm_effective_list_approve(&s->typed_source->saved,key,raw,row,lists):-1;
}
/* This is called only after the ORIGINAL capture owns the same script,
 * record and writer lock. The model's source is retained, never re-created. */
static int rec_source_rows_captured(struct bound_source *b,void *ctx) {
    struct rec_source *s=ctx;struct rm_chain *m=s->policy_ctx;
    if(s->ready!=rm_ready||!m||!m->effective_count||s->typed_source||
       rec_model_bind_retained(&s->model,m,b))return -1;
    for(int i=0;i<m->intents_count;i++) {
        struct rm_intent *in=&m->model_intents[i];
        if(strcmp(in->plan.script,s->name)||strcmp(in->plan.app,s->typed_app)||!in->roster)continue;
        const char *raw=b->record.present?(const char *)b->record.bytes:"{}";
        if(!ext_settings_identity(&in->roster->saved.script_stat,&b->script->stat)||
           strcmp(in->roster->saved.raw,raw))return -1;
        s->typed_source=calloc(1,sizeof(*s->typed_source));if(!s->typed_source)return -1;
        s->typed_source->saved.dir=s->typed_source->saved.owner_lock=-1;
        return rs_retain(s->typed_source,in->roster);
    }
    return -1;
}
#endif
static int rec_source_match(void *ctx,const char *text,struct lx06_match_result *out,int *branch) {
    struct rec_source *s=ctx;
    if(s->recognizing) return CFG_INVALID;
    s->recognizing=1;
    struct rec_result result;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    int model=s->ready==rm_ready;
    if(model&&rec_model_enter(&s->model,s->policy_ctx,DECL_CTL,s->name,
        s->retained.source->epoch,rec_source_model_current,s)){s->recognizing=0;return CFG_INVALID;}
#endif
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    int rc;
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(s->ctl_preparation)rc=rec_match_impl(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
        DECL_CTL,s->name,text,&result,s->ready,rec_source_list_approve,s);
    else
#endif
    if(s->typed_source)rc=rec_match_rows_final(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
        s->name,text,&result,rec_source_list_approve,s);
    else
#endif
    rc=rec_match_final(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
#else
    int rc=rec_match(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
#endif
                     DECL_CTL,s->name,text,&result);
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    if(model) {
        if(!rc&&result.status==REC_MODEL_RESULT) {
            rc=rec_model_prepare(&s->model,text,s->model_source,s->retained.source->owner);
            /* The original WINDOW must not remap this as a regex row. Its
             * MISS ends capture; the source keeps a distinct model result. */
            result.match=(struct lx06_match_result){.kind=LX06_MATCH_NONE,.index=-1};result.branch=-1;
        }
        rec_model_leave(&s->model);
    }
#endif
    s->recognizing=0;
    if(rc) return rc;
    s->status=result.status;
    /* An unresolved model request remains a refusal; never invent a matcher
     * hit or fall back to an unrelated deterministic control row. */
    if(result.status==REC_MODEL_PENDING||result.status==REC_DISABLED) return CFG_INVALID;
    *out=result.match;*branch=result.branch;return CFG_OK;
}
static struct rec_source *rec_source_open_impl(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,
    const struct lx06_listen_asr *asr,uint64_t now,int typed,const void *caps_snapshot) {
    if(!current||!name||strnlen(name,65)>64) return NULL;
    struct rec_source *s=calloc(1,sizeof(*s));if(!s) return NULL;
    strcpy(s->name,name);s->ready=ready;s->policy_ctx=policy_ctx;
    s->retained.current=current;s->retained.context=context;
#ifndef LX06_PARAMETER_COMPLETION_FIXTURE
    (void)caps_snapshot;
#endif
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
    if(typed) {
        if(!app||strnlen(app,sizeof(s->typed_app))>=sizeof(s->typed_app))goto bad;
        strcpy(s->typed_app,app);
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
        if(typed==2) {
            if(!caps_snapshot)goto bad;
            s->ctl_preparation=calloc(1,sizeof(*s->ctl_preparation));if(!s->ctl_preparation)goto bad;
            s->ctl_preparation->saved.dir=s->ctl_preparation->saved.owner_lock=-1;
            s->ctl_preparation->caps_snapshot=caps_snapshot;
            int n=snprintf(s->ctl_preparation->script,sizeof(s->ctl_preparation->script),"%s/%s",path,name);
            if(n<0||(size_t)n>=sizeof(s->ctl_preparation->script))goto bad;
            s->retained.source=bound_source_acquire_rows(scope,scripts,path,name,owner,epoch,review,review_ctx,
                rec_source_list_approve,s,rct_captured);
        } else
#endif
        s->retained.source=bound_source_acquire_rows(scope,scripts,path,name,owner,epoch,review,review_ctx,
            rec_source_list_approve,s,rec_source_rows_captured);
    } else
#else
    if(typed)goto bad;
#endif
    s->retained.source=bound_source_acquire(scope,scripts,path,name,owner,epoch,review,review_ctx);
    if(!s->retained.source) goto bad;
    struct bound_source *b=s->retained.source;
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && (defined(LX06_ROSTER_SELECTION_FIXTURE) || defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE))
    if(!typed&&ready==rm_ready&&rec_model_bind_retained(&s->model,policy_ctx,b))goto bad;
#endif
    const char *raw=b->record.present?(const char *)b->record.bytes:"{}";
    /* The effective CTL overlay is idempotent: rec_record_open uses the SAME
     * captured record and original overlay, no reopen/unlocked settings read.
     * Check the resulting cfg byte-for-byte before any ASR attachment. */
    if(rec_source_current(s,name,owner,epoch)||
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
       (typed?rec_record_open_schema_rows_impl(
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
        s->ctl_preparation?s->ctl_preparation->saved.schema:
#endif
        s->typed_source->saved.schema,&b->effective,raw,field,app,
        resolve_prompt,ready,policy_ctx,&s->record,rec_source_list_approve,s):
        rec_record_open(&b->effective,raw,field,app,resolve_prompt,ready,policy_ctx,&s->record))||
#else
       rec_record_open(&b->effective,raw,field,app,resolve_prompt,ready,policy_ctx,&s->record)||
#endif
       memcmp(&b->effective,&s->record->cfg,sizeof(b->effective))||
       rec_source_current(s,name,owner,epoch)) goto bad;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    struct lx06_listen_asr wrapped;
    if(ready==rm_ready
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
       ||typed==2
#endif
       ) {
        if(s->record->effective.paths[DECL_CTL]&REC_MODEL_PATH)
            if(ready!=rm_ready||rm_ready_for(policy_ctx,DECL_CTL,name,NULL)!=1)goto bad;
        if(!source||(strcmp(source,"local")&&strcmp(source,"official"))||rec_model_asr_wrap(&s->model,asr,&wrapped))goto bad;
        strcpy(s->model_source,source);asr=&wrapped;
    }
#endif
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
    if(typed)s->retained.window=decl_expr_guard_open_rec_rows(rec_source_resolve,s,app,name,source,wake_text,
        owner,epoch,rec_source_current,s,asr,now,rec_source_match,s,rec_source_list_approve,s);
    else
#endif
    s->retained.window=decl_expr_guard_open_rec(rec_source_resolve,s,app,name,source,wake_text,
        owner,epoch,rec_source_current,s,asr,now,rec_source_match,s);
    if(!s->retained.window) goto bad;
    return s;
bad:
    rec_source_close(s);return NULL;
}

static struct rec_source *rec_source_open(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,
    const struct lx06_listen_asr *asr,uint64_t now) {
    return rec_source_open_impl(scope,scripts,path,app,name,source,wake_text,owner,epoch,
        review,review_ctx,current,context,resolve_prompt,ready,policy_ctx,field,asr,now,0,NULL);
}
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
static struct rec_source *rec_source_open_rows(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,
    const struct lx06_listen_asr *asr,uint64_t now) {
    return rec_source_open_impl(scope,scripts,path,app,name,source,wake_text,owner,epoch,
        review,review_ctx,current,context,resolve_prompt,ready,policy_ctx,field,asr,now,1,NULL);
}
#endif

#ifdef LX06_RECOGNITION_MODEL_FIXTURE
/* CTL callers use this source adapter for both deterministic and model paths.
 * The underlying guarded WINDOW continues to own capture/prompt lifecycle. */
static int rec_source_bind_model(struct rec_source *s,pp_current current,pp_validate validate,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *),void *ctx) {
    if(!s||s->recognizing||s->ready!=rm_ready||rec_source_model_current(s))return -1;
    return rec_model_bind(&s->model,current,validate,sink,ctx);
}
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int rec_source_bind_model_rows(struct rec_source *s,pp_current current,pp_validate validate,
        pp_rows_validate validate_rows,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *,const struct rs_values *),void *ctx) {
    if(!s||s->recognizing||s->ready!=rm_ready||rec_source_model_current(s))return -1;
    return rec_model_bind_rows(&s->model,current,validate,validate_rows,sink,ctx);
}
#endif
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
/* Legacy original CTL entry: no model registry/configuration is constructed. */
static struct rec_source *rec_source_open_prepared(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current,void *context,const char *field,const br_json *caps_snapshot,
    const struct lx06_listen_asr *asr,uint64_t now) {
    return rec_source_open_impl(scope,scripts,path,app,name,source,wake_text,owner,epoch,
        review,review_ctx,current,context,NULL,NULL,NULL,field,asr,now,2,caps_snapshot);
}
/* Explicit same-owner scalar preparation. The flag is not model permission.
 * Call before polling the original WINDOW; actual model paths are unchanged. */
static int rec_source_bind_preparation(struct rec_source *s,pp_current current,pp_validate validate,
    int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *),void *ctx) {
    if(!s||s->closing||s->recognizing||s->preparation_polling||s->prepare_deterministic)return -1;
    if(!s->ctl_preparation&&(!s->typed_source||!s->model.retained_chain||
       !s->model.retained_chain->effective_count))return -1;
    s->recognizing=1;
    int rc=rec_source_model_current(s)?-1:rec_model_bind(&s->model,current,validate,sink,ctx);
    if(!rc&&rec_source_model_current(s))rc=-1;
    if(!rc)s->prepare_deterministic=1;
    s->recognizing=0;return rc;
}
static int rec_source_prepare_selected(struct rec_source *s) {
    if(s->ctl_preparation)return rct_prepare_selected(s);
    struct rec_model_window *w=&s->model;struct rm_chain *m=w->retained_chain;
    struct wt1_dispatch hit;struct decl_expr_control control;
    if(!s->prepare_deterministic||w->observed||!w->bound||!m||m->canceled||
       !m->effective_count||!s->typed_source||rec_source_model_current(s)||
       !rm_effective_live(m)||decl_expr_guard_preparation(s->retained.window,&hit,&control))return -1;
    struct rm_intent *selected=NULL;
    for(int i=0;i<m->intents_count;i++) {
        struct rm_intent *in=&m->model_intents[i];const struct pp_plan *p=&in->plan;
        if(!(in->scopes&(1U<<DECL_CTL))||strcmp(p->script,hit.script)||strcmp(p->app,s->typed_app)||
           p->index!=hit.match.index||p->line!=hit.line||p->branch!=control.branch||strcmp(p->op,control.op))continue;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
        if(in->mapping_kind!=RM_MAPPING_OP)return -1;
#endif
        if(selected)return -1;selected=in;
    }
    if(!selected||!selected->roster||
       !ext_settings_current(&selected->roster->saved)||
       strcmp(selected->roster->binding,s->typed_source->binding)||
       strcmp(selected->roster->saved.raw,s->typed_source->saved.raw)||
       !ext_settings_identity(&selected->roster->saved.script_stat,&s->typed_source->saved.script_stat)||
       !ext_settings_identity(&selected->roster->saved.record_stat,&s->typed_source->saved.record_stat))return -1;
    struct rs_target target={0};strcpy(target.kind,"op_param");
    strcpy(target.app,selected->plan.app);strcpy(target.op,selected->plan.op);
    w->live=rec_source_model_current;w->source=s;w->delivery=hit;w->observed=1;
    int rc=pp_start_rows_retained(&w->preparation,&selected->plan,&hit,control.branch,
        rec_model_pp_current,rec_model_pp_validate,w,selected->roster,&target);
    if(rec_source_model_current(s)||m->canceled||!rm_effective_live(m)) {pp_cancel(&w->preparation);return -1;}
    return rc;
}
#endif
static int rec_source_poll(struct rec_source *s,uint64_t now,struct lx06_listen_outcome *out) {
    if(!s||s->recognizing)return CFG_INVALID;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(s->closing||s->preparation_polling)return CFG_INVALID;
    if(s->prepare_deterministic)s->preparation_polling=1;
#endif
    struct lx06_listen_outcome value={0};
    int rc=decl_expr_guard_poll(s->retained.window,now,&value);
    if(rc>0&&s->status==REC_MODEL_RESULT) {
        if(value.readers_after_close!=0) {
            s->retained.revoked=1;rec_model_cancel(&s->model);
            decl_expr_guard_cancel(s->retained.window,now);
            memset(&value,0,sizeof(value));value.status=LX06_LISTEN_CANCELLED;
            value.match.index=value.branch=-1;
        } else if(value.status==LX06_LISTEN_MISS)value.prompt[0]=0;
    }
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(rc>0&&value.status==LX06_LISTEN_HIT&&s->status==REC_DETERMINISTIC&&s->prepare_deterministic&&!s->model.observed) {
        s->recognizing=1;
        int failed=value.readers_after_close||rec_source_prepare_selected(s);
        s->recognizing=0;
        if(failed) {
            s->retained.revoked=1;rec_model_cancel(&s->model);decl_expr_guard_cancel(s->retained.window,now);
            memset(&value,0,sizeof(value));value.status=LX06_LISTEN_CANCELLED;value.match.index=value.branch=-1;
        }
    }
    s->preparation_polling=0;
#endif
    if(out)*out=value;
    return rc;
}
static int rec_source_take(struct rec_source *s,uint64_t owner,uint64_t epoch,
        int (*sink)(void *,const struct wt1_dispatch *,const struct decl_expr_control *),void *ctx) {
    if(!s||s->recognizing)return CFG_INVALID;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(s->closing||s->preparation_polling)return CFG_INVALID;
    if(s->prepare_deterministic&&s->status==REC_DETERMINISTIC) {
        s->recognizing=1;
        int rc=CFG_INVALID;
        if(!rec_source_model_current(s)&&s->model.observed&&s->model.preparation.state==PP_READY)
            rc=decl_expr_guard_take_prepared(s->retained.window,owner,epoch,&s->model.preparation,s->model.sink,s->model.owner_context);
        s->recognizing=0;return rc;
    }
#endif
    if(rec_source_model_current(s))return CFG_INVALID;
    if(s->status==REC_MODEL_RESULT)return rec_model_take(&s->model,owner,epoch);
    return decl_expr_guard_take(s->retained.window,owner,epoch,sink,ctx);
}
static void rec_source_cancel(struct rec_source *s,uint64_t now) {
    if(!s)return;
#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
    if(s->closing)return;
    int active=s->recognizing;s->recognizing=1;
#endif
    s->retained.revoked=1;rec_model_cancel(&s->model);
    decl_expr_guard_cancel(s->retained.window,now);
#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
    s->recognizing=active;
#endif
}
#endif

#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
static const struct rec_record *rec_source_reply_resolve(void *ctx,const struct pp_request *request,int *scope) {
    struct rec_source *s=ctx;
    if(!s||!scope||request!=&s->model.preparation||rec_source_model_current(s)||
       !s->prepare_deterministic||s->status!=REC_DETERMINISTIC||
       strcmp(request->plan.app,s->typed_app)||strcmp(request->plan.script,s->name))return NULL;
    *scope=DECL_CTL;return s->record;
}
static void rec_source_preparation_reply_cancel(void *ctx,uint64_t now) {
    struct rec_source *s=ctx;pr_cancel(&s->preparation_reply,now);
}
/* This callback supplies only original source-owned declaration readiness.
 * Its distinct address prevents rec_match from invoking a new model intent.
 * No provider available/refresh/invoke callback is consulted for a reply. */
static int rec_source_reply_declared(void *ctx,int scope,const struct rec_channel *channel) {
    struct rec_source *s=ctx;
    if(!s||!s->recognizing||rec_source_model_current(s))return -1;
    if(s->ctl_preparation||s->ready!=rm_ready)return -1;
    struct rm_chain *chain=s->policy_ctx;
    if(rec_model_enter(&s->model,chain,scope,s->name,s->model.preparation.hit.epoch,
        rec_source_model_current,s))return -1;
    int declared=rm_final_declared(chain,scope,channel);
    rec_model_leave(&s->model);
    return rec_source_model_current(s)?-1:declared;
}
struct rec_source_reply_call {struct rec_source *source;pr_play play;void *context;uint64_t now;};
static int rec_source_preparation_reply_enter(void *ctx,int *original_budget) {
    struct rec_source_reply_call *call=ctx;struct rec_source *s=call->source;
    struct cfg_control timing;struct lx06_listen_asr wrapped;
    if(rec_source_model_current(s)||cfg_control_view(&s->record->cfg,s->model.preparation.plan.app,&timing)||
       rec_model_asr_wrap(&s->model,&s->model.original,&wrapped))return -1;
    return prp_begin(s->preparation_projection,&s->preparation_reply,original_budget,
        call->play,call->context,&wrapped,timing.start_ms,timing.max_ms,call->now);
}
static int rec_source_preparation_reply_begin(struct rec_source *s,pr_play play,void *ctx,uint64_t now) {
    if(!s||s->closing||s->recognizing||s->preparation_polling||!play||!s->prepare_deterministic||
       s->status!=REC_DETERMINISTIC||!s->model.observed||s->model.preparation.state!=PP_NEEDS_REPLY||
       s->preparation_projection||s->preparation_reply.state!=PR_EMPTY||s->model.reply_cancel)return -1;
    s->recognizing=1;int rc=-1;
    if(rec_source_model_current(s))goto done;
    s->preparation_projection=prp_open_ctl(&s->model.preparation,s->record,rec_source_list_approve,s,
        rec_source_reply_resolve,s,rec_source_reply_declared,s);
    if(!s->preparation_projection||rec_source_model_current(s))goto done;
    s->model.reply_cancel=rec_source_preparation_reply_cancel;s->model.reply_context=s;
    struct rec_source_reply_call call={s,play,ctx,now};
    rc=decl_expr_guard_begin_reply(s->retained.window,s->model.preparation.hit.owner,
        s->model.preparation.hit.epoch,rec_source_preparation_reply_enter,&call);
done:
    if(rc)rec_source_cancel(s,now);
    s->recognizing=0;return rc;
}
static int rec_source_preparation_reply_feed(struct rec_source *s,const void *pcm,size_t bytes,uint64_t now) {
    if(!s||s->closing||s->recognizing||s->preparation_polling||s->preparation_reply.state!=PR_LISTENING)return -1;
    s->recognizing=1;int rc=rec_source_model_current(s)?-1:pr_feed(&s->preparation_reply,pcm,bytes,now);
    if(rc||rec_source_model_current(s)){rec_source_cancel(s,now);rc=-1;}
    s->recognizing=0;return rc;
}
static int rec_source_preparation_reply_poll(struct rec_source *s,uint64_t now) {
    if(!s||s->closing||s->recognizing||s->preparation_polling||s->preparation_reply.state!=PR_LISTENING)return -1;
    s->recognizing=1;int rc=rec_source_model_current(s)?-1:pr_poll(&s->preparation_reply,now);
    if(rc<0||rec_source_model_current(s)){rec_source_cancel(s,now);rc=-1;}
    s->recognizing=0;return rc;
}
#endif
