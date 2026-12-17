/* A-05 HOST ONLY. Unpublished input rehearsal under the existing admission.
 * Include after recognition-extension-admission.inc. No job start, UID handoff,
 * public state, input.json publication, settings/cache writer or executor.
 * Serialize callers. All views and descriptors are synchronously borrowed. */
#ifndef LX06_RECOGNITION_EXTENSION_INPUT_FIXTURE
#error "extension input is fixture-only"
#endif
struct rec_extension_input {
    const struct rec_extension_handoff *request;
    int dir,fd;
    int (*current)(const struct rec_extension_input *);
};
typedef int (*rec_extension_input_observer)(const struct rec_extension_input *,void *);
struct rec_extension_input_receipt {
    int created,prepared,entered,observer_result,current_failed,cleanup_failed,close_failed;
};
struct rec_extension_input_call {
    rec_extension_input_observer observe;
    void *ctx;
    struct rec_extension_input_receipt *receipt;
};
struct rxi_work {
    struct rec_extension_input view;
    struct rec_extension_input_receipt receipt;
    struct ctl_store_root *root;
    struct stat stat;
    char path[4096],name[100];
    /* Private synchronous resource-owner hook; never supplied by an observer.
     * 1 means this exact reserved name is held/verified by that owner. */
    int (*reserved_current)(struct rxi_work *,const char *);
    int held,tracked,closed,removed,checking,failed;
};
static struct rxi_work *rxi_active;
static int rxi_original_write_all(int,const char *,size_t);
static int rxi_held_bytes(int dir,const char *name,int held,const struct stat *expected,
        const char *bytes,size_t length) {
    struct stat st;
    if(!S_ISREG(expected->st_mode)||expected->st_uid!=0||expected->st_nlink!=1||
       (expected->st_mode&07777)!=0600||expected->st_size<0||
       (uintmax_t)expected->st_size>length) return -1;
    if(fstat(held,&st)||!ctl_same_stat(&st,expected)||
       fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,expected)) return -1;
    /* This reader never confers ownership: only the original created fd does.
     * Check both ends against that held identity before accepting its bytes. */
    int fd=app_open_file(dir,name,O_RDONLY);if(fd<0) return -1;
    int rc=-1;char block[512];
    if(fstat(fd,&st)||!ctl_same_stat(&st,expected)) goto done;
    for(size_t i=0;i<(size_t)expected->st_size;) {
        size_t n=(size_t)expected->st_size-i;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(fd,block,n,(off_t)i)||memcmp(block,bytes+i,n)) goto done;
        i+=n;
    }
    if(fstat(fd,&st)||!ctl_same_stat(&st,expected)) goto done;
    rc=0;
