/* A-05 HOST ONLY. One joint owner: idle -> uncertain -> running -> closed.
 * Include after identity.inc. Providers remain explicit synthetic evidence.
 * No RPC installation, UID handoff, input publication, STOP or execution.
 * Serialize callers. An observer borrow ends on return; phase survives ONLY
 * until the original admission releases the entire locked resource chain. */
#ifndef LX06_RECOGNITION_EXTENSION_RUNNING_FIXTURE
#error "extension running owner is fixture-only"
#endif
#include "extension-running.generated.h"
enum rxr_phase { RXR_UNCERTAIN=1,RXR_RUNNING,RXR_CLOSED };
struct rec_extension_running {
    const struct rec_extension_launch *launch;
    const struct lk_job_info *job;
    int (*current)(const struct rec_extension_running *);
};
typedef int (*rec_extension_running_observer)(const struct rec_extension_running *,void *);
struct rec_extension_running_receipt {
    int attempted,start_returned,start_valid,entered,observer_result,current_failed;
};
struct rec_extension_running_call {
    struct rec_extension_identity_provider provider;
    rec_extension_running_observer observe;
    void *ctx;
    struct rec_extension_running_receipt *receipt;
};
struct rxr_work {
    struct rec_extension_running view;
    struct rec_extension_identity_provider provider;
    struct rec_extension_admission *admission;
    struct rec_extension_running_receipt receipt;
    struct lk_request submitted,canonical_request;
    struct lk_job_info canonical,exposed;
    struct lk_reply reply;
    char name[65];
    enum rxr_phase phase;
    int checking,borrowing;
    int cache_attempted; /* one private cache preparation per same-call identity */
};
static struct rxr_work *rxr_active;
static int rxr_current(const struct rec_extension_running *);
static void rxr_close(struct rxr_work *w) {
    w->phase=RXR_CLOSED;w->receipt.current_failed=1;errno=ECANCELED;
}
static int rxr_gate(const char *name,void *ctx) {
    struct rxr_work *w=ctx;
    if(w!=rxr_active||w->checking) return -1;
    w->checking=1;
    int bad=w->phase!=RXR_RUNNING||rec_extension_admission_active!=w->admission||
        strcmp(name,w->name)||memcmp(&w->submitted,&w->canonical_request,sizeof(w->submitted))||
        memcmp(&w->exposed,&w->canonical,sizeof(w->exposed))||rxr_original_scopes();
    struct lk_job_info fresh={0};
    if(!bad) {
        memset(&w->reply,0,sizeof(w->reply));
        bad=w->provider.status_evidence(&w->reply,w->provider.ctx)||
            memcmp(&w->submitted,&w->canonical_request,sizeof(w->submitted))||
            memcmp(&w->exposed,&w->canonical,sizeof(w->exposed))||
            rxr_original_scopes()||rxj_select(&w->reply,&w->submitted,&fresh)||
            memcmp(&fresh,&w->canonical,sizeof(fresh));
    }
    rec_owner_wipe(&fresh,sizeof(fresh));rec_owner_wipe(&w->reply,sizeof(w->reply));
    w->checking=0;
    if(bad) rxr_close(w);
    return bad?-1:0;
}
static void rxr_release(void *ctx) {
    struct rxr_work *w=ctx;
    assert(w==rxr_active&&w->admission==rec_extension_admission_active&&!w->borrowing);
    rxr_active=NULL;rec_owner_wipe(w,sizeof(*w));free(w);
}
static int rxr_source(struct rxr_work *w) {
    return !rxl_active||w->view.launch!=&rxl_active->view||
        w->view.job!=&w->exposed||w->view.current!=rxr_current||
        memcmp(&w->exposed,&w->canonical,sizeof(w->canonical))||
        memcmp(&w->submitted,&rxl_active->canonical,sizeof(w->submitted))||
        memcmp(&w->submitted,&rxl_active->exposed,sizeof(w->submitted));
}
static int rxr_current(const struct rec_extension_running *view) {
    struct rxr_work *w=rxr_active;
    if(!w||!w->borrowing||view!=&w->view||w->checking) return -1;
    if(w->phase!=RXR_RUNNING||rxr_source(w)||rxl_current(view->launch)) {
        rxr_close(w);return -1;
    }
    /* External status callbacks execute inside rxl_current. Recheck exposed
     * pointers/bytes afterward before the caller can use the borrowed view. */
    if(rxr_source(w)) {rxr_close(w);return -1;}
    return 0;
}
static int rec_extension_running_consume(const struct rec_extension_launch *launch,void *ctx) {
    struct rec_extension_running_call *call=ctx;
    struct rec_extension_admission *a=rec_extension_admission_active;
    if(rxr_active||rxj_active||!call||!call->observe||!call->receipt||
       !call->provider.start_evidence||!call->provider.status_evidence||!a||
       a->phase_gate||a->phase_release||!rxl_active||launch!=&rxl_active->view||
       rxl_active->identity_attempted||rxl_current(launch)) return -1;
    struct rxr_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    /* Snapshot all callback targets before allowing any external code. */
    rec_extension_running_observer observe=call->observe;void *observe_ctx=call->ctx;
    struct rec_extension_running_receipt *destination=call->receipt;
    w->view=(struct rec_extension_running){launch,&w->exposed,rxr_current};
    w->provider=call->provider;w->admission=a;w->receipt.observer_result=-1;
    w->phase=RXR_UNCERTAIN;w->borrowing=1;strcpy(w->name,a->name);
    memcpy(&w->submitted,&rxl_active->canonical,sizeof(w->submitted));
    memcpy(&w->canonical_request,&w->submitted,sizeof(w->submitted));
    rxr_active=w;rxl_active->identity_attempted=1;
    a->phase_gate=rxr_gate;a->phase_release=rxr_release;a->phase_ctx=w;
    int rc=-1;w->receipt.attempted=1;
    int result=w->provider.start_evidence(&w->submitted,&w->reply,w->provider.ctx);
    w->receipt.start_returned=!result;
    /* No upstream idle check between START and adopting its SAME-call reply.
     * Source and lock checks resume in RUNNING; observed uncertainty is final. */
    if(w->phase!=RXR_UNCERTAIN||a->failed||result||rxr_source(w)||
       rxj_select(&w->reply,&w->submitted,&w->canonical)||
       w->reply.pid!=w->canonical.pid||w->reply.start_ticks!=w->canonical.start_ticks) goto done;
    memcpy(&w->exposed,&w->canonical,sizeof(w->exposed));
    rec_owner_wipe(&w->reply,sizeof(w->reply));w->phase=RXR_RUNNING;
    w->receipt.start_valid=1;
    if(rxr_current(&w->view)) goto done;
    w->receipt.entered=1;
    w->receipt.observer_result=observe(&w->view,observe_ctx);
    int current=rxr_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(rc) rxr_close(w);
    w->borrowing=0;*destination=w->receipt;
    /* Do not revert to idle or free here: state/input/handoff still unwind
     * through this same admission. Even a failed attempt remains closed. */
    return rc;
}
