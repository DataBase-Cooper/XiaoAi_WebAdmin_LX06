/* Synthetic resource observer only. No keeper START/STOP, socket or exec. */
static int rxst_mode,rxst_writes;
ssize_t __wrap_write(int fd,const void *bytes,size_t n) {
    if(rxs_active&&fd==rxs_active->held) {
        rxst_writes++;
        if(rxst_mode==1||(rxst_mode==2&&rxst_writes==2)) {errno=ENOSPC;return -1;}
        if(rxst_mode==2&&n>1) n/=2;
        ssize_t rc=__real_write(fd,bytes,n);
        if(rc>0&&rxst_mode==3) assert(!ftruncate(fd,rc-1));
        if(rc>0&&rxst_mode==4) assert(pwrite(fd,"X",1,0)==1);
        return rc;
    }
    return rxst_input_wrap_write(fd,bytes,n);
}
void rxst_write_fault(int mode) {rxst_mode=mode;rxst_writes=0;}
int rxst_consume(const struct rec_extension_input *input,rec_extension_state_observer observe,
        void *ctx,struct rec_extension_input_receipt *receipt) {
    struct rec_extension_state_call call={observe,ctx,receipt};
    return rec_extension_state_consume(input,&call);
}
int rxst_current(const struct rec_extension_state *view) {return rxs_current(view);}
int rxst_active(void) {return !!rxs_active;}
void rxst_scope_fault(int relative) {
    assert(relative>=0&&rxi_active&&!rxs_active);
    ro_fail_at=relative?ro_allocations+relative:0;
}
void rxst_close_fault(void) {assert(rxs_active&&rah_release_fd<0);rah_release_fd=rxs_active->held;}
#ifdef REC_EXTENSION_STATE_RUNNER
static int rxst_native_mode,rxst_attempts;
static int rxst_native_observe(const struct rec_extension_state *view,void *ctx) {
    assert(!view->current(view)&&!view->input->current(view->input)&&
        !rah_check_view(view->input->request));
    struct stat held,path;assert(!fstat(view->fd,&held)&&
        !fstatat(view->input->dir,"state.json",&path,AT_SYMLINK_NOFOLLOW));
    assert(held.st_ino==path.st_ino&&held.st_dev==path.st_dev&&held.st_uid==0&&
        (held.st_mode&07777)==0600&&held.st_nlink==1);
    assert(!strcmp(rxs_active->bytes,"{\"running\":true,\"exit\":0,\"values_updated\":false,"
        "\"event\":{\"message\":\"正在启动…\"}}"));
    memcpy(ctx,view->input->request->action,33);
    if(rxst_native_mode==5) rxst_close_fault();
    return rxst_native_mode==1?-9:0;
}
static int rxst_native_input(const struct rec_extension_input *input,void *ctx) {
    wo_fault(rxst_native_mode==4?3:0);
    struct rec_extension_input_receipt receipt;
    int rc=rxst_consume(input,rxst_native_observe,ctx,&receipt);
    wo_fault(0);
    assert((rxst_native_mode?rc<0:rc==0)&&receipt.created&&!receipt.current_failed&&!receipt.cleanup_failed);
    assert(receipt.close_failed==(rxst_native_mode==5));
    assert(receipt.prepared==(rxst_native_mode==0||rxst_native_mode==1||rxst_native_mode==5));
    return rc;
}
static int rxst_native_consume(const struct rec_extension_handoff *request,void *ctx) {
    /* Six resource rehearsals; no dispatched action is ever retried. */
    for(rxst_native_mode=0;rxst_native_mode<6;rxst_native_mode++) {
        rxst_write_fault(rxst_native_mode==2?1:rxst_native_mode==3?2:0);
        wo_fault(0);
        /* Rename fault must occur only after original input.new is prepared. */
        struct rec_extension_input_receipt receipt;
        struct rec_extension_input_call call={rxst_native_input,ctx,&receipt};
        int rc=rec_extension_input_consume(request,&call);
        assert((rxst_native_mode?rc<0:rc==0)&&receipt.created&&receipt.prepared&&
            !receipt.current_failed&&!receipt.cleanup_failed&&!receipt.close_failed);
        struct stat st;int dir=ext_cache_environment();assert(dir>=0);
        const char *names[]={"input.new","input.json","state.new","state.json"};
        for(int i=0;i<4;i++) assert(fstatat(dir,names[i],&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT);
        close(dir);rxst_attempts++;
    }
    rxst_write_fault(0);wo_fault(0);return 0;
}
static int rxst_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxst_native_consume,observed,&receipt,dynamic);
    if(!rc) {assert(receipt.entered&&!receipt.consumer_result&&!receipt.current_failed);memcpy(action,observed,33);}
    else assert(receipt.entered==77);
    assert(!rxs_active&&!rxi_active&&!rec_extension_admission_active&&!rec_extension_handoff_active&&!rec_unbind_active&&!rex_bad);
    return rc;
}
#include "state-native.generated.h"
#endif
