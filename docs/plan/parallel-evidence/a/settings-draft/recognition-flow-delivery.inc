/* Explicit original EO source -> original writer scope. It borrows a dup of
 * the already held EX description and retains all original current checks.
 * The callback result remains authoritative once entered; no rollback claim. */
static int rec_flow_source_run(struct eo_saved_source *original,ctl_writer_mutation capture,
        void *ctx,ctl_owner_gate gate,void *gate_ctx,int *result) {
    if(!original||!original->owner||!capture||!result)return -1;
    struct eo_origin origin=original->owner->origin;
    if(eo_saved_current(original,&origin)!=1||(gate&&gate(gate_ctx))||
       eo_saved_current(original,&origin)!=1)return -1;
    struct ctl_writer_scope scope={.store=-1,.lock=-1,.root=NULL};int rc=-1;
    scope.store=fcntl(original->directory[1],F_DUPFD_CLOEXEC,0);
    scope.lock=fcntl(original->lock,F_DUPFD_CLOEXEC,0);
    if(scope.store<0||scope.lock<0)goto done;
    scope.root=ctl_store_root_open(scope.store);
    if(!scope.root||ctl_writer_current(&scope)||eo_saved_current(original,&origin)!=1)goto done;
    *result=capture(&scope,ctx);
    rc=eo_saved_current(original,&origin)==1&&!ctl_writer_current(&scope)?0:-1;
done:
    ctl_store_root_release(scope.root);
    if(scope.lock>=0)close(scope.lock);
    if(scope.store>=0)close(scope.store);
    return rc;
}
/* An existing EX view can be reused only with its explicit original flow
 * owner. Inode identity alone is insufficient: while that original still
 * holds EX, a separately opened same-inode description cannot acquire EX. */
