/* A-05 HOST ONLY. Called by the ORIGINAL locked uninstall review callback.
 * Borrow rec_uninstall's existing selector/records; no capture, store or lock.
 * Reuse the original complete parser/overlay/compiler for an audit projection.
 * Recognition policy still runs independently in the original mutation gate. */
#if !defined(LX06_UNINSTALL_DECLARATION_REVIEW_FIXTURE) || !defined(LX06_EXTENSION_UNINSTALL_METADATA_FIXTURE)
#error "uninstall declaration review is fixture-only"
#endif
typedef int (*udn_session)(const char *,const char *,enum cfg_session_kind *,void *);
typedef int (*udn_consume)(const char *,const struct cfg *,const struct decl_table *,
                         const char *,size_t,void *);
typedef int (*udn_finish)(void *);
struct udn_summary { size_t scripts,apps,channel_only,projections; };
struct udn_work {
    struct rec_uninstall_step *step;
    int checking,failed;
};
static struct udn_work *udn_active;
int uninstall_declaration_current(void) {
    struct udn_work *w=udn_active;
    if(!w) return -1;
    if(w->checking) {w->failed=1;return -1;}
    w->checking=1;
    int rc=w->failed||w->step!=rec_uninstall_active||!rkn_active||
        w->step->call!=uninstall_active||rkn_current()||
        rec_uninstall_gate(w->step->call->request);
    w->checking=0;
    if(rc||w->failed) {w->failed=1;return -1;}
    return 0;
}
int uninstall_declaration_review(void *scope,const char *name,udn_session session,
        udn_consume consume,udn_finish finish,void *ctx,struct udn_summary *out) {
    if(udn_active) {udn_active->failed=1;return -1;}
    struct rec_uninstall_step *s=rec_uninstall_active;
    if(!s||!scope||scope!=s->writer||!name||strcmp(name,s->call->name)||
       !session||!consume||!finish||!out||!s->selected.selection) return -1;
    struct udn_work current={.step=s};udn_active=&current;
    struct udn_projection {
        struct cfg defaults,effective;
        struct ctl_map map;
        struct cfg_bridge_app app;
        struct decl_table table;
        struct udn_summary summary;
    } *p=NULL;
    int rc=-1;
    if(uninstall_declaration_current()) goto done;
    p=calloc(1,sizeof(*p));if(!p) goto done;
    const struct ctl_catalog *catalog=s->selected.selection->catalog;
    for(size_t i=0;i<catalog->count;i++) {
        const char *peer=catalog->names[i];
        if(!strcmp(peer,name)) continue; /* Never restore removed defaults. */
        const struct ctl_catalog_entry *entry=&catalog->entries[i];
        const struct ctl_revision *r=entry->revision;
        const char *record=entry->record;size_t extent=0;
        if(uninstall_declaration_current()||!r||
           (r->size>=4&&!memcmp(r->bytes,"\177ELF",4))||
           cfg_parse_script(r->bytes,r->size,&p->defaults,&extent)||
           ctl_stored_map(record,&p->map)||ctl_effective(&p->defaults,&p->map,&p->effective)) goto done;
        if(!p->effective.app_count) {
            if(decl_compile_channels(&p->effective,&p->table)||
               consume(peer,&p->effective,&p->table,record,strlen(record),ctx)||
               uninstall_declaration_current()) goto done;
            p->summary.channel_only++;p->summary.projections++;
        }
        for(size_t a=0;a<p->effective.app_count;a++) {
            const char *app=cfg_bridge_app_name(&p->effective,a);
            enum cfg_session_kind kind=(enum cfg_session_kind)-1;
            if(!app||session(peer,app,&kind,ctx)||uninstall_declaration_current()||
               cfg_bridge_app_view(&p->effective,app,kind,&p->app)||
               decl_compile(&p->effective,app,&p->table)||
               consume(peer,&p->effective,&p->table,record,strlen(record),ctx)||
               uninstall_declaration_current()) goto done;
            p->summary.apps++;p->summary.projections++;
        }
        p->summary.scripts++;
    }
    if(uninstall_declaration_current()||finish(ctx)||uninstall_declaration_current()) goto done;
    *out=p->summary;rc=0;
done:
    if(p) {rec_owner_wipe(p,sizeof(*p));free(p);}
    udn_active=NULL;return rc;
}
