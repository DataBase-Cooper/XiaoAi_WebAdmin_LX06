/* Real writer integration, private host only. */
static int wd_allocation_fault;
void wd_fault(int fault) { wd_allocation_fault=fault; }
static void *wd_calloc(size_t n,size_t m) { return wd_allocation_fault?NULL:calloc(n,m); }
#define calloc wd_calloc
#include "ctl-web-declaration-review.inc"
#undef calloc
#define WEB_WRITER_NO_MAIN
#include "test-web-writer.c"
size_t wd_count(const struct decl_table *t,int scope) {
    return scope>=0&&scope<DECL_SCOPES?t->count[scope]:0;
}
int wd_owned(const struct decl_table *t,const struct cfg *c) { return t->source==c; }
int wd_busy(void) { return web_declaration_reviewing; }

#ifdef WEB_DECLARATION_RUNNER
static int wd_cancelled,wd_mode,wd_calls,wd_session_calls;
static struct web_declaration_summary wd_summary;
static int wd_gate(void *ctx) { (void)ctx;return wd_cancelled; }
static int wd_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;
    if(strcmp(app,"qishui")) return -1;
    wd_session_calls++; *kind=CFG_SESSION_COMMAND;
    return 0;
}
static int wd_review(const char *script,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)defaults;(void)metadata;(void)ctx;
    wd_calls++;
    if(strcmp(app->app,"qishui")||table->source!=effective||
       table->count[0]!=280||table->count[1]!=280||table->count[2]!=224||table->count[3]!=292)
        return -1;
    web_test_locked();
    for(int i=0;i<DECL_SCOPES;i++) {
        struct lx06_match_result result;
        if(decl_match(table,(enum decl_scope)i,script,"点播晴天",&result)||
           result.kind!=LX06_MATCH_TEMPLATE||result.index!=223) return -1;
    }
    if(wd_mode==1) return -1;
    if(wd_mode==2) wd_cancelled=1;
    return 0;
}
static int wd_owner(void *scope,int op,const char *name,const unsigned char *data,size_t n,void *ctx) {
    (void)op;(void)name;(void)data;(void)n;(void)ctx;
    return web_writer_review_declaration(scope,wd_session,wd_review,NULL,&wd_summary);
}
static int wd_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    if(argc!=2) return 1;
    FILE *f=fopen(argv[1],"rb");if(!f||fseek(f,0,SEEK_END)) return 2;
    long n=ftell(f);if(n<=0||fseek(f,0,SEEK_SET)) return 3;
    unsigned char *raw=malloc((size_t)n);if(!raw||fread(raw,1,(size_t)n,f)!=(size_t)n||fclose(f)) return 4;
    int baseline=wd_fds(),cases=0;
    for(int round=0;round<20;round++) for(wd_mode=0;wd_mode<4;wd_mode++) {
        wd_cancelled=wd_calls=wd_session_calls=0;wd_fault(wd_mode==3);
        web_test_fault(0);
        memset(&wd_summary,0x5a,sizeof(wd_summary));
        struct web_declaration_summary prior=wd_summary;
        int result=777;
        int rc=web_writer_run(1,"review.sh",raw,(size_t)n,wd_owner,NULL,wd_gate,NULL,&result);
        if(rc||result!=(wd_mode? -1:0)||web_test_lock_errors()||wd_busy()||
           wd_calls!=(wd_mode==3?0:1)||wd_session_calls!=wd_calls) return 5;
        if(wd_mode&&memcmp(&wd_summary,&prior,sizeof(prior))) return 6;
        if(!wd_mode&&(wd_summary.apps_reviewed!=1||wd_summary.max_candidates[3]!=292)) return 7;
        if(wd_fds()!=baseline||access(LOCKFILE,F_OK)==0) return 8;
        cases++;
    }
    free(raw);
    printf("review rounds=20 cases=%d full_matches=240 fd_stable=1\n",cases);
    return 0;
}
#endif
