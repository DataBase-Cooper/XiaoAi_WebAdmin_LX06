/* Private generator input from the original retained script/settings owner.
 * Original cfg/decl/ext readers own all parsing. The caller supplies the
 * existing same-schema row approval and retains this object through emission.
 * Explicit startup callers also reuse the original guarded settings writer.
 * No disk format, runtime permission, or shadow parser is added. */
struct gen_source {
    struct bound_source *source;
    struct ext_schema *schema;
    struct ext_settings_view saved;
    char path[512];
    struct cfg declaration;
    struct decl_table table;
    cfg_list_approve approve;
    int extension,startup_lists;
    char policy_field[33];
    rec_resolve_prompt resolve;
    rec_model_ready ready;
    void *policy_ctx;
};
static void gen_source_close(struct gen_source *s){
    if(!s)return;ext_settings_close(&s->saved);bound_source_release(s->source);
    if(s->schema){memset(s->schema,0,sizeof(*s->schema));free(s->schema);}
    memset(s,0,sizeof(*s));free(s);
}
static int gen_source_current(struct gen_source *s){
    return !s||!s->source||(s->extension==1&&!ext_settings_current(&s->saved))? -1:
        bound_source_current(s->source,s->source->script->name,s->source->owner,s->source->epoch);
}
static int gen_source_approve(void *ctx,const char *key,const char *raw,const struct cfg_row *row,unsigned flags){
    struct gen_source *s=ctx;
    return !s||s->extension!=1||!s->approve?-1:s->approve(&s->saved,key,raw,row,flags);
}
static int gen_source_startup_approve(void *ctx,const struct cfg *cfg,const char *key,unsigned row,
        const struct expr_program *program,struct expr_list_bounds *bounds) {
    struct gen_source *s=ctx;
    /* Capture has not assigned s->source yet. The original saved view already
     * proves this exact script/schema/record under the retained writer lock. */
    if(!s||!s->startup_lists||s->extension!=1||!ext_settings_current(&s->saved))return -1;
    return rec_startup_list_program(s->saved.schema,cfg,key,row,program,bounds);
}
static int gen_source_record(struct gen_source *s,const char *record) {
    if(!s->startup_lists)return 0;
    struct rec_record *r=NULL;
    int rc=rec_record_open_schema_common(s->schema,&s->declaration,record,s->policy_field,NULL,
        s->resolve,s->ready,s->policy_ctx,&r,gen_source_approve,s,gen_source_startup_approve);
    rec_record_close(r);return rc;
}
static int gen_source_captured(struct bound_source *b,void *ctx){
    struct gen_source *s=ctx;
    int fd=ctl_revision_open(b->scripts,b->script->name,b->script);if(fd<0)return -1;
    s->extension=ext_read(fd,s->schema);close(fd);
    if(s->extension<0||bound_source_current(b,b->script->name,b->owner,b->epoch))return -1;
    if(s->extension==1) {
        /* Retain the ORIGINAL settings view under the captured writer lock.
         * Same script/record bytes and schema must match this source owner. */
        const char *raw=b->record.present?(const char *)b->record.bytes:"{}";
        SETTINGS_STAT store;
        if(ext_settings_open_impl(&s->saved,s->path,b->lock)||
           !ext_settings_identity(&s->saved.script_stat,&b->script->stat)||
           s->saved.present!=b->record.present||strcmp(s->saved.raw,raw)||
           strcmp(s->saved.schema->json,s->schema->json)||SETTINGS_FSTAT(b->store,&store)||
           store.st_dev!=s->saved.dir_stat.st_dev||store.st_ino!=s->saved.dir_stat.st_ino||
           !ext_settings_current(&s->saved))return -1;
    }
    return bound_source_current(b,b->script->name,b->owner,b->epoch);
}
static struct gen_source *gen_source_open_impl(void *scope,int scripts,const char *path,const char *name,
        const char *app,uint64_t owner,uint64_t epoch,bound_source_review review,void *ctx,cfg_list_approve approve,
        const char *policy_field,rec_resolve_prompt resolve,rec_model_ready ready,void *policy_ctx){
    int startup_lists=policy_field!=NULL;
    if(!path||!name||!app||!approve||(startup_lists&&(!ext_ident(policy_field)||strlen(policy_field)>32)))return NULL;
    struct gen_source *s=calloc(1,sizeof(*s));if(!s)return NULL;
    s->saved.dir=s->saved.owner_lock=-1;
    int length=snprintf(s->path,sizeof(s->path),"%s/%s",path,name);
    if(length<0||(size_t)length>=sizeof(s->path))goto bad;
    s->schema=calloc(1,sizeof(*s->schema));s->approve=approve;s->startup_lists=startup_lists;
    if(startup_lists)strcpy(s->policy_field,policy_field);
    s->resolve=resolve;s->ready=ready;s->policy_ctx=policy_ctx;
    if(!s->schema)goto bad;
    s->source=startup_lists?bound_source_acquire_startup(scope,scripts,path,name,owner,epoch,review,ctx,
        gen_source_approve,s,gen_source_captured,gen_source_startup_approve):
        bound_source_acquire_rows(scope,scripts,path,name,owner,epoch,review,ctx,
        gen_source_approve,s,gen_source_captured);
    /* The retained effective cfg validates local execution, but its user
     * overrides are NOT generator metadata. Reuse the same original parser
     * on this retained original script to project declaration defaults only. */
    size_t extent;
    if(!s->source||gen_source_current(s)||
       (startup_lists?cfg_parse_script_startup(s->source->script->bytes,s->source->script->size,&s->declaration,&extent,
            gen_source_approve,s,gen_source_startup_approve):
        cfg_parse_script_rows(s->source->script->bytes,s->source->script->size,&s->declaration,&extent,gen_source_approve,s))||
       (startup_lists?decl_compile_startup(&s->declaration,app,&s->table,gen_source_approve,s,gen_source_startup_approve):
        decl_compile_rows(&s->declaration,app,&s->table,gen_source_approve,s))||
       gen_source_record(s,s->source->record.present?(const char *)s->source->record.bytes:"{}")||gen_source_current(s))goto bad;
    return s;
bad:gen_source_close(s);return NULL;
}
static struct gen_source *gen_source_open(void *scope,int scripts,const char *path,const char *name,
        const char *app,uint64_t owner,uint64_t epoch,bound_source_review review,void *ctx,cfg_list_approve approve){
    return gen_source_open_impl(scope,scripts,path,name,app,owner,epoch,review,ctx,approve,NULL,NULL,NULL,NULL);
}
static struct gen_source *gen_source_open_startup(void *scope,int scripts,const char *path,const char *name,
        const char *app,uint64_t owner,uint64_t epoch,bound_source_review review,void *ctx,cfg_list_approve approve,
        const char *policy_field,rec_resolve_prompt resolve,rec_model_ready ready,void *policy_ctx){
    return policy_field?gen_source_open_impl(scope,scripts,path,name,app,owner,epoch,review,ctx,approve,
        policy_field,resolve,ready,policy_ctx):NULL;
}
static int gen_source_field(struct gen_source *s,size_t index,struct gen_field *out){
    if(!out||gen_source_current(s)||index>=s->declaration.count)return -1;
    const struct cfg *cfg=&s->declaration;
    struct gen_field value={cfg->entries[index].key,cfg->arena+cfg->entries[index].offset};
    if(gen_source_current(s))return -1;*out=value;return 0;
}
static int gen_source_candidate(struct gen_source *s,size_t index,struct gen_candidate *out){
    if(!out||gen_source_current(s))return -1;
    for(int scope=0;scope<DECL_SCOPES;scope++){
        if(index<s->table.count[scope]){
            struct lx06_match_candidate candidate;
            if(decl_candidate(&s->table,(enum decl_scope)scope,index,s->source->script->name,&candidate))return -1;
            struct gen_candidate value={scope,candidate.line,candidate.phrase,
                scope==DECL_CTL?decl_ctl_row(&s->table,index):NULL};
            if(gen_source_current(s))return -1;*out=value;return 0;
        }
        index-=s->table.count[scope];
    }
    return -1;
}
/* Digest the captured original bytes, not a reconstructed declaration. Missing
 * record is represented by the same {} used by the original reader. */
