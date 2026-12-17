/* HOST ONLY. No new file, writer, process or authorization provider. */
static int rxot_fault;
extern void rxb_fault(int,int);
static int rxot_read(int fd,void *buf,size_t length,off_t offset) {
    if(rxot_fault==1) {errno=EIO;return -1;}
    int rc=ctl_pread_exact(fd,buf,length,offset);
    if(!rc&&rxot_fault==2&&length) ((char *)buf)[0]='X';
    if(!rc&&rxot_fault==3) rxb_fault(1,10000);
    return rc;
}
#include "output-scope.generated.h"
void rxot_config(int fault) {assert(!rxo_active);rxot_fault=fault;}
int rxot_consume(const struct rec_extension_state_access *v,rec_extension_output_observer observe,
        void *ctx,struct rec_extension_output_receipt *receipt) {
    return rec_extension_output_consume(v,observe,ctx,receipt);
}
int rxot_current(const struct rec_extension_output *v) {return rxo_current(v);}
int rxot_active(void) {return !!rxo_active;}
int rxot_decode(char *raw,int length,struct rxo_decoded *out) {
    return rxo_decode(raw,length,NULL,out); /* pure decoder probe; never authorization */
}
#ifdef REC_EXTENSION_EXCHANGE_RUNNER
static int rxot_native(const struct rec_extension_output *v,void *ctx) {
    (void)ctx;assert(!v->current(v)&&v->running&&!v->exitcode&&!v->values_updated);
    assert(v->length==strlen(v->event)&&strstr(v->event,"正在启动"));
    puts("output_observation_native=1 original_decoder=1 job_exit_proven=0 executor=0");return 0;
}
static void rxot_native_stage(const struct rec_extension_state_access *v) {
    struct rec_extension_output_receipt r={0};
    assert(!rec_extension_output_consume(v,rxot_native,NULL,&r));
    assert(r.attempted&&r.read&&r.valid&&r.entered&&!r.observer_result&&!r.current_failed);
}
#endif
