int rxjt_consume(const struct rec_extension_launch *launch,
        int (*start)(const struct lk_request *,struct lk_reply *,void *),
        int (*status)(struct lk_reply *,void *),void *provider_ctx,
        rec_extension_identity_observer observe,void *ctx,
        struct rec_extension_identity_receipt *receipt) {
    struct rec_extension_identity_call call={{start,status,provider_ctx},observe,ctx,receipt};
    return rec_extension_identity_consume(launch,&call);
}
int rxjt_current(const struct rec_extension_identity *v) {return rxj_current(v);}
int rxjt_active(void) {return !!rxj_active;}
void rxjt_scope_fault(int relative) {
    assert(relative>=0&&rxl_active&&!rxj_active);
    ro_fail_at=relative?ro_allocations+relative:0;
}
#ifdef REC_EXTENSION_IDENTITY_RUNNER
static int rxjt_mode,rxjt_attempts,rxjt_starts,rxjt_statuses;
static void rxjt_reply(struct lk_reply *r) {
    memset(r,0,sizeof(*r));r->magic=LK_MAGIC;r->jobs=1;
    r->job[0].pid=1234;r->job[0].start_ticks=UINT64_C(0x100000001);
    r->job[0].uid=LK_UID_BASE;ext_job("target.sh",r->job[0].name);
}
static int rxjt_start(const struct lk_request *q,struct lk_reply *r,void *ctx) {
    (void)ctx;rxjt_starts++;
    assert(q->action==LK_START&&q->argc==5&&q->flags==LK_LOG_OFF);
    rxjt_reply(r);r->pid=r->job[0].pid;r->start_ticks=r->job[0].start_ticks;
    if(rxjt_mode==1) return -1;
    if(rxjt_mode==2) r->start_ticks++;
    return 0;
}
static int rxjt_status(struct lk_reply *r,void *ctx) {
    (void)ctx;rxjt_statuses++;rxjt_reply(r);
    if(rxjt_mode==3) r->job[0].start_ticks++;
    return 0;
}
static int rxjt_observe(const struct rec_extension_identity *v,void *ctx) {
    assert(!v->current(v)&&!v->launch->current(v->launch));
    assert(v->job->pid==1234&&v->job->start_ticks==UINT64_C(0x100000001)&&
        v->job->uid==LK_UID_BASE&&!v->job->rss_kb&&!v->job->members);
    memcpy(ctx,v->launch->state->input->request->action,33);
    if(rxjt_mode==4) ((struct lk_job_info *)v->job)->pid++;
    if(rxjt_mode==5) rex_config(1,1); /* original busy admission MUST still refuse */
    return 0;
}
static int rxjt_launch(const struct rec_extension_launch *launch,void *ctx) {
    struct rec_extension_identity_receipt r={0};
    int rc=rxjt_consume(launch,rxjt_start,rxjt_status,NULL,rxjt_observe,ctx,&r);
    assert((rxjt_mode?rc<0:rc==0)&&r.attempted&&r.start_returned==(rxjt_mode!=1));
    assert(r.start_valid==(rxjt_mode!=1&&rxjt_mode!=2));
    assert(r.entered==(rxjt_mode==0||rxjt_mode>=4));
    assert(r.current_failed==(rxjt_mode==3||rxjt_mode==4||rxjt_mode==5));
    struct rec_extension_identity_receipt again={77,77,77,77,77,77,77};
    assert(rxjt_consume(launch,rxjt_start,rxjt_status,NULL,rxjt_observe,ctx,&again)<0&&again.attempted==77);
    assert(!rxj_active);rxjt_attempts++;
    return 0; /* launch still propagates its own gate failure in busy mode */
}
static int rxjt_state(const struct rec_extension_state *state,void *ctx) {
    for(rxjt_mode=0;rxjt_mode<6;rxjt_mode++) {
        struct rec_extension_launch_receipt r;
        struct rec_extension_launch_call call={rxjt_launch,ctx,&r};
        int rc=rec_extension_launch_consume(state,&call);
        assert((rxjt_mode==5?rc<0:rc==0)&&r.prepared&&r.entered);
        assert(r.current_failed==(rxjt_mode==5));
    }
    rex_config(1,0);return 0;
}
static int rxjt_input(const struct rec_extension_input *input,void *ctx) {
    struct rec_extension_input_receipt receipt;
    struct rec_extension_state_call call={rxjt_state,ctx,&receipt};
    /* Mode 5 intentionally latches the original admission/resource owner. */
    int rc=rec_extension_state_consume(input,&call);
    assert(rc<0&&receipt.current_failed);return 0;
}
static int rxjt_consumer(const struct rec_extension_handoff *request,void *ctx) {
    struct rec_extension_input_receipt receipt;
    struct rec_extension_input_call call={rxjt_input,ctx,&receipt};
    int rc=rec_extension_input_consume(request,&call);
    assert(rc<0&&receipt.current_failed);return 0;
}
static int rxjt_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxjt_consumer,observed,&receipt,dynamic);
    if(receipt.entered==1) {
        /* Intentional busy revocation invalidates the joint owner too. The
         * upstream native harness expects its valid case to finish here. */
        assert(rc==1&&receipt.current_failed&&!receipt.consumer_result);
        memcpy(action,observed,33);rc=0;
    } else assert(receipt.entered==77);
    assert(!rxj_active&&!rxl_active&&!rxs_active&&!rxi_active&&!rec_extension_admission_active&&
        !rec_extension_handoff_active&&!rec_unbind_active&&!rex_bad);
    return rc;
}
#include "identity-native.generated.h"
#endif