static int gen_source_digest(struct gen_source *s,int (*digest)(const void *,size_t,char[65]),
        char script[65],char record[65]){
    if(!digest||!script||!record||gen_source_current(s))return -1;
    char a[65],b[65];const struct bound_source *source=s->source;
    const void *raw=source->record.present?(const void *)source->record.bytes:(const void *)"{}";
    size_t n=source->record.present?source->record.size:2;
    if(digest(source->script->bytes,source->script->size,a)!=1||digest(raw,n,b)!=1||gen_source_current(s))return -1;
    memcpy(script,a,65);memcpy(record,b,65);return 0;
}

/* The saved-source generation path uses the SAME original row approval on
 * both original script and complete emitted artifact. No generic list permit:
 * original compiler flags, every mapped row member and current settings view
 * remain checked by the accepted owner callback. */
static int gen_source_verify_artifact(struct gen_source *s,int fd,const char *app,
        const struct gen_field *fields,size_t field_count,
        const struct gen_candidate *candidates,size_t candidate_count,struct gen_summary *out) {
    if(!out||gen_source_current(s))return CFG_INVALID;
    struct ext_schema *schema=calloc(1,sizeof(*schema));if(!schema)return CFG_CAPACITY;
    SETTINGS_STAT before,after;struct gen_summary original,next;int rc=CFG_INVALID,source=-1;
    if(SETTINGS_FSTAT(fd,&before)||!S_ISREG(before.st_mode))goto done;
    int extension=ext_read(fd,schema);
    if(extension!=s->extension||(extension==1&&strcmp(schema->json,s->schema->json)))goto done;
    source=ctl_revision_open(s->source->scripts,s->source->script->name,s->source->script);
    if(source<0)goto done;
    rc=s->startup_lists?gen_verify_fd_startup(source,app,fields,field_count,candidates,candidate_count,
        &original,gen_source_approve,s,gen_source_startup_approve):
        gen_verify_fd_rows(source,app,fields,field_count,candidates,candidate_count,&original,s->approve,&s->saved);
    if(rc)goto done;
    rc=s->startup_lists?gen_verify_fd_startup(fd,app,fields,field_count,candidates,candidate_count,
        &next,gen_source_approve,s,gen_source_startup_approve):
        gen_verify_fd_rows(fd,app,fields,field_count,candidates,candidate_count,&next,s->approve,&s->saved);
    if(!rc&&(SETTINGS_FSTAT(fd,&after)||!ext_settings_identity(&before,&after)||
             gen_source_current(s)))rc=CFG_INVALID;
    if(!rc)*out=next;
done:if(source>=0)close(source);memset(schema,0,sizeof(*schema));free(schema);return rc;
}

