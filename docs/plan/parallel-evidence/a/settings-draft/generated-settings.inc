/* Host-only composition after the original helper/recognition record TU.
 * Same reader, generator verification, complete record, overlay and matcher.
 * No new disk/wire field, parser, writer, caps validator or launch permission. */
#ifndef LX06_GENERATED_SETTINGS_FIXTURE
#error "generated settings composition is fixture-only"
#endif
static int gs_validate_cfg(const struct cfg *);
#include "generated-settings-verifier.generated.h"

static int gs_validate_cfg(const struct cfg *c) {
    struct cfg_metadata metadata;struct cfg_bridge_app app;
    if(cfg_metadata_view(c,&metadata)) return -1;
    for(size_t a=0;a<c->app_count;a++)
        if(cfg_bridge_app_view(c,c->apps[a],CFG_SESSION_SILENT,&app)) return -1;
    return 0;
}

struct gs_expected {
    const char *app;
    const struct gen_field *fields;
    size_t field_count;
    const struct gen_candidate *candidates;
    size_t candidate_count;
};
struct gs_object {
    struct cfg defaults;
    struct gen_summary declaration;
    struct rec_record *effective;
    struct stat source;
};
static void gs_close(struct gs_object *o) {
    if(!o) return;
    rec_record_close(o->effective);
    volatile unsigned char *p=(void *)o;
    for(size_t i=0;i<sizeof(*o);i++) p[i]=0;
    free(o);
}
/* Immutable header-only fd and complete record are supplied by the owner.
 * Output owns all effective strings; expected arrays are only borrowed here.
 * Header parsed once, then the ORIGINAL full verifier consumes that cfg.
 * This is a snapshot, not a pathname lease or permission to execute. */
