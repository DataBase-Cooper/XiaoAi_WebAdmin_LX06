/* HOST ONLY. Real directory fchown, before/after syscall fault injection. */
static int rxdt_fault,rxdt_calls;
static int rxdt_chown(int fd,uid_t uid,gid_t gid) {
    int nth=++rxdt_calls;
    if(rxdt_fault==nth) {errno=EIO;return -1;}
    int rc=fchown(fd,uid,gid);
    if(rxdt_fault==10+nth) {errno=EIO;return -1;}
    return rc;
}
#include "directory-scope.generated.h"
int rxdt_consume(const struct rec_extension_publish *v,rec_extension_directory_observer observe,
        void *ctx,struct rec_extension_directory_receipt *receipt) {
    return rec_extension_directory_consume(v,observe,ctx,receipt);
}
int rxdt_current(const struct rec_extension_directory *v) {return rxd_current(v);}
void rxdt_config(int fault) {assert(!rxd_active);rxdt_fault=fault;rxdt_calls=0;}
int rxdt_active(void) {return !!rxd_active||!!rxd_root_hook;}
int rxdt_call_count(void) {return rxdt_calls;}
#ifdef REC_EXTENSION_EXCHANGE_RUNNER
static int rxdt_native(const struct rec_extension_directory *v,void *ctx) {
    (void)ctx;struct stat st;
    assert(!v->current(v));
    assert(!fstat(v->dir,&st)&&st.st_uid==rxd_active->uid&&st.st_gid==st.st_uid&&
        (st.st_mode&07777)==0700);
    assert(!fstatat(v->dir,"input.json",&st,AT_SYMLINK_NOFOLLOW)&&st.st_uid==rxd_active->uid);
    puts("directory_handoff_native=1 same_uid=1 mode=0700 executor=0");return 0;
}
static void rxdt_native_stage(const struct rec_extension_publish *v) {
    struct rec_extension_directory_receipt r={0};rxdt_config(0);
    assert(!rec_extension_directory_consume(v,rxdt_native,NULL,&r));
    assert(r.attempted&&r.granted&&r.entered&&r.restored&&
        !r.current_failed&&!r.restore_failed&&!r.uncertain&&rxdt_calls==2);
}
#endif
