/* Synthetic diagnostics/faults. No runtime registration or release API. */
static int rkzt_fault;
static int rkzt_close(int fd) {
    int rc=close(fd);
    if(rkzt_fault==4) {errno=EIO;return -1;}
    return rc;
}
static int rkzt_read(int fd,void *raw,size_t length,off_t offset) {
    if(rkzt_fault==1) {errno=EIO;return -1;}
    int rc=ctl_pread_exact(fd,raw,length,offset);
    if(!rc&&rkzt_fault==2&&length) ((char *)raw)[0]='!';
    if(!rc&&rkzt_fault==3) rxb_fault(1,10000);
    return rc;
}
#include "state-snapshot.generated.inc"
void rkzt_config(int fault) {assert(!rkz_active);rkzt_fault=fault;}
int rkzt_consume(const struct rec_extension_running *v,rec_extension_state_snapshot_observer observe,
        void *ctx,struct rec_extension_state_snapshot_receipt *receipt) {
    return rec_extension_state_snapshot_consume(v,observe,ctx,receipt);
}
int rkzt_current(const struct rec_extension_state_snapshot *v) {return rkz_current(v);}
int rkzt_active(void) {return !!rkz_active;}
int rkzt_attempted(void) {return rkp_pending?rkp_pending->snapshot_attempted:-1;}
int rkzt_size(void) {return sizeof(struct rkz_work);}
#ifdef RKZ_NATIVE
extern int64_t rxb_value(int);
static int rkz_native_callback(const struct rec_extension_state_snapshot *v,void *ctx) {
    (void)ctx;
    assert(!v->current(v)&&!v->reported_running&&!v->exitcode&&!v->values_updated);
    assert(v->length==strlen(v->event)&&strstr(v->event,"synthetic output"));
    assert(!rkp_audit()&&rkp_pending->captured);
    puts("state_snapshot_cycles=1 original_decoder=1 output_ownership=0 terminal_authority=0 inert_job=1");
    return 0;
}
void rkz_native_observe(const struct rec_extension_running *v) {
    struct rec_extension_state_snapshot_receipt receipt={0};
    assert(!rec_extension_state_snapshot_consume(v,rkz_native_callback,NULL,&receipt));
    assert(receipt.attempted&&receipt.opened&&receipt.read&&receipt.valid&&receipt.entered);
    assert(!receipt.observer_result&&!receipt.current_failed&&!receipt.close_failed&&!rkz_active);
    printf("snapshot_rpc_used=%lld snapshot_rpc_failed=%lld\n",(long long)rxb_value(2),(long long)rxb_value(1));
    fflush(stdout);
}
#endif