done:
    rec_owner_wipe(block,sizeof(block));if(close(fd)) rc=-1;return rc;
}
static int rxi_inode(struct rxi_work *w) {
    return rxi_held_bytes(w->view.dir,w->name,w->held,&w->stat,
        w->view.request->raw,w->view.request->length);
}
static int rxi_files(struct rxi_work *w) {
    struct stat st;
    static const char *const reserved[]={"input.new","input.json","state.new","state.json"};
    for(unsigned i=0;i<4;i++) {
        if(w->reserved_current) {
            int owned=w->reserved_current(w,reserved[i]);
            if(owned<0) return -1;
            if(owned) continue;
        }
        if(w->tracked&&!w->removed&&!strcmp(w->name,reserved[i])) continue;
        if(!fstatat(w->view.dir,reserved[i],&st,AT_SYMLINK_NOFOLLOW)||errno!=ENOENT) return -1;
    }
    if(!w->tracked||w->removed) return 0;
    return rxi_inode(w);
}
static int rxi_guard(struct rxi_work *w) {
    if(w!=rxi_active||w->checking||w->failed) return -1;
    w->checking=1;
    const char *env=getenv("LX06_EXTENSION_DIR");
    int rc=w->view.request->current(w->view.request)||!env||strcmp(env,w->path)||
        ctl_store_root_current(w->root,w->view.dir)||rxi_files(w);
    w->checking=0;
    if(rc) {w->failed=1;w->receipt.current_failed=1;errno=ECANCELED;}
    return rc?-1:0;
}
static int rxi_refresh(struct rxi_work *w) {
    if(fstat(w->held,&w->stat)||!S_ISREG(w->stat.st_mode)||w->stat.st_uid!=0||
       w->stat.st_nlink!=1||(w->stat.st_mode&07777)!=0600||w->stat.st_size<0||
       (uintmax_t)w->stat.st_size>w->view.request->length) {
        w->failed=1;return -1;
    }
    return 0;
}
static int rxi_open(int dir,const char *name,int flags,mode_t mode) {
    struct rxi_work *w=rxi_active;
    if(!w||dir!=w->view.dir||w->tracked||mode!=0600||
       flags!=(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC)||
       strncmp(name,".webd-",6)||strchr(name,'/')||strlen(name)>=sizeof(w->name)||rxi_guard(w)) return -1;
    int fd=openat(dir,name,flags,mode);
    if(fd>=0) {
        w->held=fd;w->tracked=1;strcpy(w->name,name);w->receipt.created=1;
        if(rxi_refresh(w)) return -1;
    }
    return fd;
}
static int rxi_write(int fd,const char *data,size_t n) {
    struct rxi_work *w=rxi_active;
    if(!w||fd!=w->held||n!=w->view.request->length||
       memcmp(data,w->view.request->raw,n)||rxi_guard(w)) return -1;
    int rc=rxi_original_write_all(fd,data,n);
    /* Only our completed/partial write advances our inode observation. */
    if(rxi_refresh(w)) return -1;
    if(!rc&&w->stat.st_size!=(off_t)n) {w->failed=1;return -1;}
    return rc;
}
static int rxi_chmod(int fd,mode_t mode) {
    struct rxi_work *w=rxi_active;
    if(!w||fd!=w->held||mode!=0600||rxi_guard(w)) return -1;
    int rc=fchmod(fd,mode);if(!rc&&rxi_refresh(w)) return -1;return rc;
}
static int rxi_fsync(int fd) {
    struct rxi_work *w=rxi_active;
    if(!w||(fd!=w->held&&fd!=w->view.dir)||rxi_guard(w)) return -1;
    return fsync(fd);
}
static int rxi_close(int fd) {
    struct rxi_work *w=rxi_active;
    if(!w||fd!=w->held||w->closed) return -1;
    w->closed=1;return 0; /* original created fd retained until cleanup; no reopen/adoption */
}
static int rxi_rename(int from,const char *name,int to,const char *dest) {
    struct rxi_work *w=rxi_active;
    if(!w||from!=w->view.dir||to!=from||strcmp(name,w->name)||strcmp(dest,"input.new")||
       !w->closed||rxi_guard(w)) return -1;
    int rc=renameat(from,name,to,dest);
    if(!rc) {strcpy(w->name,dest);if(rxi_refresh(w)) return -1;}
    return rc;
}
/* Cleanup must work after permission/source revocation, but may remove ONLY
 * the unchanged inode we created. Never adopt or delete a replacement. */
static int rxi_cleanup(struct rxi_work *w) {
    if(!w->tracked||w->removed) return 0;
    if(rxi_inode(w)||unlinkat(w->view.dir,w->name,0)) return -1;
    w->removed=1;return 0;
}
static int rxi_unlink(int dir,const char *name,int flags) {
    struct rxi_work *w=rxi_active;
    if(!w||dir!=w->view.dir||flags||!w->tracked||strcmp(name,w->name)) return -1;
    return rxi_cleanup(w);
}
#include "extension-input.generated.h"
static int rxi_current(const struct rec_extension_input *view) {
    struct rxi_work *w=rxi_active;
    return !w||view!=&w->view?-1:rxi_guard(w);
}
static int rec_extension_input_consume(const struct rec_extension_handoff *request,void *ctx) {
    struct rec_extension_input_call *call=ctx;
    if(rxi_active||!rec_extension_admission_active||!request||!call||!call->observe||
       !call->receipt||rec_extension_handoff_current(request)) return -1;
    struct rxi_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->view=(struct rec_extension_input){request,-1,-1,rxi_current};w->held=-1;
    w->receipt.observer_result=-1;
    int rc=-1;const char *env=getenv("LX06_EXTENSION_DIR");
    if(!env||!*env||strlen(env)>=sizeof(w->path)) goto done;
    strcpy(w->path,env);w->view.dir=ext_cache_environment();
    if(w->view.dir<0||!(w->root=ctl_path_root_open(w->path,w->view.dir))) goto done;
    struct stat st;
    if(fstat(w->view.dir,&st)||st.st_uid!=0||(st.st_mode&07777)!=0700) goto done;
    rxi_active=w;
    if(rxi_guard(w)||rxi_original_atomic(w->view.dir,"input.new",request->raw,request->length,0600)||
       rxi_guard(w)) goto done;
    if(w->stat.st_size!=(off_t)request->length) {
        w->failed=1;w->receipt.current_failed=1;goto done;
    }
    w->receipt.prepared=1;w->view.fd=w->held;w->receipt.entered=1;
    w->receipt.observer_result=call->observe(&w->view,call->ctx);
    int current=rxi_guard(w); /* observe revocation even when observer reports failure */
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(w->tracked&&rxi_cleanup(w)) {w->receipt.cleanup_failed=1;rc=-1;}
    if(w->held>=0&&close(w->held)) {w->receipt.close_failed=1;rc=-1;}
    rxi_active=NULL;
    ctl_store_root_release(w->root);
    if(w->view.dir>=0&&close(w->view.dir)) {w->receipt.close_failed=1;rc=-1;}
    *call->receipt=w->receipt;
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
