/* A-05 HOST ONLY. Include after ctl-web-uninstall.inc and recognition-selection.
 * Each ORIGINAL locked uninstall step captures a fresh complete selector.
 * No script execution, second parser/store/lock, binding/model owner or route. */
#if !defined(LX06_RECOGNITION_UNINSTALL_FIXTURE) || !defined(LX06_RECOGNITION_SELECTION_FIXTURE)
#error "recognition uninstall is fixture-only"
#endif
struct rec_uninstall_options {
    const char *field;
    rec_resolve_prompt resolve;rec_model_ready ready;void *model_ctx;
};
struct rec_uninstall_step {
    struct ctl_owner_edit owner;
    struct rec_selection_scope selected;
    struct rec_catalog_provider provider;
    struct rec_catalog_scope catalog;
    struct web_uninstall_call *call;
    void *writer;
    char record[CFG_BYTES+1];int present,deleted;
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
    struct wake_review_source *wake;
#endif
};
static const struct rec_uninstall_options *rec_uninstall_options;
static struct rec_uninstall_step *rec_uninstall_active;
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
#include "recognition-uninstall-binding.inc"
#endif
static void rec_uninstall_end(void) {
    struct rec_uninstall_step *s=rec_uninstall_active;
    if(!s) return;
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
    rec_uninstall_binding_release(s);
#endif
    rec_selection_release(s->catalog.catalog,&s->selected);
    rec_uninstall_active=NULL;
    rec_owner_wipe(s,sizeof(*s));free(s);
}
static int rec_uninstall_snapshot_current(void) {
    struct rec_uninstall_step *s=rec_uninstall_active;
    if(!s||ctl_writer_current(s->writer)||rec_catalog_source_current(&s->catalog)) return -1;
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
    if(!s->wake||wake_review_current(s->wake)) return -1;
#endif
    char record[CFG_BYTES+1];
    int present=cfg_store_read(s->owner.store,s->call->name,record);
    int rc=present<0||present!=(s->deleted?0:s->present)||
        strcmp(record,s->deleted?"{}":s->record)?-1:0;
    rec_owner_wipe(record,sizeof(record));return rc;
}
struct rec_uninstall_dependency {ctl_request_dependency original;void *ctx;};
static int rec_uninstall_dependency_current(void *ctx) {
    struct rec_uninstall_dependency *d=ctx;
    if(d->original&&d->original(d->ctx)) return -1;
    struct rec_uninstall_step *s=rec_uninstall_active;
    return !s||rec_catalog_current(&s->catalog)||rec_uninstall_snapshot_current()?-1:0;
}
static int rec_uninstall_gate(void *request) {
    /* Reuse the original gate's TWO request checks around its dependency.
     * Model callbacks belong inside that same loan: cancellation/deadline
     * during recognition must not pass the guard preceding the syscall. */
    struct ctl_http_request *r=request;
    if(!r||r->in_gate) {errno=ECANCELED;return -1;}
    struct rec_uninstall_dependency d={r->dependency,r->dependency_ctx};
    r->dependency=rec_uninstall_dependency_current;r->dependency_ctx=&d;
    int rc=ctl_http_request_gate(r);
    r->dependency=d.original;r->dependency_ctx=d.ctx;
    /* The request's injected clock/dependency is synchronous too. Final
     * source checks do no model/external calls and cannot rebaseline it. */
    if(rc||rec_uninstall_snapshot_current()) {errno=ECANCELED;return -1;}
    return 0;
}
static int rec_uninstall_begin(void *scope,struct web_uninstall_call *c) {
    const struct rec_uninstall_options *o=rec_uninstall_options;
    if(!o||rec_uninstall_active) return -1;
    struct rec_uninstall_step *s=calloc(1,sizeof(*s));if(!s) return -1;
    rec_uninstall_active=s;s->call=c;s->writer=scope;
    struct ctl_writer_scope *writer=scope;
    s->owner=(struct ctl_owner_edit){.store=ctl_writer_store(scope),.lock=ctl_writer_lock(scope),
        .store_root=writer->root,.scope_active=1};
    /* Original order is uploads,persistent,meta. The selector is persistent
     * first. Borrow their already pinned absolute chains and immediate parents. */
    const unsigned order[]={1,0,2};struct ctl_selection_root roots[3];
    struct ctl_store_root *ancestors[3];
    for(unsigned i=0;i<3;i++) {
        struct ctl_store_root *r=c->roots[order[i]];
        if(!r||!r->count) goto bad;
        roots[i]=(struct ctl_selection_root){c->dirs[order[i]],r->fds[r->count-1],r->entries[r->count-1]};
        ancestors[i]=r;
    }
    s->selected.selection=ctl_selection_capture(&s->owner,roots,ancestors,0,0);
    if(!s->selected.selection) goto bad;
    s->provider=(struct rec_catalog_provider){.current=rec_selection_current,.scripts=rec_selection_scripts,
        .release=rec_selection_release,.ctx=&s->selected};
    s->catalog=(struct rec_catalog_scope){.catalog=s->selected.selection->catalog,.owner=&s->owner,
        .field=o->field,.excluded=c->name,.resolve=o->resolve,.ready=o->ready,
        .model_ctx=o->model_ctx,.provider=&s->provider};
    /* The record remains a dependency even when both script copies are gone.
     * It is deleted whole; never audit restored defaults of a removed script.
     * Surviving scripts still use their FULL declaration and saved policy. */
    s->present=cfg_store_read(s->owner.store,c->name,s->record);
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
    if(rec_uninstall_binding_acquire(s)) goto bad;
#endif
    if(s->present<0||rec_uninstall_gate(c->request)) goto bad;
    return 0;
bad: rec_uninstall_end();return -1;
}
static int rec_uninstall_forget_unlink(int dir,const char *name,int flags) {
    struct rec_uninstall_step *s=rec_uninstall_active;
    char expected[80];
    if(!s||!s->call->finalizing||flags||dir!=s->owner.store||
       snprintf(expected,sizeof(expected),"%s.json",s->call->name)<0||strcmp(name,expected)||
       rec_uninstall_gate(s->call->request)) {errno=ECANCELED;return -1;}
    int rc=unlinkat(dir,name,flags);
    if(!rc) s->deleted=1; /* permit ONLY this known mutation at the next guard */
    return rc;
}
/* Existing response/status/progress flags keep their original meaning.
 * audit/gate (request-owned) MUST cover actual wake, binding, model/caps,
 * session and permission owners. This adapter does not supply their lease.
 * A fresh explicit request rereads partial state; no rollback or blind retry. */
static int rec_uninstall_options_valid(const struct rec_uninstall_options *options) {
    return options&&options->field&&ext_ident(options->field)&&
        strcmp(options->field,CTL_RECORD_KEY)&&options->resolve&&options->ready;
}
int rec_uninstall_request_run_body_fd(struct ctl_http_request *request,int fd,const char *name,const char *body,
        web_writer_review review,void *ctx,int *removed,int *sync_failed,
        const struct rec_uninstall_options *options) {
    if(rec_uninstall_options||rec_uninstall_active||!rec_uninstall_options_valid(options))
        return CTL_REQUEST_CONTROL;
    rec_uninstall_options=options;
    int rc=web_uninstall_request_run_body_fd(request,fd,name,body,review,ctx,removed,sync_failed);
    rec_uninstall_options=NULL;return rc;
}
