/* Synthetic observer and write fault. Never keeper START/STOP, exec or socket. */
static int rxit_write_mode,rxit_write_calls;
ssize_t __real_write(int,const void *,size_t);
ssize_t __wrap_write(int fd,const void *bytes,size_t n) {
    if(rxi_active&&fd==rxi_active->held) {
        rxit_write_calls++;
        if(rxit_write_mode==1||(rxit_write_mode==2&&rxit_write_calls==2)) {errno=ENOSPC;return -1;}
        if(rxit_write_mode==2&&n>1) n/=2;
        if(rxit_write_mode==3||rxit_write_mode==4) {
            ssize_t rc=__real_write(fd,bytes,n);
            if(rc>0) {
                if(rxit_write_mode==3) assert(!ftruncate(fd,rc-1));
                else assert(pwrite(fd,"X",1,0)==1);
            }
            return rc;
        }
    }
    return __real_write(fd,bytes,n);
}
void rxit_write_fault(int mode) {rxit_write_mode=mode;rxit_write_calls=0;}
/* The existing ro_fault reset requires zero live objects. Keep its registry,
 * byte counts and wipe assertions intact; scope a RELATIVE fault only while
 * the real joint owner is live. Never reset/reassign live allocations. */
void rxit_scope_fault(int relative) {
    assert(relative>=0&&rec_extension_admission_active&&rec_extension_handoff_active&&!rxi_active);
    ro_fail_at=relative?ro_allocations+relative:0;
}
int rxit_consume(const struct rec_extension_handoff *v,rec_extension_input_observer observe,
        void *ctx,struct rec_extension_input_receipt *receipt) {
    struct rec_extension_input_call call={observe,ctx,receipt};
    return rec_extension_input_consume(v,&call);
}
int rxit_current(const struct rec_extension_input *v) {return rxi_current(v);}
void rxit_close_fault(void) {assert(rxi_active&&rah_release_fd<0);rah_release_fd=rxi_active->held;}
int rxit_active(void) {return !!rxi_active;}
#ifdef REC_EXTENSION_INPUT_RUNNER
static int rxit_native_mode,rxit_native_attempts;
static int rxit_observe_native(const struct rec_extension_input *v,void *ctx) {
    assert(!v->current(v)&&!rah_check_view(v->request));
    struct stat held,path;assert(!fstat(v->fd,&held)&&!fstatat(v->dir,"input.new",&path,0));
    assert(held.st_ino==path.st_ino&&held.st_dev==path.st_dev&&held.st_uid==0&&
        (held.st_mode&07777)==0600&&held.st_size==(off_t)v->request->length);
    memcpy(ctx,v->request->action,33);
    if(rxit_native_mode==7) rxit_close_fault();
    return rxit_native_mode==1?-9:0;
}
static int rxit_native_consume(const struct rec_extension_handoff *v,void *ctx) {
    /* Eight explicit resource rehearsals, never retries of a sent action. */
    for(rxit_native_mode=0;rxit_native_mode<8;rxit_native_mode++) {
        rxit_write_fault(rxit_native_mode==2?1:rxit_native_mode==3?2:0);
        wo_fault(rxit_native_mode>=4&&rxit_native_mode<=6?rxit_native_mode-3:0);
        struct rec_extension_input_receipt receipt;
        int rc=rxit_consume(v,rxit_observe_native,ctx,&receipt);
        assert((rxit_native_mode?rc<0:rc==0)&&receipt.created&&!receipt.current_failed&&!receipt.cleanup_failed);
        assert(receipt.close_failed==(rxit_native_mode==7));
        assert(receipt.prepared==(rxit_native_mode==0||rxit_native_mode==1||rxit_native_mode==7));
        struct stat st;int d=ext_cache_environment();assert(d>=0);
        assert(fstatat(d,"input.new",&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT);close(d);
        rxit_native_attempts++;
    }
    rxit_write_fault(0);wo_fault(0);return 0;
}
static int rxit_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxit_native_consume,observed,&receipt,dynamic);
    if(!rc) {assert(receipt.entered&&!receipt.consumer_result&&!receipt.current_failed);memcpy(action,observed,33);}
    else assert(receipt.entered==77);
    assert(!rxi_active&&!rec_extension_admission_active&&!rec_extension_handoff_active&&!rec_unbind_active&&!rex_bad);
    return rc;
}
#include "input-native.generated.h"
#endif
