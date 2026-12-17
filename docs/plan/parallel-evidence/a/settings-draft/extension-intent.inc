/* HOST ONLY / PROVISIONAL(P-20261113-2048-A). Owner-supplied persistence
 * seam, not a disk codec, result inbox, execution receipt or recovery API. */
#ifndef LX06_EXTENSION_INTENT_FIXTURE
#error "extension intent is fixture-only"
#endif
int rxb_current(void);
enum { RKD_IDLE=0,RKD_WRITING,RKD_COMMITTED,RKD_REJECTED,RKD_UNCERTAIN };
/* Private in-process ABI only. Never fwrite this host layout to disk. */
struct rkd_intent {
    uint32_t version;
    int64_t deadline_ms;
    struct lk_instance keeper;
    struct lk_request start;
};
typedef int (*rkd_writer)(const void *,size_t,void *);
static struct {
    int enabled,state,calls,error,busy;
    rkd_writer write;
    void *ctx;
    struct rkd_intent canonical,borrowed;
} rkd;
static int rkd_without_responsibility(void) {
    if(!rkd.enabled) return 0;
    errno=EACCES;return -1;
}
int rkd_config(int enabled,rkd_writer write,void *ctx) {
    if(rkd.busy||rkc.pending||rks.active) {errno=EBUSY;return -1;}
    if((enabled!=0&&enabled!=1)||(enabled&&!write)||(!enabled&&(write||ctx))) {
        errno=EINVAL;return -1;
    }
    memset(&rkd,0,sizeof(rkd));rkd.enabled=enabled;rkd.write=write;rkd.ctx=ctx;
    return 0;
}
static int rkd_fail(int state,int error) {
    rkd.state=state;rkd.error=error;errno=error;return -1;
}
static int rkd_before_start(void) {
    if(!rkd.enabled) return 0; /* Historical fixtures keep their old behavior. */
    if(rkd.busy) {errno=EBUSY;return -1;}
    if(rkd.state!=RKD_IDLE) {errno=EALREADY;return -1;}
    if(!rkc.enabled||!rkc.pending||rkc.has_job||!rks.active||!rks.has_source||
       rks.failed||!lki_equal(&rkc.keeper,&rks.fixed))
        return rkd_fail(RKD_REJECTED,EACCES);
    if(rxb_current()) return rkd_fail(RKD_REJECTED,errno);
    memset(&rkd.canonical,0,sizeof(rkd.canonical));
    rkd.canonical.version=1;rkd.canonical.deadline_ms=rxb.until;
    rkd.canonical.keeper=rkc.keeper;
    rkd.canonical.start=rkc.start;rkd.borrowed=rkd.canonical;
    rkd_writer write=rkd.write;void *ctx=rkd.ctx;
    rkd.busy=1;rkd.state=RKD_WRITING;rkd.calls++;
    int result=write(&rkd.borrowed,sizeof(rkd.borrowed),ctx);
    int changed=memcmp(&rkd.borrowed,&rkd.canonical,sizeof(rkd.borrowed))||
        memcmp(&rkc.start,&rkd.canonical.start,sizeof(rkc.start))||
        !lki_equal(&rkc.keeper,&rkd.canonical.keeper);
    /* The callback may not retain the borrow. Nothing secret is logged. */
    memset(&rkd.borrowed,0,sizeof(rkd.borrowed));
    memset(&rkd.canonical,0,sizeof(rkd.canonical));rkd.busy=0;
    if(changed) return rkd_fail(RKD_UNCERTAIN,ESTALE);
    if(result==1) return rkd_fail(RKD_REJECTED,ECANCELED);
    if(result==2) return rkd_fail(RKD_UNCERTAIN,EIO);
    if(result!=0) return rkd_fail(RKD_UNCERTAIN,EPROTO);
    rkd.state=RKD_COMMITTED; /* Only the trusted writer's assertion. */
    /* A slow writer never grants a fresh business budget. The stored intent
     * may now exist, but expiration still forbids START and keeps pending. */
    if(rxb_current()) {rkd.error=errno;return -1;}
    return 0;
}
int rkd_value(int key) {
    switch(key) {
    case 0:return rkd.state;case 1:return rkd.calls;case 2:return rkd.error;
    case 3:return rkd.busy;case 4:return rkd.enabled;default:assert(0);return -1;
    }
}
