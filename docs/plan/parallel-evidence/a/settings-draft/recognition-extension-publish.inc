/* A-05 HOST ONLY. Input UID/name transition inside the SAME cache swap.
 * Directory stays root 0700: no executor can consume this intermediate layout.
 * Ordinary rename, no retry, conditional inverse operations on held identity.
 * Synchronous borrowing only; serialize callers. */
#ifndef LX06_RECOGNITION_EXTENSION_PUBLISH_FIXTURE
#error "extension input publication is fixture-only"
#endif
struct rec_extension_publish {
    const struct rec_extension_swap *swap;
    int dir,fd;
    int (*current)(const struct rec_extension_publish *);
};
struct rec_extension_publish_receipt {
    int attempted,uid_changed,published,entered,observer_result,current_failed;
    int restored,restore_failed,uncertain;
};
typedef int (*rec_extension_publish_observer)(const struct rec_extension_publish *,void *);
struct rxp_work {
    struct rec_extension_publish view;
    struct rec_extension_publish_receipt receipt;
    struct rxi_work *input;
    const struct rec_extension_swap *swap;
    struct stat original,expected;
    uid_t uid;
    int dir,location,owned,checking,failed;
};
static struct rxp_work *rxp_active;
static int rxp_current(const struct rec_extension_publish *);
static int rxp_file(struct rxp_work *w,int changed,int owner) {
    struct stat expected=w->expected,actual,compare;
    if(fstat(w->input->held,&actual)) return -1;
    compare=actual;
    /* Only a just-attempted local syscall may change these fields. All
     * other stat fields AND complete bytes must still match the held fd. */
    if(changed) {
        compare.st_ctim=expected.st_ctim;
        if(owner) {compare.st_uid=expected.st_uid;compare.st_gid=expected.st_gid;}
    }
    if(!ctl_same_stat(&compare,&expected)||compare.st_gid!=expected.st_gid) return -1;
    if(owner&&(!((actual.st_uid==w->uid&&actual.st_gid==w->uid)||
        (actual.st_uid==w->original.st_uid&&actual.st_gid==w->original.st_gid)))) return -1;
    const char *name=w->location?"input.json":"input.new";
    if(rxt_file(w->dir,name,w->input->held,&actual,
            w->input->view.request->raw,w->input->view.request->length,0)) return -1;
    w->expected=actual;return 0;
}
static int rxp_local(struct rxp_work *w) {
    if(w!=rxp_active||w->input!=rxi_active||
       strcmp(w->input->name,w->location?"input.json":"input.new")||
       rxp_file(w,0,0)||rxt_absent(w->dir,w->location?"input.new":"input.json")) return -1;
    return 0;
}
static int rxp_input(struct rxi_work *input) {
    struct rxp_work *w=rxp_active;
    return !w||input!=w->input?-1:rxp_local(w);
}
static void rxp_fail(struct rxp_work *w) {
    w->failed=1;w->receipt.current_failed=1;
    w->input->failed=1;w->input->receipt.current_failed=1;
    rxt_fail(rxt_active);errno=ECANCELED;
}
static int rxp_current(const struct rec_extension_publish *view) {
    struct rxp_work *w=rxp_active;
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=view->swap!=w->swap||view->dir!=w->dir||w->input->view.dir!=w->dir||
        view->fd!=w->input->held||view->current!=rxp_current||
        !w->location||!w->owned||w->expected.st_uid!=w->uid||
        w->expected.st_gid!=w->uid||rxt_current(w->swap)||rxp_local(w);
    w->checking=0;
    if(bad) rxp_fail(w);
    return bad?-1:0;
}
static int rxp_chown(struct rxp_work *w,int forward) {
    if(rxp_local(w)) return -1;
    uid_t uid=forward?w->uid:w->original.st_uid;
    gid_t gid=forward?w->uid:w->original.st_gid;
    int result=fchown(w->input->held,uid,gid);
    if(!rxp_file(w,1,1)) {
        w->owned=w->expected.st_uid!=w->original.st_uid||
            w->expected.st_gid!=w->original.st_gid;
        /* Root jobs still require a confirmed successful handoff operation. */
        if(forward&&!result) w->owned=1;
        if(w->expected.st_uid!=uid||w->expected.st_gid!=gid) result=-1;
    } else {w->receipt.restore_failed=1;result=-1;}
    if(result) w->receipt.uncertain=1;
    return result;
}
static int rxp_move(struct rxp_work *w,int forward) {
    const char *from=forward?"input.new":"input.json";
    const char *to=forward?"input.json":"input.new";
    if(rxp_local(w)||rxt_absent(w->dir,to)) return -1;
    int result=renameat(w->dir,from,w->dir,to);
    /* Resolve only our held inode's landing, including a lost reply. Never
     * retry or claim a path merely because it appeared after the call. */
    w->location=forward;
    if(!rxp_file(w,1,0)&&!rxt_absent(w->dir,from)) {
        strcpy(w->input->name,to);
    } else {
        w->location=!forward;
        if(rxp_file(w,0,0)||rxt_absent(w->dir,to)) w->receipt.restore_failed=1;
        if(!result) result=-1;
    }
    if(result) w->receipt.uncertain=1;
    return result;
}
static int rec_extension_publish_consume(const struct rec_extension_swap *swap,
        rec_extension_publish_observer observe,void *ctx,struct rec_extension_publish_receipt *receipt) {
    if(rxp_active||!observe||!receipt||rxt_current(swap)||rxt_active->publish_attempted||
       !rxi_active||rxi_active->transition_current||strcmp(rxi_active->name,"input.new")||
       swap->cache->running->launch->state->input!=&rxi_active->view) return -1;
    struct rxp_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    rxt_active->publish_attempted=1;w->receipt.attempted=1;w->receipt.observer_result=-1;
    w->input=rxi_active;w->swap=swap;w->original=w->expected=w->input->stat;
    w->uid=swap->cache->running->job->uid;w->dir=swap->dir;
    w->view=(struct rec_extension_publish){swap,w->dir,w->input->held,rxp_current};
    int rc=-1;rxp_active=w;
    if(rxp_local(w)||w->expected.st_size!=(off_t)w->input->view.request->length) goto done;
    w->input->transition_current=rxp_input;
    if(rxp_chown(w,1)) goto done;
    w->receipt.uid_changed=1;
    if(rxt_current(swap)||rxp_local(w)||rxp_move(w,1)) goto done;
    w->receipt.published=1;
    if(rxp_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rxp_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(rc) rxp_fail(w);
    /* Cleanup does not extend authority. Authenticate the held directory via
     * the original root chain even when source/status/budget has revoked. */
    if(ctl_store_root_current(w->input->root,w->dir)||rxp_local(w)) w->receipt.restore_failed=1;
    if(!w->receipt.restore_failed&&w->location&&rxp_move(w,0)) rc=-1;
    if(!w->receipt.restore_failed&&!w->location&&w->owned&&rxp_chown(w,0)) rc=-1;
    if(!w->receipt.restore_failed&&!w->location&&!w->owned&&!rxp_local(w)) {
        w->input->stat=w->expected;w->receipt.restored=1;
    } else w->receipt.restore_failed=1;
    w->input->transition_current=NULL;
    if(w->receipt.restore_failed||w->receipt.uncertain) {rxp_fail(w);rc=-1;}
    rxp_active=NULL;*receipt=w->receipt;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
