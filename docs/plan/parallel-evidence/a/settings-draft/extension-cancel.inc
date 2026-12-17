/* HOST ONLY / PROVISIONAL(P-20261113-1841-A). Volatile responsibility,
 * never completion, reaping, persistence or authority to remove files. */
#ifndef LX06_EXTENSION_CANCEL_FIXTURE
#error "extension cancel is fixture-only"
#endif
static struct {
    int enabled,pending,has_job,attempted,outcome,error;
    struct lk_instance keeper;
    struct lk_request start,stop;
    struct lk_job_info job;
} rkc;
/* outcome: 0 not requested, 1 requested (NOT stopped), 2 UNKNOWN. */
int rkc_config(int enabled) {
    if(rks.active||rkc.pending) {errno=EBUSY;return -1;}
    if(enabled!=0&&enabled!=1) {errno=EINVAL;return -1;}
    memset(&rkc,0,sizeof(rkc));rkc.enabled=enabled;return 0;
}
int rkc_starting(const struct lk_request *q) {
    if(!rkc.enabled) return 0;
    if(rkc.pending||!rks.active||!rks.has_source||rks.failed||q->action!=LK_START) {
        errno=EACCES;return -1;
    }
    rkc.pending=1;rkc.keeper=rks.fixed;rkc.start=*q;
    /* No same-call job yet. Even a failed exchange may have executed. */
    rkc.outcome=2;return 0;
}
int rkc_capture(const struct lk_request *q,const struct lk_job_info *job) {
    if(!rkc.enabled) return 0;
    if(!rkc.pending||rkc.has_job||memcmp(q,&rkc.start,sizeof(*q))||
       !lki_equal(&rkc.keeper,&rks.fixed)||!rks.active||!rks.has_source||
       job->pid<=0||!job->start_ticks||strcmp(q->name,job->name)) {
        errno=ESTALE;return -1;
    }
    /* Called only after the ORIGINAL phase's same-call rxj_select validation. */
    rkc.job=*job;rkc.has_job=1;rkc.outcome=0;return 0;
}
static int rxb_call(const struct lk_request *,struct lk_reply *,int);
int rkc_request(const struct lk_request *q,const struct lk_job_info *job) {
    if(!rkc.enabled||!rkc.pending||!rkc.has_job||!rks.active||
       !rks.has_source||rkc.attempted||rks.busy||
       memcmp(q,&rkc.start,sizeof(*q))||memcmp(job,&rkc.job,sizeof(*job))||
       !lki_equal(&rkc.keeper,&rks.fixed)) {errno=EACCES;return -1;}
    /* Freeze before any external call; no automatic second request. */
    rkc.attempted=1;rkc.outcome=2;
    struct lk_request *stop=&rkc.stop;memset(stop,0,sizeof(*stop));
    stop->magic=LK_MAGIC;stop->action=6U;stop->argc=5;
    memcpy(stop->name,rkc.start.name,sizeof(stop->name));
    snprintf(stop->argv[0],LK_ARG_LEN,"%lld",(long long)rkc.job.pid);
    snprintf(stop->argv[1],LK_ARG_LEN,"%llu",(unsigned long long)rkc.job.start_ticks);
    snprintf(stop->argv[2],LK_ARG_LEN,"%u",rkc.job.uid);
    snprintf(stop->argv[3],LK_ARG_LEN,"%lld",(long long)rkc.keeper.pid);
    snprintf(stop->argv[4],LK_ARG_LEN,"%llu",(unsigned long long)rkc.keeper.start_ticks);
    struct lk_reply reply={0};
    int rc=rxb_call(stop,&reply,500),error=errno;
    if(!rc) rkc.outcome=1; /* stopping or safe_mode still is not reaped */
    else rkc.error=error?error:EIO;
    memset(&reply,0,sizeof(reply));
    if(rc) errno=rkc.error;
    return rc;
}
int64_t rkc_value(int key) {
    switch(key) {
    case 0:return rkc.pending;case 1:return rkc.has_job;
    case 2:return rkc.attempted;case 3:return rkc.outcome;case 4:return rkc.error;
    case 5:return rkc.keeper.pid;case 6:return (int64_t)rkc.keeper.start_ticks;
    case 7:return rkc.job.pid;case 8:return (int64_t)rkc.job.start_ticks;
    case 9:return rkc.job.uid;default:assert(0);return -1;
    }
}
