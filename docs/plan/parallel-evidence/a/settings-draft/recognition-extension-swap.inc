/* A-05 HOST ONLY. Reversible cache inode transition under the SAME owner.
 * Ordinary renameat only. Both locks and the root 0700 workspace stay held.
 * No input publication, directory chown, executor, STOP, or durable receipt.
 * Missing/seed: park an admitted stale inode if present; never manufacture a
 * fetched catalogue from seeds. Serialize callers. */
#ifndef LX06_RECOGNITION_EXTENSION_SWAP_FIXTURE
#error "extension cache transition is fixture-only"
#endif
struct rec_extension_swap {
    const struct rec_extension_cache *cache;
    int dir,fd;
    int (*current)(const struct rec_extension_swap *);
};
struct rec_extension_swap_receipt {
    int attempted,old_parked,new_installed,entered,observer_result,current_failed;
    int restored,restore_failed,uncertain;
};
typedef int (*rec_extension_swap_observer)(const struct rec_extension_swap *,void *);
struct rxt_work {
    struct rec_extension_swap view;
    struct rec_extension_swap_receipt receipt;
    struct rxc_work *cache;
    struct rec_helper_catalog *catalog;
    struct wc_blob old;
    struct stat old_stat;
    int oldfd,old_present,new_present,old_location,new_location,checking,failed;
};
static struct rxt_work *rxt_active;
static int rxt_current(const struct rec_extension_swap *);
static int rxt_absent(int dir,const char *name) {
    struct stat st;return fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT?0:-1;
}
/* A completed owned rename may change ctime, ONLY. No path confers ownership.
 * Read from the previously held fd and compare every byte at both ends. */
static int rxt_file(int dir,const char *name,int fd,struct stat *expected,
        const char *bytes,size_t length,int renamed) {
    struct stat before,after,named,compare;
    if(fstat(fd,&before)) return -1;
    compare=before;if(renamed) compare.st_ctim=expected->st_ctim;
    if(!ctl_same_stat(&compare,expected)||before.st_gid!=expected->st_gid||
       !S_ISREG(before.st_mode)||before.st_nlink!=1||before.st_size!=(off_t)length||
       fstatat(dir,name,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&before,&named)||
       before.st_gid!=named.st_gid) return -1;
    char block[512];int rc=0;
    for(size_t i=0;i<length;) {
        size_t n=length-i;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(fd,block,n,(off_t)i)||memcmp(block,bytes+i,n)) {rc=-1;break;}
        i+=n;
    }
    rec_owner_wipe(block,sizeof(block));
    if(rc||fstat(fd,&after)||!ctl_same_stat(&before,&after)||before.st_gid!=after.st_gid||
       fstatat(dir,name,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&after,&named)||
       after.st_gid!=named.st_gid) return -1;
    if(renamed) *expected=after;
    return 0;
}
static int rxt_local(struct rxt_work *w) {
    struct rxc_work *c=w->cache;struct stat st;
    if(w!=rxt_active||c!=rxc_active||
       fstat(c->dir,&st)||!rxc_same_directory(&st,&c->directory)||
       st.st_uid!=0||(st.st_mode&07777)!=0700||st.st_gid!=c->directory.st_gid||
       fstatat(c->parent,c->name,&st,AT_SYMLINK_NOFOLLOW)||
       !rxc_same_directory(&st,&c->directory)||st.st_uid!=0||
       (st.st_mode&07777)!=0700||st.st_gid!=c->directory.st_gid) return -1;
    int olddir=w->old_location?c->dir:c->parent;
    const char *oldname=w->old_location?"previous.json":"dynamic.json";
    int newdir=w->new_location?c->parent:c->dir;
    if(w->old_present&&rxt_file(olddir,oldname,w->oldfd,&w->old_stat,
            (const char *)w->old.bytes,w->old.size,0)) return -1;
    if(w->new_present&&rxt_file(newdir,"dynamic.json",c->held,&c->file,c->bytes,c->length,0)) return -1;
    if(!w->new_location&&(!w->old_present||w->old_location)&&rxt_absent(c->parent,"dynamic.json")) return -1;
    if((!w->new_present||w->new_location)&&rxt_absent(c->dir,"dynamic.json")) return -1;
    if((!w->old_present||!w->old_location)&&rxt_absent(c->dir,"previous.json")) return -1;
    /* Absence is a pinned state, not permission to adopt a later file. */
    if(!w->new_present&&(c->held!=-1||c->tracked||c->length||c->reader!=-1||
            c->schema.options_json[0]||c->schema.current_json[0])) return -1;
    return 0;
}
static int rxt_catalog(struct rec_helper_catalog *catalog,void *ctx) {
    struct rxt_work *w=ctx;
    return w!=rxt_active||catalog!=w->catalog||rxt_local(w)?-1:0;
}
static int rxt_cache(struct rxc_work *cache) {
    struct rxt_work *w=rxt_active;
    return !w||cache!=w->cache?-1:rxt_local(w);
}
static void rxt_fail(struct rxt_work *w) {
    w->failed=1;w->receipt.current_failed=1;
    w->cache->failed=1;w->cache->receipt.current_failed=1;
    w->catalog->failed=1;errno=ECANCELED;
}
static int rxt_current(const struct rec_extension_swap *view) {
    struct rxt_work *w=rxt_active;
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=view->cache!=&w->cache->view||view->dir!=w->cache->parent||
        view->fd!=w->cache->held||view->current!=rxt_current||
        w->old_location!=w->old_present||w->new_location!=w->new_present||
        rxc_current(&w->cache->view)||rxt_local(w);
    w->checking=0;
    if(bad) rxt_fail(w);
    return bad?-1:0;
}
/* One attempt, no overwrite and no callback inside the observation gap.
 * A negative return is uncertain even if the owned destination proves that
 * the rename completed. Reconcile ONLY for conditional cleanup, never retry. */
