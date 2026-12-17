int rxrt_consume(const struct rec_extension_launch *launch,
        int (*start)(const struct lk_request *,struct lk_reply *,void *),
        int (*status)(struct lk_reply *,void *),void *provider_ctx,
        rec_extension_running_observer observe,void *ctx,
        struct rec_extension_running_receipt *receipt) {
    struct rec_extension_running_call call={{start,status,provider_ctx},observe,ctx,receipt};
    return rec_extension_running_consume(launch,&call);
}
int rxrt_current(const struct rec_extension_running *v) {return rxr_current(v);}
int rxrt_active(void) {return !!rxr_active;}
int rxrt_phase(void) {return rxr_active?(int)rxr_active->phase:0;}
void rxrt_scope_fault(int relative) {
    assert(relative>=0&&rxl_active&&(!relative||!rxr_active));
    ro_fail_at=relative?ro_allocations+relative:0;
}
#ifdef REC_EXTENSION_RUNNING_RUNNER
static int rxrt_mode,rxrt_attempts,rxrt_starts,rxrt_statuses;
static void rxrt_reply(struct lk_reply *r) {
    memset(r,0,sizeof(*r));r->magic=LK_MAGIC;r->jobs=1;
    r->job[0].pid=1234;r->job[0].start_ticks=UINT64_C(0x100000001);
    r->job[0].uid=LK_UID_BASE;ext_job("target.sh",r->job[0].name);
}
static int rxrt_start(const struct lk_request *q,struct lk_reply *r,void *ctx) {
    (void)ctx;rxrt_starts++;
    assert(q->action==LK_START&&q->argc==5&&q->flags==LK_LOG_OFF);
    /* Original idle gate now observes a synthetic busy task. New phase must
     * survive unwind without changing ext_running or ordinary idle callers. */
    rex_config(1,1);rxrt_reply(r);r->pid=r->job[0].pid;r->start_ticks=r->job[0].start_ticks;
    return rxrt_mode==1?-1:0;
}
static int rxrt_status(struct lk_reply *r,void *ctx) {
    (void)ctx;rxrt_statuses++;rxrt_reply(r);
    if(rxrt_mode==2) r->job[0].start_ticks++;
    return 0;
}
static int rxrt_observe(const struct rec_extension_running *v,void *ctx) {
    assert(!v->current(v)&&!v->launch->current(v->launch));
    assert(!v->launch->state->current(v->launch->state));
    assert(!rah_check_view(v->launch->state->input->request));
    assert(rex_original_admission("target.sh")<0); /* idle still blocks */
    assert(v->job->pid==1234&&v->job->start_ticks==UINT64_C(0x100000001));
    memcpy(ctx,v->launch->state->input->request->action,33);
    return rxrt_mode==3?-9:0;
}
static int rxrt_launch(const struct rec_extension_launch *launch,void *ctx) {
    struct rec_extension_running_receipt r={0};
    int rc=rxrt_consume(launch,rxrt_start,rxrt_status,NULL,rxrt_observe,ctx,&r);
    assert((rxrt_mode?rc<0:rc==0)&&r.attempted&&r.start_returned==(rxrt_mode!=1));
    assert(r.start_valid==(rxrt_mode!=1)&&r.entered==(rxrt_mode==0||rxrt_mode==3));
    assert(r.current_failed==(rxrt_mode!=0)&&rxr_active&&!rxr_active->borrowing);
    assert(rxr_current(&rxr_active->view)<0);
    struct rec_extension_running_receipt again={77,77,77,77,77,77};
    assert(rxrt_consume(launch,rxrt_start,rxrt_status,NULL,rxrt_observe,ctx,&again)<0&&again.attempted==77);
    return rc;
}
static int rxrt_state(const struct rec_extension_state *state,void *ctx) {
    struct rec_extension_launch_receipt r;
    struct rec_extension_launch_call call={rxrt_launch,ctx,&r};
    return rec_extension_launch_consume(state,&call);
}
static int rxrt_input(const struct rec_extension_input *input,void *ctx) {
    struct rec_extension_input_receipt r;
    struct rec_extension_state_call call={rxrt_state,ctx,&r};
    return rec_extension_state_consume(input,&call);
}
static int rxrt_consumer(const struct rec_extension_handoff *request,void *ctx) {
    struct rec_extension_input_receipt r;
    struct rec_extension_input_call call={rxrt_input,ctx,&r};
    return rec_extension_input_consume(request,&call);
}
static int rxrt_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    rxrt_mode=rxrt_attempts%4;
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxrt_consumer,observed,&receipt,dynamic);
    if(receipt.entered==1) {
        assert(rc==(rxrt_mode?1:0)&&receipt.current_failed==(rxrt_mode!=0));
        memset(action,0,33);strcpy(action,"connect");rxrt_attempts++;rc=0;
    } else assert(receipt.entered==77);
    assert(!rxr_active&&!rxj_active&&!rxl_active&&!rxs_active&&!rxi_active&&
        !rec_extension_admission_active&&!rec_extension_handoff_active&&!rec_unbind_active&&!rex_bad);
    return rc;
}
#include "running-native.generated.h"
#endif
