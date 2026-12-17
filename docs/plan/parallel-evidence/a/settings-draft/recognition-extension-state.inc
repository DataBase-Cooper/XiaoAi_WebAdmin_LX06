/* A-05 HOST ONLY. Original initial status while input.new remains root-only.
 * Include after recognition-extension-input.inc. No UID/job/input publication.
 * Synchronous borrowing only; never use this receipt as execution authority. */
#ifndef LX06_RECOGNITION_EXTENSION_STATE_FIXTURE
#error "extension state is fixture-only"
#endif
struct rec_extension_state {
    const struct rec_extension_input *input;
    int fd;
    int (*current)(const struct rec_extension_state *);
};
typedef int (*rec_extension_state_observer)(const struct rec_extension_state *,void *);
struct rec_extension_state_call {
    rec_extension_state_observer observe;
    void *ctx;
    struct rec_extension_input_receipt *receipt; /* same resource outcome fields */
};
struct rxs_work {
    struct rec_extension_state view;
    struct rec_extension_input_receipt receipt;
    struct rxi_work *input;
    struct stat stat;
    char name[16],bytes[EXT_EVENT_CAP+256];
    size_t length;
    int held,tracked,removed,closed,checking,failed;
};
static struct rxs_work *rxs_active;
static int rxs_inode(struct rxs_work *w) {
    return rxi_held_bytes(w->view.input->dir,w->name,w->held,&w->stat,w->bytes,w->length);
}
static int rxs_reserved(struct rxi_work *input,const char *name) {
    struct rxs_work *w=rxs_active;
    if(!w||w->input!=input) return -1;
    if(!w->tracked||w->removed||strcmp(name,w->name)) return 0;
    return rxs_inode(w)?-1:1;
}
static int rxs_guard(struct rxs_work *w) {
    if(w!=rxs_active||w->checking||w->failed) return -1;
    w->checking=1;
    int rc=w->input!=rxi_active||w->input->reserved_current!=rxs_reserved||
        rxi_current(w->view.input);
    w->checking=0;
    if(rc) {w->failed=1;w->receipt.current_failed=1;errno=ECANCELED;}
    return rc?-1:0;
}
static int rxs_refresh(struct rxs_work *w) {
    if(fstat(w->held,&w->stat)||!S_ISREG(w->stat.st_mode)||w->stat.st_uid!=0||
       w->stat.st_nlink!=1||(w->stat.st_mode&07777)!=0600||w->stat.st_size<0||
       (uintmax_t)w->stat.st_size>w->length) {w->failed=1;return -1;}
    return 0;
}
static int rxs_open(int dir,const char *name,int flags,mode_t mode) {
    struct rxs_work *w=rxs_active;
    if(!w||dir!=w->view.input->dir||w->tracked||strcmp(name,"state.new")||mode!=0600||
       flags!=(O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW)||rxs_guard(w)) return -1;
    int fd=openat(dir,name,flags,mode);
    if(fd>=0) {
        w->held=fd;w->tracked=1;strcpy(w->name,name);w->receipt.created=1;
        if(rxs_refresh(w)) return -1;
    }
    return fd;
}
static int rxs_write(int fd,const char *bytes,size_t length) {
    struct rxs_work *w=rxs_active;
    if(!w||fd!=w->held||w->length||!length||length>=sizeof(w->bytes)||rxs_guard(w)) return -1;
    /* Retain EXACTLY the original formatter's output, not another serializer. */
    memcpy(w->bytes,bytes,length);w->length=length;
    int rc=rxi_original_write_all(fd,bytes,length);
    if(rxs_refresh(w)) return -1;
    if(!rc&&w->stat.st_size!=(off_t)length) {w->failed=1;return -1;}
    return rc;
}
static int rxs_close(int fd) {
    struct rxs_work *w=rxs_active;
    if(!w||fd!=w->held||w->closed) return -1;
    w->closed=1;return 0; /* retain original created fd through observation/cleanup */
}
static int rxs_unlink(int dir,const char *name,int flags) {
    struct rxs_work *w=rxs_active;struct stat st;
    if(!w||dir!=w->view.input->dir||strcmp(name,"state.new")||flags||w->tracked||rxs_guard(w)) return -1;
    /* Original writer unconditionally unlinks. Only an absent name is allowed;
     * the exclusive open rechecks. Never delete or adopt somebody else's state. */
    if(fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT) return 0;
    w->failed=1;w->receipt.current_failed=1;return -1;
}
static int rxs_rename(int from,const char *name,int to,const char *dest) {
    struct rxs_work *w=rxs_active;
    if(!w||from!=w->view.input->dir||to!=from||strcmp(name,w->name)||
       strcmp(dest,"state.json")||!w->closed||rxs_guard(w)) return -1;
    int rc=renameat(from,name,to,dest);
    if(!rc) {strcpy(w->name,dest);if(rxs_refresh(w)) return -1;}
    return rc;
}
#include "extension-state.generated.h"
static int rxs_current(const struct rec_extension_state *view) {
    struct rxs_work *w=rxs_active;
    return !w||view!=&w->view?-1:rxs_guard(w);
}
static int rec_extension_state_consume(const struct rec_extension_input *input,void *ctx) {
    struct rec_extension_state_call *call=ctx;
    /* Authenticate identity BEFORE touching callback pointers in a forged view. */
    if(rxs_active||!call||!call->observe||!call->receipt||rxi_current(input)||
       rxi_active->reserved_current) return -1;
    struct rxs_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->view=(struct rec_extension_state){input,-1,rxs_current};w->held=-1;
    w->input=rxi_active;w->receipt.observer_result=-1;
    rxs_active=w;w->input->reserved_current=rxs_reserved;
    int rc=-1;
    if(rxs_guard(w)||rxs_original_initial(input->dir)||rxs_guard(w)) goto done;
    if(!w->length||w->stat.st_size!=(off_t)w->length) {
        w->failed=1;w->receipt.current_failed=1;goto done;
    }
    w->receipt.prepared=1;w->view.fd=w->held;w->receipt.entered=1;
    w->receipt.observer_result=call->observe(&w->view,call->ctx);
    int current=rxs_guard(w); /* failure and source revocation are independent */
    rc=w->receipt.observer_result||current?-1:0;
done:
    /* Source revocation cannot prevent removal of our unchanged owned inode. */
    if(w->tracked&&!w->removed) {
        if(rxs_inode(w)||unlinkat(input->dir,w->name,0)) {w->receipt.cleanup_failed=1;rc=-1;}
        else w->removed=1;
    }
    if(w->held>=0&&close(w->held)) {w->receipt.close_failed=1;rc=-1;}
    w->input->reserved_current=NULL;rxs_active=NULL;
    *call->receipt=w->receipt;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
