/* Test-only selection of the complete-header plan reviewer on real HTTP. */
#define uh_set_review up_original_set_review
#include "test-web-upload-header.c"
#undef uh_set_review
#include "ctl-web-upload-plan.inc"
static struct web_upload_plan_observation up_observation;
static struct web_upload_plan_owner up_owner;
static int up_has_observation=1;
static int up_legacy;
void uh_set_review(web_writer_review review,void *ctx) {
    if(review==web_upload_review_header&&ctx&&!up_legacy) {
        up_owner=(struct web_upload_plan_owner){.header=*(struct web_upload_header_owner *)ctx,
            .observation=up_has_observation?&up_observation:NULL};
        up_original_set_review(web_upload_review_plan,&up_owner);
    } else up_original_set_review(review,ctx);
}
void up_reset(void) {
    if(upload_plan.active||upload_plan.reviewing||upload_plan.normalized) abort();
    memset(&up_observation,0x5a,sizeof(up_observation));memset(&up_owner,0,sizeof(up_owner));
    up_has_observation=1;up_legacy=0;
}
void up_legacy_review(int enabled) { up_legacy=enabled; }
void up_require_observation(int enabled) { up_has_observation=enabled; }
int up_outside(void) { return web_upload_review_plan(NULL,1,NULL,NULL,0,&up_owner); }
int up_active(void) { return upload_plan.active||upload_plan.reviewing||upload_plan.approved||upload_plan.normalized!=NULL; }
const struct web_upload_plan_observation *up_result(void) { return &up_observation; }
int up_reenter(void) {
    if(!web_active) return -2;
    struct web_writer_call *c=web_active;
    return web_upload_review_plan(c->scope,1,c->name,c->data,c->length,&up_owner);
}
int up_wrong_candidate(void) {
    if(!web_active) return -2;
    struct web_writer_call *c=web_active;
    return web_upload_review_plan(c->scope,1,c->name,c->data+1,c->length-1,&up_owner);
}
void up_mutate_candidate(void) {
    if(!web_active||!web_active->length) abort();
    ((unsigned char *)web_active->data)[0]^=1;
}
static int up_mutation_stage;
static void up_mutation_event(int stage) { if(stage==up_mutation_stage) up_mutate_candidate(); }
void up_mutate_next_sync(void) { up_mutation_stage=100+uh_syncs+1;uh_event=up_mutation_event; }
void up_omit_observation(void) { up_owner.observation=NULL; }

