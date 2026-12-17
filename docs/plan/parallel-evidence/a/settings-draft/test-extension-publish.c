/* HOST ONLY: fault before or after real rename/fchown, no executor. */
static int rxpt_fault,rxpt_calls;
static int rxpt_chown(int fd,uid_t uid,gid_t gid) {
    int nth=++rxpt_calls;
    if(rxpt_fault==nth) {errno=EIO;return -1;}
    int rc=fchown(fd,uid,gid);
    if(rxpt_fault==10+nth) {errno=EIO;return -1;}
    return rc;
}
static int rxpt_rename(int from,const char *src,int to,const char *dst) {
    int nth=++rxpt_calls;
    if(rxpt_fault==nth) {errno=EIO;return -1;}
    int rc=renameat(from,src,to,dst);
    if(rxpt_fault==10+nth) {errno=EIO;return -1;}
    return rc;
}
#include "publish-scope.generated.h"
int rxpt_consume(const struct rec_extension_swap *v,rec_extension_publish_observer observe,
        void *ctx,struct rec_extension_publish_receipt *receipt) {
    return rec_extension_publish_consume(v,observe,ctx,receipt);
}
int rxpt_current(const struct rec_extension_publish *v) {return rxp_current(v);}
void rxpt_config(int fault) {assert(!rxp_active);rxpt_fault=fault;rxpt_calls=0;}
int rxpt_active(void) {return !!rxp_active;}
int rxpt_call_count(void) {return rxpt_calls;}
#ifdef REC_EXTENSION_EXCHANGE_RUNNER
static int rxpt_native(const struct rec_extension_publish *v,void *ctx) {
    (void)ctx;struct stat st;
    assert(!v->current(v));
    assert(!fstatat(v->dir,"input.json",&st,AT_SYMLINK_NOFOLLOW)&&st.st_uid==rxp_active->uid);
    assert(faccessat(v->dir,"input.new",F_OK,0)<0&&errno==ENOENT);
    assert(!fstat(v->dir,&st)&&st.st_uid==0&&(st.st_mode&07777)==0700);
    puts("input_publish_native=1 held_inode=1 directory_handoff=0");return 0;
}
static void rxpt_native_stage(const struct rec_extension_swap *v) {
    struct rec_extension_publish_receipt r={0};rxpt_config(0);
    assert(!rec_extension_publish_consume(v,rxpt_native,NULL,&r));
    assert(r.attempted&&r.uid_changed&&r.published&&r.entered&&r.restored&&
        !r.current_failed&&!r.restore_failed&&!r.uncertain&&rxpt_calls==4);
}
#endif
