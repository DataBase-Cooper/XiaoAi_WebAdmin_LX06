/* HOST ONLY. Real state fchown; negative replies before/after the syscall. */
static int rxsat_fault,rxsat_calls;
static int rxsat_chown(int fd,uid_t uid,gid_t gid) {
    int nth=++rxsat_calls;
    if(rxsat_fault==nth) {errno=EIO;return -1;}
    int rc=fchown(fd,uid,gid);
    if(rxsat_fault==10+nth) {errno=EIO;return -1;}
    return rc;
}
#include "state-access-scope.generated.h"
int rxsat_consume(const struct rec_extension_directory *v,rec_extension_state_access_observer observe,
        void *ctx,struct rec_extension_state_access_receipt *receipt) {
    return rec_extension_state_access_consume(v,observe,ctx,receipt);
}
int rxsat_current(const struct rec_extension_state_access *v) {return rxsa_current(v);}
void rxsat_config(int fault) {assert(!rxsa_active);rxsat_fault=fault;rxsat_calls=0;}
int rxsat_active(void) {return !!rxsa_active;}
int rxsat_call_count(void) {return rxsat_calls;}
#ifdef REC_EXTENSION_EXCHANGE_RUNNER
static int rxsat_native(const struct rec_extension_state_access *v,void *ctx) {
    (void)ctx;struct stat st;assert(!v->current(v));
    assert(!fstat(v->fd,&st)&&st.st_uid==rxsa_active->uid&&st.st_gid==st.st_uid&&
        (st.st_mode&07777)==0600);
    puts("state_access_native=1 held_inode=1 same_uid=1 executor=0");return 0;
}
static void rxsat_native_stage(const struct rec_extension_directory *v) {
    struct rec_extension_state_access_receipt r={0};rxsat_config(0);
    assert(!rec_extension_state_access_consume(v,rxsat_native,NULL,&r));
    assert(r.attempted&&r.granted&&r.entered&&r.restored&&
        !r.current_failed&&!r.restore_failed&&!r.uncertain&&rxsat_calls==2);
}
#endif
