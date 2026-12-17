/* Same retained record -> selected bound channel -> original WINDOW/dispatch.
 * Caller already selected and authorized the wake target. Not an official
 * unbound router, public lease, model connector, or business mapper. */
#include "recognition-channel.h"
#if defined(LX06_RECOGNITION_STARTUP_FIXTURE) && defined(LX06_RECOGNITION_FLOW_FIXTURE)
struct rec_entry;
struct rec_startup_flow;
static void rec_entry_startup_flow_dispose(struct rec_entry *);
#endif
struct rec_entry {
    struct expr_source retained;
    struct rec_record *record;
    struct bound_channel *channel;
    struct wt1_dispatch identity;
    rec_model_ready ready;
    void *policy_ctx;
    int scope,busy,cancelled,status,branch,started,startup_lists;
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
    struct rm_effective_source *startup;
    int startup_selected;
    struct pr_reply startup_reply;
    struct prp_projection *startup_projection;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    struct rec_startup_flow *startup_flow;
#endif
#endif
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
    struct ext_settings_view *rows;
    char rows_path[512];
#endif
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    struct rec_model_window model;
#endif
};
static void rec_entry_cancel(struct rec_entry *,uint64_t);
static void rec_entry_close(struct rec_entry *s) {
    if(!s) return;
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
    if(s->busy&&s->startup){rec_entry_cancel(s,0);return;}
    (void)pr_dispose(&s->startup_reply);
    (void)prp_close(s->startup_projection);s->startup_projection=NULL;
    if(s->startup){s->model.reply_cancel=NULL;s->model.reply_context=NULL;}
#endif
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    /* A synchronous typed callback can request cancellation, but the outer
     * owner still borrows this address. Retry close after that call returns. */
    if(s->busy&&s->model.flow){rec_entry_cancel(s,0);return;}
#endif
    bound_channel_close(s->channel);
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    rec_model_dispose(&s->model);
#endif
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    rec_entry_startup_flow_dispose(s);
#endif
    rm_effective_source_close(s->startup);
#endif
    rec_record_close(s->record);
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
    if(s->rows){ext_settings_close(s->rows);free(s->rows);}
#endif
    bound_source_release(s->retained.source);
    bound_source_erase(s,sizeof(*s));free(s);
}
static int rec_entry_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    struct rec_entry *s=ctx;
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
    if(s->startup&&!ext_settings_current(&s->startup->saved))s->cancelled=1;
#endif
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
    if(s->rows&&(!ext_settings_current(s->rows)||(s->model.retained_chain&&
        (s->model.retained_chain->canceled||s->model.retained_chain->epoch!=s->identity.epoch))))s->cancelled=1;
