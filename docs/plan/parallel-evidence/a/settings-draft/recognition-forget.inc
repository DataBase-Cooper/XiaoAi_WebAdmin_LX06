/* A-05 HOST ONLY. Whole-record forget, NOT per-field restore or uninstall.
 * After ctl-writer.inc, recognition-selection.inc. Original lock/selector/
 * parser/recognition audit and mechanically extracted original helper delete.
 * No production route, binding writer, runtime permission, retry or new store. */
#if !defined(LX06_RECOGNITION_FORGET_FIXTURE) || !defined(LX06_RECOGNITION_SELECTION_FIXTURE)
#error "recognition forget is fixture-only"
#endif
struct rec_forget_receipt { int helper_result,unlinked,sync_failed; };
struct rec_forget_work {
    struct ctl_owner_edit owner;
    struct rec_catalog_scope catalog;
    struct rec_selection_scope selected;
    struct rec_catalog_provider provider;
    struct ctl_owner_transform transform;
    struct rec_forget_receipt receipt;
};
static struct rec_forget_work *rec_forget_active;
static int rec_forget_unlink(int dir,const char *name,int flags) {
    struct rec_forget_work *w=rec_forget_active;
    if(!w||dir!=w->owner.store||flags||ctl_owner_guard(&w->owner)) {errno=ECANCELED;return -1;}
    int rc=unlinkat(dir,name,flags);
    if(!rc) w->receipt.unlinked=1;
    return rc;
}
static int rec_forget_sync(int dir) {
    struct rec_forget_work *w=rec_forget_active;
    int rc=fsync(dir);
    if(rc) w->receipt.sync_failed=1;
    return rc; /* original helper deliberately ignores this result */
}
#include "recognition-forget.generated.h"
static int rec_forget_locked(void *scope,void *ctx) {
    struct rec_forget_work *w=ctx;struct ctl_owner_edit *o=&w->owner;
    struct ctl_writer_scope *writer=scope;
    o->store=ctl_writer_store(scope);o->lock=ctl_writer_lock(scope);o->store_root=writer->root;
    int rc=-1;
    if(o->store<0||o->lock<0||ctl_store_root_current(o->revision->store_root,o->store)||
       ctl_owner_directory(o)) goto done;
    o->current_present=cfg_store_read(o->store,o->name,o->current);
    if(o->current_present<0||!o->revision->record_ready||
       o->current_present!=o->revision->record_present||strcmp(o->current,o->revision->record)) {
        o->refusal=-2;goto done;
    }
    if(ctl_owner_defaults(o)) goto done;
    /* Candidate absence restores script defaults for CTL AND recognition.
     * It must never be audited using the soon-to-be-deleted user overrides. */
    struct ctl_map *map=calloc(1,sizeof(*map));struct cfg *cfg=calloc(1,sizeof(*cfg));
    int invalid=!map||!cfg||ctl_stored_map("{}",map)||ctl_effective(&o->edit.defaults,map,cfg)||
        ctl_public(cfg,map,o->edit.public_json);
    if(map) {rec_owner_wipe(map,sizeof(*map));free(map);}
    if(cfg) {rec_owner_wipe(cfg,sizeof(*cfg));free(cfg);}
    if(invalid) goto done;
    strcpy(o->committed_record,"{}");o->scope_active=1;
    if(rec_catalog_audit(o->edit.public_json,o,&w->catalog)) {o->refusal=-3;goto done;}
    if(ctl_owner_guard(o)||ctl_writer_current(scope)) goto done;
    rec_forget_active=w;
    w->receipt.helper_result=rec_forget_original(o->store,o->name);
    rec_forget_active=NULL;
    if(w->receipt.helper_result) goto done;
    /* Deletion, including missing-record success, invalidates the old editor.
     * Never cancel/reclassify a completed delete after the helper returns. */
    ((struct ctl_revision *)o->revision)->record_ready=0;
    rc=w->receipt.sync_failed?1:0;
done:
    o->scope_active=0;
    return rc<0&&o->refusal?o->refusal:rc;
}
/* 0=helper success with confirmed fsync; 1=helper success, fsync uncertain.
 * Negative=refused before deletion. Receipt is untouched on negative return.
 * audit/gate are synchronous loans. Host gate/audit MUST cover real binding,
 * model/caps/session/permission owners; this fixture does not implement them.
 * Loaded target must still be the selected root. Rebuild/reload after change. */
int rec_selection_forget_loaded(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *field,rec_resolve_prompt resolve,
        rec_model_ready ready,void *model_ctx,ctl_scoped_audit audit,void *audit_ctx,
        ctl_owner_gate gate,void *gate_ctx,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const ancestors[3],struct rec_forget_receipt *receipt) {
    if(rec_forget_active||parent<0||!revision||!revision->record_ready||!name||
       !settings_name(name)||strcmp(name,revision->name)||!field||!ext_ident(field)||
       !strcmp(field,CTL_RECORD_KEY)||!audit||!gate||!roots||!ancestors||!receipt) return -1;
    struct rec_forget_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->owner=(struct ctl_owner_edit){.revision=revision,.scripts=scripts,.scripts_parent=parent,
        .scripts_entry=entry,.scripts_root=revision->scripts_root,.name=name,.gate=gate,.gate_ctx=gate_ctx};
    w->selected=(struct rec_selection_scope){roots,ancestors,NULL};
    w->provider=(struct rec_catalog_provider){rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&w->selected};
    w->catalog=(struct rec_catalog_scope){.field=field,.resolve=resolve,.ready=ready,.model_ctx=model_ctx,
        .audit=audit,.audit_ctx=audit_ctx,.provider=&w->provider};
    w->transform=(struct ctl_owner_transform){.guard=rec_catalog_current,.ctx=&w->catalog};
    w->owner.transform=&w->transform;
    int result=-1,rc=ctl_writer_run(rec_forget_locked,w,gate,gate_ctx,&result);
    if(!rc) rc=result;
    if(rc>=0) *receipt=w->receipt;
    rec_selection_release(w->catalog.catalog,&w->selected);
    rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
