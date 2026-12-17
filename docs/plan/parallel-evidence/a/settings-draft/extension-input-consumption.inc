/* HOST ONLY. One-way permission to unlink the original input pathname.
 * Keep the original FD and bytes; never adopt a new input or infer execution.
 * Serialized callers, original synchronous running view, no recovery/release. */
#ifndef LX06_EXTENSION_INPUT_CONSUMPTION_FIXTURE
#error "input consumption delegation is fixture-only"
#endif

static int rky_input_audit(struct rkp_owner *p) {
    struct stat st,after,compare,named;
    if(!p||fstat(p->input,&st)) return -1;
    if(!p->consume_granted) {
        return !ctl_same_stat(&st,&p->input_stat)||st.st_gid!=p->input_stat.st_gid||
            fstatat(p->dir,p->input_name,&named,AT_SYMLINK_NOFOLLOW)||
            !ctl_same_stat(&named,&p->input_stat)||named.st_gid!=p->input_stat.st_gid?-1:0;
    }
    compare=st;
    if(st.st_nlink==0) {
        compare.st_nlink=p->input_stat.st_nlink;
        compare.st_ctim=p->input_stat.st_ctim;
    }
    if(!ctl_same_stat(&compare,&p->input_stat)||st.st_gid!=p->input_stat.st_gid||
       st.st_nlink>1||!p->consume_length||p->consume_length>sizeof(p->consume_original)||
       st.st_size!=(off_t)p->consume_length) return -1;
    /* Input is consumed once, never a reusable output namespace. A new
     * input.json (including symlink/FIFO) is drift, not another request. */
    int rc=fstatat(p->dir,p->input_name,&named,AT_SYMLINK_NOFOLLOW);
    if(st.st_nlink==0) {
        if(!rc||errno!=ENOENT) return -1;
    } else if(rc||!ctl_same_stat(&named,&p->input_stat)||
              named.st_gid!=p->input_stat.st_gid) return -1;
    char block[512];rc=-1;
    for(size_t i=0;i<p->consume_length;) {
        size_t n=p->consume_length-i;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(p->input,block,n,(off_t)i)||
           memcmp(block,p->consume_original+i,n)) goto done;
        i+=n;
    }
    if(fstat(p->input,&after)||!ctl_same_stat(&st,&after)||after.st_gid!=st.st_gid) goto done;
    int named_result=fstatat(p->dir,p->input_name,&named,AT_SYMLINK_NOFOLLOW);
    if(st.st_nlink==0) {
        if(!named_result||errno!=ENOENT) goto done;
    } else if(named_result||!ctl_same_stat(&named,&p->input_stat)||
              named.st_gid!=p->input_stat.st_gid) goto done;
    rc=0;
done:
    rec_owner_wipe(block,sizeof(block));return rc;
}
static int rky_input(struct rxi_work *s) {
    struct rkp_owner *p=rkp_pending;
    return !p||!s||!p->consume_granted||s!=rxi_active||s!=p->input_owner||s->held<0||
        strcmp(s->name,p->input_name)||!rkp_same_inode(&s->stat,&p->input_stat)||
        rkp_audit()||rxt_absent(p->dir,"input.new")?-1:0;
}
static int rec_extension_input_consumption(const struct rec_extension_running *view) {
    struct rkp_owner *p=rkp_pending;struct rxr_work *w=rxr_active;
    if(!w||view!=&w->view||!w->borrowing||w->checking||!p||
       p->consume_attempted||p->consume_busy||p->output_busy||p->output_failed||
       !p->output_granted||p->directory_busy||p->state_busy||p->publish_busy||
       !p->captured||!p->directory_durable||p->directory_failed||p->directory_uncertain||
       !p->state_durable||p->state_failed||p->state_uncertain||
       !p->publish_durable||p->publish_failed||p->publish_uncertain||
       !rkg.enabled||rkg.state!=RKG_COMMITTED||rkg.busy||rxd_root_hook!=rkw_root||
       !rxi_active||!rxs_active||!rxl_active||rxl_active->checking||
       rxi_active->checking||rxs_active->checking||p->input_owner!=rxi_active||
       p->state_owner!=rxs_active||rxi_active->transition_current!=rku_input||
       rxs_active->transition_current!=rkv_state) return -1;
    p->consume_attempted=1;p->consume_busy=1;
    p->output_busy=p->directory_busy=p->state_busy=p->publish_busy=1;
    int rc=-1;
    if(rkw_gate(p,w)||!rxi_active->view.request->length||
       rxi_active->view.request->length>sizeof(p->consume_original)) goto done;
    memcpy(p->consume_original,rxi_active->view.request->raw,rxi_active->view.request->length);
    p->consume_length=rxi_active->view.request->length;
    /* No callback/syscall between the complete gate and this memory-only
     * permission. Neither removal nor a read is an execution receipt. */
    p->consume_granted=1;
    if(rkw_gate(p,w)) goto done;
    rc=0;
done:
    p->output_busy=p->directory_busy=p->state_busy=p->publish_busy=0;p->consume_busy=0;
    if(rc) {p->consume_failed=1;rxr_close(w);}
    /* Irreversible even if the last source/deadline check fails. Keep the
     * pending v2 job responsibility and all three original CLOEXEC FDs. */
    return rc;
}
