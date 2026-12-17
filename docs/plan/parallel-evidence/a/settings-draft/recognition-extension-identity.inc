/* A-05 HOST ONLY. Rehearse same-call START evidence against fresh STATUS.
 * Include after recognition-extension-launch.inc. Providers are synthetic;
 * no socket/RPC, actual START, STOP, UID handoff or execution authority.
 * The original idle admission is UNCHANGED: a real busy job still refuses.
 * Serialize callers. Every view is borrowed only during its observer. */
#ifndef LX06_RECOGNITION_EXTENSION_IDENTITY_FIXTURE
#error "extension identity is fixture-only"
#endif
#include "extension-identity.generated.h"
struct rec_extension_identity {
    const struct rec_extension_launch *launch;
    const struct lk_job_info *job;
    int (*current)(const struct rec_extension_identity *);
};
struct rec_extension_identity_provider {
    int (*start_evidence)(const struct lk_request *,struct lk_reply *,void *);
    int (*status_evidence)(struct lk_reply *,void *);
    void *ctx;
};
typedef int (*rec_extension_identity_observer)(const struct rec_extension_identity *,void *);
struct rec_extension_identity_receipt {
    int attempted,start_returned,start_valid,status_valid,entered,observer_result,current_failed;
};
struct rec_extension_identity_call {
    struct rec_extension_identity_provider provider;
    rec_extension_identity_observer observe;
    void *ctx;
    struct rec_extension_identity_receipt *receipt;
};
struct rxj_work {
    struct rec_extension_identity view;
    struct rec_extension_identity_provider provider;
    rec_extension_identity_observer observe;
    void *ctx;
    struct rec_extension_identity_receipt *destination;
    struct rec_extension_identity_receipt receipt;
    struct lk_job_info canonical,exposed;
    struct lk_request submitted;
    struct lk_reply reply;
    int checking,failed;
};
static struct rxj_work *rxj_active;
static int rxj_current(const struct rec_extension_identity *);
static int rxj_envelope(const struct lk_reply *r) {
    if(r->magic!=LK_MAGIC||r->error||r->safe_mode||r->jobs>LK_MAX_JOBS) return -1;
    for(unsigned i=0;i<r->jobs;i++) {
        if(!rxj_original_name(r->job[i].name)) return -1;
        for(unsigned j=0;j<i;j++) {
            /* UID zero may belong to several explicit root jobs. Reserved
             * UIDs and live process identities must not be shared by jobs. */
            if(!strcmp(r->job[i].name,r->job[j].name)||
               (r->job[i].pid>0&&r->job[i].pid==r->job[j].pid)||
               (r->job[i].uid&&r->job[i].uid==r->job[j].uid)) return -1;
        }
    }
    return 0;
}
static int rxj_select(const struct lk_reply *r,const struct lk_request *q,
        struct lk_job_info *out) {
    if(rxj_envelope(r)) return -1;
    for(unsigned i=0;i<r->jobs;i++) if(!strcmp(r->job[i].name,q->name)) {
        const struct lk_job_info *j=&r->job[i];
        /* pid_t on LX06 is signed 32-bit; zero/dead/overflow is never proof.
         * ticks is the original uint64_t ABI. Never truncate it to compare. */
        if(j->pid<=1||j->pid>INT32_MAX||!j->start_ticks||
           ((q->flags&LK_ROOT)?j->uid!=0:
             (j->uid<LK_UID_BASE||j->uid>=LK_UID_BASE+LK_MAX_SLOTS))) return -1;
        /* Retain only identity, not counters, padding or daemon reason text. */
        memset(out,0,sizeof(*out));
        strcpy(out->name,j->name);out->pid=j->pid;
        out->start_ticks=j->start_ticks;out->uid=j->uid;
        return 0;
    }
    return -1;
}
static int rxj_source(struct rxj_work *w) {
    /* Identity comparisons precede dereferencing observer-controlled pointers. */
    return !rxl_active||w->view.launch!=&rxl_active->view||
        w->view.job!=&w->exposed||w->view.current!=rxj_current||
        memcmp(&w->canonical,&w->exposed,sizeof(w->canonical))||
        memcmp(&w->submitted,&rxl_active->canonical,sizeof(w->submitted))||
        rxl_current(w->view.launch);
}
static int rxj_guard(struct rxj_work *w) {
    if(w!=rxj_active||w->checking||w->failed||!w->receipt.start_valid) return -1;
    w->checking=1;
    int bad=rxj_source(w);
    struct lk_job_info fresh={0};
    if(!bad) {
        memset(&w->reply,0,sizeof(w->reply));
        bad=w->provider.status_evidence(&w->reply,w->provider.ctx)||
            rxj_source(w)||rxj_select(&w->reply,&w->submitted,&fresh)||
            memcmp(&fresh,&w->canonical,sizeof(fresh));
    }
    rec_owner_wipe(&fresh,sizeof(fresh));rec_owner_wipe(&w->reply,sizeof(w->reply));
    w->checking=0;
    if(bad) {w->failed=1;w->receipt.current_failed=1;errno=ECANCELED;}
    else w->receipt.status_valid=1;
    return bad?-1:0;
}
static int rxj_current(const struct rec_extension_identity *view) {
    return !rxj_active||view!=&rxj_active->view?-1:rxj_guard(rxj_active);
}
static int rec_extension_identity_consume(const struct rec_extension_launch *launch,void *ctx) {
    struct rec_extension_identity_call *call=ctx;
    if(rxj_active||!call||!call->observe||!call->receipt||
       !call->provider.start_evidence||!call->provider.status_evidence||
       !rxl_active||launch!=&rxl_active->view||rxl_active->identity_attempted||
       rxl_current(launch)) return -1;
    struct rxj_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->view=(struct rec_extension_identity){launch,&w->exposed,rxj_current};
    w->provider=call->provider;w->observe=call->observe;w->ctx=call->ctx;
    w->destination=call->receipt;w->receipt.observer_result=-1;
    memcpy(&w->submitted,&rxl_active->canonical,sizeof(w->submitted));
    rxj_active=w;rxl_active->identity_attempted=1;int rc=-1;
    if(rxj_source(w)) goto done;
    /* One direct callback invocation. A lost/error reply is unconfirmed and
     * consumes the attempt. No retry, by-name STOP or guessed identity. */
    w->receipt.attempted=1;
    int result=w->provider.start_evidence(&w->submitted,&w->reply,w->provider.ctx);
    w->receipt.start_returned=!result;
    if(rxj_source(w)) {w->receipt.current_failed=1;goto done;}
    if(result||rxj_select(&w->reply,&w->submitted,&w->canonical)||
       w->reply.pid!=w->canonical.pid||w->reply.start_ticks!=w->canonical.start_ticks) goto done;
    w->receipt.start_valid=1;memcpy(&w->exposed,&w->canonical,sizeof(w->exposed));
    rec_owner_wipe(&w->reply,sizeof(w->reply));
    if(rxj_guard(w)) goto done;
    w->receipt.entered=1;
    w->receipt.observer_result=w->observe(&w->view,w->ctx);
    int current=rxj_guard(w);
    rc=w->receipt.observer_result||current?-1:0;
done:
    *w->destination=w->receipt;rxj_active=NULL;
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
