/* Pre-START source for PROVISIONAL(P-20261113-1841-A), local host candidate.
 * The reader is a trusted synchronous owner adapter, never response data.
 * No process parser, retry, execution or name-based identity adoption here. */
#ifndef LX06_KEEPER_INSTANCE_FIXTURE
#error "keeper instance binding is fixture-only"
#endif
struct lk_instance {
    int64_t pid;
    uint64_t start_ticks;
    uint32_t uid;
};
typedef int (*lk_instance_reader)(int64_t,struct lk_instance *,void *);

static inline int lki_valid(const struct lk_instance *p) {
    return p&&p->pid>0&&p->pid<=INT32_MAX&&p->start_ticks&&p->uid==0;
}
static inline int lki_equal(const struct lk_instance *a,const struct lk_instance *b) {
    return a->pid==b->pid&&a->start_ticks==b->start_ticks&&a->uid==b->uid;
}
static inline int lki_check(const struct ucred *peer,const struct lk_instance *fixed,
                           struct lk_instance *observed,lk_instance_reader reader,
                           void *opaque,int64_t until) {
    struct lk_instance current={0};
    if(lk_time_left(until)<0) return -1;
    if(!reader||peer->pid<=0||peer->uid) { errno=EPERM; return -1; }
    /* Do not read a replacement peer's process, let alone send to it. */
    if(fixed&&peer->pid!=fixed->pid) { errno=ESTALE; return -1; }
    if(reader((int64_t)peer->pid,&current,opaque)!=0) { errno=EIO; return -1; }
    if(lk_time_left(until)<0) return -1;
    if(!lki_valid(&current)||current.pid!=peer->pid) { errno=EIO; return -1; }
    if(fixed&&!lki_equal(fixed,&current)) { errno=ESTALE; return -1; }
    *observed=current;
    return 0;
}
