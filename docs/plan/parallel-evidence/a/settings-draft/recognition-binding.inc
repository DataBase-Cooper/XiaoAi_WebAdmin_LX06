/* A-06 HOST ONLY: the original caller borrows settings -> wake, in that order.
 * Reuse wake_review's exact binding/KWS snapshot and rec_entry's single parsed
 * effective record. No binding write, new store, parser, ASR or runtime lease.
 * The original caller runs while this object holds BOTH existing locks.
 * Callbacks may cancel; may not close/free. Single-threaded synchronous API. */
#ifndef LX06_RECOGNITION_BINDING_FIXTURE
#error "recognition binding is fixture-only"
#endif
struct rec_binding {
    struct wake_review_source *wake;
    struct rec_entry *entry;
    bound_current current;
    void *context;
    uint64_t owner,epoch;
    int busy,cancelled,state;
};
static void rec_binding_close(struct rec_binding *s) {
    if(!s) return;
    rec_entry_close(s->entry); /* ASR close still sees both retained locks. */
    wake_review_release(s->wake);
    bound_source_erase(s,sizeof(*s));free(s);
}
static int rec_binding_current(void *context,const char *name,uint64_t owner,uint64_t epoch) {
    struct rec_binding *s=context;
    if(!s||s->cancelled||owner!=s->owner||epoch!=s->epoch||!s->wake||
       strcmp(name,s->wake->bound)||!lx06_scripts_allowed()||wake_review_current(s->wake)||
       s->current(s->context,name,owner,epoch)||s->cancelled||!lx06_scripts_allowed()||
       wake_review_current(s->wake)) {
        if(s) s->cancelled=1;
        return -1;
    }
    return 0;
}
static void rec_binding_cancel(struct rec_binding *s,uint64_t now) {
    if(!s) return;
    s->cancelled=1;
    rec_entry_cancel(s->entry,now);
}
static struct rec_binding *rec_binding_capture(void *scope,int scripts,const char *path,
    const char *wake,const char *locks,uint64_t owner,uint64_t epoch,
    bound_source_review review,void *review_ctx,bound_current current,void *context,
    rec_resolve_prompt resolve,rec_model_ready ready,void *policy_ctx,const char *field,
    uint64_t now) {
    if(!scope||!current||!owner||!epoch) return NULL;
    struct rec_binding *s=calloc(1,sizeof(*s));if(!s) return NULL;
    s->current=current;s->context=context;s->owner=owner;s->epoch=epoch;s->busy=1;
    s->wake=wake_review_acquire(scope,wake,locks);
    if(!s->wake) {rec_binding_close(s);return NULL;}
    /* Invalid/disabled/empty target remains stock. No reader, prompt, matcher,
     * direct delivery or eager stale-file cleanup before native interception. */
    if(s->wake->official_enabled&&s->wake->binding_present==1) {
        if(!lx06_scripts_allowed()) s->state=LX06_BIND_PAUSED;
        else {
            s->entry=rec_entry_capture(scope,scripts,path,NULL,s->wake->bound,
                "official","小爱同学",owner,epoch,review,review_ctx,
                rec_binding_current,s,resolve,ready,policy_ctx,field,now);
            if(s->entry) {
                const char *marker=cfg_value(&s->entry->record->cfg,"LX06-OFFICIALWAKEUP");
                if(marker&&!strcmp(marker,"on")&&!rec_entry_check(s->entry,now))
                    s->state=LX06_BIND_ARMED;
            }
        }
    }
    s->busy=0;return s;
}
/* Capture and start are separate moments. Recheck the original model readiness
 * callback against the SAME parsed record, with entry operations blocked during
 * callbacks. No parse, model request or new capability validator. */
static int rec_binding_validated(struct rec_binding *s,uint64_t now) {
    struct rec_entry *entry=s->entry;
    if(!entry||entry->busy) return -1;
    entry->busy=1;struct rec_effective current;
    int rc=rec_entry_check(entry,now)||
        rec_validate(&entry->record->table,&entry->record->settings,
                     entry->ready,entry->policy_ctx,&current)||
        memcmp(&current,&entry->record->effective,sizeof(current))||
        rec_entry_check(entry,now);
    if(rc) rec_binding_cancel(s,now);
    entry->busy=0;return rc?-1:0;
}
/* Read-only replacement at the original caller's decision point. A stale or
 * unavailable dependency returns NONE so native leaves its stock callback.
 * Does not assert a durable unbind or modify the device-level binding file. */
static int rec_binding_decide(struct rec_binding *s,char *id,size_t cap,uint64_t now) {
    if(!s||s->busy||s->cancelled||!id||cap<2) return LX06_BIND_NONE;
    s->busy=1;int state=LX06_BIND_NONE;
    if(!wake_review_current(s->wake)) {
        if(s->state==LX06_BIND_ARMED) {
            if(!rec_binding_validated(s,now)&&strlen(s->wake->bound)<cap) {
                strcpy(id,s->wake->bound);state=LX06_BIND_ARMED;
            }
        } else state=s->state;
    } else rec_binding_cancel(s,now);
    s->busy=0;return state;
}
static int rec_binding_start(struct rec_binding *s,const char *id,
                             const struct lx06_listen_asr *asr,uint64_t now) {
    if(!s||s->busy||s->cancelled||s->state!=LX06_BIND_ARMED||
       !id||strcmp(id,s->wake->bound)) return CFG_INVALID;
    s->busy=1;
    int rc=rec_binding_validated(s,now)?CFG_INVALID:rec_entry_start(s->entry,asr,now);
    if(rc||s->cancelled||wake_review_current(s->wake)) {
        rec_binding_cancel(s,now);rc=CFG_INVALID;
    }
    s->busy=0;return rc;
}
