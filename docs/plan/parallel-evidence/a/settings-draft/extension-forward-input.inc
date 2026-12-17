/* HOST ONLY. One forward input publication under the original live owner.
 * No directory/state handoff, inverse operation, runner, recovery or release.
 * Serialize callers. The original retained responsibility owns every FD. */
#ifndef LX06_EXTENSION_FORWARD_INPUT_FIXTURE
#error "forward input publication is fixture-only"
#endif
static int rku_chown(int,uid_t,gid_t);
static int rku_rename(int,const char *,int,const char *);
static int rku_sync(int);

static int rku_input(struct rxi_work *w) {
    struct rkp_owner *p=rkp_pending;
    if(!p||p->input_owner!=w||w!=rxi_active||w->held<0||
       strcmp(w->name,p->input_name)||rkp_audit()||
       rxt_file(p->dir,p->input_name,p->input,&p->input_stat,
           w->view.request->raw,w->view.request->length,0)||
       rxt_absent(p->dir,p->publish_renamed?"input.new":"input.json")) return -1;
    return 0;
}
static int rku_local(struct rkp_owner *p,struct rxr_work *w) {
    return p!=rkp_pending||w!=rxr_active||!w->borrowing||w->checking||
        w->phase!=RXR_RUNNING||!p->captured||p->input_owner!=rxi_active||
        !rxi_active||p->state_owner!=rxs_active||!rxs_active||
        memcmp(&p->job,&w->canonical,sizeof(p->job))||
        memcmp(&p->intent.start,&w->canonical_request,sizeof(p->intent.start))||
        rxi_active->transition_current!=rku_input||rku_input(rxi_active)?-1:0;
}
static int rku_running_gate(const char *name,void *ctx) {
    struct rkp_owner *p=ctx;struct rxr_work *w=rxr_active;
    if(!p||p!=rkp_pending||!p->publish_busy||!w||!w->checking||!w->borrowing||
       w->phase!=RXR_RUNNING||w->admission!=rec_extension_admission_active||
       w->admission->phase_gate!=rku_running_gate||w->admission->phase_ctx!=p) return -1;
    /* Same private checking transfer as the original association writer.
     * Both gaps contain no external callback. The ORIGINAL gate still runs. */
    w->checking=0;int rc=rxr_gate(name,w);w->checking=1;return rc;
}
static int rku_gate(struct rkp_owner *p,struct rxr_work *w) {
    /* Cover the entire original source chain, including callbacks upstream
     * of rxr_gate. Public current must reject without poisoning this phase. */
    if(rku_local(p,w)||rxr_source(w)||w->admission!=rec_extension_admission_active||
       w->admission->phase_gate!=rxr_gate||w->admission->phase_ctx!=w) return -1;
    struct rec_extension_admission *a=w->admission;
    w->checking=1;a->phase_gate=rku_running_gate;a->phase_ctx=p;
    int rc=rxl_current(w->view.launch);
    int changed=a->phase_gate!=rku_running_gate||a->phase_ctx!=p;
    a->phase_gate=rxr_gate;a->phase_ctx=w;w->checking=0;
    if(rc||changed||rxr_source(w)||rku_local(p,w)) {a->failed=1;return -1;}
    return 0;
}
static int rku_advance(struct rkp_owner *p,int owner,int renamed) {
    struct stat actual,compare;
    if(fstat(p->input,&actual)) return -1;
    compare=actual;compare.st_ctim=p->input_stat.st_ctim;
    if(owner) {compare.st_uid=p->input_stat.st_uid;compare.st_gid=p->input_stat.st_gid;}
    if(!ctl_same_stat(&compare,&p->input_stat)||compare.st_gid!=p->input_stat.st_gid||
       (owner&&!((actual.st_uid==p->job.uid&&actual.st_gid==p->job.uid)||
                  (actual.st_uid==p->input_stat.st_uid&&actual.st_gid==p->input_stat.st_gid)))) return -1;
    const char *name=renamed?"input.json":p->input_name;
    if(rxt_file(p->dir,name,p->input,&actual,rxi_active->view.request->raw,
            rxi_active->view.request->length,0)) return -1;
    /* Only the just-attempted local syscall advances metadata, never STATUS,
     * a path lookup or arbitrary runner output. No callback in this gap. */
    p->input_stat=actual;rxi_active->stat=actual;
    if(renamed) {
        p->publish_renamed=1;
        strcpy(p->input_name,name);strcpy(rxi_active->name,name);
    }
    return 0;
}
static int rec_extension_forward_input(const struct rec_extension_running *view) {
    struct rkp_owner *p=rkp_pending;struct rxr_work *w=rxr_active;
    /* Authenticate the actual borrowed view before following any pointer. */
    if(!w||view!=&w->view||!p||p->publish_attempted||p->publish_busy||
       !p->captured||!rkg.enabled||rkg.state!=RKG_COMMITTED||rkg.busy||
       !rxi_active||!rxs_active||p->input_owner!=rxi_active||
       p->state_owner!=rxs_active||rxi_active->transition_current||
       strcmp(p->input_name,"input.new")||strcmp(rxi_active->name,"input.new")) return -1;
    p->publish_attempted=1;p->publish_busy=1;
    rxi_active->transition_current=rku_input;
    int rc=-1;
    if(rku_gate(p,w)) goto done;
    int result=rku_chown(p->input,p->job.uid,p->job.uid);
    if(rku_advance(p,1,0)) {p->publish_uncertain=1;goto done;}
    if(result) {p->publish_uncertain=1;goto done;}
    if(p->input_stat.st_uid!=p->job.uid||p->input_stat.st_gid!=p->job.uid) {
        p->publish_uncertain=1;goto done;
    }
    p->publish_owned=1;
    if(rku_gate(p,w)) goto done;
    if(rku_sync(p->input)) {p->publish_uncertain=1;goto done;}
    if(rku_gate(p,w)) goto done;
    result=rku_rename(p->dir,"input.new",p->dir,"input.json");
    /* Resolve only the held inode's landing for responsibility accounting.
     * Even a proven landing after a failed syscall never grants success. */
    if(!rku_advance(p,0,1)&&!rxt_absent(p->dir,"input.new")) {
        if(result) {p->publish_uncertain=1;goto done;}
    } else {
        p->publish_uncertain=1;goto done;
    }
    if(rku_gate(p,w)) goto done;
    if(rku_sync(p->dir)) {p->publish_uncertain=1;goto done;}
    if(rku_gate(p,w)) goto done;
    p->publish_durable=1;rc=0;
done:
    p->publish_busy=0;
    if(rc) {p->publish_failed=1;rxr_close(w);}
    /* Keep the original creator's hook until its deferred unwind. Never
     * chown back, rename back, unlink, refresh budget or release ownership. */
    return rc;
}
