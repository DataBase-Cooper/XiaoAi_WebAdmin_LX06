/* HOST ONLY: original exchange -> scoped phase -> complete joint unwind. */
#ifndef LX06_KEEPER_SESSION_FIXTURE
#error "extension exchange owner is fixture-only"
#endif
extern int rxx_start(const struct lk_request *,struct lk_reply *,void *);
extern int rxx_status(struct lk_reply *,void *);
extern void rxx_control(const char *);
int rxx_consume(const struct rec_extension_launch *launch,rec_extension_running_observer observer,
        void *ctx,struct rec_extension_running_receipt *receipt) {
    return rxrt_consume(launch,rxx_start,rxx_status,NULL,observer,ctx,receipt);
}
#ifdef REC_EXTENSION_EXCHANGE_RUNNER
static int rxx_mode,rxx_attempts;
static int rxx_observe(const struct rec_extension_running *v,void *ctx) {
    assert(!v->current(v)&&!v->launch->current(v->launch));
    assert(!v->launch->state->current(v->launch->state));
    assert(!rah_check_view(v->launch->state->input->request));
    assert(rex_original_admission("target.sh")<0);
    assert(v->job->pid==1234&&v->job->start_ticks==UINT64_C(0x100000001));
    memcpy(ctx,v->launch->state->input->request->action,33);
    return rxx_mode==3?-9:0;
}
static int rxx_launch(const struct rec_extension_launch *v,void *ctx) {
    struct rec_extension_running_receipt r={0};
    int rc=rxx_consume(v,rxx_observe,ctx,&r);
    assert((rxx_mode?rc<0:rc==0)&&r.attempted&&r.start_returned==(rxx_mode!=1));
    assert(r.start_valid==(rxx_mode!=1)&&r.entered==(rxx_mode==0||rxx_mode==3));
    assert(r.current_failed==(rxx_mode!=0)&&rxr_active&&!rxr_active->borrowing);
    return rc;
}
static int rxx_state(const struct rec_extension_state *v,void *ctx) {
    struct rec_extension_launch_receipt r;
    struct rec_extension_launch_call call={rxx_launch,ctx,&r};return rec_extension_launch_consume(v,&call);
}
static int rxx_input(const struct rec_extension_input *v,void *ctx) {
    struct rec_extension_input_receipt r;
    struct rec_extension_state_call call={rxx_state,ctx,&r};return rec_extension_state_consume(v,&call);
}
static int rxx_handoff(const struct rec_extension_handoff *v,void *ctx) {
    struct rec_extension_input_receipt r;
    struct rec_extension_input_call call={rxx_input,ctx,&r};return rec_extension_input_consume(v,&call);
}
static int rxx_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    const char *modes[]={"reset:normal","reset:lost","reset:ticks-change","reset:normal"};
    rxx_mode=rxx_attempts%4;
    rxx_control(rex_running?"reset:idle-busy":modes[rxx_mode]);
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxx_handoff,observed,&receipt,dynamic);
    if(receipt.entered==1) {
        assert(rc==(rxx_mode?1:0)&&receipt.current_failed==(rxx_mode!=0));
        memset(action,0,33);strcpy(action,"connect");rxx_attempts++;rc=0;
    } else assert(receipt.entered==77);
    assert(!rxr_active&&!rxj_active&&!rxl_active&&!rxs_active&&!rxi_active&&
        !rec_extension_admission_active&&!rec_extension_handoff_active&&!rec_unbind_active&&!rex_bad);
    rxx_control("reset:normal");return rc;
}
#include "exchange-native.generated.h"
#endif
