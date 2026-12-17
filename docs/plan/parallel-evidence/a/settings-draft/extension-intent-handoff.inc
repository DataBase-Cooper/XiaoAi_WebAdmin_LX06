/* HOST ONLY / PROVISIONAL(P-20261113-2048-A, P-20261113-2110-A).
 * Same-owner source advancement after the original durable intent write.
 * No production entry, new storage, START retry, recovery or retirement API. */
#ifndef LX06_EXTENSION_INTENT_HANDOFF_FIXTURE
#error "extension intent handoff is fixture-only"
#endif
#include "handoff-intent-types.generated.h"
extern int rkd_config(int,int (*)(const void *,size_t,void *),void *);
extern int rkd_value(int);
static int rkh_capture_merge(const char *,char [CFG_BYTES+1],void *);
#include "handoff-intent-store.generated.h"
struct rkh_work {
    struct rki_owner store;
    struct rec_unbind_work *op;
    struct rxr_work *phase;
    struct rec_extension_admission *admission;
    struct ctl_revision *loaded;
    char expected[CFG_BYTES+1],prior[CFG_BYTES+1];
    int present,captured,checking,advanced;
};
static struct rkh_work *rkh_active;

/* The original admission is temporarily borrowed ONLY while the original
 * full source guard runs, before START. Public running/current/cancel entry
 * points remain blocked by phase->checking and rkd.busy throughout. */
static int rkh_idle_gate(const char *name,void *ctx) {
    struct rkh_work *h=ctx;
    if(h!=rkh_active||!h->checking||h->admission!=rec_extension_admission_active||
       h->phase!=rxr_active||!h->phase->checking||h->phase->phase!=RXR_UNCERTAIN||
       !h->phase->borrowing||rkd_value(0)!=1||!rkd_value(3)||
       strcmp(name,h->phase->name)) return -1;
    return rex_original_admission(name); /* original STATUS, fixed peer/budget */
}
static int rkh_current(void *ctx) {
    struct rkh_work *h=ctx;
    if(h!=rkh_active||h->checking||h->op!=rec_unbind_active||
       h->phase!=rxr_active||h->admission!=rec_extension_admission_active||
       h->op->owner.compare_loaded!=h->loaded||!h->loaded->record_ready||
       h->loaded->record_present!=h->present||strcmp(h->loaded->record,h->prior)||
       h->admission->failed||h->admission->phase_gate!=rxr_gate||
       h->admission->phase_ctx!=h->phase||!h->phase->checking||
       h->phase->phase!=RXR_UNCERTAIN||!h->phase->borrowing||rxr_source(h->phase)) return -1;
    h->checking=1;
    h->admission->phase_gate=rkh_idle_gate;h->admission->phase_ctx=h;
    /* Reuse the complete original locked chain, including held input/state,
     * source script, wake/catalog roots and external dependency callbacks. */
    int rc=rxl_current(h->phase->view.launch);
    int changed=h->admission->phase_gate!=rkh_idle_gate||h->admission->phase_ctx!=h;
    h->admission->phase_gate=rxr_gate;h->admission->phase_ctx=h->phase;
    h->checking=0;
    if(rc||changed||rxr_source(h->phase)) {h->admission->failed=1;return -1;}
    return 0;
}
static int rkh_capture_merge(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct rkh_work *h=rkh_active;
    if(!h||ctx==NULL||h->captured||strcmp(current,h->prior)||rki_merge(current,next,ctx)) return -1;
    strcpy(h->expected,next);h->captured=1;return 0;
}
static int rkh_writer(const void *bytes,size_t size,void *ctx) {
    (void)ctx;
    struct rec_unbind_work *op=rec_unbind_active;
    struct rxr_work *phase=rxr_active;
    struct rec_extension_admission *a=rec_extension_admission_active;
    if(rkh_active||!op||!phase||!a||!op->owner.compare_loaded||
       !op->owner.compare_loaded->record_ready||!op->owner.compare_loaded->record||
       size!=sizeof(struct rkd_intent)||!bytes) return 1;
    struct rkh_work *h=calloc(1,sizeof(*h));if(!h) return 1;
    h->op=op;h->phase=phase;h->admission=a;h->loaded=op->owner.compare_loaded;
    h->present=op->owner.current_present;strcpy(h->prior,op->owner.current);
    h->store=(struct rki_owner){op->owner.store,op->owner.lock,op->owner.name,rkh_current,h,0,0};
    rkh_active=h;
    int rc=rki_writer(bytes,size,&h->store);
    if(!rc) {
        char actual[CFG_BYTES+1];
        /* Do not adopt whatever happens to be on disk. Only THIS merger's
         * complete candidate, durable return, original lock and loaded owner. */
        if(!h->captured||cfg_store_lock_valid(h->store.dir,h->store.lock)||
           cfg_store_read(h->store.dir,h->store.script,actual)!=1||strcmp(actual,h->expected)) rc=2;
        else {
            strcpy(op->owner.current,h->expected);op->owner.current_present=1;
            if(rkh_current(h)) {
                strcpy(op->owner.current,h->prior);op->owner.current_present=h->present;rc=2;
            } else {
                strcpy(op->owner.committed_record,h->expected);
                strcpy(h->loaded->record,h->expected);h->loaded->record_present=1;h->advanced=1;
            }
        }
        rki_wipe(actual,sizeof(actual));
    }
    if(rc) {
        /* No rollback of durable or uncertain bytes. Refusal never retires
         * pending responsibility; the caller cannot reload and retry START. */
        h->loaded->record_ready=0;a->failed=1;
    }
    rkh_active=NULL;rki_wipe(h,sizeof(*h));free(h);return rc;
}
static int rkh_arm(void) {return rkd_config(1,rkh_writer,NULL);}
