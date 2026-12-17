/* Test driver for the original HTTP review callback, private TMP only. */
typedef int (*udn_test_callback)(void *,const char *);
static udn_test_callback udn_test_owner;
static size_t udn_test_visits,udn_test_finishes;
void udn_test_config(udn_test_callback callback) {
    udn_test_owner=callback;udn_test_visits=udn_test_finishes=0;
}
size_t udn_test_size(int table) {return table?sizeof(struct decl_table):sizeof(struct cfg);}
void udn_test_cancel(void) {ctl_http_request_cancel(rec_uninstall_active->call->request);}
static int udn_test_session(const char *script,const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)script;(void)app;(void)ctx;*kind=CFG_SESSION_SILENT;return 0;
}
static int udn_test_consume(const char *script,const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t length,void *ctx) {
    (void)script;(void)ctx;
    if(uninstall_declaration_current()||table->source!=cfg||length>CFG_BYTES||strlen(record)!=length)
        return -1;
    struct cfg *copy=malloc(sizeof(*copy));struct decl_table *declaration=malloc(sizeof(*declaration));
    if(!copy||!declaration) {free(copy);free(declaration);return -1;}
    memcpy(copy,cfg,sizeof(*copy));memcpy(declaration,table,sizeof(*declaration));declaration->source=copy;
    int rc=memcmp(copy,cfg,sizeof(*copy));
    rec_owner_wipe(copy,sizeof(*copy));rec_owner_wipe(declaration,sizeof(*declaration));
    free(copy);free(declaration);udn_test_visits++;return rc;
}
static int udn_test_finish(void *ctx) {
    (void)ctx;udn_test_finishes++;return uninstall_declaration_current();
}
static int udn_test_reject(void *ctx) {(void)ctx;return -1;}
static int udn_test_nested(void *ctx) {
    (void)ctx;
    struct udn_summary out={99,98,97,96};
    assert(uninstall_declaration_review(udn_active->step->writer,udn_active->step->call->name,
        udn_test_session,udn_test_consume,udn_test_finish,NULL,&out)==-1);
    assert(out.scripts==99&&out.apps==98&&out.channel_only==97&&out.projections==96);
    return 0; /* Ignoring the nested failure must still reject the outer call. */
}
static int udn_test_review(void *scope,int operation,const char *name) {
    if(operation!=2) return -1;
    if(udn_test_owner) return udn_test_owner(scope,name);
    struct udn_summary out={99,98,97,96};
    assert(uninstall_declaration_review(scope,name,udn_test_session,udn_test_consume,
        udn_test_reject,NULL,&out)==-1);
    assert(uninstall_declaration_review(scope,name,udn_test_session,udn_test_consume,
        udn_test_nested,NULL,&out)==-1);
    assert(out.scripts==99&&out.apps==98&&out.channel_only==97&&out.projections==96);
    return uninstall_declaration_review(scope,name,udn_test_session,udn_test_consume,udn_test_finish,NULL,&out);
}
#ifdef UNINSTALL_BINDING_HTTP_RUNNER
static void udn_native_cases(const char *wake,const char *locks,const char *binding) {
    int before=u_fdcount();size_t visits=0,finishes=0;
    for(int i=0;i<20;i++) {
        assert(!u_write(APPPERSIST "/declaration-peer.sh",
            "# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: pause => pause\nexit 2\n",0755));
        assert(!u_seed());ubh_init(wake,locks,0);assert(!u_write(binding,"uninstall.sh\n",0600));
        udn_test_config(NULL);
        ubh_cycle(wake,locks,binding,0,0,0);
        visits+=udn_test_visits;finishes+=udn_test_finishes;
        assert(!unlink(APPPERSIST "/declaration-peer.sh"));
        assert(!udn_active&&uninstall_declaration_current()==-1&&u_fdcount()==before);
    }
    printf("uninstall_declaration cycles=20 visits=%zu finishes=%zu fd_stable=1\n",visits,finishes);
}
int main(void) {
    uc_first_init();char wake[4096],locks[4096],binding[4200],lock[4200];
    snprintf(wake,sizeof(wake),"%s/http-wake",BKDIR);
    snprintf(locks,sizeof(locks),"%s/http-locks",BKDIR);
    snprintf(binding,sizeof(binding),"%s/official_bind",wake);
    snprintf(lock,sizeof(lock),"%s/lx06-ww-mutate.lock",locks);
    assert(!mkdir(wake,0700));assert(!mkdir(locks,0700));
    assert(!u_write(lock,"",0600));
    udn_native_cases(wake,locks,binding);http_init();return 0;
}
#endif
