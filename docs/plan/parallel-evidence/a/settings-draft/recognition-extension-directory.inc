/* A-05 HOST ONLY. Reversible directory UID grant inside the SAME input borrow.
 * No executor, chmod, new parser, persistent receipt or production hook.
 * Serialize callers. Directory ownership permits mutation; every observation
 * must still authenticate the original files and root chain. */
#ifndef LX06_RECOGNITION_EXTENSION_DIRECTORY_FIXTURE
#error "extension directory handoff is fixture-only"
#endif
struct rec_extension_directory {
    const struct rec_extension_publish *publish;
    int dir;
    int (*current)(const struct rec_extension_directory *);
};
struct rec_extension_directory_receipt {
    int attempted,granted,entered,observer_result,current_failed,restored,restore_failed,uncertain;
};
typedef int (*rec_extension_directory_observer)(const struct rec_extension_directory *,void *);
struct rxd_work {
    struct rec_extension_directory view;
    struct rec_extension_directory_receipt receipt;
    const struct rec_extension_publish *publish;
    struct ctl_store_root *input_root,*catalog_root;
    struct stat original,expected;
    uid_t uid;
    int dir,owned,checking,failed;
};
static struct rxd_work *rxd_active;
static int rxd_current(const struct rec_extension_directory *);
static int rxd_directory(struct rxd_work *w,int changed) {
    struct stat actual,compare;
    if(fstat(w->dir,&actual)) return -1;
    compare=actual;
    if(changed) {
        compare.st_ctim=w->expected.st_ctim;
        compare.st_uid=w->expected.st_uid;compare.st_gid=w->expected.st_gid;
    }
    if(!ctl_same_stat(&compare,&w->expected)||compare.st_gid!=w->expected.st_gid||
       compare.st_nlink!=w->expected.st_nlink||
       !S_ISDIR(actual.st_mode)||(actual.st_mode&07777)!=0700) return -1;
    if(changed&&!((actual.st_uid==w->uid&&actual.st_gid==w->uid)||
       (actual.st_uid==w->original.st_uid&&actual.st_gid==w->original.st_gid))) return -1;
    w->expected=actual;return 0;
}
/* Borrow the original chain checker with a PRIVATE leaf expectation. Never
 * rebase shared root snapshots, ancestors, names, or replacement identities. */
static int rxd_chain(const struct ctl_store_root *root,int dir,struct rxd_work *w) {
    if(!root||root->count>CTL_STORE_DEPTH||rxd_directory(w,0)||
       !ctl_store_identity(&root->stats[root->count],&w->original)) return -1;
    struct ctl_store_root *copy=malloc(sizeof(*copy));if(!copy) return -1;
    memcpy(copy,root,sizeof(*copy));copy->stats[copy->count]=w->expected;
    int rc=ctl_store_root_current(copy,dir);
    rec_owner_wipe(copy,sizeof(*copy));free(copy);return rc;
}
static int rxd_root(const struct ctl_store_root *root,int dir) {
    struct rxd_work *w=rxd_active;
    if(!w||(root!=w->input_root&&root!=w->catalog_root))
        return ctl_store_root_current(root,dir);
    return rxd_chain(root,dir,w);
}
static int rxd_local(struct rxd_work *w) {
    return w!=rxd_active||rxd_chain(w->input_root,w->dir,w)||
        rxd_chain(w->catalog_root,w->dir,w)?-1:0;
}
static void rxd_fail(struct rxd_work *w) {
    w->failed=1;w->receipt.current_failed=1;rxp_fail(rxp_active);errno=ECANCELED;
}
static int rxd_current(const struct rec_extension_directory *view) {
    struct rxd_work *w=rxd_active;
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=view->publish!=w->publish||view->dir!=w->dir||view->current!=rxd_current||
        !w->owned||w->expected.st_uid!=w->uid||w->expected.st_gid!=w->uid||
        rxd_local(w)||rxp_current(w->publish);
    w->checking=0;if(bad) rxd_fail(w);return bad?-1:0;
}
static int rxd_chown(struct rxd_work *w,int forward) {
    if(rxd_local(w)) return -1;
    uid_t uid=forward?w->uid:w->original.st_uid;
    gid_t gid=forward?w->uid:w->original.st_gid;
    int result=fchown(w->dir,uid,gid);
    /* A lost reply remains failure even when the SAME held directory moved.
     * Resolve owner only for inverse cleanup; never retry the forward grant. */
    if(!rxd_directory(w,1)) {
        w->owned=w->expected.st_uid!=w->original.st_uid||w->expected.st_gid!=w->original.st_gid;
        if(forward&&!result) w->owned=1;
        if(w->expected.st_uid!=uid||w->expected.st_gid!=gid) result=-1;
    } else {w->receipt.restore_failed=1;result=-1;}
    if(result) w->receipt.uncertain=1;
    return result;
}
static int rec_extension_directory_consume(const struct rec_extension_publish *publish,
        rec_extension_directory_observer observe,void *ctx,struct rec_extension_directory_receipt *receipt) {
    if(rxd_active||rxd_root_hook||!observe||!receipt||rxp_current(publish)||
       rxp_active->directory_attempted) return -1;
    struct rxd_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    rxp_active->directory_attempted=1;w->receipt.attempted=1;w->receipt.observer_result=-1;
    w->publish=publish;w->dir=rxp_active->dir;w->uid=rxp_active->uid;
    w->input_root=rxp_active->input->root;w->catalog_root=rxt_active->catalog->root;
    w->view=(struct rec_extension_directory){publish,w->dir,rxd_current};
    int rc=-1;
    if(fstat(w->dir,&w->original)||w->original.st_uid!=0||
       (w->original.st_mode&07777)!=0700) {
        w->receipt.current_failed=w->receipt.restore_failed=1;rxp_fail(rxp_active);
        *receipt=w->receipt;rec_owner_wipe(w,sizeof(*w));free(w);return -1;
    }
    w->expected=w->original;rxd_active=w;rxd_root_hook=rxd_root;
    if(rxd_local(w)||rxd_chown(w,1)) goto done;
    w->receipt.granted=1;
    if(rxd_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rxd_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(rc) rxd_fail(w);
    /* Reclaim only the same unchanged directory through both pinned chains.
     * Source/budget revocation does not grant new work or prevent cleanup. */
    if(rxd_local(w)) w->receipt.restore_failed=1;
    if(!w->receipt.restore_failed&&w->owned&&rxd_chown(w,0)) rc=-1;
    if(!w->receipt.restore_failed&&!w->owned&&!rxd_local(w)) w->receipt.restored=1;
    else w->receipt.restore_failed=1;
    if(w->receipt.restore_failed||w->receipt.uncertain) {rxd_fail(w);rc=-1;}
    rxd_root_hook=NULL;rxd_active=NULL;*receipt=w->receipt;
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
