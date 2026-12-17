/* A-05 HOST ONLY. Reversible state access within the SAME directory borrow.
 * Retain the original formatter/creation fd, bytes and reserved-name owner.
 * No state writer, executor, fresh pathname adoption or persistent receipt. */
#ifndef LX06_RECOGNITION_EXTENSION_STATE_ACCESS_FIXTURE
#error "state access is fixture-only"
#endif
struct rec_extension_state_access {
    const struct rec_extension_directory *directory;
    int dir,fd;
    int (*current)(const struct rec_extension_state_access *);
};
struct rec_extension_state_access_receipt {
    int attempted,granted,entered,observer_result,current_failed,restored,restore_failed,uncertain;
};
typedef int (*rec_extension_state_access_observer)(const struct rec_extension_state_access *,void *);
struct rxsa_work {
    struct rec_extension_state_access view;
    struct rec_extension_state_access_receipt receipt;
    const struct rec_extension_directory *directory;
    struct rxd_work *parent;
    struct rxs_work *state;
    struct stat original,expected;
    uid_t uid;
    int dir,held,owned,checking,failed;
};
static struct rxsa_work *rxsa_active;
static int rxsa_current(const struct rec_extension_state_access *);
static int rxsa_file(struct rxsa_work *w,int changed) {
    struct stat actual,compare;
    if(fstat(w->held,&actual)) return -1;
    compare=actual;
    if(changed) {
        compare.st_ctim=w->expected.st_ctim;
        compare.st_uid=w->expected.st_uid;compare.st_gid=w->expected.st_gid;
    }
    if(!ctl_same_stat(&compare,&w->expected)||compare.st_gid!=w->expected.st_gid||
       !S_ISREG(actual.st_mode)||actual.st_nlink!=1||(actual.st_mode&07777)!=0600||
       !((actual.st_uid==w->uid&&actual.st_gid==w->uid)||
         (actual.st_uid==w->original.st_uid&&actual.st_gid==w->original.st_gid))) return -1;
    /* rxt_file checks both held and named identity, every byte, and both ends.
     * Only our just-attempted fchown may advance owner/ctime expectations. */
    if(rxt_file(w->dir,"state.json",w->held,&actual,w->state->bytes,w->state->length,0)) return -1;
    w->expected=actual;return 0;
}
static int rxsa_local(struct rxsa_work *w) {
    return w!=rxsa_active||w->parent!=rxd_active||w->state!=rxs_active||
        w->state->held!=w->held||w->state->input!=rxi_active||
        w->state->removed||!w->state->tracked||strcmp(w->state->name,"state.json")||
        rxd_local(w->parent)||rxsa_file(w,0)||rxt_absent(w->dir,"state.new")?-1:0;
}
static int rxsa_state(struct rxs_work *state) {
    struct rxsa_work *w=rxsa_active;
    return !w||state!=w->state?-1:rxsa_local(w);
}
static void rxsa_fail(struct rxsa_work *w) {
    w->failed=1;w->receipt.current_failed=1;rxd_fail(w->parent);errno=ECANCELED;
}
static int rxsa_current(const struct rec_extension_state_access *view) {
    struct rxsa_work *w=rxsa_active;
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=view->directory!=w->directory||view->dir!=w->dir||view->fd!=w->held||
        view->current!=rxsa_current||w->state->transition_current!=rxsa_state||
        !w->owned||w->expected.st_uid!=w->uid||w->expected.st_gid!=w->uid||
        rxsa_local(w)||rxd_current(w->directory);
    w->checking=0;if(bad) rxsa_fail(w);return bad?-1:0;
}
static int rxsa_chown(struct rxsa_work *w,int forward) {
    if(rxsa_local(w)) return -1;
    uid_t uid=forward?w->uid:w->original.st_uid;
    gid_t gid=forward?w->uid:w->original.st_gid;
    int result=fchown(w->held,uid,gid);
    if(!rxsa_file(w,1)) {
        w->owned=w->expected.st_uid!=w->original.st_uid||w->expected.st_gid!=w->original.st_gid;
        if(forward&&!result) w->owned=1;
        if(w->expected.st_uid!=uid||w->expected.st_gid!=gid) result=-1;
    } else {w->receipt.restore_failed=1;result=-1;}
    if(result) w->receipt.uncertain=1;
    return result;
}
static int rec_extension_state_access_consume(const struct rec_extension_directory *directory,
        rec_extension_state_access_observer observe,void *ctx,struct rec_extension_state_access_receipt *receipt) {
    if(rxsa_active||!observe||!receipt||rxd_current(directory)||
       rxd_active->state_access_attempted||!rxs_active||rxs_active->transition_current||
       &rxs_active->view!=directory->publish->swap->cache->running->launch->state) return -1;
    struct rxsa_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    rxd_active->state_access_attempted=1;w->receipt.attempted=1;w->receipt.observer_result=-1;
    w->directory=directory;w->parent=rxd_active;w->state=rxs_active;
    w->dir=w->parent->dir;w->uid=w->parent->uid;w->held=w->state->held;
    w->original=w->expected=w->state->stat;
    w->view=(struct rec_extension_state_access){directory,w->dir,w->held,rxsa_current};
    int rc=-1;rxsa_active=w;
    if(rxsa_local(w)||w->original.st_uid!=0||w->original.st_size!=(off_t)w->state->length) goto done;
    w->state->transition_current=rxsa_state;
    if(rxsa_chown(w,1)) goto done;
    w->receipt.granted=1;
    if(rxsa_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rxsa_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(rc) rxsa_fail(w);
    /* Revoked business authority permits only inverse cleanup of the original
     * unchanged inode under both pinned directory chains. No forward retry. */
    if(rxsa_local(w)) w->receipt.restore_failed=1;
    if(!w->receipt.restore_failed&&w->owned&&rxsa_chown(w,0)) rc=-1;
    if(!w->receipt.restore_failed&&!w->owned&&!rxsa_local(w)) {
        w->state->stat=w->expected;w->receipt.restored=1;
    } else w->receipt.restore_failed=1;
    w->state->transition_current=NULL;
    if(w->receipt.restore_failed||w->receipt.uncertain) {rxsa_fail(w);rc=-1;}
    rxsa_active=NULL;*receipt=w->receipt;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
