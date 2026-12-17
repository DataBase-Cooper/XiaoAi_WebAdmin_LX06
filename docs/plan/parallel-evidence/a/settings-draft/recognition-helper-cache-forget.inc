/* A-05 HOST ONLY. Original forget-options inside the same joint preview owner.
 * TMP cache only, no settings save/delete/unbind, action, exec or runtime grant.
 * Include after recognition-helper-save.inc. Serialize synchronous callers. */
#ifndef LX06_RECOGNITION_HELPER_CACHE_FORGET_FIXTURE
#error "recognition helper cache forget is fixture-only"
#endif
struct rec_helper_cache_receipt {
    int helper_result,removed_json,removed_new,reset_created,release_failed;
};
struct rec_helper_cache_forget {
    struct rec_helper_catalog cache;
    struct wc_blob pending;
    struct rec_helper_cache_receipt receipt;
    int preview,reset_fd;
    const char *field;
    char ctl[CFG_BYTES+1],recognition[CFG_BYTES+1];
};
static int rhcf_current(struct rec_helper_cache_forget *w) {
    if(rec_helper_catalog_current(&w->cache)||
       (w->cache.loaded&&wc_blob_current(w->cache.dir,"dynamic.new",&w->pending))) {
        w->cache.failed=1;return -1;
    }
    return 0;
}
static int rhcf_gate(void *ctx) {
    struct rec_helper_cache_forget *w=ctx;
    if(w->cache.gate(w->cache.gate_ctx)) {w->cache.failed=1;return -1;}
    return rhcf_current(w);
}
static int rhcf_guard(struct rec_helper_cache_forget *w) {
    struct rec_unbind_work *op=rec_unbind_active;
    if(!op||op->prepare_ctx!=w||!w->cache.loaded||ctl_owner_guard(&op->owner)||
       ctl_writer_current(op->scope)||rhcf_current(w)) {errno=ECANCELED;return -1;}
    return 0;
}
static int rhcf_unlink(int dir,const char *name,int flags) {
    struct rec_unbind_work *op=rec_unbind_active;
    struct rec_helper_cache_forget *w=op?op->prepare_ctx:NULL;
    if(!w||dir!=w->cache.dir||flags||
       (strcmp(name,"dynamic.json")&&strcmp(name,"dynamic.new"))||rhcf_guard(w)) {
        errno=ECANCELED;return -1;
    }
    struct wc_blob *b=!strcmp(name,"dynamic.json")?&w->cache.snapshot:&w->pending;
    int rc=unlinkat(dir,name,0);
    if(!rc) {
        if(b==&w->pending) w->receipt.removed_new=1;else w->receipt.removed_json=1;
        wc_blob_release(b); /* ONLY our completed syscall advances to absent. */
    }
    return rc;
}
static int rhcf_open(int dir,const char *name,int flags,mode_t mode) {
    struct rec_unbind_work *op=rec_unbind_active;
    struct rec_helper_cache_forget *w=op?op->prepare_ctx:NULL;
    if(!w||dir!=w->cache.dir||strcmp(name,"dynamic.reset")||w->reset_fd>=0||mode!=0600||
       flags!=(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC)||rhcf_guard(w)) {
        errno=ECANCELED;return -1;
    }
    int fd=openat(dir,name,flags,mode);
    if(fd>=0) {
        /* Keep the ORIGINAL created fd through final observation, including
         * the original helper's close call. No reopen/duplicate/adoption. */
        w->reset_fd=fd;w->receipt.reset_created=1;
        struct stat st;
        if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size||st.st_nlink!=1||
           (st.st_mode&0777)!=0600||st.st_uid!=getuid()) w->cache.failed=1;
        else {wc_blob_release(&w->cache.reset);w->cache.reset=(struct wc_blob){.stat=st,.present=1};}
    }
    return fd;
}
static int rhcf_close(int fd) {
    struct rec_unbind_work *op=rec_unbind_active;
    struct rec_helper_cache_forget *w=op?op->prepare_ctx:NULL;
    if(!w||fd!=w->reset_fd) {errno=ECANCELED;return -1;}
    return 0; /* owned fd closes after joint owner and provider release */
}
#include "helper-cache-forget.generated.h"
static int rhcf_prepare(const struct cfg *cfg,const char *record,char next[CFG_BYTES+1],void *ctx) {
    (void)cfg;struct rec_helper_cache_forget *w=ctx;int rc=-1;rec_helper_clear();
    struct rec_helper_catalog *c=&w->cache;
    if(!rec_unbind_active||!ext_has_dynamic(&schema)||ext_field_index(&schema,w->field)>=0||
       ext_field_index(&schema,CTL_RECORD_KEY)>=0) goto done;
    const char *path=getenv("LX06_EXTENSION_DIR");
    if(!path||!*path||strlen(path)>=sizeof(c->path)) goto done;
    strcpy(c->path,path);c->dir=ext_cache_environment();
    if(c->dir<0||!(c->root=ctl_path_root_open(c->path,c->dir))||
       wc_blob_capture(c->dir,"dynamic.json",EXT_OPTIONS_CACHE_CAP,&c->snapshot)||
       wc_blob_capture(c->dir,"dynamic.new",EXT_OPTIONS_CACHE_CAP,&w->pending)||
       wc_blob_capture(c->dir,"dynamic.reset",0,&c->reset)||ext_cache_reset_requested(c->dir)<0) goto done;
    const struct wc_blob *files[]={&c->snapshot,&w->pending,&c->reset};
    for(unsigned i=0;i<3;i++) if(files[i]->present&&
       ((files[i]->stat.st_mode&0777)!=0600||files[i]->stat.st_uid!=getuid()||
        files[i]->stat.st_nlink!=1)) goto done;
    c->loaded=1;
    /* Original forget-options skips cache parsing, stored values and defaults.
     * A safe malformed/stale cache can be invalidated; reserved policy still
     * undergoes the SAME complete record and selection audit. */
    strcpy(next,record);rc=0;
done:
    rec_helper_clear();return rc;
}
static int rhcf_complete(struct rec_unbind_work *op) {
    struct rec_helper_cache_forget *w=op->prepare_ctx;
    if(rhcf_guard(w)) return -1;
    if(w->preview) return 0;
    int original=rhcf_original(w->cache.dir);
    w->receipt.helper_result=original?2:0;
    int changed=w->receipt.removed_json||w->receipt.removed_new||w->receipt.reset_created;
    int refused=original||rhcf_guard(w);
    if(refused&&!changed) return -1;
    /* Every completed/partial mutation needs explicit editor reload. Never
     * retry, restore deleted cache, repair binding or claim disk durability. */
    op->owner.compare_loaded->record_ready=0;
    return refused?1:0;
}
static int rec_helper_cache_forget_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,int preview,
        rec_resolve_prompt resolve,rec_model_ready ready,void *model_ctx,
        ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const char *wake,const char *locks,const struct rec_catalog_provider *provider,
        struct rec_helper_cache_receipt *receipt) {
    if(rec_unbind_active||!field||!gate||!receipt||(preview!=0&&preview!=1)) return -1;
    struct rec_helper_cache_forget *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->cache=(struct rec_helper_catalog){.dir=-1,.gate=gate,.gate_ctx=gate_ctx};
    w->reset_fd=-1;w->preview=preview;w->field=field;w->receipt.helper_result=-1;
    struct rec_unbind_receipt joint;
    int rc=rec_unbind_apply_core_loaded(scripts,parent,entry,name,revision,field,
        "{}",2,NULL,0,0,1,resolve,ready,model_ctx,audit,audit_ctx,rhcf_gate,w,
        wake,locks,provider,w->ctl,w->recognition,&joint,rhcf_prepare,w,NULL,rhcf_complete);
    if(rc>=0) {w->receipt.release_failed=joint.release_failed;*receipt=w->receipt;}
    if(w->reset_fd>=0) close(w->reset_fd);
    wc_blob_release(&w->pending);rec_helper_catalog_release(&w->cache);
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
