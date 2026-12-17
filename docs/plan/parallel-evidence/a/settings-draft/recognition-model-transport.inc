/* Serial composition of the original rm_io adapters. Include after the model
 * implementation. No request executor, protocol, account lookup or retry here.
 * The model chain still owns connection order, stage attempts and the deadline.
 * Both borrowed adapters must use the owner's same monotonic clock domain. */
struct rm_transport {
    struct rm_io local,chat;
    uint64_t epoch,revision,last;
    char request_id[96];
    int initialized,active,checking,clocking,canceled,invalid;
};
static const struct rm_io *rmt_backend(struct rm_transport *t,int which) {
    return which==RM_LOCAL?&t->local:(which==RM_CHAT||which==RM_EMBEDDING)?&t->chat:NULL;
}
static int rmt_complete(const struct rm_io *io) {
    return io&&io->now&&io->current&&io->available&&io->invoke&&io->cancel;
}
/* Zero-initialize once; adapters remain borrowed through disposal. Empty
 * transports are unavailable. The HTTP owner handles chat and lx06-scores-v1;
 * raw embedding vectors remain unsupported by that explicit protocol. */
static int rmt_init(struct rm_transport *t,const struct rm_io *local,const struct rm_io *chat,
                    uint64_t epoch,uint64_t revision) {
    if(!t||t->initialized||!epoch||!revision||(!local&&!chat)||
       (local&&!rmt_complete(local))||(chat&&!rmt_complete(chat)))return -1;
    memset(t,0,sizeof(*t));if(local)t->local=*local;if(chat)t->chat=*chat;
    t->epoch=epoch;t->revision=revision;t->initialized=1;return 0;
}
static int rmt_dispose(struct rm_transport *t) {
    if(!t)return 0;
    if(t->active||t->checking||t->clocking)return -1;
    memset(t,0,sizeof(*t));return 0;
}
static uint64_t rmt_now(void *ctx) {
    struct rm_transport *t=ctx;
    if(!t||!t->initialized||t->invalid||t->clocking)return 0;
    const struct rm_io *clock=t->local.now?&t->local:&t->chat;
    t->clocking=1;
    uint64_t now=clock->now(clock->context);
    t->clocking=0;
    if(!t->initialized||t->invalid||!now||(t->last&&now<t->last)){t->invalid=1;return 0;}
    t->last=now;return now;
}
static int rmt_current(void *ctx,uint64_t epoch,uint64_t revision) {
    struct rm_transport *t=ctx;
    if(!t||!t->initialized||t->invalid||t->checking||t->clocking||epoch!=t->epoch||revision!=t->revision)return -1;
    t->checking=1;int failed=!rmt_now(t);
    const struct rm_io *adapters[]={&t->local,&t->chat};
    for(size_t i=0;!failed&&i<2;i++)if(adapters[i]->current)
        failed=adapters[i]->current(adapters[i]->context,epoch,revision)||t->invalid;
    t->checking=0;
    if(failed){t->invalid=1;return -1;}return t->active&&t->canceled?-1:0;
}
static int rmt_available(void *ctx,const struct rm_connection *connection) {
    struct rm_transport *t=ctx;
    if(!t||!connection||!connection->enabled||t->active||t->checking||t->clocking||
       rmt_current(t,t->epoch,t->revision))return 0;
    const struct rm_io *io=rmt_backend(t,connection->type);
    if(!rmt_complete(io))return 0;
    t->checking=1;int available=io->available(io->context,connection)==1;t->checking=0;
    return available&&!rmt_current(t,t->epoch,t->revision);
}
static void rmt_cancel(void *ctx,const char *id) {
    struct rm_transport *t=ctx;
    if(!t||!t->active||t->canceled||!id||strcmp(t->request_id,id))return;
    t->canceled=1;
    const struct rm_io *io=rmt_backend(t,t->active);
    if(io&&io->cancel)io->cancel(io->context,id);
}
static int rmt_begin(struct rm_transport *t,const struct rm_connection *connection,
        const char *id,unsigned timeout,uint64_t deadline) {
    if(!t||!connection||!connection->enabled||!t->initialized||t->active||t->checking||t->clocking||
       !rmt_complete(rmt_backend(t,connection->type))||!id||!id[0]||
       strnlen(id,sizeof(t->request_id))>=sizeof(t->request_id)||!timeout||timeout>10000)return -1;
    /* Bind before entering current callbacks so synchronous cancellation has
     * a precise destination and suppresses the first backend operation. */
    strcpy(t->request_id,id);t->active=connection->type;t->canceled=0;
    uint64_t now=rmt_now(t);
    if(!now||deadline<=now||deadline-now>timeout||rmt_current(t,t->epoch,t->revision)||t->canceled)return -1;
    return 0;
}
static void rmt_end(struct rm_transport *t) {
    t->active=0;t->request_id[0]=0;
}
static int rmt_live(struct rm_transport *t,uint64_t deadline) {
    if(t->canceled||rmt_current(t,t->epoch,t->revision)||t->canceled)return 0;
    uint64_t now=rmt_now(t);return now&&now<deadline;
}
static int rmt_refresh(void *ctx,const struct rm_connection *connection,const char *id,
        unsigned timeout,uint64_t deadline) {
    struct rm_transport *t=ctx;
    if(!t||t->active||t->checking||t->clocking)return -1;
    int rc=-1;
    if(!rmt_begin(t,connection,id,timeout,deadline)) {
        const struct rm_io *io=rmt_backend(t,t->active);
        rc=io->refresh?io->refresh(io->context,connection,id,timeout,deadline):0;
        if(!rmt_live(t,deadline))rc=-1;
    }
    if(t->active&&rc)rmt_cancel(t,t->request_id);
    rmt_end(t);return rc;
}
static int rmt_invoke(void *ctx,const struct rm_connection *connection,const char *request,
        const char *prompt,unsigned timeout,uint64_t deadline,char out[RM_BYTES+1],size_t *size) {
    struct rm_transport *t=ctx;
    if(!out||!size)return -1;
    out[0]=0;*size=0;
    if(!t||t->active||t->checking||t->clocking||!request)return -1;
    xz_json_doc *d=malloc(sizeof(*d));char id[96];int rc=-1;
    if(!d||!rm_json(d,request)||!ext_text(d,0,"request_id",id,sizeof(id),1)||
       rmt_begin(t,connection,id,timeout,deadline))goto done;
    const struct rm_io *io=rmt_backend(t,t->active);
    rc=io->invoke(io->context,connection,request,prompt,timeout,deadline,out,size);
    if(!rmt_live(t,deadline)||*size>RM_BYTES||out[*size]||memchr(out,0,*size))rc=-1;
done:
    if(t->active&&rc)rmt_cancel(t,t->request_id);
    if(rc){memset(out,0,RM_BYTES+1);*size=0;}
    rmt_end(t);free(d);return rc;
}
static struct rm_io rmt_callbacks(struct rm_transport *t) {
    /* Reuse one underlying serial owner's continuous clock across failover;
     * connection selection must not select a fresh trust baseline. */
    struct lx06_system_clock *clock=t&&t->initialized?
        (t->local.reference_clock?t->local.reference_clock:t->chat.reference_clock):NULL;
    return (struct rm_io){rmt_now,rmt_current,rmt_available,rmt_invoke,rmt_cancel,t,rmt_refresh,clock};
}
