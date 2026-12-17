/* HOST ONLY / existing PROVISIONAL(P-20261113-2110-A/2205-A).
 * Exact record advancement inside the ORIGINAL synchronous mutation borrow.
 * No new writer/parser/lock, recovery, retirement or production registration. */
#ifndef LX06_EXTENSION_MUTATION_ADVANCE_FIXTURE
#error "mutation advancement is fixture-only"
#endif
struct rka_receipt { int attempted,writer_result,advanced; };
struct rka_work {
    const struct rkm_view *view;
    char next[CFG_BYTES+1];
};
static struct rka_work *rka_active;
static int rka_guard(void *ctx) {
    struct rka_work *a=ctx;
    return a!=rka_active||!rkm_active?-1:rkm_current(a->view);
}
static int rka_edit(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct rka_work *a=ctx;
    if(rka_guard(a)||strcmp(current,rkm_active->expected)) return -1;
    memcpy(next,a->next,strlen(a->next)+1);return 0;
}
/* Owner supplies the COMPLETE encoded postimage BEFORE the writer. Only the
 * original writer's definite success, followed by exact readback under the
 * SAME lock and unchanged external owner gate, permits a later stage.
 * 0=advanced; -1=stop. receipt preserves the original writer result even when
 * readback/dependencies subsequently fail. 1 (rename/fsync uncertain) NEVER
 * advances. Failure poisons the current borrow; no retry/rollback here.
 * This advances the target RECORD only: script/root/catalog changes still
 * need their own owner-approved handoff and must fail the external guard. */
static int rka_save(const struct rkm_view *view,const char *next,size_t length,
                    struct rka_receipt *receipt) {
    struct rkm_work *w=rkm_active;
    /* Compare opaque pointer identities before any public view dereference. */
    if(!w||view!=&w->view) return -1;
    if(rka_active||!next||!receipt||!length||length>CFG_BYTES||
       memchr(next,0,length)||rkm_current(view)) {w->failed=1;return -1;}
    struct rka_work *a=calloc(1,sizeof(*a));
    if(!a) {w->failed=1;return -1;}
    a->view=view;memcpy(a->next,next,length);a->next[length]=0;
    /* ORIGINAL strict codec validates JSON/strings and refuses any pending
     * v1/v2 responsibility. Never insert/erase an envelope through this seam. */
    if(rkm_classify(a->next)) {
        w->failed=1;rki_wipe(a,sizeof(*a));free(a);return -1;
    }
    rka_active=a;
    /* ORIGINAL writer does not create an absent record on byte-identical
     * no-op (the absent reader projects "{}"). Pin that presence BEFORE IO. */
    int next_present=strcmp(w->expected,a->next)?1:w->source.present;
    struct rka_receipt result={1,-1,0};
    result.writer_result=cfg_store_guarded_locked(w->source.dir,w->source.lock,
                                                 w->name,rka_edit,rka_guard,a);
    if(!result.writer_result&&!w->failed) {
        /* Do not adopt whatever happens to be on disk: retain the preselected
         * postimage, then let ORIGINAL snapshot+owner+snapshot verify it. */
        memcpy(w->expected,a->next,length+1);w->source.present=next_present;
        if(!rkm_current(view)) result.advanced=1;
    }
    if(!result.advanced) w->failed=1;
    rka_active=NULL;rki_wipe(a,sizeof(*a));free(a);*receipt=result;
    return result.advanced?0:-1;
}
