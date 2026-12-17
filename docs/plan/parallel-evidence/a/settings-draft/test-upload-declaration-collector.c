/* Native coverage of the new record loan inside the ORIGINAL HTTP runner. */
#ifdef WEB_REVIEW_BUNDLE_RUNNER
static int udct_copies;
static int udct_copy(const char *name,const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t length,void *ctx) {
    (void)name;(void)ctx;
    if(upload_declaration_current()||length!=2||memcmp(record,"{}",2)||table->source!=cfg) return -1;
    struct cfg *owned=malloc(sizeof(*owned));
    struct decl_table *declaration=malloc(sizeof(*declaration));
    if(!owned||!declaration) {free(owned);free(declaration);return -1;}
    memcpy(owned,cfg,sizeof(*owned));memcpy(declaration,table,sizeof(*declaration));
    declaration->source=owned;
    int rc=memcmp(owned,cfg,sizeof(*owned))||declaration->count[3]!=292?-1:0;
    upload_plan_erase(owned,sizeof(*owned));upload_plan_erase(declaration,sizeof(*declaration));
    free(owned);free(declaration);udct_copies++;return rc;
}
static int udct_refuse(const char *name,const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t length,void *ctx) {
    (void)name;(void)cfg;(void)table;(void)record;(void)length;(void)ctx;return -1;
}
static int udct_reenter(const char *name,const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t length,void *ctx) {
    (void)record;(void)length;(void)ctx;
    if(!upload_declaration_collect(name,cfg,table,udct_copy,NULL)) abort();
    return 0; /* ignored nested refusal must still poison the OUTER call */
}
static int udct_review(const char *name,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    if(!upload_declaration_collect(name,effective,table,udct_refuse,NULL)||
       !upload_declaration_collect(name,effective,table,udct_reenter,NULL)||
       !upload_declaration_collect("absent.sh",effective,table,udct_copy,NULL)||
       !upload_declaration_collect(name,defaults,table,udct_copy,NULL)||
       upload_declaration_collect(name,effective,table,udct_copy,NULL)) return -1;
    return br_review(name,defaults,effective,metadata,app,table,ctx);
}
#endif
size_t udct_size(int table) { return table?sizeof(struct decl_table):sizeof(struct cfg); }
