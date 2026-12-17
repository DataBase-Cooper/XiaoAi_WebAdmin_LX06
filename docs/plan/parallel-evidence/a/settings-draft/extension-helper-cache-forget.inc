/* HOST ONLY / PROVISIONAL(P-20261113-2110-A/2205-A).
 * Original TMP cache invalidation; no recovery, retirement or exec grant. */
#ifndef LX06_EXTENSION_HELPER_CACHE_FORGET_FIXTURE
#error "helper cache forget integration is fixture-only"
#endif
struct rhc_work {
    struct rhf_work owner;
    const struct rkm_view *view;
    int cache,missing,failed,changed,present[3];
    struct stat nodes[3];
};
static struct rhc_work *rhc_active;
static const char *const rhc_names[]={"dynamic.json","dynamic.new","dynamic.reset"};
/* Cache metadata only: no catalogue parser or second settings implementation.
 * Full script/root/dependency authority stays with the mandatory owner seam. */
static int rhc_same(const struct stat *a,const struct stat *b) {
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&
        a->st_mode==b->st_mode&&a->st_uid==b->st_uid&&a->st_gid==b->st_gid&&
        a->st_nlink==b->st_nlink&&a->st_mtim.tv_sec==b->st_mtim.tv_sec&&
        a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&a->st_ctim.tv_sec==b->st_ctim.tv_sec&&
        a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static int rhc_node(int dir,int i,struct stat *st) {
    if(fstatat(dir,rhc_names[i],st,AT_SYMLINK_NOFOLLOW)) return errno==ENOENT?0:-1;
    if(!S_ISREG(st->st_mode)||st->st_uid!=getuid()||st->st_nlink!=1||
       (st->st_mode&0777)!=0600||st->st_size<0||
       st->st_size>(i==2?0:EXT_OPTIONS_CACHE_CAP)) return -1;
    return 1;
}
static int rhc_cache_current(struct rhc_work *w) {
    int observed=ext_cache_environment(),err=errno,bad=0;
    if(w->missing) {
        if(observed>=0) close(observed);
        return observed<0&&err==ENOENT?0:-1;
    }
    struct stat held,named;
    if(observed<0) return -1;
    bad=fstat(w->cache,&held)||fstat(observed,&named)||held.st_dev!=named.st_dev||
        held.st_ino!=named.st_ino;
    close(observed);
    for(int i=0;!bad&&i<3;i++) {
        struct stat st;int present=rhc_node(w->cache,i,&st);
        bad=present<0||present!=w->present[i]||(present&&!rhc_same(&st,&w->nodes[i]));
    }
    return bad?-1:0;
}
static int rhc_guard(void *opaque) {
    struct rhc_work *w=opaque;
    if(w->failed||rhc_cache_current(w)||rhf_guard(&w->owner)||rhc_cache_current(w)) {
        w->failed=1;return -1;
    }
    return 0;
}
static int rhc_current(struct rhc_work *w) {
    if(!w||w!=rhc_active||!w->view||w->failed||w->view->current(w->view)) {
        if(w) w->failed=1;
        errno=ECANCELED;return -1;
    }
    return 0;
}
static int rhc_unlink(int dir,const char *name,int flags) {
    struct rhc_work *w=rhc_active;
    int i=!strcmp(name,"dynamic.json")?0:!strcmp(name,"dynamic.new")?1:-1;
    if(!w||dir!=w->cache||flags||i<0||rhc_current(w)) {errno=ECANCELED;return -1;}
    int rc=unlinkat(dir,name,0);
    if(!rc) {w->present[i]=0;memset(&w->nodes[i],0,sizeof(w->nodes[i]));w->changed=1;}
    return rc;
}
static int rhc_open(int dir,const char *name,int flags,mode_t mode) {
    struct rhc_work *w=rhc_active;
    if(!w||dir!=w->cache||strcmp(name,"dynamic.reset")||mode!=0600||
       flags!=(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC)||rhc_current(w)) {
        errno=ECANCELED;return -1;
    }
    int fd=openat(dir,name,flags,mode);
    if(fd>=0) {
        w->changed=1;w->present[2]=1;
        if(fstat(fd,&w->nodes[2])) w->failed=1;
    }
    return fd;
}
static int rhc_close(int fd) {return close(fd);}
#include "helper-cache-forget.generated.h"
static int rhc_commit(const struct rkm_view *view,void *opaque) {
    struct rhc_work *w=opaque;
    if(rhc_active||view->operation!=RKM_CACHE_FORGET||strcmp(view->script,w->owner.name)) return -1;
    w->view=view;rhc_active=w;
    int rc=rhc_current(w)?-1:w->missing?0:rhc_original(w->cache);
    if(!rc&&rhc_current(w)) rc=-1;
    rhc_active=NULL;w->view=NULL;
    /* A later failure cannot undo an earlier unlink/create. No retry/repair.
     * TMP has no durable receipt; 1 means incomplete, NEVER fsync ambiguity. */
    return rc?(w->changed?1:-1):0;
}
static int rhc_forget(const char *name,int cachedir,int cache_errno) {
    int dir=-1,lock=-1,rc=-1;char *record=NULL;
    if(!rhf_owner||!name||!settings_name(name)||(cachedir<0&&cache_errno!=ENOENT)) goto done;
    dir=settings_dir(0);if(dir<0) goto done;
    lock=openat(dir,".lock",O_WRONLY|O_CREAT|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600);
    if(lock<0||cfg_store_lock_valid(dir,lock)) goto done;
    record=calloc(1,CFG_BYTES+1);if(!record) goto done;
    int present=cfg_store_read(dir,name,record);if(present<0) goto done;
    struct rhc_work work={.owner={dir,lock,name,rhf_owner,rhf_owner_ctx},
                          .cache=cachedir,.missing=cachedir<0};
    if(cachedir>=0) for(int i=0;i<3;i++) {
        work.present[i]=rhc_node(cachedir,i,&work.nodes[i]);
        if(work.present[i]<0) goto done;
    }
    struct rkm_source source={dir,lock,present,name,record,rhc_guard,&work};
    struct rkm_receipt receipt={0};
    if(!rkm_run(&source,RKM_CACHE_FORGET,rhc_commit,&work,&receipt)&&receipt.entered)
        rc=receipt.result;
done:
    if(record) {rki_wipe(record,CFG_BYTES+1);free(record);}
    if(lock>=0) close(lock);
    if(dir>=0) close(dir);
    if(cachedir>=0) close(cachedir);
    return rc<0?2:rc?message("cache_mutation_incomplete",3):0;
}
