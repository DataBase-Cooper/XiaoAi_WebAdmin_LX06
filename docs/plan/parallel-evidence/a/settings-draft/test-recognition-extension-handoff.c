/* Synthetic trusted runtime consumer. NEVER starts keeper or user code. */
static int rah_release_fd=-1;
int __real_close(int);
int __wrap_close(int fd) {
    int rc=__real_close(fd);
    /* Real close/release still occurs; inject only its reported error. The
     * held fd cannot be reused before this exact release call. */
    if(rah_release_fd>=0&&fd==rah_release_fd) {rah_release_fd=-1;errno=EIO;return -1;}
    return rc;
}
void rah_release_fault(void) {
    assert(rec_unbind_active&&rah_release_fd<0);
    rah_release_fd=rec_unbind_active->wake->mutation->lock;
}
int rah_fixture(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *raw,size_t length,int preview,
        ctl_scoped_audit audit,ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        rec_extension_consume consume,void *ctx,struct rec_extension_handoff_receipt *receipt,
        int dynamic) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_extension_handoff_loaded(scripts,parent,entry,name,revision,"fixture_rec",raw,length,
        preview,rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,
        consume,ctx,receipt,dynamic);
}
int rah_current(const struct rec_extension_handoff *view) {
    return rec_extension_handoff_current(view);
}
int rah_check_view(const struct rec_extension_handoff *v) {
    if(!v||v->current(v)||!rh_buffers_clear()||strlen(v->raw)!=v->length||
       v->schema==&schema||v->schema->doc.source!=v->schema->json||
       (v->schema->options_doc.source&&v->schema->options_doc.source!=v->schema->options_json))
        return -1;
    char action[33];
    if(!ext_request(v->schema,v->raw,action)||strcmp(action,v->action)) return -1;
    struct rec_unbind_work *op=rec_unbind_active;
    int fd=openat(op->owner.store,".lock",O_RDWR|O_CLOEXEC);
    if(fd<0) return -1;
    int locked=flock(fd,LOCK_EX|LOCK_NB)<0&&errno==EWOULDBLOCK;close(fd);
    if(!locked) return -1;
    fd=openat(op->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    if(fd<0) return -1;
    locked=flock(fd,LOCK_EX|LOCK_NB)<0&&errno==EWOULDBLOCK;close(fd);
    return locked&&v->scripts==op->owner.scripts?0:-1;
}
#ifdef REC_EXTENSION_HANDOFF_RUNNER
static int rah_native_consume(const struct rec_extension_handoff *v,void *ctx) {
    assert(!rah_check_view(v));memcpy(ctx,v->action,33);return 0;
}
static int rah_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rah_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rah_native_consume,observed,&receipt,dynamic);
    if(!rc) {assert(receipt.entered&&!receipt.consumer_result&&!receipt.current_failed);
        memcpy(action,observed,33);}
    else assert(receipt.entered==77); /* these native negatives precede entry */
    assert(!rec_extension_handoff_active&&!rec_unbind_active);
    return rc;
}
#include "handoff-native.generated.h"
#endif
