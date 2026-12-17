/* A-05 HOST ONLY. Read-only state observation inside the SAME UID grant.
 * No writer/exec/exit inference, pathname adoption or persistent receipt.
 * Current owner deliberately rejects changed state; future runner output
 * needs a separate irreversible owner transition before this can consume it. */
#ifndef LX06_RECOGNITION_EXTENSION_OUTPUT_FIXTURE
#error "extension output observation is fixture-only"
#endif
struct rxo_decoded {
    int running,exitcode,values_updated;
    size_t length;
    char event[EXT_EVENT_CAP+1];
};
#include "extension-output-decoder.generated.h"
struct rec_extension_output {
    const struct rec_extension_state_access *state;
    const char *event;
    size_t length;
    int running,exitcode,values_updated;
    int (*current)(const struct rec_extension_output *);
};
struct rec_extension_output_receipt {
    int attempted,read,valid,entered,observer_result,current_failed;
};
typedef int (*rec_extension_output_observer)(const struct rec_extension_output *,void *);
struct rxo_work {
    struct rec_extension_output view;
    struct rec_extension_output_receipt receipt;
    struct rxo_decoded canonical;
    const struct rec_extension_state_access *state;
    struct rxsa_work *owner;
    char raw[EXT_EVENT_CAP+256],event[EXT_EVENT_CAP+1];
    int checking,failed;
};
static struct rxo_work *rxo_active;
static int rxo_current(const struct rec_extension_output *);
static void rxo_fail(struct rxo_work *w) {
    w->failed=1;w->receipt.current_failed=1;rxsa_fail(w->owner);errno=ECANCELED;
}
static int rxo_view(struct rxo_work *w,const struct rec_extension_output *view) {
    return rxsa_active!=w->owner||view->state!=w->state||view->event!=w->event||
        view->length!=w->canonical.length||view->running!=w->canonical.running||
        view->exitcode!=w->canonical.exitcode||view->values_updated!=w->canonical.values_updated||
        view->current!=rxo_current||memcmp(w->event,w->canonical.event,sizeof(w->event));
}
static int rxo_current(const struct rec_extension_output *view) {
    struct rxo_work *w=rxo_active;
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=rxo_view(w,view)||rxsa_current(w->state)||rxo_view(w,view);
    w->checking=0;if(bad) rxo_fail(w);return bad?-1:0;
}
static int rec_extension_output_consume(const struct rec_extension_state_access *state,
        rec_extension_output_observer observe,void *ctx,struct rec_extension_output_receipt *receipt) {
    if(rxo_active||!observe||!receipt||rxsa_current(state)||rxsa_active->output_attempted) return -1;
    struct rxo_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->state=state;w->owner=rxsa_active;w->owner->output_attempted=1;
    w->receipt.attempted=1;w->receipt.observer_result=-1;rxo_active=w;
    size_t length=w->owner->state->length;int rc=-1;
    /* Borrow the ORIGINAL creation fd. Full stat/name/bytes and same-job
     * identity are verified before and after this exact, bounded pread. */
    if(!length||length>=sizeof(w->raw)-1||
       ctl_pread_exact(w->owner->held,w->raw,length,0)||
       memcmp(w->raw,w->owner->state->bytes,length)||rxsa_current(state)) goto done;
    w->receipt.read=1;
    if(rxo_decode(w->raw,(ssize_t)length,&rxt_active->cache->schema,&w->canonical)||
       rxsa_current(state)) goto done;
    w->receipt.valid=1;memcpy(w->event,w->canonical.event,sizeof(w->event));
    w->view=(struct rec_extension_output){state,w->event,w->canonical.length,
        w->canonical.running,w->canonical.exitcode,w->canonical.values_updated,rxo_current};
    if(rxo_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rxo_current(&w->view);
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(rc) rxo_fail(w);
    *receipt=w->receipt;rxo_active=NULL;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
