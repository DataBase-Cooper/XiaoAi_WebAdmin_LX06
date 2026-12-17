/* A-05 HOST ONLY. Request-long wake sources in the ORIGINAL uninstall.
 * Borrow the original wake flock only while the settings scope is held.
 * Keep anchored readers across external callbacks, never a held wake lock.
 * No parser, writer, runtime permission, recovery or product route. */
#ifndef LX06_EXTENSION_UNINSTALL_WAKE_FIXTURE
#error "uninstall wake sources are fixture-only"
#endif
struct rku_work {
    struct wake_mutation_scope *anchor;
    struct wc_blob conf,official,binding;
};
static void rku_release(struct rkn_work *w) {
    if(!w||!w->wake) return;
    struct rku_work *u=w->wake;
    wc_blob_release(&u->conf);wc_blob_release(&u->official);wc_blob_release(&u->binding);
    wake_mutation_release(u->anchor);
    rki_wipe(u,sizeof(*u));free(u);w->wake=NULL;
}
static int rku_roots_current(struct rkn_work *w) {
    struct rku_work *u=w?w->wake:NULL;
    struct wake_mutation_scope *a=u?u->anchor:NULL;
    struct stat named;
    return !a||a->lock!=-1||w->failed||!w->scope||ctl_writer_current(w->scope)||
        ctl_store_root_current(a->wake_root,a->wake)||
        ctl_store_root_current(a->lock_root,a->locks)||
        fstatat(a->locks,"lx06-ww-mutate.lock",&named,AT_SYMLINK_NOFOLLOW)||
        !ctl_same_stat(&a->lock_stat,&named)?-1:0;
}
static int rku_current(struct rkn_work *w) {
    if(rku_roots_current(w)) return -1;
    struct rku_work *u=w->wake;
    return wc_blob_current(u->anchor->wake,"wakeword.conf",&u->conf)||
        wc_blob_current(u->anchor->wake,"official_xiaoai",&u->official)||
        wc_blob_current(u->anchor->wake,"official_bind",&u->binding)?-1:0;
}
static int rku_begin(struct rkn_work *w) {
    if(w->wake) return rku_current(w); /* Never adopt the next phase's view. */
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    if(!b||!w->scope||ctl_writer_current(w->scope)) return -1;
    struct rku_work *u=calloc(1,sizeof(*u));if(!u) return -1;
    w->wake=u;
    /* Same reader/parser and same settings -> wake lock order as the original
     * per-step review. Transfer its exact blobs and anchored directory chain. */
    struct wake_review_source *s=wake_review_acquire(w->scope,b->wake_path,b->locks);
    if(!s) return -1;
    u->anchor=s->mutation;s->mutation=NULL;
    u->conf=s->conf;memset(&s->conf,0,sizeof(s->conf));
    u->official=s->official;memset(&s->official,0,sizeof(s->official));
    u->binding=s->binding;memset(&s->binding,0,sizeof(s->binding));
    int fd=u->anchor->lock;u->anchor->lock=-1;
    int rc=close(fd); /* Release BEFORE any external stop/cleanup callback. */
    if(wake_review_release(s)||rc) return -1;
    return rku_current(w);
}
/* ONLY the successful original clear's held, exclusively created, empty
 * inode may advance binding. No capture from a newly resolved pathname.
 * Original rename success/directory fsync/partial receipts remain facts. */
static void rku_binding_renamed(int fd) {
    struct rkn_work *w=rkn_active;
    struct rec_uninstall_step *s=rec_uninstall_active;
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    struct stat held,named,dir,original;
    if(!w||!w->wake||!s||!s->wake||s->wake->failed||!b||!b->committing||
       !b->receipt.renamed||fd<0||fd!=b->temp_fd||!w->call->finalizing||
       rku_roots_current(w)||
       fstat(w->wake->anchor->wake,&dir)||fstat(s->wake->mutation->wake,&original)||
       dir.st_dev!=original.st_dev||dir.st_ino!=original.st_ino||
       wc_blob_current(w->wake->anchor->wake,"wakeword.conf",&w->wake->conf)||
       wc_blob_current(w->wake->anchor->wake,"official_xiaoai",&w->wake->official)||
       fstat(fd,&held)||!S_ISREG(held.st_mode)||held.st_nlink!=1||held.st_size||
       held.st_dev!=b->temporary.st_dev||held.st_ino!=b->temporary.st_ino||
       held.st_mode!=b->temporary.st_mode||held.st_uid!=b->temporary.st_uid||
       held.st_gid!=b->temporary.st_gid||
       fstatat(w->wake->anchor->wake,"official_bind",&named,AT_SYMLINK_NOFOLLOW)||
       !ctl_same_stat(&held,&named)||fstat(fd,&named)||!ctl_same_stat(&held,&named)) {
        if(w) w->failed=1;
        if(s&&s->wake) s->wake->failed=1;
        return;
    }
    wc_blob_release(&w->wake->binding);
    w->wake->binding=(struct wc_blob){.stat=held,.size=0,.bytes=NULL,.present=1};
}
