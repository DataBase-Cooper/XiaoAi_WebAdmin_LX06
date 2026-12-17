/* HOST ONLY / PROVISIONAL(P-20261113-2205-A). Serialized same-call association.
 * No production entry, recovery, replay, STOP, file deletion or retirement. */
#ifndef LX06_EXTENSION_JOB_HANDOFF_FIXTURE
#error "extension job handoff is fixture-only"
#endif
extern int rkg_snapshot(const struct lk_request *,const struct lk_job_info *,void *,size_t);
static int rkg_capture_merge(const char *,char [CFG_BYTES+1],void *);
#include "handoff-job-store.generated.h"
enum { RKG_IDLE=0,RKG_WRITING,RKG_COMMITTED,RKG_REJECTED,RKG_UNCERTAIN };
static struct { int enabled,state,calls,error,busy; } rkg;
struct rkg_work {
    struct rkj_owner store;
    struct rkd_intent intent;
    struct lk_job_info job;
    struct rec_unbind_work *op;
    struct rxr_work *phase;
    struct rec_extension_admission *admission;
    struct ctl_revision *loaded;
    char prior[CFG_BYTES+1],expected[CFG_BYTES+1];
    int checking,captured;
};
static struct rkg_work *rkg_active;

static int rkg_same(struct rkg_work *h) {
    struct rkd_intent v={0};
    int bad=rkg_snapshot(&h->phase->canonical_request,&h->phase->canonical,&v,sizeof(v))||
        memcmp(&v,&h->intent,sizeof(v))||memcmp(&h->job,&h->phase->canonical,sizeof(h->job));
    rki_wipe(&v,sizeof(v));return bad?-1:0;
}
static int rkg_running_gate(const char *name,void *ctx) {
    struct rkg_work *h=ctx;
    if(h!=rkg_active||!rkg.busy||!h->checking||h->phase!=rxr_active||
       h->admission!=rec_extension_admission_active||!h->phase->checking||
       h->phase->phase!=RXR_RUNNING||!h->phase->borrowing||strcmp(name,h->phase->name)) return -1;
    /* Delegate to the ORIGINAL running gate. It raises checking before any
     * external callback; there is no callback in either transfer gap. Public
     * current/cancel/observe remain closed during every external call. */
    h->phase->checking=0;
    int rc=rxr_gate(name,h->phase);
    h->phase->checking=1;return rc;
}
static int rkg_current(void *ctx) {
    struct rkg_work *h=ctx;
    if(h!=rkg_active||h->checking||!rkg.busy||h->op!=rec_unbind_active||
       h->phase!=rxr_active||h->admission!=rec_extension_admission_active||
       h->op->owner.compare_loaded!=h->loaded||!h->loaded->record_ready||
       h->loaded->record_present!=1||strcmp(h->loaded->record,h->prior)||
       h->admission->failed||h->admission->phase_gate!=rxr_gate||
       h->admission->phase_ctx!=h->phase||!h->phase->checking||
       h->phase->phase!=RXR_RUNNING||!h->phase->borrowing||rxr_source(h->phase)||rkg_same(h)) return -1;
    h->checking=1;h->admission->phase_gate=rkg_running_gate;h->admission->phase_ctx=h;
    int rc=rxl_current(h->phase->view.launch);
    int changed=h->admission->phase_gate!=rkg_running_gate||h->admission->phase_ctx!=h;
    h->admission->phase_gate=rxr_gate;h->admission->phase_ctx=h->phase;h->checking=0;
    if(rc||changed||rxr_source(h->phase)||rkg_same(h)) {h->admission->failed=1;return -1;}
    return 0;
}
static int rkg_capture_merge(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct rkg_work *h=rkg_active;
    if(!h||!ctx||h->captured||strcmp(current,h->prior)||rkj_merge(current,next,ctx)) return -1;
    strcpy(h->expected,next);h->captured=1;return 0;
}
static int rkg_after_capture(void) {
    if(!rkg.enabled) return 0; /* All historical fixtures keep their behavior. */
    if(rkg.busy||rkg.calls||rkg.state!=RKG_IDLE) {errno=EALREADY;return -1;}
    rkg.calls=1;rkg.busy=1;rkg.state=RKG_WRITING;
    struct rec_unbind_work *op=rec_unbind_active;
    struct rxr_work *phase=rxr_active;
    struct rec_extension_admission *a=rec_extension_admission_active;
    struct rkg_work *h=calloc(1,sizeof(*h));int rc=1,error=EACCES;
    if(!h||!op||!phase||!a||!op->owner.compare_loaded||
       !op->owner.compare_loaded->record_ready||!op->owner.current_present||
       rkg_snapshot(&phase->canonical_request,&phase->canonical,&h->intent,sizeof(h->intent))) goto done;
    h->op=op;h->phase=phase;h->admission=a;h->loaded=op->owner.compare_loaded;
    h->job=phase->canonical;strcpy(h->prior,op->owner.current);
    h->store.store=(struct rki_owner){op->owner.store,op->owner.lock,op->owner.name,rkg_current,h,0,0};
    h->store.expected=h->prior;h->store.intent=&h->intent;h->store.same_call_job=&h->job;
    rkg_active=h;rc=rkj_associate(&h->store);error=errno;
    if(!rc) {
        char actual[CFG_BYTES+1];
        if(!h->captured||cfg_store_lock_valid(h->store.store.dir,h->store.store.lock)||
           cfg_store_read(h->store.store.dir,h->store.store.script,actual)!=1||strcmp(actual,h->expected)) rc=2;
        else {
            strcpy(op->owner.current,h->expected);
            if(rkg_current(h)) {strcpy(op->owner.current,h->prior);rc=2;}
            else {
                strcpy(op->owner.committed_record,h->expected);
                strcpy(h->loaded->record,h->expected);h->loaded->record_present=1;
            }
        }
        rki_wipe(actual,sizeof(actual));
        if(rc) error=ESTALE;
    }
done:
    rkg.state=rc==0?RKG_COMMITTED:rc==1?RKG_REJECTED:RKG_UNCERTAIN;
    if(rc) {
        rkg.error=error?error:EIO;
        if(op&&op->owner.compare_loaded) op->owner.compare_loaded->record_ready=0;
        if(a) a->failed=1;
        /* Keep both original pending and same-call job, even if the v2 save
         * was refused or ambiguous. No rollback, fresh lookup or retry. */
    }
    rkg_active=NULL;
    if(h) {rki_wipe(h,sizeof(*h));free(h);}
    rkg.busy=0;if(rc) errno=rkg.error;return rc?-1:0;
}
static int rkg_arm(void) {
    if(rkg.busy||rxr_active||rkh_arm()) return -1;
    memset(&rkg,0,sizeof(rkg));rkg.enabled=1;return 0;
}
