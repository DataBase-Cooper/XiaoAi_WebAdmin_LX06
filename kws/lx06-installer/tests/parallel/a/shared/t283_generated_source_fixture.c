/* Test ABI around the original retained source and original settings writer.
 * It exposes native projections, never a second parser or source string DSL. */
#include "generator-source.inc"
#include "generator-template.inc"
#include <openssl/sha.h>
static int gs_digest(const void *raw,size_t n,char out[65]){
    unsigned char bytes[32];SHA256(raw,n,bytes);static const char hex[]="0123456789abcdef";
    for(unsigned i=0;i<32;i++){out[2*i]=hex[bytes[i]>>4];out[2*i+1]=hex[bytes[i]&15];}out[64]=0;return 1;
}
struct gs_capture {struct gen_source *source;const char *name,*app;int startup_lists;};
static int gs_capture_source(void *scope,void *ctx){
    struct gs_capture *c=ctx;int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(fd<0)return -1;
    c->source=c->startup_lists?gen_source_open_startup(scope,fd,APPPERSIST,c->name,c->app,3,4,es_review,NULL,rm_effective_list_approve,
        "fixture_rec",NULL,NULL,NULL):
        gen_source_open(scope,fd,APPPERSIST,c->name,c->app,3,4,es_review,NULL,rm_effective_list_approve);
    close(fd);return c->source?0:-1;
}
void *gs_native_open_for(const char *name,const char *app){
    struct gs_capture capture={.name=name,.app=app};int rc=-1;
    if(ctl_writer_run(gs_capture_source,&capture,NULL,NULL,&rc)||rc)return NULL;
    return capture.source;
}
void *gs_native_open_startup_for(const char *name,const char *app){
    struct gs_capture capture={.name=name,.app=app,.startup_lists=1};int rc=-1;
    if(ctl_writer_run(gs_capture_source,&capture,NULL,NULL,&rc)||rc)return NULL;
    return capture.source;
}
int gs_native_save_startup(void *s,const char *request,int restoring){
    return request?gen_source_save(s,request,strnlen(request,CFG_BYTES+1),restoring,NULL):-1;
}
void *gs_native_open(void){return gs_native_open_for("demo.sh","demo");}
int gs_native_verify(void *s,int fd,const char *app,const struct gen_field *fields,size_t fields_n,
        const struct gen_candidate *candidates,size_t candidates_n,struct gen_summary *out){
    return gen_source_verify_artifact(s,fd,app,fields,fields_n,candidates,candidates_n,out);
}
int gs_native_template_bytes(void *s,const char **raw,size_t *length){return gen_template_bytes(s,raw,length);}
int gs_native_verify_template(void *s,int fd,const char *app,const struct gen_field *fields,size_t fields_n,
        const struct gen_candidate *candidates,size_t candidates_n,struct gen_summary *out){
    return gen_template_verify(s,fd,app,fields,fields_n,candidates,candidates_n,out);
}
int gs_native_current(void *s){return gen_source_current(s);}
void gs_native_close(void *s){gen_source_close(s);}
int gs_native_counts(void *pointer,size_t *fields,size_t *candidates){
    struct gen_source *s=pointer;if(!fields||!candidates||gen_source_current(s))return -1;
    size_t n=0;for(int i=0;i<DECL_SCOPES;i++)n+=s->table.count[i];
    *fields=s->declaration.count;*candidates=n;return 0;
}
int gs_native_field(void *s,size_t index,struct gen_field *out){return gen_source_field(s,index,out);}
int gs_native_candidate(void *s,size_t index,struct gen_candidate *out){return gen_source_candidate(s,index,out);}
const char *gs_native_extension(void *pointer){
    struct gen_source *s=pointer;return gen_source_current(s)||s->extension!=1?NULL:s->schema->json;
}
int gs_native_digest(void *s,char script[65],char record[65]){return gen_source_digest(s,gs_digest,script,record);}
struct gs_edit {struct gen_source *source;struct ctl_edit edit;};
static int gs_edit_record(const char *current,char next[CFG_BYTES+1],void *ctx){
    return ctl_edit_record(current,next,&((struct gs_edit *)ctx)->edit);
}
static int gs_edit_current(void *ctx){return gen_source_current(((struct gs_edit *)ctx)->source);}
int gs_native_save(void *pointer,const char *request){
    struct gen_source *s=pointer;if(gen_source_current(s)||!request)return -1;
    struct gs_edit *edit=calloc(1,sizeof(*edit));if(!edit)return -1;edit->source=s;
    size_t extent=0,n=strnlen(request,CFG_BYTES+1);int rc=-1;
    if(n>CFG_BYTES||cfg_parse_script(s->source->script->bytes,s->source->script->size,&edit->edit.defaults,&extent)||
       ctl_request_bytes(&edit->edit,request,n))goto done;
    rc=cfg_store_guarded_locked(s->source->store,s->source->lock,s->source->script->name,
        gs_edit_record,gs_edit_current,edit);
done:memset(edit,0,sizeof(*edit));free(edit);return rc;
}

#ifdef GS_RUNNER
int main(int argc,char **argv){
    assert(argc==3);int expected=atoi(argv[2]);uh_first_init();
    struct gen_source *s=gs_native_open();assert(s);
    size_t fields=0,candidates=0;assert(!gs_native_counts(s,&fields,&candidates));
    for(size_t i=0;i<fields;i++){struct gen_field field;assert(!gen_source_field(s,i,&field)&&field.key&&field.value);}
    for(size_t i=0;i<candidates;i++){struct gen_candidate candidate;assert(!gen_source_candidate(s,i,&candidate)&&candidate.phrase);}
    char before_script[65],before_record[65];assert(!gs_native_digest(s,before_script,before_record));
    int rc=gs_native_save(s,argv[1]);assert(rc==expected);
    if(rc<0){char after_script[65],after_record[65];assert(!gs_native_digest(s,after_script,after_record));
        assert(!strcmp(before_script,after_script)&&!strcmp(before_record,after_record));}
    gen_source_close(s);
    puts("PASS original retained saved source projection and original guarded settings transaction");return 0;
}
#endif