static int rxt_move(struct rxt_work *w,int old,int forward) {
    struct rxc_work *c=w->cache;
    int from=old?(forward?c->parent:c->dir):(forward?c->dir:c->parent);
    int to=old?(forward?c->dir:c->parent):(forward?c->parent:c->dir);
    const char *src=old&&!forward?"previous.json":"dynamic.json";
    const char *dst=old&&forward?"previous.json":"dynamic.json";
    struct stat *st=old?&w->old_stat:&c->file;
    int fd=old?w->oldfd:c->held;
    const char *bytes=old?(const char *)w->old.bytes:c->bytes;
    size_t length=old?w->old.size:c->length;
    if(rxt_file(from,src,fd,st,bytes,length,0)||rxt_absent(to,dst)) return -1;
    int result=renameat(from,src,to,dst);
    if(!rxt_file(to,dst,fd,st,bytes,length,1)&&!rxt_absent(from,src)) {
        if(old) w->old_location=forward;else w->new_location=forward;
    } else {
        /* If unchanged, cleanup can still act on the held source. Any other
         * layout is quarantined; do not infer an identity from its name. */
        if(rxt_file(from,src,fd,st,bytes,length,0)||rxt_absent(to,dst)) w->receipt.restore_failed=1;
        if(!result) result=-1;
    }
    if(result) w->receipt.uncertain=1;
    return result;
}
static int rec_extension_swap_consume(const struct rec_extension_cache *cache,
        rec_extension_swap_observer observe,void *ctx,struct rec_extension_swap_receipt *receipt) {
    if(rxt_active||!observe||!receipt||rxc_current(cache)||rxc_active->swap_attempted||
       rxc_active->published_current||!rec_extension_handoff_active) return -1;
    struct rec_helper_catalog *catalog=&rec_extension_handoff_active->cache;
    struct rxc_work *c=rxc_active;
    if(!catalog->loaded||catalog->failed||
       catalog->transition_current||rec_helper_catalog_current(catalog)) return -1;
    struct rxt_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    c->swap_attempted=1;w->receipt.attempted=1;w->receipt.observer_result=-1;
    w->cache=c;w->catalog=catalog;w->old=catalog->snapshot;w->old_stat=w->old.stat;
    w->old_present=!!w->old.present;w->new_present=c->held>=0;
    w->oldfd=w->old_present?app_open_file(catalog->dir,"dynamic.json",O_RDONLY):-1;
    w->view=(struct rec_extension_swap){cache,c->parent,c->held,rxt_current};
    int rc=-1;struct stat a,b;
    rxt_active=w;
    if((w->old_present&&w->oldfd<0)||fstat(catalog->dir,&a)||fstat(c->parent,&b)||
       !ctl_store_identity(&a,&b)||rxt_local(w)||rxc_current(cache)) goto done;
    /* The only new current hook accepts our two HELD inodes, not fresh path
     * captures. The original source/root/reset/locks/status checks still run. */
    catalog->transition_current=rxt_catalog;catalog->transition_ctx=w;
    c->published_current=rxt_cache;
    if(w->old_present) {
        if(rxt_move(w,1,1)) goto done;
        w->receipt.old_parked=1;
    }
    if(rxt_local(w)||rxc_current(cache)) goto done;
    if(w->new_present) {
        if(rxt_move(w,0,1)) goto done;
        w->receipt.new_installed=1;
    }
    if(rxt_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rxt_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    /* Revoke before cleanup on ANY failure. Cleanup uses local ownership and
     * root identities, independently of upstream authority/elapsed budget. */
    if(rc) rxt_fail(w);
    if(ctl_store_root_current(catalog->root,c->parent)||rxt_local(w)) w->receipt.restore_failed=1;
    if(!w->receipt.restore_failed&&w->new_location&&rxt_move(w,0,0)) rc=-1;
    if(!w->receipt.restore_failed&&!w->new_location&&w->old_location&&rxt_move(w,1,0)) rc=-1;
    if(!w->receipt.restore_failed&&!w->new_location&&!w->old_location&&!rxt_local(w)) {
        /* Rebase ONLY ctime of the SAME original held inode after our inverse
         * rename. Original bytes, UID, GID, mode, mtime and nlink are unchanged. */
        if(w->old_present) catalog->snapshot.stat=w->old_stat;
        w->receipt.restored=1;
    } else w->receipt.restore_failed=1;
    c->published_current=NULL;catalog->transition_current=NULL;catalog->transition_ctx=NULL;
    if(w->receipt.restore_failed||w->receipt.uncertain) {rxt_fail(w);rc=-1;}
    if(w->oldfd>=0&&close(w->oldfd)) {w->receipt.restore_failed=1;rc=-1;rxt_fail(w);}
    rxt_active=NULL;*receipt=w->receipt;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
