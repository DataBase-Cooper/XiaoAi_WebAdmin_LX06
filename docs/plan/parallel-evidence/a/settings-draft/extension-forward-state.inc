/* HOST ONLY. Initial state handoff after the SAME owner's durable input.
 * The directory stays root-private. No runner output, rollback or retirement.
 * Original creator FDs only; serialized callers and synchronous borrowing. */
#ifndef LX06_EXTENSION_FORWARD_STATE_FIXTURE
#error "forward state publication is fixture-only"
#endif
static int rkv_chown(int,uid_t,gid_t);
static int rkv_sync(int);

static int rkv_state(struct rxs_work *s) {
    struct rkp_owner *p=rkp_pending;
    if(!p||!s||s!=rxs_active||p->state_owner!=s||s->held<0||
       strcmp(s->name,p->state_name)||strcmp(s->name,"state.json")||
       s->input!=rxi_active||rkp_audit()||
       rxt_file(p->dir,p->state_name,p->state,&p->state_stat,s->bytes,s->length,0)||
       rxt_absent(p->dir,"state.new")) return -1;
    return 0;
}
static int rkv_gate(struct rkp_owner *p,struct rxr_work *w) {
    /* Reuse the complete original input/source/keeper/deadline gate and its
     * checking transfer. No second current validator or refreshed budget. */
    if(!p||p!=rkp_pending||!p->state_busy||!p->publish_busy||
       !p->publish_durable||p->publish_failed||p->publish_uncertain||
       !rxs_active||p->state_owner!=rxs_active||
       rxs_active->transition_current!=rkv_state||rkv_state(rxs_active)) return -1;
    if(rku_gate(p,w)||rkv_state(rxs_active)) return -1;
    return 0;
}
static int rkv_advance(struct rkp_owner *p) {
    struct stat actual,compare;struct rxs_work *s=rxs_active;
    if(!s||s!=p->state_owner||fstat(p->state,&actual)) return -1;
    compare=actual;compare.st_ctim=p->state_stat.st_ctim;
    compare.st_uid=p->state_stat.st_uid;compare.st_gid=p->state_stat.st_gid;
    if(!ctl_same_stat(&compare,&p->state_stat)||compare.st_gid!=p->state_stat.st_gid||
       !((actual.st_uid==p->job.uid&&actual.st_gid==p->job.uid)||
         (actual.st_uid==p->state_stat.st_uid&&actual.st_gid==p->state_stat.st_gid))||
       rxt_file(p->dir,p->state_name,p->state,&actual,s->bytes,s->length,0)) return -1;
    /* Only this just-attempted local fchown may change uid/gid/ctime. Every
     * original byte and both held/named identities still have to agree. */
    p->state_stat=actual;s->stat=actual;return 0;
}
static int rec_extension_forward_state(const struct rec_extension_running *view) {
    struct rkp_owner *p=rkp_pending;struct rxr_work *w=rxr_active;
    /* Authenticate the actual borrowed pointer before following any member. */
    if(!w||view!=&w->view||!w->borrowing||w->checking||!p||
       p->state_attempted||p->state_busy||p->publish_busy||
       !p->captured||!p->publish_durable||p->publish_failed||p->publish_uncertain||
       !rkg.enabled||rkg.state!=RKG_COMMITTED||rkg.busy||
       !rxi_active||!rxs_active||p->input_owner!=rxi_active||p->state_owner!=rxs_active||
       !rxl_active||rxl_active->checking||rxi_active->checking||rxs_active->checking||
       rxi_active->transition_current!=rku_input||rxs_active->transition_current||
       strcmp(p->input_name,"input.json")||strcmp(p->state_name,"state.json")) return -1;
    p->state_attempted=1;p->state_busy=1;p->publish_busy=1;
    rxs_active->transition_current=rkv_state;
    int rc=-1;
    if(rkv_gate(p,w)) goto done;
    int result=rkv_chown(p->state,p->job.uid,p->job.uid);
    if(rkv_advance(p)||result) {p->state_uncertain=1;goto done;}
    if(p->state_stat.st_uid!=p->job.uid||p->state_stat.st_gid!=p->job.uid) {
        p->state_uncertain=1;goto done;
    }
    p->state_owned=1;
    if(rkv_gate(p,w)) goto done;
    if(rkv_sync(p->state)) {p->state_uncertain=1;goto done;}
    if(rkv_gate(p,w)) goto done;
    if(rkv_sync(p->dir)) {p->state_uncertain=1;goto done;}
    if(rkv_gate(p,w)) goto done;
    p->state_durable=1;rc=0;
done:
    p->state_busy=0;p->publish_busy=0;
    if(rc) {p->state_failed=1;rxr_close(w);}
    /* Keep the original creator hook until its deferred unwind. No inverse
     * chown, rename, unlink, retry, new owner, STOP or terminal inference. */
    return rc;
}
