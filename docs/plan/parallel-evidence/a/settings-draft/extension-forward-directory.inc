/* HOST ONLY. One irreversible directory grant by the original responsibility.
 * No runner output adoption, inverse operation, recovery or retirement.
 * Serialized callers; roots are retained only through the original unwind. */
#ifndef LX06_EXTENSION_FORWARD_DIRECTORY_FIXTURE
#error "forward directory publication is fixture-only"
#endif
static int rkw_chown(int,uid_t,gid_t);
static int rkw_sync(int);

static int rkw_directory(struct rkp_owner *p) {
    struct stat st;
    return !p||fstat(p->dir,&st)||!ctl_same_stat(&st,&p->directory)||
        st.st_gid!=p->directory.st_gid||!S_ISDIR(st.st_mode)||
        (st.st_mode&07777)!=0700?-1:0;
}
static int rkw_chain(struct rkp_owner *p,const struct ctl_store_root *root,
        int dir,const struct stat *leaf) {
    if(!root||root->count>CTL_STORE_DEPTH||
       !ctl_store_identity(&root->stats[root->count],&p->directory_original)) return -1;
    /* Reuse the original full ancestor/name checker with a PRIVATE leaf.
     * Never rewrite shared roots, ancestors, paths or replacement identities. */
    struct ctl_store_root *copy=malloc(sizeof(*copy));if(!copy) return -1;
    memcpy(copy,root,sizeof(*copy));copy->stats[copy->count]=*leaf;
    int rc=ctl_store_root_current(copy,dir);
    rec_owner_wipe(copy,sizeof(*copy));free(copy);return rc;
}
static int rkw_root(const struct ctl_store_root *root,int dir) {
    struct rkp_owner *p=rkp_pending;
    if(!p||(root!=p->directory_input_root&&root!=p->directory_catalog_root))
        return ctl_store_root_current(root,dir);
    return rkw_directory(p)||rkw_chain(p,root,dir,&p->directory)?-1:0;
}
static int rkw_local(struct rkp_owner *p) {
    return p!=rkp_pending||rxd_root_hook!=rkw_root||rkw_directory(p)||
        rkw_root(p->directory_input_root,p->dir)||
        rkw_root(p->directory_catalog_root,p->dir)||rkp_audit()?-1:0;
}
static int rkw_gate(struct rkp_owner *p,struct rxr_work *w) {
    if(!p||!p->directory_busy||!p->state_busy||!p->publish_busy||
       !p->state_durable||p->state_failed||p->state_uncertain||rkw_local(p)) return -1;
    /* The original gate covers source/record/locks/keeper/same job/deadline,
     * including its private checking transfer around external callbacks. */
    return rkv_gate(p,w)||rkw_local(p)?-1:0;
}
static int rkw_advance(struct rkp_owner *p) {
    struct stat actual,compare;
    if(fstat(p->dir,&actual)) return -1;
    compare=actual;compare.st_ctim=p->directory.st_ctim;
    compare.st_uid=p->directory.st_uid;compare.st_gid=p->directory.st_gid;
    if(!ctl_same_stat(&compare,&p->directory)||
       !((actual.st_uid==p->job.uid&&actual.st_gid==p->job.uid)||
         (actual.st_uid==p->directory.st_uid&&actual.st_gid==p->directory.st_gid))||
       rkw_chain(p,p->directory_input_root,p->dir,&actual)||
       rkw_chain(p,p->directory_catalog_root,p->dir,&actual)) return -1;
    /* Only the just-attempted local fchown advances uid/gid/ctime. */
    p->directory=actual;return 0;
}
static void rkw_end(void) {
    struct rkp_owner *p=rkp_pending;
    if(!p||!p->directory_attempted) return;
    /* Called after the enclosing source owner's final check/lock release,
     * before its catalog release. No runtime release of retained resources. */
    assert((!rxr_active||!rxr_active->borrowing)&&!rxi_active&&!rxs_active&&!p->directory_busy);
    if(rxd_root_hook==rkw_root) rxd_root_hook=NULL;
    ctl_store_root_release(p->directory_input_root);
    ctl_store_root_release(p->directory_catalog_root);
    p->directory_input_root=p->directory_catalog_root=NULL;
}
static int rec_extension_forward_directory(const struct rec_extension_running *view) {
    struct rkp_owner *p=rkp_pending;struct rxr_work *w=rxr_active;
    /* Compare the actual borrow before dereferencing any exposed member. */
    if(!w||view!=&w->view||!w->borrowing||w->checking||!p||
       p->directory_attempted||p->directory_busy||p->state_busy||p->publish_busy||
       !p->captured||!p->state_durable||p->state_failed||p->state_uncertain||
       !p->publish_durable||p->publish_failed||p->publish_uncertain||
       !rkg.enabled||rkg.state!=RKG_COMMITTED||rkg.busy||rxd_root_hook||
       !rxi_active||!rxs_active||!rxl_active||rxl_active->checking||
       rxi_active->checking||rxs_active->checking||
       p->input_owner!=rxi_active||p->state_owner!=rxs_active||
       rxi_active->transition_current!=rku_input||rxs_active->transition_current!=rkv_state||
       !rec_extension_handoff_active||!rxi_active->root||
       !rec_extension_handoff_active->cache.root) return -1;
    p->directory_attempted=1;p->directory_busy=1;p->state_busy=1;p->publish_busy=1;
    int rc=-1;struct stat actual;
    if(fstat(p->dir,&actual)||!ctl_store_identity(&p->directory,&actual)||
       actual.st_nlink!=p->directory.st_nlink||actual.st_uid!=0||actual.st_gid!=0||
       !S_ISDIR(actual.st_mode)||(actual.st_mode&07777)!=0700) goto done;
    /* Input rename legitimately changed directory timestamps before entry.
     * Snapshot once; thereafter every metadata change is checked strictly. */
    p->directory_original=p->directory=actual;
    p->directory_input_root=ctl_store_root_retain(rxi_active->root);
    p->directory_catalog_root=ctl_store_root_retain(rec_extension_handoff_active->cache.root);
    rxd_root_hook=rkw_root;
    if(rkw_gate(p,w)) goto done;
    int result=rkw_chown(p->dir,p->job.uid,p->job.uid);
    if(rkw_advance(p)||result) {p->directory_uncertain=1;goto done;}
    if(p->directory.st_uid!=p->job.uid||p->directory.st_gid!=p->job.uid) {
        p->directory_uncertain=1;goto done;
    }
    p->directory_owned=1;
    if(rkw_gate(p,w)) goto done;
    if(rkw_sync(p->dir)) {p->directory_uncertain=1;goto done;}
    if(rkw_gate(p,w)) goto done;
    p->directory_durable=1;rc=0;
done:
    p->directory_busy=0;p->state_busy=0;p->publish_busy=0;
    if(rc) {p->directory_failed=1;rxr_close(w);}
    /* Keep actual owner, original files/FDs and durable intent/job. No retry,
     * chown back, unlink, STOP, terminal inference or fresh business budget. */
    return rc;
}