static int gs_open(int fd,const char *record,size_t record_bytes,const char *field,
        const struct gs_expected *expected,rec_resolve_prompt resolve,
        rec_model_ready ready,void *ctx,struct gs_object **out) {
    if(!expected||!out||!record||record_bytes>CFG_BYTES||
            strnlen(record,record_bytes+1)!=record_bytes) return CFG_INVALID;
    struct gs_object *o=calloc(1,sizeof(*o));
    if(!o) return CFG_CAPACITY;
    int rc=CFG_INVALID;struct stat after;
    if(fstat(fd,&o->source)||!S_ISREG(o->source.st_mode)) goto done;
    rc=decl_read_fd(fd,&o->defaults);
    if(rc) goto done;
    rc=gs_verify_cfg(&o->defaults,expected->app,expected->fields,expected->field_count,
        expected->candidates,expected->candidate_count,&o->declaration);
    if(rc) goto done;
    rc=rec_record_open(&o->defaults,record,field,expected->app,resolve,ready,ctx,&o->effective);
    if(rc) goto done;
    /* Preserve the original public-view syntax checks without serializing
     * 42KiB of defaults into an 8192B public buffer or persistence record. */
    rc=CFG_INVALID;
    if(gs_validate_cfg(&o->effective->cfg)) goto done;
    if(fstat(fd,&after)||!same_file(&o->source,&after)) goto done;
    *out=o;o=NULL;rc=CFG_OK;
done:
    gs_close(o);return rc;
}
enum gs_operation { GS_POLICY=0,GS_CTL_SAVE,GS_CTL_RESTORE,GS_REUPLOAD };
struct gs_edit {
    int fd;
    enum gs_operation operation;
    int dir,lock;
    const char *script,*current;
    const struct rkm_view *view;
    const char *field,*policy;
    const struct gs_expected *expected;
    rec_resolve_prompt resolve;
    rec_model_ready ready;
    cfg_record_guard owner;
    void *ctx;
    struct gs_object *object;
};
static int gs_current(struct gs_edit *e) {
    struct stat st;
    return !e->object||fstat(e->fd,&st)||!same_file(&e->object->source,&st)?-1:0;
}
static int gs_edit_record(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct gs_edit *e=ctx;
    if(!e->view||strcmp(current,e->current)||e->view->current(e->view)||
            gs_open(e->fd,current,strlen(current),e->field,e->expected,
            e->resolve,e->ready,e->ctx,&e->object)) return -1;
    int rc=-1;
    if(e->operation==GS_POLICY)
        rc=rec_record_merge(&e->object->defaults,current,e->field,e->expected->app,
            e->policy,e->resolve,e->ready,e->ctx,next);
    else if(e->operation==GS_REUPLOAD) {strcpy(next,current);rc=0;}
    else {
        struct ctl_edit *edit=calloc(1,sizeof(*edit));
        if(edit) {
            edit->defaults=e->object->defaults;edit->restoring=e->operation==GS_CTL_RESTORE;
            if(!ctl_request_bytes(edit,e->policy,strlen(e->policy)))
                rc=gs_ctl_edit_record(current,next,edit);
            volatile unsigned char *p=(void *)edit;
            for(size_t i=0;i<sizeof(*edit);i++) p[i]=0;
            free(edit);
        }
        /* CTL restoration/save must validate the SAME complete retained policy
         * against the proposed overlay; no stale pre-edit recognition object. */
        struct rec_record *proposed=NULL;
        if(!rc) rc=rec_record_open(&e->object->defaults,next,e->field,e->expected->app,
            e->resolve,e->ready,e->ctx,&proposed);
        if(!rc) rc=gs_validate_cfg(&proposed->cfg);
        rec_record_close(proposed);
    }
    return rc||gs_current(e)?-1:0;
}
static int gs_guard(void *ctx) {
    struct gs_edit *e=ctx;
    if(gs_current(e)||!e->view||e->view->current(e->view)) return -1;
    return gs_current(e);
}
static int gs_commit(const struct rkm_view *view,void *ctx) {
    struct gs_edit *e=ctx;
    if(view->current(view)) return -1;
    e->view=view;
    int rc=cfg_store_guarded_locked(e->dir,e->lock,e->script,gs_edit_record,gs_guard,e);
    e->view=NULL;return rc;
}
/* Caller owns the ORIGINAL settings directory/lock and fd lifetime. The
 * required external owner must review full catalog/wake/permissions and all
 * active/pending responsibility, including named source identity. fd checks
 * alone do not prove those facts. Original store handles no-op/rename/fsync;
 * return 1 remains durability uncertain, never retry or cancel after commit. */
static int gs_save_locked(int dir,int lock,const char *script,int fd,
        const char *field,enum gs_operation operation,const char *policy,const struct gs_expected *expected,
        rec_resolve_prompt resolve,rec_model_ready ready,cfg_record_guard owner,void *ctx) {
    if(!owner||!expected||!policy||operation<GS_POLICY||operation>GS_REUPLOAD) return -1;
    if(cfg_store_lock_valid(dir,lock)) return -1;
    char *current=calloc(1,CFG_BYTES+1);if(!current) return -1;
    int present=cfg_store_read(dir,script,current),rc=-1;
    if(present<0) goto done;
    struct gs_edit e={.fd=fd,.operation=operation,.dir=dir,.lock=lock,.script=script,
        .current=current,.field=field,.policy=policy,.expected=expected,
        .resolve=resolve,.ready=ready,.owner=owner,.ctx=ctx};
    struct rkm_source source={dir,lock,present,script,current,owner,ctx};
    struct rkm_receipt receipt={0};
    int kind=operation==GS_CTL_SAVE?RKM_CTL_SAVE:operation==GS_CTL_RESTORE?RKM_CTL_RESTORE:
        operation==GS_REUPLOAD?RKM_UPLOAD:RKM_SAVE;
    if(!rkm_run(&source,kind,gs_commit,&e,&receipt)&&receipt.entered) rc=receipt.result;
    gs_close(e.object);
done:
    rki_wipe(current,CFG_BYTES+1);free(current);return rc;
}
