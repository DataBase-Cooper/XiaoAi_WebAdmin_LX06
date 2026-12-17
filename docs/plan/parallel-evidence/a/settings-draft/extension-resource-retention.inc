/* HOST ONLY: conservative responsibility after a possible START.
 * No publication, execution, recovery, retirement, STOP or runtime cleanup API.
 * Serialized callers. File descriptors derive ONLY from original creators. */
#ifndef LX06_EXTENSION_RESOURCE_RETENTION_FIXTURE
#error "extension resource retention is fixture-only"
#endif
extern int rkp_intent_snapshot(void *,size_t);
struct rkp_owner {
    int dir,input,state;
    struct stat directory,input_stat,state_stat;
    struct rkd_intent intent;
    struct lk_job_info job;
    char input_name[100],state_name[16];
    /* Compare only during unwind; never dereference after owner release. */
    struct rxi_work *input_owner;
    struct rxs_work *state_owner;
    int captured,input_deferred,state_deferred;
};
static struct rkp_owner *rkp_pending;
static int rkp_enabled,rkp_fault,rkp_duplicates,rkp_attempts;
static int rkp_same_inode(const struct stat *a,const struct stat *b) {
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino;
}
static void rkp_close_private(struct rkp_owner *p) {
    if(p->state>=0) close(p->state);
    if(p->input>=0) close(p->input);
    if(p->dir>=0) close(p->dir);
    rec_owner_wipe(p,sizeof(*p));free(p);
}
static int rkp_duplicate(int fd) {
    if(++rkp_duplicates==rkp_fault) {errno=EMFILE;return -1;}
    return fcntl(fd,F_DUPFD_CLOEXEC,3);
}
static int rkp_before_submit(void) {
    if(!rkp_enabled) return 0;
    if(rkp_pending||!rxr_active||!rxr_active->borrowing||rxr_active->checking||
       rxr_active->phase!=RXR_UNCERTAIN||!rxi_active||!rxs_active||!rxl_active||
       !rxi_active->tracked||rxi_active->removed||!rxs_active->tracked||rxs_active->removed||
       rxr_source(rxr_active)||rxi_inode(rxi_active)||rxs_inode(rxs_active)) return -1;
    struct rkp_owner *p=rkp_fault==4?NULL:calloc(1,sizeof(*p));
    if(!p) {errno=ENOMEM;return -1;}
    p->dir=p->input=p->state=-1;rkp_duplicates=0;
    if(rkp_intent_snapshot(&p->intent,sizeof(p->intent))||
       memcmp(&p->intent.start,&rxr_active->canonical_request,sizeof(p->intent.start))) goto fail;
    p->input_stat=rxi_active->stat;p->state_stat=rxs_active->stat;
    strcpy(p->input_name,rxi_active->name);strcpy(p->state_name,rxs_active->name);
    if(fstat(rxi_active->view.dir,&p->directory)||
       (p->dir=rkp_duplicate(rxi_active->view.dir))<0||
       (p->input=rkp_duplicate(rxi_active->held))<0||
       (p->state=rkp_duplicate(rxs_active->held))<0) goto fail;
    struct stat st;
    if(fstat(p->dir,&st)||!ctl_same_stat(&st,&p->directory)||
       fstat(p->input,&st)||!ctl_same_stat(&st,&p->input_stat)||
       fstat(p->state,&st)||!ctl_same_stat(&st,&p->state_stat)||
       rxi_inode(rxi_active)||rxs_inode(rxs_active)) goto fail;
    /* No external callback between the final checks and the START provider.
     * Mark possible execution BEFORE calling it. No allocation after submit. */
    p->input_owner=rxi_active;p->state_owner=rxs_active;
    rkp_pending=p;rkp_attempts++;return 0;
fail:
    {int error=errno;rkp_close_private(p);errno=error;}return -1;
}
static int rkp_after_capture(void) {
    if(!rkp_enabled) return 0;
    struct rkp_owner *p=rkp_pending;struct rxr_work *w=rxr_active;
    if(!p||!w||p->captured||memcmp(&p->intent.start,&w->canonical_request,sizeof(p->intent.start))) return -1;
    /* Invoked only immediately after the ORIGINAL rkc_capture succeeded. */
    p->job=w->canonical;p->captured=1;return 0;
}
static int rkp_defer_input(struct rxi_work *w) {
    struct rkp_owner *p=rkp_pending;
    if(!p||p->input_owner!=w) return 0;
    p->input_owner=NULL;p->input_deferred=1;return 1;
}
static int rkp_defer_state(struct rxs_work *w) {
    struct rkp_owner *p=rkp_pending;
    if(!p||p->state_owner!=w) return 0;
    p->state_owner=NULL;p->state_deferred=1;return 1;
}
/* Read-only diagnostic, NEVER a business/current/retirement gate. Directory
 * timestamps may change during unwind; file metadata is deliberately strict.
 * Drift does not release ownership and never adopts a replacement pathname. */
static int rkp_audit(void) {
    struct rkp_owner *p=rkp_pending;struct stat st;
    if(!p||fstat(p->dir,&st)||!rkp_same_inode(&st,&p->directory)||
       !S_ISDIR(st.st_mode)||st.st_uid!=p->directory.st_uid||
       (st.st_mode&07777)!=(p->directory.st_mode&07777)||
       fstat(p->input,&st)||!ctl_same_stat(&st,&p->input_stat)||
       fstatat(p->dir,p->input_name,&st,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,&p->input_stat)||
       fstat(p->state,&st)||!ctl_same_stat(&st,&p->state_stat)||
       fstatat(p->dir,p->state_name,&st,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,&p->state_stat)) return -1;
    return 0;
}
static int rkp_reserved_input(struct rxi_work *w,const char *name) {
    struct rkp_owner *p=rkp_pending;
    if(!p||p->input_owner!=w||p->state_owner||!p->state_deferred||
       strcmp(name,p->state_name)) return 0;
    /* State's original owner has unwound. The still-live original input
     * owner recognizes ONLY this responsibility's exact retained state. */
    return rkp_audit()?-1:1;
}