static int rec_flow_same_lock(struct rm_flow_source *f,const struct bound_source *b) {
    SETTINGS_STAT dir,lock,held;
    if(!f||!rm_flow_current(f)||!f->original||f->original->lock<0||
       SETTINGS_FSTAT(b->store,&dir)||SETTINGS_FSTAT(b->lock,&lock)||
       SETTINGS_FSTAT(f->original->lock,&held)||
       dir.st_dev!=f->extension.dir_stat.st_dev||dir.st_ino!=f->extension.dir_stat.st_ino||
       !ext_settings_identity(&lock,&held)||flock(b->lock,LOCK_EX|LOCK_NB)||
       !rm_flow_current(f))return -1;
    return 0;
}
static int rec_flow_bind_retained(struct rm_chain *m,const struct bound_source *b) {
    if(!m||!b||m->busy||m->canceled||m->epoch!=b->epoch)return -1;
    for(size_t i=0;i<m->effective_count;i++) {
        struct rm_effective_source *s=m->effective_sources[i];
        if(s->saved.owner_lock<0) {
            if(ext_settings_bind_owner(&s->saved,b->store,b->lock))goto bad;
        } else {
            int matched=0;
            for(size_t j=0;j<s->count;j++)if(s->flows[j]) {
                if(rec_flow_same_lock(s->flows[j],b)||
                   !ext_settings_identity(&s->saved.script_stat,&s->flows[j]->extension.script_stat)||
                   !ext_settings_identity(&s->saved.record_stat,&s->flows[j]->extension.record_stat))goto bad;
                matched=1;
            }
            if(!matched||!ext_settings_current(&s->saved))goto bad;
        }
    }
    for(int i=0;i<m->intents_count;i++)if(m->model_intents[i].flow&&
        rec_flow_same_lock(m->model_intents[i].flow,b))goto bad;
    return rm_live(m)?0:-1;
bad:rm_cancel(m);return -1;
}
static int rec_model_bind_flow(struct rec_model_window *w,rec_flow_current current,rec_flow_sink sink,void *ctx) {
    if(!w||w->busy||w->observed||w->flow||!current||!sink)return -1;
    struct rec_flow_delivery *f=calloc(1,sizeof(*f));if(!f)return -1;
    f->current=current;f->sink=sink;f->context=ctx;w->flow=f;return 0;
}
static int rec_flow_bind_roster(struct rm_chain *m,int i,const struct bound_source *b) {
    struct rm_intent *in=&m->model_intents[i];struct rs_source *r=in->roster;
    if(!r)return -1;
    if(r->saved.owner_lock<0)return ext_settings_bind_owner(&r->saved,b->store,b->lock);
    /* Only the explicitly selected original flow's retained row snapshot may
     * already own this EX description. No generic already-bound exception. */
    return in->mapping_kind!=RM_MAPPING_FLOW||!in->flow||!in->flow->roster||
        rec_flow_same_lock(in->flow,b)||!rm_flow_roster_same(r,in->flow->roster)||
        !ext_settings_current(&r->saved)?-1:0;
}
static int rec_model_flow_current(struct rec_model_window *w) {
    struct rec_flow_delivery *f=w?w->flow:NULL;
    if(!f||f->canceled||!f->retained||rec_model_current(w)||
       !rm_flow_current(f->retained)||f->current(f->context,f)||f->canceled||
       rec_model_current(w)||!rm_flow_current(f->retained))return -1;
    return 0;
}
static int rec_model_flow_check(struct rec_model_window *w){
    return !w||!w->flow||!w->flow->ready?-1:rec_model_flow_current(w);
}
static int rec_model_flow_prepare(struct rec_model_window *w,const char *text,const char *source,uint64_t owner) {
    struct rec_flow_delivery *f=w->flow;struct rm_chain *m=w->chain;
    if(!f||f->ready||f->consumed||f->canceled||!m||!owner||!text||
       strnlen(text,513)>512||!cfg_utf8_valid(text,strlen(text))||
       !source||(strcmp(source,"local")&&strcmp(source,"official"))||
       m->result.intent<0||m->result.intent>=m->intents_count||rec_model_current(w))return -1;
    struct rm_intent *in=&m->model_intents[m->result.intent];
    if(in->mapping_kind!=RM_MAPPING_FLOW||!in->flow||f->retained)return -1;
    /* Copy scalar identity before any original source callback can revoke the
     * chain. The typed object itself is never copied or moved. */
    f->owner=owner;f->epoch=m->epoch;strcpy(f->script,in->plan.script);
    strcpy(f->source,source);strcpy(f->text,text);strcpy(f->intent,in->id);strcpy(f->name,in->flow->name);
    f->retained=rm_flow_retain(in->flow);if(!f->retained||f->canceled||m->canceled)return -1;
    int prepared=rm_flow_prepare(m,&f->object);
    if(prepared<0||f->canceled||rec_model_current(w))goto bad;
    if(prepared==RM_FLOW_NEEDS_REPLY){
        f->waiting=1;if(rec_model_flow_current(w))goto bad;return RM_FLOW_NEEDS_REPLY;
    }
    f->ready=1;
    if(rec_model_flow_check(w))goto bad;
    return 0;
bad:f->canceled=1;return -1;
}
static int rec_model_flow_take_gated(struct rec_model_window *w,uint64_t owner,uint64_t epoch,ctl_owner_gate gate,void *ctx) {
    struct rec_flow_delivery *f=w?w->flow:NULL;
    if(!f||w->busy||f->consumed||owner!=f->owner||epoch!=f->epoch)return -1;
    w->busy=1;int rc=-1;
    if(rec_model_flow_check(w)||(gate&&gate(ctx)))goto done;
    f->consumed=1;
    if(!rec_model_flow_check(w)&&(!gate||!gate(ctx)))rc=f->sink(f->context,f);
done:
    w->busy=0;return rc; /* an entered business sink is never retried */
}
static int rec_model_flow_take(struct rec_model_window *w,uint64_t owner,uint64_t epoch) {
    return rec_model_flow_take_gated(w,owner,epoch,NULL,NULL);
}
static void rec_model_flow_cancel(struct rec_model_window *w) {
    if(w&&w->flow)w->flow->canceled=1;
}
static void rec_model_flow_dispose(struct rec_model_window *w) {
    if(!w||!w->flow)return;
    struct rec_flow_delivery *f=w->flow;f->canceled=1;
    rm_flow_close(f->retained);memset(f,0,sizeof(*f));free(f);w->flow=NULL;
}