#ifdef UPLOAD_PLAN_RUNNER
static int up_mode,up_originals,up_policies,up_reviews;
static int up_original(void *scope,int op,const char *name,const unsigned char *data,size_t n,void *ctx) {
    (void)op;(void)name;(void)data;(void)n;(void)ctx;up_originals++;return ctl_writer_current(scope);
}
static int up_official(void *scope,int *enabled,void *ctx) {
    (void)ctx;*enabled=1;return ctl_writer_current(scope);
}
static int up_policy(void *scope,const char *name,const unsigned char *data,size_t n,
        size_t extent,unsigned flags,void *ctx) {
    (void)name;(void)data;(void)n;(void)extent;(void)flags;(void)ctx;up_policies++;
    if(up_mode==5) uh_now=uh_deadline;
    if(up_mode==6) return -1;
    if(up_mode==8) up_mutate_next_sync();
    return ctl_writer_current(scope);
}
static int up_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)app;(void)ctx;*kind=CFG_SESSION_COMMAND;return 0;
}
static int up_review(const char *name,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)defaults;(void)metadata;(void)app;(void)ctx;up_reviews++;
    if(table->source!=effective) return -1;
    for(int i=0;i<DECL_SCOPES;i++) {
        struct lx06_match_result result;
        if(decl_match(table,(enum decl_scope)i,name,"点播晴天",&result)||result.kind!=LX06_MATCH_TEMPLATE) return -1;
    }
    if(up_mode==7) uh_fault=uh_syncs+1;
    return 0;
}
static int up_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    if(argc!=2) return 1;
    FILE *f=fopen(argv[1],"rb");if(!f||fseek(f,0,SEEK_END)) return 2;
    long size=ftell(f);if(size<1||fseek(f,0,SEEK_SET)) return 3;
    char *base=malloc((size_t)size+1),*script=malloc((size_t)size*2+128),*wire=malloc((size_t)size*2+2048);
    if(!base||!script||!wire||fread(base,1,(size_t)size,f)!=(size_t)size||fclose(f)) return 4;
    base[size]=0;uh_first_init();int before=up_fds(),cases=0,matches=0;
    for(int round=0;round<20;round++) for(up_mode=0;up_mode<10;up_mode++) {
        uh_init();up_reset();ud_budget(262144);uh_header_reset();up_originals=up_policies=up_reviews=0;
        f=fopen(SESSFILE,"w");if(!f||fputs("offline-session-a\n",f)<0||fclose(f)) return 5;
        const char *early=up_mode==2?"# LX06-RUN: root\n":up_mode==3?"# LX06-RU\rN: root\n":"";
        const char *late=up_mode==1?"# LX06-RUN: root\n":"";
        int length=snprintf(script,(size_t)size*2+128,"%s%.*s%sexit 2\n",early,(int)size,base,late);
        if(length<1||(size_t)length>=(size_t)size*2+128) return 6;
        struct web_declaration_summary summary,prior;memset(&summary,0x5a,sizeof(summary));prior=summary;
        struct web_upload_header_owner owner={{up_original,up_session,up_review,NULL,&summary},up_official,up_policy};
        up_legacy_review(up_mode==9);
        uh_set_review(web_upload_review_header,&owner);
        const char *start="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n";
        const char *end="\r\n--synthetic--\r\n";
        const char *query=up_mode==4?"?run=1&isroot=1&profile=resident":"?run=1";
        int n=snprintf(wire,(size_t)size*2+2048,"POST /api/apps%s HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s%s%s",
            query,strlen(start)+(size_t)length+strlen(end),start,script,end);
        if(n<1||(size_t)n>=(size_t)size*2+2048) return 7;
        int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return 8;
        if(write(sv[1],wire,(size_t)n)!=n) return 9;
        for(int step=0;step<32&&!uh_routes&&conns[0].fd>=0;step++) uh_receive();
        int mismatch=up_mode==1||up_mode==3,refused=mismatch||up_mode>=5;
        int audited=!refused||up_mode==7||up_mode==8;
        if(uh_rc||uh_out.start_status||uh_out.writer_status||uh_out.managed_result!=(refused?-1:0)||
           hdr_parses!=1||up_originals!=1||up_policies!=(mismatch?0:1)||up_reviews!=(audited||up_mode==9)||
           uh_errors||uh_lock_errors||ud_busy()||up_active()||conns[0].fd!=-1||conns[0].buf||
           web_conn_dispatching||web_conn_owners[0].borrowed||web_conn_owners[0].slot.active) return 10;
        if(!audited&&((up_mode!=9&&memcmp(&summary,&prior,sizeof(summary)))||
           up_observation.run_requested!=0x5a5a5a5a)) return 11;
        if(audited&&(up_observation.raw_flags!=up_observation.header_flags||
           up_observation.normalized_flags!=up_observation.header_flags||up_observation.run_requested!=1)) return 12;
        if(up_mode==4&&(up_observation.query_added_flags!=(APP_RUN_ROOT|APP_INSTALL_ROOT)||
           up_observation.original_profile_flags!=APP_RESIDENT)) return 13;
        char response[2048];ssize_t got=read(sv[1],response,sizeof(response)-1);if(got<=0) return 14;
        response[got]=0;if(!strstr(response,refused?"503 ":"200 ")) return 15;
        close(sv[1]);cases++;matches+=up_reviews*4;if(up_fds()!=before) return 16;
    }
    free(base);free(script);free(wire);uh_init();
    printf("upload plan rounds=20 cases=%d full_matches=%d fd_stable=1\n",cases,matches);return 0;
}
#endif
