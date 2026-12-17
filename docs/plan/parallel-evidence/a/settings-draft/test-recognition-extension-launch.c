/* No START/STOP transport is installed by this construction-only fixture. */
int rxlt_consume(const struct rec_extension_state *state,rec_extension_launch_observer observe,
        void *ctx,struct rec_extension_launch_receipt *receipt) {
    struct rec_extension_launch_call call={observe,ctx,receipt};
    return rec_extension_launch_consume(state,&call);
}
int rxlt_current(const struct rec_extension_launch *v) {return rxl_current(v);}
int rxlt_active(void) {return !!rxl_active;}
void rxlt_close_fault(void) {assert(rxl_active&&rah_release_fd<0);rah_release_fd=rxl_active->script_fd;}
void rxlt_scope_fault(int relative) {
    assert(relative>=0&&rxs_active&&!rxl_active);
    ro_fail_at=relative?ro_allocations+relative:0;
}
unsigned rxlt_markers(const unsigned char *header,size_t length) {return rxl_original_markers(header,length);}
int rxlt_arguments(const char *runner,const char *path,const char *script,const char *name,const char *action) {
    return rxl_arguments(runner,path,script,name,action);
}
#ifdef REC_EXTENSION_LAUNCH_RUNNER
static int rxlt_mode,rxlt_attempts;
static int rxlt_native_observe(const struct rec_extension_launch *view,void *ctx) {
    assert(!view->current(view)&&!view->state->current(view->state)&&
        !rah_check_view(view->state->input->request));
    const struct lk_request *q=view->request;
    assert(q->magic==LK_MAGIC&&q->action==LK_START&&q->flags==LK_LOG_OFF&&q->argc==5);
    char job[40];ext_job("target.sh",job);assert(!strcmp(q->name,job));
    assert(!strcmp(q->argv[1],"--extension-run")&&!strcmp(q->argv[4],"connect"));
    assert(!q->timeout_sec&&!q->reserved&&!q->argv[5][0]);
    memcpy(ctx,view->state->input->request->action,33);
    if(rxlt_mode==2) ((struct lk_request *)q)->flags|=LK_ROOT;
    if(rxlt_mode==3) rxlt_close_fault();
    return rxlt_mode==1?-9:0;
}
static int rxlt_native_state(const struct rec_extension_state *state,void *ctx) {
    for(rxlt_mode=0;rxlt_mode<4;rxlt_mode++) {
        struct rec_extension_launch_receipt receipt;
        struct rec_extension_launch_call call={rxlt_native_observe,ctx,&receipt};
        int rc=rec_extension_launch_consume(state,&call);
        assert((rxlt_mode?rc<0:rc==0)&&receipt.prepared&&receipt.entered);
        assert(receipt.current_failed==(rxlt_mode==2)&&receipt.close_failed==(rxlt_mode==3));
        assert(!rxl_active);rxlt_attempts++;
    }
    return 0;
}
static int rxlt_native_input(const struct rec_extension_input *input,void *ctx) {
    struct rec_extension_input_receipt receipt;
    struct rec_extension_state_call call={rxlt_native_state,ctx,&receipt};
    return rec_extension_state_consume(input,&call);
}
static int rxlt_native_consume(const struct rec_extension_handoff *request,void *ctx) {
    struct rec_extension_input_receipt receipt;
    struct rec_extension_input_call call={rxlt_native_input,ctx,&receipt};
    return rec_extension_input_consume(request,&call);
}
static int rxlt_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxlt_native_consume,observed,&receipt,dynamic);
    if(!rc) {assert(receipt.entered&&!receipt.consumer_result&&!receipt.current_failed);memcpy(action,observed,33);}
    else assert(receipt.entered==77);
    assert(!rxl_active&&!rxs_active&&!rxi_active&&!rec_extension_admission_active&&
        !rec_extension_handoff_active&&!rec_unbind_active&&!rex_bad);
    return rc;
}
#include "launch-native.generated.h"
#endif
