/* A-06 synchronous native-owner composition, HOST ONLY. The original native
 * callback treats ANY nonzero intercept result as accepted. Never pass writer
 * errors to that boolean boundary. No callback registration or epoch allocator.
 * Include after the existing writer and recognition-binding implementations. */
#ifndef LX06_RECOGNITION_NATIVE_FIXTURE
#error "recognition native is fixture-only"
#endif
struct rec_native_source {
    int scripts;
    const char *path,*wake,*locks;
    uint64_t owner,epoch,now;
    bound_source_review review;
    void *review_ctx;
    bound_current current;
    void *context;
    rec_resolve_prompt resolve;
    rec_model_ready ready;
    void *policy_ctx;
    const char *field;
};
/* call borrows the capture only until it returns. It invokes the pinned
 * publication-before-effects intercept; exactly 1 means event published and
 * stock callback suppressed. It must not retain/free/start the capture or
 * report an error after accepting. Cleanup cannot revoke a published event. */
typedef int (*rec_native_call)(struct rec_binding *,unsigned,float,void *);
struct rec_native_receipt {int entered,result,accepted;};
struct rec_native_attempt {
    const struct rec_native_source *source;
    rec_native_call call;
    void *context;
    unsigned event;
    float angle;
    struct rec_native_receipt receipt;
};
static int rec_native_locked(void *scope,void *ctx) {
    struct rec_native_attempt *a=ctx;
    const struct rec_native_source *q=a->source;
    struct rec_binding *binding=rec_binding_capture(scope,q->scripts,q->path,
        q->wake,q->locks,q->owner,q->epoch,q->review,q->review_ctx,q->current,
        q->context,q->resolve,q->ready,q->policy_ctx,q->field,q->now);
    if(!binding) return -1;
    a->receipt.entered=1;
    a->receipt.result=a->call(binding,a->event,a->angle,a->context);
    a->receipt.accepted=a->receipt.result==1;
    rec_binding_close(binding); /* wake/source references BEFORE settings */
    return a->receipt.result;
}
static int rec_native_intercept(const struct rec_native_source *source,
        unsigned event,float angle,rec_native_call call,void *ctx,
        struct rec_native_receipt *out) {
    int saved=errno;
    struct rec_native_attempt a={.source=source,.call=call,.context=ctx,
        .event=event,.angle=angle,.receipt={0,-1,0}};
    if(source&&call&&source->scripts>=0&&source->path&&source->wake&&source->locks&&
       source->owner&&source->epoch&&source->current&&event==1) {
        int result=-1;
        /* Same original nonblocking settings -> wake order. On contention no
         * intercept executes. Both locks are released before native fallback. */
        (void)ctl_writer_run(rec_native_locked,&a,NULL,NULL,&result);
    }
    if(out) *out=a.receipt;
    errno=saved;
    return a.receipt.accepted; /* always 0 or 1; never a truthy error */
}