#endif
    if(s->cancelled||expr_source_current(&s->retained,name,owner,epoch)||s->cancelled) {
        s->cancelled=1;return -1;
    }
    return 0;
}
static int rec_entry_check(struct rec_entry *s,uint64_t now) {
    if(rec_entry_current(s,s->identity.script,s->identity.owner,s->identity.epoch)) {
        bound_channel_cancel(s->channel,now);return -1;
    }
    return 0;
}
static int rec_entry_startup_match(struct rec_entry *,const char *,struct rec_result *);
static int rec_entry_startup_list_approve(void *,const struct cfg *,const char *,unsigned,
        const struct expr_program *,struct expr_list_bounds *);
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
#include "recognition-startup-preparation.inc"
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
#include "recognition-startup-flow.inc"
#endif
#endif
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
static int rec_entry_model_current(void *ctx) {
    struct rec_entry *s=ctx;return rec_entry_current(s,s->identity.script,s->identity.owner,s->identity.epoch);
}
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int rec_entry_bind_model_rows(struct rec_entry *s,pp_current current,pp_validate validate,
        pp_rows_validate validate_rows,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *,const struct rs_values *),void *ctx) {
    if(!s||s->busy||s->ready!=rm_ready||rec_entry_model_current(s))return -1;
    return rec_model_bind_rows(&s->model,current,validate,validate_rows,sink,ctx);
}
#endif
static int rec_entry_bind_model(struct rec_entry *s,pp_current current,pp_validate validate,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *),void *ctx) {
    if(!s||s->busy||s->ready!=rm_ready||rec_entry_model_current(s))return -1;
    return rec_model_bind(&s->model,current,validate,sink,ctx);
}
#endif
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
static int rec_entry_bind_flow(struct rec_entry *s,rec_flow_current current,rec_flow_sink sink,void *ctx) {
    if(!s||s->busy||s->status||s->ready!=rm_ready||rec_entry_model_current(s))return -1;
    return rec_model_bind_flow(&s->model,current,sink,ctx);
}
static int rec_entry_take_flow(struct rec_entry *s,uint64_t owner,uint64_t epoch) {
    if(!s||s->busy||!s->started||
       (s->status!=REC_MODEL_FLOW_RESULT
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
        &&!(s->status==REC_DETERMINISTIC&&s->startup_flow)
#endif
       )||
       owner!=s->identity.owner||epoch!=s->identity.epoch)return CFG_INVALID;
    s->busy=1;int rc=CFG_INVALID;
    if(!rec_entry_check(s,0)) {
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
        if(s->startup_flow) {
            if(!rec_entry_startup_flow_ready(s))
                rc=bound_channel_take(s->channel,owner,epoch,rec_entry_startup_flow_sink,s);
        }
        else
#endif
        rc=rec_model_flow_take(&s->model,owner,epoch);
    }
    s->busy=0;return rc;
}
#endif
static int rec_entry_match(void *ctx,const char *text,struct lx06_match_result *out,int *branch) {
    struct rec_entry *s=ctx;struct rec_result result;
    /* Outer poll holds busy. Reentry into any exported operation is refused. */
    if(!s->busy||rec_entry_check(s,0)) return CFG_INVALID;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    int model=s->ready==rm_ready;
    if(model&&rec_model_enter(&s->model,s->policy_ctx,s->scope,s->identity.script,
        s->identity.epoch,rec_entry_model_current,s))return CFG_INVALID;
#endif
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    int rc=s->startup_lists?rec_entry_startup_match(s,text,&result):rec_match_final(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
#else
    int rc=rec_match(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
#endif
        (enum decl_scope)s->scope,s->identity.script,text,&result);
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    if(model) {
        if(!rc&&result.status==REC_MODEL_RESULT) {
            rc=rec_model_prepare(&s->model,text,s->identity.source,s->identity.owner);
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
            if(rc>=0&&s->model.flow&&(s->model.flow->ready||s->model.flow->waiting)){
                result.status=REC_MODEL_FLOW_RESULT;rc=0;
            }
#endif
            result.match=(struct lx06_match_result){.kind=LX06_MATCH_NONE,.index=-1};result.branch=-1;
        }
        rec_model_leave(&s->model);
    }
#endif
    if(rec_entry_check(s,0)||rc) return CFG_INVALID;
    s->status=result.status;s->branch=result.branch;
    if(result.status==REC_MODEL_PENDING) return CFG_INVALID;
    /* A WINDOW already opened never falls back to direct on a miss. */
    *out=result.match;*branch=result.branch;return CFG_OK;
}
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
/* Only a matching original effective declaration can request row-aware
 * parsing. The approval authority remains a separately retained ORIGINAL
 * settings view, so cancellation of the model chain cannot dangle this view. */
static int rec_entry_rows_requested(struct rec_entry *s,const char *path) {
    if(s->ready!=rm_ready||!s->policy_ctx)return 0;
    struct rm_chain *m=s->policy_ctx;int requested=0;
    if(!path)return -1;
    int n=snprintf(s->rows_path,sizeof(s->rows_path),"%s/%s",path,s->identity.script);
    if(n<0||(size_t)n>=sizeof(s->rows_path))return -1;
    for(size_t i=0;i<m->effective_count;i++) {
        const struct ext_settings_view *view=&m->effective_sources[i]->saved;
        if(strcmp(view->script,s->rows_path))continue;
        /* This only selects the existing capture API, not row authority.
         * The caller may already own EX while this source still has its old
         * read lease. Capture validates its own view under that exact EX;
         * rec_model_bind_retained then rebinds and checks EVERY model source.
         * Checking another lock description here falsely rejects ordinary
         * non-list entries before the original owner handoff can run. */
        if(!view->schema)return -1;
        if(xz_json_object_get(&view->schema->doc,0,"list_slots")>=0) {
            if(requested)return -1;requested=1;
        }
    }
    return requested;
}
static int rec_entry_rows_approve(void *ctx,const char *key,const char *raw,
        const struct cfg_row *row,unsigned flags) {
    struct rec_entry *s=ctx;
    return !s||!s->rows||s->cancelled?-1:rm_effective_list_approve(s->rows,key,raw,row,flags);
}
static int rec_entry_rows_captured(struct bound_source *b,void *ctx) {
    struct rec_entry *s=ctx;SETTINGS_STAT store;
    const char *raw=b->record.present?(const char *)b->record.bytes:"{}";
    if(!s||!s->rows||s->cancelled||ext_settings_open_impl(s->rows,s->rows_path,b->lock)||
       !ext_settings_identity(&s->rows->script_stat,&b->script->stat)||
       s->rows->present!=b->record.present||strcmp(s->rows->raw,raw)||
       SETTINGS_FSTAT(b->store,&store)||store.st_dev!=s->rows->dir_stat.st_dev||
       store.st_ino!=s->rows->dir_stat.st_ino||!ext_settings_current(s->rows))return -1;
    return bound_source_current(b,b->script->name,b->owner,b->epoch);
}
static int rec_entry_startup_list_approve(void *ctx,const struct cfg *cfg,const char *key,unsigned row,
        const struct expr_program *program,struct expr_list_bounds *bounds) {
    struct rec_entry *s=ctx;
    if(!s||!s->startup_lists||!s->rows||s->cancelled||!ext_settings_current(s->rows))return -1;
    return rec_startup_list_program(s->rows->schema,cfg,key,row,program,bounds);
}
#endif
static int rec_entry_startup_match(struct rec_entry *s,const char *text,struct rec_result *out) {
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
    if(s->startup_lists)return rec_match_startup_impl(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
        (enum decl_scope)s->scope,s->identity.script,text,out,s->ready==rm_ready?rm_final_declared:s->ready,
        rec_entry_rows_approve,s,rec_entry_startup_list_approve);
#endif
    return rec_match(&s->record->table,&s->record->settings,s->ready,s->policy_ctx,
        (enum decl_scope)s->scope,s->identity.script,text,out);
}
/* Capture/validate without opening WINDOW or creating a direct delivery. The
 * original binding owner can now decide BEFORE suppressing its stock callback.
 * start below consumes this SAME record/source, without reparsing or rereading. */
static struct rec_entry *rec_entry_capture_impl(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current_cb,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,uint64_t now,int startup_lists) {
    if(!current_cb||(startup_lists&&app)) return NULL;
    struct rec_entry *s=calloc(1,sizeof(*s));if(!s) return NULL;
    if(wt1_dispatch_legacy(&s->identity,name,wake_text,source,owner,epoch)) goto bad;
    s->scope=!strcmp(s->identity.source,"official")?DECL_OFFICIAL:DECL_LOCAL;
    s->busy=1;s->branch=-1;s->ready=ready;s->policy_ctx=policy_ctx;s->startup_lists=startup_lists;
    s->retained.current=current_cb;s->retained.context=context;
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
    int rows=app?0:rec_entry_rows_requested(s,path);if(rows<0)goto bad;
    if(startup_lists) {
        if(!path)goto bad;int n=snprintf(s->rows_path,sizeof(s->rows_path),"%s/%s",path,s->identity.script);
        if(n<0||(size_t)n>=sizeof(s->rows_path))goto bad;rows=1;
    }
    if(rows) {
        s->rows=calloc(1,sizeof(*s->rows));if(!s->rows)goto bad;
        s->rows->dir=s->rows->owner_lock=-1;
        if(startup_lists)s->retained.source=bound_source_acquire_startup(scope,scripts,path,s->identity.script,
            owner,epoch,review,review_ctx,rec_entry_rows_approve,s,rec_entry_rows_captured,rec_entry_startup_list_approve);
        else s->retained.source=bound_source_acquire_rows(scope,scripts,path,s->identity.script,
            owner,epoch,review,review_ctx,rec_entry_rows_approve,s,rec_entry_rows_captured);
    } else
#endif
    s->retained.source=bound_source_acquire(scope,scripts,path,s->identity.script,
        owner,epoch,review,review_ctx);
    if(!s->retained.source) goto bad;
    struct bound_source *b=s->retained.source;
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && (defined(LX06_ROSTER_SELECTION_FIXTURE) || defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE))
    if(ready==rm_ready&&rec_model_bind_retained(&s->model,policy_ctx,b))goto bad;
#endif
    const char *raw=b->record.present?(const char *)b->record.bytes:"{}";
    if(rec_entry_check(s,now)||
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
       (s->startup_lists?rec_record_open_schema_common(s->rows->schema,&b->effective,raw,field,app,
            resolve_prompt,ready,policy_ctx,&s->record,rec_entry_rows_approve,s,rec_entry_startup_list_approve):
        s->rows?rec_record_open_schema_rows_impl(s->rows->schema,&b->effective,raw,field,app,
            resolve_prompt,ready,policy_ctx,&s->record,rec_entry_rows_approve,s):
#endif
       (app?rec_record_open(&b->effective,raw,field,app,resolve_prompt,ready,policy_ctx,&s->record):
            rec_record_open_entry(&b->effective,raw,field,resolve_prompt,ready,policy_ctx,&s->record))
#if defined(LX06_RECOGNITION_MODEL_FIXTURE) && defined(LX06_RECOGNITION_EFFECTIVE_FIXTURE) && defined(LX06_TYPED_CTL_WINDOW_FIXTURE)
       )
#endif
       ||
       memcmp(&b->effective,&s->record->cfg,sizeof(b->effective))||rec_entry_check(s,now)) goto bad;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    if(ready==rm_ready&&(s->record->effective.paths[s->scope]&REC_MODEL_PATH)) {
        const struct rec_channel *ch=s->scope==DECL_OFFICIAL?&s->record->settings.official:&s->record->settings.local;
        if(rm_ready_for(policy_ctx,s->scope,s->identity.script,ch)!=1)goto bad;
    }
#endif
    /* An off official entry invalidates the binding before any reader/direct
     * delivery. Caller must use its original unbound/official path; this
     * object never chooses or executes that fallback. */
    if(s->scope==DECL_OFFICIAL&&s->record->effective.official_mode==REC_OFF) goto bad;
    s->busy=0;return s;
bad:
    rec_entry_close(s);return NULL;
}
static struct rec_entry *rec_entry_capture(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current_cb,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,uint64_t now) {
    return rec_entry_capture_impl(scope,scripts,path,app,name,source,wake_text,owner,epoch,
        review,review_ctx,current_cb,context,resolve_prompt,ready,policy_ctx,field,now,0);
}
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
static struct rec_entry *rec_entry_capture_startup_lists(void *scope,int scripts,const char *path,
    const char *name,const char *source,const char *wake_text,uint64_t owner,uint64_t epoch,
    bound_source_review review,void *review_ctx,bound_current current_cb,void *context,
    rec_resolve_prompt resolve_prompt,rec_model_ready ready,void *policy_ctx,const char *field,uint64_t now) {
    return rec_entry_capture_impl(scope,scripts,path,NULL,name,source,wake_text,owner,epoch,
        review,review_ctx,current_cb,context,resolve_prompt,ready,policy_ctx,field,now,1);
}
#endif
static int rec_entry_start(struct rec_entry *s,const struct lx06_listen_asr *asr,uint64_t now) {
    if(!s||s->busy||s->started||s->cancelled) return CFG_INVALID;
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
    if(s->startup_lists&&!s->startup)return CFG_INVALID;
#else
    if(s->startup_lists)return CFG_INVALID;
#endif
    s->busy=1;s->started=1;
    if(rec_entry_check(s,now)) goto bad;
    /* Valid binding uses the derived local shape and independent official
     * candidates/mode. It never borrows local text or bypasses official.off. */
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    struct lx06_listen_asr wrapped;
    if((s->ready==rm_ready
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
        ||s->startup
#endif
       )&&s->record->effective.wake_dispatch==REC_LISTEN) {
        if(rec_model_asr_wrap(&s->model,asr,&wrapped))goto bad;
        asr=&wrapped;
    }
#endif
    if(s->startup_lists)s->channel=bound_channel_open_rec_startup(&s->record->cfg,s->scope,
        s->record->effective.wake_dispatch,s->identity.script,s->identity.source,
        s->identity.text,s->identity.owner,s->identity.epoch,rec_entry_current,s,asr,now,rec_entry_match,s,rec_entry_startup_list_approve,s);
    else s->channel=bound_channel_open_rec(&s->record->cfg,s->scope,
        s->record->effective.wake_dispatch,s->identity.script,s->identity.source,
        s->identity.text,s->identity.owner,s->identity.epoch,rec_entry_current,s,asr,now,rec_entry_match,s);
    if(!s->channel||rec_entry_check(s,now)) goto bad;
    s->busy=0;return CFG_OK;
bad:
    s->cancelled=1;bound_channel_cancel(s->channel,now);s->busy=0;return CFG_INVALID;
}
static struct rec_entry *rec_entry_open_impl(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current_cb,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,
    const struct lx06_listen_asr *asr,uint64_t now) {
    struct rec_entry *s=rec_entry_capture(scope,scripts,path,app,name,source,wake_text,
        owner,epoch,review,review_ctx,current_cb,context,resolve_prompt,ready,policy_ctx,field,now);
    if(s&&rec_entry_start(s,asr,now)) {rec_entry_close(s);return NULL;}
    return s;
}
/* Preserve the explicit-App entry: a missing/misspelled App must never turn
 * into script-wide recognition. Existing control consumers keep their table.
 * The new script entry below deliberately has NO App parameter or CTL table. */
