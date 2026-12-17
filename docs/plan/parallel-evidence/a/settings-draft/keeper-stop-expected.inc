/* PROVISIONAL(P-20261113-1841-A). Local keeper only; HOST candidate.
 * Compare in the daemon's single request turn, then use its original stop_job.
 * A successful reply means stop requested, never reaped or durably completed. */
#ifndef LX06_KEEPER_STOP_EXPECTED_FIXTURE
#error "expected keeper stop is fixture-only"
#endif
#define LK_STOP_EXPECTED 6U
struct lkse_identity {
    pid_t pid,keeper_pid;
    uid_t uid;
    uint64_t ticks,keeper_ticks;
};
static int lkse_number(const char *s,uint64_t maximum,uint64_t *out) {
    uint64_t n=0;
    if(!*s||(s[0]=='0'&&s[1])) return EINVAL;
    for(;*s;s++) {
        if(*s<'0'||*s>'9'||n>(maximum-(unsigned)(*s-'0'))/10) return EINVAL;
        n=n*10+(unsigned)(*s-'0');
    }
    *out=n;return 0;
}
static int lkse_zero_tail(const char *s,size_t length) {
    const char *end=memchr(s,0,length);
    if(!end) return 0;
    for(size_t i=(size_t)(end-s);i<length;i++) if(s[i]) return 0;
    return 1;
}
static int lkse_validate(const struct lk_request *q,struct lkse_identity *identity) {
    uint64_t n[5];
    const uint64_t maximum[5]={INT32_MAX,UINT64_MAX,UINT32_MAX-1U,INT32_MAX,UINT64_MAX};
    if(q->magic!=LK_MAGIC||q->action!=LK_STOP_EXPECTED||q->reserved||q->flags||
       q->argc!=5||q->timeout_sec||!lkse_zero_tail(q->name,sizeof(q->name))||
       !valid_name(q->name)) return EINVAL;
    for(unsigned i=0;i<LK_ARGC;i++) {
        if(!lkse_zero_tail(q->argv[i],LK_ARG_LEN)) return EINVAL;
        if(i<5) {if(lkse_number(q->argv[i],maximum[i],&n[i])) return EINVAL;}
        else if(q->argv[i][0]) return EINVAL;
    }
    if(!n[0]||!n[1]||!n[3]||!n[4]||
       (n[2]&&(n[2]<LK_UID_BASE||n[2]>=LK_UID_BASE+LK_MAX_SLOTS))) return EINVAL;
    if(identity) *identity=(struct lkse_identity){(pid_t)n[0],(pid_t)n[3],
        (uid_t)n[2],n[1],n[4]};
    return 0;
}
static int lkse_stop(const struct lk_request *q) {
    struct lkse_identity expected;struct procinfo keeper;
    int error=lkse_validate(q,&expected),found=-1;
    if(error) return error;
    if(expected.keeper_pid!=getpid()) return ESTALE;
    if(read_proc(getpid(),&keeper)!=1) return EIO;
    if(keeper.pid!=expected.keeper_pid||keeper.uid||keeper.ticks!=expected.keeper_ticks) return ESTALE;
    for(int i=0;i<LK_MAX_SLOTS;i++) if(jobs[i].used&&!strcmp(jobs[i].name,q->name)) {
        if(found>=0) return EPROTO; /* corrupt/ambiguous table: no partial stop */
        found=i;
    }
    if(found<0) return ESRCH; /* absent is unknown, not release evidence */
    struct job *j=&jobs[found];
    if(j->pid!=expected.pid||j->ticks!=expected.ticks||j->uid!=expected.uid) return ESTALE;
    int64_t now=lk_now_ms();
    if(now<0||now>INT64_MAX-250) return EIO;
    stop_job(j,now);
    return 0;
}
