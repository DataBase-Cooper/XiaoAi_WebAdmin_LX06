/* HOST ONLY / PROVISIONAL(P-20261113-2110-A/2205-A).
 * Original-lock participant for forget/reupload/uninstall. No writer, parser,
 * recovery, retirement, job lookup or production registration. */
#ifndef LX06_EXTENSION_MUTATION_GATE_FIXTURE
#error "extension mutation gate is fixture-only"
#endif
enum { RKM_FORGET=1,RKM_UPLOAD,RKM_UNINSTALL };
struct rkm_source {
    int dir,lock,present;
    const char *script,*expected;
    /* Mandatory original owner gate: roots, script, cancellation AND all
     * live/unrecorded responsibility. Zero only when that whole gate is clear.
     * Absence of this record alone is never a global recovery certificate. */
    cfg_record_guard guard;
    void *guard_ctx;
};
struct rkm_view {
    int operation;
    const char *script;
    int (*current)(const struct rkm_view *);
};
struct rkm_receipt {
    int entered,result,pending_version,refused;
};
typedef int (*rkm_mutation)(const struct rkm_view *,void *);
struct rkm_work {
    struct rkm_source source;
    struct rkm_view view;
    char name[65],canonical_name[65],expected[CFG_BYTES+1],observed[CFG_BYTES+1];
    int operation,checking,failed,pending_version;
};
static struct rkm_work *rkm_active;
static int rkm_current(const struct rkm_view *);
/* The ORIGINAL codecs decide absent/v1/v2/invalid. Do not inspect deadlines,
 * infer completion, expose recovered identities, or add a second parser. */
static int rkm_classify(const char *record) {
    struct rkj_record *v=calloc(1,sizeof(*v));
    if(!v) return -1;
    int found=rki_from_record(record,&v->intent);
    int result=found==0?0:found==1?1:rkj_from_record(record,v)==1?2:-1;
    rki_wipe(v,sizeof(*v));free(v);return result;
}
static int rkm_snapshot(struct rkm_work *w) {
    if(cfg_store_lock_valid(w->source.dir,w->source.lock)) return -1;
    int present=cfg_store_read(w->source.dir,w->name,w->observed);
    if(present<0||present!=w->source.present||strcmp(w->expected,w->observed)||
       cfg_store_lock_valid(w->source.dir,w->source.lock)) return -1;
    int version=rkm_classify(w->observed);
    if(version) {
        w->pending_version=version;
        errno=version>0?EBUSY:EPROTO;return -1;
    }
    return 0;
}
static int rkm_current(const struct rkm_view *view) {
    struct rkm_work *w=rkm_active;
    /* Check identity before dereferencing caller-controlled/expired pointers. */
    if(!w||view!=&w->view) {errno=EINVAL;return -1;}
    if(w->checking||w->failed) {w->failed=1;errno=ECANCELED;return -1;}
    w->checking=1;
    int bad=w->view.operation!=w->operation||w->view.script!=w->name||
        w->view.current!=rkm_current||memcmp(w->name,w->canonical_name,sizeof(w->name))||
        rkm_snapshot(w)||w->source.guard(w->source.guard_ctx)||rkm_snapshot(w)||w->failed;
    /* A dependency callback can alter the public view. */
    if(w->view.operation!=w->operation||w->view.script!=w->name||w->view.current!=rkm_current||
       memcmp(w->name,w->canonical_name,sizeof(w->name))) bad=1;
    w->checking=0;
    if(bad) {w->failed=1;return -1;}
    return 0;
}
/* Caller already holds the ORIGINAL lock. No acquire/close/unlock, new store,
 * mutation or retry here. 0 means callback ran, with its exact result preserved
 * (including partial/uncertain/error). -2 means pending v1/v2; -1 other refusal.
 * No post-commit check can turn a callback result into permission to retry.
 * A multi-step owner MUST call current before EACH original mutation.
 * Intentional record changes invalidate this borrow for subsequent stages;
 * source advancement/multi-stage handler composition is not provided here. */
static int rkm_run(const struct rkm_source *source,int operation,rkm_mutation mutate,
                   void *ctx,struct rkm_receipt *receipt) {
    if(rkm_active||!source||!source->script||!source->expected||!source->guard||
       !mutate||!receipt||operation<RKM_FORGET||operation>RKM_UNINSTALL||
       (source->present!=0&&source->present!=1)||
       strnlen(source->script,65)>64||!settings_name(source->script)||
       strnlen(source->expected,CFG_BYTES+1)>CFG_BYTES) {errno=EINVAL;return -1;}
    struct rkm_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->source=*source;strcpy(w->name,source->script);strcpy(w->canonical_name,source->script);
    strcpy(w->expected,source->expected);
    w->source.script=w->name;w->source.expected=w->expected;w->operation=operation;
    w->view=(struct rkm_view){operation,w->name,rkm_current};
    struct rkm_receipt result={0,0,0,0};int rc=-1;
    rkm_active=w;
    if(rkm_current(&w->view)) {
        result.pending_version=w->pending_version;result.refused=1;
        rc=w->pending_version>0?-2:-1;
    } else {
        result.entered=1;result.result=mutate(&w->view,ctx);rc=0;
    }
    rkm_active=NULL;*receipt=result;
    rki_wipe(w,sizeof(*w));free(w);return rc;
}