/* Source-owned call into the ORIGINAL request parser, merge, guarded writer
 * and rename. A successful edit invalidates the captured record; callers must
 * close and reacquire it before generation or startup. */
struct gen_source_edit {struct gen_source *source;struct ctl_edit edit;};
static int gen_source_edit_record(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct gen_source_edit *work=ctx;struct gen_source *s=work->source;
    if(gen_source_current(s))return -1;
    if(ctl_edit_record_impl(current,next,&work->edit,gen_source_approve,s,
        s->startup_lists?gen_source_startup_approve:NULL))return -1;
    return gen_source_record(s,next);
}
static int gen_source_edit_guard(void *ctx) {
    return gen_source_current(((struct gen_source_edit *)ctx)->source);
}
static int gen_source_save(struct gen_source *s,const char *request,size_t length,int restoring,char *public) {
    if(!request||length>CFG_BYTES||(restoring!=0&&restoring!=1)||gen_source_current(s))return -1;
    struct gen_source_edit *work=calloc(1,sizeof(*work));if(!work)return -1;
    work->source=s;work->edit.defaults=s->declaration;work->edit.restoring=restoring;
    int rc=-1;
    if(ctl_request_bytes(&work->edit,request,length))goto done;
    rc=cfg_store_guarded_locked(s->source->store,s->source->lock,s->source->script->name,
        gen_source_edit_record,gen_source_edit_guard,work);
    if(!rc&&public)strcpy(public,work->edit.public_json);
done:memset(work,0,sizeof(*work));free(work);return rc;
}
