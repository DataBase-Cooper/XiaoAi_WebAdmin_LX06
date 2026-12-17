/* A-05 HOST ONLY. Original directory visitor -> complete retained record ->
 * owned snapshot collector -> one aggregate finish, under the original lock.
 * Include after ctl-web-declaration-catalog.inc. No parser or mutation grant. */
#if !defined(LX06_DIRECTORY_DECLARATION_REVIEW_FIXTURE) || !defined(LX06_WEB_DECLARATION_CATALOG_FIXTURE)
#error "directory declaration review is fixture-only"
#endif
typedef int (*directory_declaration_consume)(const char *,const struct cfg *,
    const struct decl_table *,const char *,size_t,void *);
typedef int (*directory_declaration_finish)(void *);
struct directory_declaration_summary {
    struct web_catalog_summary peers;
    struct web_declaration_summary target;
    size_t projections;
};
struct ddr_work {
    web_catalog_session session;
    directory_declaration_consume consume;
    directory_declaration_finish finish;
    void *ctx;
    int operation,ready,failed;
    struct directory_declaration_summary summary;
};
static struct ddr_work *ddr_active;
int directory_declaration_current(void) {
    struct ddr_work *w=ddr_active;
    if(!w||w->failed||!web_active||web_active->review_ctx!=w) return -1;
    int rc=web_writer_current();
    return rc||ddr_active!=w||w->failed?-1:0;
}
static int ddr_session(const char *name,const char *app,enum cfg_session_kind *kind,void *ctx) {
    struct ddr_work *w=ctx;
    if(directory_declaration_current()) return -1;
    int rc=w->session(name,app,kind,w->ctx);
    return rc||directory_declaration_current()?-1:0;
}
static int ddr_target_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    return ddr_session(web_active->name,app,kind,ctx);
}
static int ddr_consume(const char *name,const struct cfg *defaults,
        const struct cfg *effective,const struct cfg_metadata *metadata,
        const struct cfg_bridge_app *app,const struct decl_table *table,void *ctx) {
    (void)defaults;(void)metadata;(void)app;
    struct ddr_work *w=ctx;
    if(directory_declaration_current()||!effective||!table||table->source!=effective) return -1;
    const struct web_declaration_catalog *c=web_active->catalog;
    const struct wc_blob *record=NULL;
    if(!c) return -1;
    if(w->operation==1&&!strcmp(name,web_active->name)) record=&c->target_record;
    else for(size_t i=0;i<c->count;i++)
        if(!strcmp(name,c->entries[i].name)) {record=&c->entries[i].record;break;}
    if(!record||record->size>CFG_BYTES||
       (record->present&&memchr(record->bytes,0,record->size))) return -1;
    const char *raw=record->present?(const char *)record->bytes:"{}";
    size_t length=record->present?record->size:2;
    int rc=w->consume(name,effective,table,raw,length,w->ctx);
    if(rc||directory_declaration_current()) return -1;
    w->summary.projections++;return 0;
}
static int ddr_review(void *scope,int operation,const char *name,
        const unsigned char *data,size_t length,void *ctx) {
    (void)name;(void)data;(void)length;
    struct ddr_work *w=ctx;
    if(directory_declaration_current()||operation!=w->operation||
       (operation==1?web_catalog_begin(scope):web_catalog_begin_remaining(scope))||
       web_catalog_visit(scope,ddr_session,ddr_consume,w,&w->summary.peers)) return -1;
    if(operation==1&&web_writer_review_declaration(scope,ddr_target_session,ddr_consume,
            w,&w->summary.target)) return -1;
    if(directory_declaration_current()||w->finish(w->ctx)||directory_declaration_current()) return -1;
    w->ready=1;
    /* ALWAYS stop before the original writer's first managed mutation.
     * A successful audit may still contain blocking issues. No save/uninstall
     * authority, receipt, HTTP registration, executor or accepted flag. */
    return -1;
}
int directory_declaration_prepare(int operation,const char *name,const unsigned char *data,
        size_t length,web_catalog_session session,directory_declaration_consume consume,
        directory_declaration_finish finish,void *ctx,ctl_owner_gate gate,void *gate_ctx,
        struct directory_declaration_summary *out) {
    if(ddr_active) { ddr_active->failed=1;return -1; }
    if(web_active||!session||!consume||!finish||!out||
       (operation!=1&&operation!=2)||(operation==2&&(data||length))) return -1;
    struct ddr_work w={.session=session,.consume=consume,.finish=finish,.ctx=ctx,.operation=operation};
    ddr_active=&w;int managed=777;
    int rc=web_writer_run(operation,name,data,length,ddr_review,&w,gate,gate_ctx,&managed);
    ddr_active=NULL;
    int accepted=!rc&&managed==-1&&w.ready;
    if(accepted) *out=w.summary;
    volatile unsigned char *p=(volatile unsigned char *)&w;
    for(size_t i=0;i<sizeof(w);i++) p[i]=0;
    return accepted?0:-1;
}
