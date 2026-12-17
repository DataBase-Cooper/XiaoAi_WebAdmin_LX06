/* A-05 HOST ONLY. Original cache serialization and UID handoff in a NEW private
 * child of the same locked workspace. Never replaces the admitted catalogue,
 * publishes input, changes the workspace UID, or grants execution authority.
 * Include after running.inc. Synchronous borrowing; serialize all callers. */
#ifndef LX06_RECOGNITION_EXTENSION_CACHE_FIXTURE
#error "extension cache staging is fixture-only"
#endif
struct rec_extension_cache {
    const struct rec_extension_running *running;
    int dir,fd;
    const char *bytes;
    size_t length;
    int (*current)(const struct rec_extension_cache *);
};
struct rec_extension_cache_receipt {
    int attempted,created,prepared,entered,observer_result,current_failed,cleanup_failed;
};
typedef int (*rec_extension_cache_observer)(const struct rec_extension_cache *,void *);
struct rxc_work {
    struct rec_extension_cache view;
    struct rec_extension_cache_receipt receipt;
    struct stat directory,file;
    const struct rec_extension_running *running;
    const struct ext_schema *source;
    struct ext_schema schema;
    int parent,dir,held,tracked,checking,failed,renamed,reader;
    uid_t uid;
    char name[80],leaf[16],bytes[EXT_OPTIONS_CACHE_CAP+1];
    size_t length;
};
static struct rxc_work *rxc_active;
static unsigned long rxc_sequence;
static int rxc_same_directory(const struct stat *a,const struct stat *b) {
    return S_ISDIR(a->st_mode)&&a->st_dev==b->st_dev&&a->st_ino==b->st_ino;
}
static int rxc_inode(struct rxc_work *w) {
    struct stat st;
    if(fstat(w->dir,&st)||!rxc_same_directory(&st,&w->directory)||
       st.st_uid!=0||(st.st_mode&07777)!=0700||
       fstatat(w->parent,w->name,&st,AT_SYMLINK_NOFOLLOW)||
       !rxc_same_directory(&st,&w->directory)||st.st_uid!=0||(st.st_mode&07777)!=0700) return -1;
    if(!w->tracked) return 0;
    /* The held creation fd, never a later opened pathname, confers ownership. */
    if(fstat(w->held,&st)||!ctl_same_stat(&st,&w->file)||st.st_gid!=w->file.st_gid||
       fstatat(w->dir,w->leaf,&st,AT_SYMLINK_NOFOLLOW)||
       !ctl_same_stat(&st,&w->file)||st.st_gid!=w->file.st_gid) return -1;
    char block[512];int rc=0;
    for(size_t i=0;i<w->length;) {
        size_t n=w->length-i;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(w->held,block,n,(off_t)i)||memcmp(block,w->bytes+i,n)) {rc=-1;break;}
        i+=n;
    }
    rec_owner_wipe(block,sizeof(block));return rc;
}
static int rxc_guard(struct rxc_work *w) {
    if(w!=rxc_active||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=w->view.running!=w->running||w->view.dir!=w->dir||
        rxr_current(w->running)||memcmp(w->source,&w->schema,sizeof(w->schema))||rxc_inode(w);
    w->checking=0;
    if(bad) {w->failed=1;w->receipt.current_failed=1;errno=ECANCELED;}
    return bad?-1:0;
}
static int rxc_refresh(struct rxc_work *w,uid_t uid) {
    struct stat st;
    if(fstat(w->held,&st)||!S_ISREG(st.st_mode)||st.st_uid!=uid||st.st_gid!=uid||
       st.st_nlink!=1||(st.st_mode&07777)!=0600||st.st_size!=(off_t)w->length||
       (w->tracked&&(st.st_ino!=w->file.st_ino||st.st_dev!=w->file.st_dev))) return -1;
    w->file=st;return 0;
}
static int rxc_open(int dir,const char *name,int flags,...) {
    struct rxc_work *w=rxc_active;
    if(!w||dir!=w->dir||rxc_guard(w)) return -1;
    if(!strcmp(name,"dynamic.new")&&flags==(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC)&&!w->tracked) {
        /* Retain a read/write creation fd for exact-byte validation. Original
         * serializer receives this fd; it still only performs its own writes. */
        int fd=openat(dir,name,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        if(fd<0) return -1;
        w->held=fd;strcpy(w->leaf,name);
        if(rxc_refresh(w,0)) {w->failed=1;return -1;}
        w->tracked=1;return fd;
    }
    if(!strcmp(name,"dynamic.json")&&flags==(O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK)) {
        if(!w->tracked) {errno=ENOENT;return -1;}
        if(!w->renamed||w->reader>=0) return -1;
        w->reader=fcntl(w->held,F_DUPFD_CLOEXEC,3);return w->reader;
    }
    errno=EPERM;return -1;
}
static int rxc_unlink(int dir,const char *name,int flags) {
    struct rxc_work *w=rxc_active;struct stat st;
    if(!w||dir!=w->dir||flags||rxc_guard(w)||
       (strcmp(name,"dynamic.new")&&strcmp(name,"dynamic.json")&&strcmp(name,"dynamic.reset"))) return -1;
    /* All original unconditional unlinks are restricted to absent names in
     * our exclusive child. A foreign inode is never adopted or removed. */
    if(fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT) return 0;
    w->failed=1;w->receipt.current_failed=1;errno=EEXIST;return -1;
}
static ssize_t rxc_write(int fd,const void *bytes,size_t n) {
    struct rxc_work *w=rxc_active;
    if(!w||fd!=w->held||n>EXT_OPTIONS_CACHE_CAP-w->length||rxc_guard(w)) return -1;
    ssize_t result=write(fd,bytes,n);
    if(result>0) {
        memcpy(w->bytes+w->length,bytes,(size_t)result);w->length+=(size_t)result;
        w->bytes[w->length]=0;
        if(rxc_refresh(w,0)) {w->failed=1;return -1;}
    }
    return result;
}
static int rxc_close(int fd) {
    struct rxc_work *w=rxc_active;
    if(!w) return -1;
    if(fd==w->held) return 0; /* original creation fd remains held */
    if(fd!=w->reader) return -1;
    w->reader=-1;return close(fd);
}
static int rxc_rename(int from,const char *name,int to,const char *dest) {
    struct rxc_work *w=rxc_active;struct stat st;
    if(!w||from!=w->dir||to!=from||strcmp(name,"dynamic.new")||
       strcmp(dest,"dynamic.json")||w->renamed||rxc_guard(w)) return -1;
    if(!fstatat(to,dest,&st,AT_SYMLINK_NOFOLLOW)||errno!=ENOENT) return -1;
    int rc=renameat(from,name,to,dest);
    if(!rc) {w->renamed=1;strcpy(w->leaf,dest);if(rxc_refresh(w,0)) return -1;}
    return rc;
}
static int rxc_chown(int fd,uid_t uid,gid_t gid) {
    struct rxc_work *w=rxc_active;
    if(!w||fd!=w->reader||uid!=w->uid||gid!=uid||rxc_guard(w)) return -1;
    int rc=fchown(fd,uid,gid);
    if(!rc&&rxc_refresh(w,uid)) {w->failed=1;return -1;}
    return rc;
}
#include "extension-cache.generated.h"
static int rxc_current(const struct rec_extension_cache *view) {
    struct rxc_work *w=rxc_active;
    if(!w||view!=&w->view) return -1;
    if(view->fd!=w->held||view->bytes!=w->bytes||
       view->length!=w->length||view->current!=rxc_current) {
        w->failed=1;w->receipt.current_failed=1;return -1;
    }
    return rxc_guard(w);
}
static int rec_extension_cache_consume(const struct rec_extension_running *running,
        rec_extension_cache_observer observe,void *ctx,struct rec_extension_cache_receipt *receipt) {
    if(rxc_active||!observe||!receipt||rxr_current(running)||rxr_active->cache_attempted) return -1;
    struct rxc_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    rxr_active->cache_attempted=1;w->receipt.attempted=1;w->receipt.observer_result=-1;
    w->held=w->reader=w->dir=-1;w->view.dir=-1;
    w->parent=running->launch->state->input->dir;w->uid=running->job->uid;
    w->running=running;w->view.running=running;w->view.current=rxc_current;
    w->source=running->launch->state->input->request->schema;
    memcpy(&w->schema,w->source,sizeof(w->schema));
    int rc=-1;
    if(rxc_sequence==ULONG_MAX) goto done;
    rxc_sequence++;
    snprintf(w->name,sizeof(w->name),".webd-cache-%ld-%lu",(long)getpid(),rxc_sequence);
    if(mkdirat(w->parent,w->name,0700)) goto done;
    w->receipt.created=1;
    w->dir=openat(w->parent,w->name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);w->view.dir=w->dir;
    if(w->dir<0||fstat(w->dir,&w->directory)||!S_ISDIR(w->directory.st_mode)) goto done;
    rxc_active=w;
    if(rxc_guard(w)||rxc_original_handoff(&w->schema,w->dir,w->uid)||
       rxc_guard(w)) goto done;
    w->view.fd=w->held;w->view.bytes=w->bytes;w->view.length=w->length;
    w->receipt.prepared=1;
    if(rxc_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rxc_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    /* Cleanup authenticates local inode ownership even after upstream
     * revocation. A replaced/modified child is quarantined, never recursively
     * removed. There is no rollback of the admitted source cache. */
    if(w->receipt.created) {
        if(w->dir<0||rxc_inode(w)||
           (w->tracked&&unlinkat(w->dir,w->leaf,0))||
           unlinkat(w->parent,w->name,AT_REMOVEDIR)) {w->receipt.cleanup_failed=1;rc=-1;}
    }
    if(w->reader>=0&&close(w->reader)) {w->receipt.cleanup_failed=1;rc=-1;}
    if(w->held>=0&&close(w->held)) {w->receipt.cleanup_failed=1;rc=-1;}
    if(w->dir>=0&&close(w->dir)) {w->receipt.cleanup_failed=1;rc=-1;}
    rxc_active=NULL;*receipt=w->receipt;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
