/* HOST ONLY. One-way state namespace delegation, before any output change.
 * Keep the original inode/FD; never adopt, parse or trust a replacement.
 * Serialized callers, same synchronous running view, no runtime release. */
#ifndef LX06_EXTENSION_OUTPUT_NAMESPACE_FIXTURE
#error "output namespace delegation is fixture-only"
#endif

static int rkx_state_audit(struct rkp_owner *p) {
    struct stat st,after,compare;
    if(!p||fstat(p->state,&st)) return -1;
    if(!p->output_granted) {
        return !ctl_same_stat(&st,&p->state_stat)||st.st_gid!=p->state_stat.st_gid||
            fstatat(p->dir,p->state_name,&st,AT_SYMLINK_NOFOLLOW)||
            !ctl_same_stat(&st,&p->state_stat)||st.st_gid!=p->state_stat.st_gid?-1:0;
    }
    /* Namespace is explicitly delegated, NOT an inferred writer identity.
     * Only removal of the original single link may alter nlink/ctime.
     * No metadata/identity of a replacement is ever copied into this owner. */
    compare=st;
    if(st.st_nlink==0) {
        compare.st_nlink=p->state_stat.st_nlink;
        compare.st_ctim=p->state_stat.st_ctim;
    }
    if(!ctl_same_stat(&compare,&p->state_stat)||st.st_gid!=p->state_stat.st_gid||
       st.st_nlink>1||!p->output_length||p->output_length>sizeof(p->output_original)||
       st.st_size!=(off_t)p->output_length) return -1;
    char block[512];int rc=-1;
    for(size_t i=0;i<p->output_length;) {
        size_t n=p->output_length-i;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(p->state,block,n,(off_t)i)||
           memcmp(block,p->output_original+i,n)) goto done;
        i+=n;
    }
    if(fstat(p->state,&after)||!ctl_same_stat(&st,&after)||after.st_gid!=st.st_gid) goto done;
    rc=0;
done:
    rec_owner_wipe(block,sizeof(block));return rc;
}
static int rkx_state(struct rxs_work *s) {
    struct rkp_owner *p=rkp_pending;
    return !p||!s||!p->output_granted||s!=rxs_active||s!=p->state_owner||
        s->input!=rxi_active||s->held<0||strcmp(s->name,p->state_name)||
        !rkp_same_inode(&s->stat,&p->state_stat)||rkp_audit()?-1:0;
}
static int rkx_reserved(struct rxi_work *w,const char *name) {
    struct rkp_owner *p=rkp_pending;
    if(!p||!p->output_granted||
       (strcmp(name,"state.new")&&strcmp(name,"state.json"))) return 0;
    return p->input_owner!=w||w!=rxi_active||rkp_audit()?-1:1;
}
static int rkx_directory(struct rkp_owner *p) {
    struct stat st;
    if(!p||fstat(p->dir,&st)) return -1;
    if(p->output_granted) {
        /* Creating/renaming output changes directory size/timestamps. Only
         * this explicit grant admits those; same inode/owner/mode/nlink. */
        return !ctl_store_identity(&st,&p->directory)||
            st.st_nlink!=p->directory.st_nlink?-1:0;
    }
    return !ctl_same_stat(&st,&p->directory)||st.st_gid!=p->directory.st_gid||
        !S_ISDIR(st.st_mode)||(st.st_mode&07777)!=0700?-1:0;
}
static int rec_extension_output_namespace(const struct rec_extension_running *view) {
    struct rkp_owner *p=rkp_pending;struct rxr_work *w=rxr_active;
    if(!w||view!=&w->view||!w->borrowing||w->checking||!p||
       p->output_attempted||p->output_busy||p->directory_busy||p->state_busy||p->publish_busy||
       !p->captured||!p->directory_durable||p->directory_failed||p->directory_uncertain||
       !p->state_durable||p->state_failed||p->state_uncertain||
       !p->publish_durable||p->publish_failed||p->publish_uncertain||
       !rkg.enabled||rkg.state!=RKG_COMMITTED||rkg.busy||rxd_root_hook!=rkw_root||
       !rxi_active||!rxs_active||!rxl_active||rxl_active->checking||
       rxi_active->checking||rxs_active->checking||p->input_owner!=rxi_active||
       p->state_owner!=rxs_active||rxi_active->transition_current!=rku_input||
       rxs_active->transition_current!=rkv_state) return -1;
    p->output_attempted=1;p->output_busy=1;
    p->directory_busy=p->state_busy=p->publish_busy=1;
    int rc=-1;
    if(rkw_gate(p,w)||!rxs_active->length||rxs_active->length>sizeof(p->output_original)) goto done;
    memcpy(p->output_original,rxs_active->bytes,rxs_active->length);
    p->output_length=rxs_active->length;
    /* No callback or syscall between the last full gate and this one-way
     * in-memory transfer. It is NOT a persisted grant or crash recovery. */
    p->output_granted=1;
    if(rkw_gate(p,w)) goto done;
    rc=0;
done:
    p->directory_busy=p->state_busy=p->publish_busy=0;p->output_busy=0;
    if(rc) {p->output_failed=1;rxr_close(w);}
    /* Do not reverse the grant on a failed final source/deadline check.
     * Keep all original resources and responsibility, no STOP/retry/retire. */
    return rc;
}