static struct rec_entry *rec_entry_open(void *scope,int scripts,const char *path,
    const char *app,const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current_cb,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,
    const struct lx06_listen_asr *asr,uint64_t now) {
    if(!app) return NULL;
    return rec_entry_open_impl(scope,scripts,path,app,name,source,wake_text,owner,epoch,
        review,review_ctx,current_cb,context,resolve_prompt,ready,policy_ctx,field,asr,now);
}
static struct rec_entry *rec_entry_open_script(void *scope,int scripts,const char *path,
    const char *name,const char *source,const char *wake_text,
    uint64_t owner,uint64_t epoch,bound_source_review review,void *review_ctx,
    bound_current current_cb,void *context,rec_resolve_prompt resolve_prompt,
    rec_model_ready ready,void *policy_ctx,const char *field,
    const struct lx06_listen_asr *asr,uint64_t now) {
    return rec_entry_open_impl(scope,scripts,path,NULL,name,source,wake_text,owner,epoch,
        review,review_ctx,current_cb,context,resolve_prompt,ready,policy_ctx,field,asr,now);
}
static int rec_entry_feed(struct rec_entry *s,const void *pcm,size_t bytes,uint64_t now) {
    if(!s||s->busy||!s->started) return CFG_INVALID;
    s->busy=1;int rc=CFG_INVALID;
    if(!rec_entry_check(s,now)) {
        rc=bound_channel_feed(s->channel,pcm,bytes,now);
        if(rec_entry_check(s,now)) rc=CFG_INVALID;
    }
    s->busy=0;return rc;
}
static int rec_entry_poll(struct rec_entry *s,uint64_t now,struct lx06_listen_outcome *out) {
    if(!s||s->busy||!s->started) return CFG_INVALID;
    s->busy=1;int rc;struct lx06_listen_outcome value={0};
    value.match.index=-1;value.branch=-1;
    if(rec_entry_check(s,now)) goto cancelled;
    rc=bound_channel_poll(s->channel,now,&value);
    if(rec_entry_check(s,now)) goto cancelled;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    if(rc>0&&(s->status==REC_MODEL_RESULT||s->status==REC_MODEL_FLOW_RESULT)) {
        if(value.readers_after_close!=0) {
            s->cancelled=1;rec_model_cancel(&s->model);
            bound_channel_cancel(s->channel,now);goto cancelled;
        }
        if(value.status==LX06_LISTEN_MISS)value.prompt[0]=0;
    }
#endif
    if(rc>0&&value.status==LX06_LISTEN_HIT&&value.readers_after_close!=0) {
        /* Closing the adapter is not proof that WINDOW ownership is gone. */
        s->cancelled=1;bound_channel_cancel(s->channel,now);goto cancelled;
    }
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
    if(rc>0&&value.status==LX06_LISTEN_HIT&&s->status==REC_DETERMINISTIC&&s->startup&&
       rec_entry_startup_prepare(s)<0) {
        rec_entry_cancel(s,now);bound_channel_cancel(s->channel,now);goto cancelled;
    }
#endif
    s->busy=0;if(out) *out=value;return rc;
cancelled:
    memset(&value,0,sizeof(value));value.status=LX06_LISTEN_CANCELLED;
    value.match.index=-1;value.branch=-1;
    s->busy=0;if(out) *out=value;return 1;
}
static int rec_entry_prompt_done(struct rec_entry *s,int played,uint64_t now,
                                 uint64_t owner,uint64_t epoch) {
    if(!s||s->busy||!s->started||owner!=s->identity.owner||epoch!=s->identity.epoch) return CFG_INVALID;
    s->busy=1;int rc=CFG_INVALID;
    if(!rec_entry_check(s,now)) {
        rc=bound_channel_prompt_done(s->channel,played,now,owner,epoch);
        if(rec_entry_check(s,now)) rc=CFG_INVALID;
    }
    s->busy=0;return rc;
}
static int rec_entry_take(struct rec_entry *s,uint64_t owner,uint64_t epoch,
    int (*sink)(void *,const struct wt1_dispatch *),void *ctx) {
    if(!s||s->busy||!s->started||!sink||owner!=s->identity.owner||epoch!=s->identity.epoch) return CFG_INVALID;
    s->busy=1;int rc=CFG_INVALID;
    if(!rec_entry_check(s,0)) {
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
        if(s->status==REC_DETERMINISTIC&&s->startup&&s->model.observed) {
            if(s->model.preparation.state==PP_READY)
                rc=bound_channel_take(s->channel,owner,epoch,rec_model_sink,&s->model);
        } else
#endif
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
        if(s->status==REC_MODEL_RESULT)rc=rec_model_take(&s->model,owner,epoch);
        else
#endif
        rc=bound_channel_take(s->channel,owner,epoch,sink,ctx);
    }
    /* A sink may already have executed. Keep its result; never claim rollback. */
    if(s->cancelled) bound_channel_cancel(s->channel,0);
    s->busy=0;return rc;
}
static void rec_entry_cancel(struct rec_entry *s,uint64_t now) {
    if(!s) return;
    s->cancelled=1;
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
    rec_model_cancel(&s->model);
#endif
    if(!s->busy) bound_channel_cancel(s->channel,now);
}
/* Queued WINDOW callbacks must carry the identity captured when registered.
 * A caller may now point at a successor for the SAME script. Checking only
 * that successor's current() would authorize old PCM/final/cancel against the
 * new window. Refuse mismatches before any callback, clock or output mutation.
 * The original unscoped helpers above remain for synchronous borrowed calls;
 * these adapters neither allocate epochs nor keep freed predecessor pointers.
 * Lifetime/serialization and non-reuse of identities belong to the host owner. */
static int rec_entry_identity(const struct rec_entry *s,uint64_t owner,uint64_t epoch) {
    return s&&owner&&epoch&&s->identity.owner==owner&&s->identity.epoch==epoch;
}
static int rec_entry_feed_for(struct rec_entry *s,uint64_t owner,uint64_t epoch,
                              const void *pcm,size_t bytes,uint64_t now) {
    if(!rec_entry_identity(s,owner,epoch)) return CFG_INVALID;
    return rec_entry_feed(s,pcm,bytes,now);
}
static int rec_entry_poll_for(struct rec_entry *s,uint64_t owner,uint64_t epoch,
                              uint64_t now,struct lx06_listen_outcome *out) {
    if(!rec_entry_identity(s,owner,epoch)) return CFG_INVALID;
    return rec_entry_poll(s,now,out);
}
static int rec_entry_cancel_for(struct rec_entry *s,uint64_t owner,uint64_t epoch,uint64_t now) {
    if(!rec_entry_identity(s,owner,epoch)) return CFG_INVALID;
    rec_entry_cancel(s,now);return CFG_OK;
}
