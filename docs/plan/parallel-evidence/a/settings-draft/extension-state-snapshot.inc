/* HOST ONLY. One bounded read-only output borrow under the ORIGINAL owner.
 * A pathname observation never acquires ownership, exit or retirement rights.
 * Serialize callers. No recovery, retry, writer, STOP or persistent receipt. */
#ifndef LX06_EXTENSION_STATE_SNAPSHOT_FIXTURE
#error "state snapshot is fixture-only"
#endif
struct rec_extension_state_snapshot {
    const struct rec_extension_running *running;
    const char *event;
    size_t length;
    int reported_running,exitcode,values_updated;
    int (*current)(const struct rec_extension_state_snapshot *);
};
struct rec_extension_state_snapshot_receipt {
    int attempted,opened,read,valid,entered,observer_result,current_failed,close_failed;
};
typedef int (*rec_extension_state_snapshot_observer)(const struct rec_extension_state_snapshot *,void *);
struct rkz_work {
    struct rec_extension_state_snapshot view;
    struct rec_extension_state_snapshot_receipt receipt;
    struct rxo_decoded decoded;
    struct rkp_owner *owner;
    struct rxr_work *running;
    struct stat file;
    char raw[EXT_EVENT_CAP+256],event[EXT_EVENT_CAP+1];
    size_t length;
    int fd,checking,failed;
};
static struct rkz_work *rkz_active;
static int rkz_current(const struct rec_extension_state_snapshot *);
static int rkz_file_shape(struct rkz_work *w,const struct stat *st) {
    return !S_ISREG(st->st_mode)||st->st_nlink!=1||
        (st->st_mode&07777)!=0600||st->st_uid!=w->owner->job.uid||
        st->st_gid!=w->owner->job.uid||st->st_size<=0||
        (uintmax_t)st->st_size>=sizeof(w->raw)-1||
        rkp_same_inode(st,&w->owner->state_stat)?-1:0;
}
static int rkz_same(const struct stat *a,const struct stat *b) {
    return ctl_same_stat(a,b)&&a->st_gid==b->st_gid;
}
static int rkz_named(struct rkz_work *w) {
    struct stat held,named;
    return fstat(w->fd,&held)||!rkz_same(&held,&w->file)||
        fstatat(w->owner->dir,"state.json",&named,AT_SYMLINK_NOFOLLOW)||
        !rkz_same(&named,&w->file)||rxt_absent(w->owner->dir,"state.new")?-1:0;
}
static int rkz_bytes(struct rkz_work *w) {
    char block[512];int rc=-1;
    if(rkz_named(w)) goto done;
    for(size_t offset=0;offset<w->length;) {
        size_t n=w->length-offset;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(w->fd,block,n,(off_t)offset)||memcmp(block,w->raw+offset,n)) goto done;
        offset+=n;
    }
    if(rkz_named(w)) goto done;
    rc=0;
done:
    rec_owner_wipe(block,sizeof(block));return rc;
}
static int rkz_source(struct rkz_work *w) {
    struct rkp_owner *p=w->owner;
    return p!=rkp_pending||w->running!=rxr_active||!w->running->borrowing||
        w->running->checking||!p->snapshot_attempted||
        !p->consume_granted||p->consume_busy||p->consume_failed||
        !p->output_granted||p->output_busy||p->output_failed||
        !p->directory_durable||p->directory_busy||p->directory_failed||p->directory_uncertain||
        !p->state_durable||p->state_busy||p->state_failed||p->state_uncertain||
        !p->publish_durable||p->publish_busy||p->publish_failed||p->publish_uncertain||
        rkw_local(p)||rxr_current(&w->running->view)||rkw_local(p)?-1:0;
}
static void rkz_fail(struct rkz_work *w) {
    w->failed=1;w->receipt.current_failed=1;rxr_close(w->running);errno=ECANCELED;
}
static int rkz_view(struct rkz_work *w) {
    return w->view.running!=&w->running->view||w->view.event!=w->event||
        w->view.length!=w->decoded.length||w->view.reported_running!=w->decoded.running||
        w->view.exitcode!=w->decoded.exitcode||w->view.values_updated!=w->decoded.values_updated||
        w->view.current!=rkz_current||memcmp(w->event,w->decoded.event,sizeof(w->event));
}
static int rkz_current(const struct rec_extension_state_snapshot *view) {
    struct rkz_work *w=rkz_active;
    /* Never follow an unauthenticated or expired caller pointer. */
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=rkz_view(w)||rkz_source(w)||rkz_bytes(w)||rkz_view(w);
    w->checking=0;if(bad) rkz_fail(w);return bad?-1:0;
}
static int rec_extension_state_snapshot_consume(const struct rec_extension_running *running,
        rec_extension_state_snapshot_observer observe,void *ctx,
        struct rec_extension_state_snapshot_receipt *receipt) {
    struct rkp_owner *p=rkp_pending;struct rxr_work *r=rxr_active;
    if(rkz_active||!r||running!=&r->view||!r->borrowing||r->checking||
       !p||p->snapshot_attempted||!observe||!receipt||!p->consume_granted||
       p->consume_failed||p->consume_busy||p->output_busy||p->directory_busy||
       p->state_busy||p->publish_busy) return -1;
    struct rkz_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->fd=-1;w->owner=p;w->running=r;w->receipt.observer_result=-1;
    w->receipt.attempted=1;p->snapshot_attempted=1;rkz_active=w;w->checking=1;
    int rc=-1;struct stat before,original;
    if(rkz_source(w)||fstat(p->state,&original)||original.st_nlink!=0||
       fstatat(p->dir,"state.json",&before,AT_SYMLINK_NOFOLLOW)||
       rkz_file_shape(w,&before)||rxt_absent(p->dir,"state.new")) goto done;
    /* This FD is a temporary reader only. It never replaces a creator FD or
     * any pending-owner identity. NONBLOCK bounds a regular->FIFO race. */
    w->fd=openat(p->dir,"state.json",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(w->fd<0) goto done;
    w->receipt.opened=1;
    if(fstat(w->fd,&w->file)||!rkz_same(&before,&w->file)||
       rkz_file_shape(w,&w->file)||rkz_named(w)) goto done;
    w->length=(size_t)w->file.st_size;
    if(ctl_pread_exact(w->fd,w->raw,w->length,0)||rkz_bytes(w)) goto done;
    w->receipt.read=1;
    /* Reuse the pinned h_extension_state extraction/public-event validator.
     * The decoder's terminal fields are reported data, never job evidence. */
    /* This path is inside the original handoff, not the separate reversible
     * cache rehearsal. Use its still-live retained schema, never rxt_active. */
    if(!rec_extension_handoff_active||!rxi_active||
       rxi_active->view.request->schema!=&rec_extension_handoff_active->retained||
       rxo_decode(w->raw,(ssize_t)w->length,&rec_extension_handoff_active->retained,&w->decoded)||
       rkz_bytes(w)) goto done;
    w->receipt.valid=1;memcpy(w->event,w->decoded.event,sizeof(w->event));
    w->view=(struct rec_extension_state_snapshot){running,w->event,w->decoded.length,
        w->decoded.running,w->decoded.exitcode,w->decoded.values_updated,rkz_current};
    w->checking=0;
    if(rkz_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rkz_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(w->fd>=0&&close(w->fd)) {w->receipt.close_failed=1;rc=-1;}
    if(rc) rkz_fail(w);
    *receipt=w->receipt;rkz_active=NULL;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
