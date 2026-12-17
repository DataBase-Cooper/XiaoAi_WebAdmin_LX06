/* Original HTTP receive/auth/send + complete declaration review, private TMP. */
#define WEB_UPLOAD_HTTP_NO_MAIN
#include "test-web-upload-http.c"
void ud_budget(size_t n) { http_buffer_budget=n; }
int ud_busy(void) { return upload_declaration_reviewing||web_declaration_reviewing; }
void ud_boundary(int action) { uh_stage=41;uh_action=action;uh_inject(41); }
int ud_reenter(void) {
    struct web_writer_call *c=web_active;
    return c?web_upload_review_declaration(c->scope,c->operation,c->name,c->data,c->length,
                                          uh_review_ctx):-1;
}
#ifdef UPLOAD_DECLARATION_RUNNER
static int ud_mode,ud_originals,ud_reviews;
static int ud_original(void *scope,int op,const char *name,const unsigned char *p,size_t n,void *ctx) {
    (void)op;(void)name;(void)p;(void)n;(void)ctx;ud_originals++;
    return ud_mode==1?-1:ctl_writer_current(scope);
}
static int ud_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;if(strcmp(app,"qishui")) return -1;*kind=CFG_SESSION_COMMAND;return 0;
}
static int ud_review(const char *name,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)defaults;(void)metadata;(void)app;(void)ctx;ud_reviews++;
    if(table->source!=effective||table->count[0]!=280||table->count[1]!=280||
       table->count[2]!=224||table->count[3]!=292) return -1;
    for(int s=0;s<DECL_SCOPES;s++) {
        struct lx06_match_result result;
        if(decl_match(table,(enum decl_scope)s,name,"点播晴天",&result)||
           result.kind!=LX06_MATCH_TEMPLATE||result.index!=223) return -1;
    }
    if(ud_mode==2) return -1;
    if(ud_mode==3) uh_now=uh_deadline;
    if(ud_mode==4) {
        FILE *f=fopen(SESSFILE,"w");if(!f||fputs("revoked\n",f)<0||fclose(f)) abort();
    }
    if(ud_mode==5) uh_fault=uh_syncs+1;
    return 0;
}
static int ud_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    if(argc!=2) return 1;
    FILE *f=fopen(argv[1],"rb");if(!f||fseek(f,0,SEEK_END)) return 2;
    long length=ftell(f);if(length<1||fseek(f,0,SEEK_SET)) return 3;
    char *script=malloc((size_t)length+1),*wire=malloc((size_t)length+2048);
    if(!script||!wire||fread(script,1,(size_t)length,f)!=(size_t)length||fclose(f)) return 4;
    script[length]=0;uh_first_init();int before=ud_fds(),cases=0;
    for(int round=0;round<10;round++) for(ud_mode=0;ud_mode<6;ud_mode++) {
        uh_init();ud_budget(262144);ud_originals=ud_reviews=0;
        f=fopen(SESSFILE,"w");if(!f||fputs("offline-session-a\n",f)<0||fclose(f)) return 5;
        struct web_declaration_summary summary,prior;
        memset(&summary,0x5a,sizeof(summary));prior=summary;
        struct web_upload_declaration_owner owner={ud_original,ud_session,ud_review,NULL,&summary};
        uh_set_review(web_upload_review_declaration,&owner);
        const char *begin="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n";
        const char *end="\r\n--synthetic--\r\n";
        int n=snprintf(wire,(size_t)length+2048,"POST /api/apps?run=1 HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s%s%s",
            strlen(begin)+(size_t)length+strlen(end),begin,script,end);
        if(n<1||(size_t)n>=(size_t)length+2048) return 6;
        int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return 7;
        if(write(sv[1],wire,(size_t)n)!=n) return 8;
        for(int step=0;step<32&&!uh_routes&&conns[0].fd>=0;step++) uh_receive();
        if(uh_rc||uh_out.start_status||uh_out.writer_status||uh_out.managed_result!=(ud_mode?-1:0)||
           uh_reviews!=1||ud_originals!=1||ud_reviews!=(ud_mode==1?0:1)||uh_attempts!=1||
           uh_errors||uh_lock_errors||ud_busy()||conns[0].fd!=-1||conns[0].buf||
           web_conn_dispatching||web_conn_owners[0].borrowed||web_conn_owners[0].slot.active||upload_preparing) return 9;
        if(ud_mode>=1&&ud_mode<=4&&memcmp(&summary,&prior,sizeof(summary))) return 10;
        if((ud_mode==0||ud_mode==5)&&(summary.apps_reviewed!=1||summary.max_candidates[3]!=292)) return 11;
        char response[2048];ssize_t got=read(sv[1],response,sizeof(response)-1);
        if(got<=0) return 12;
        response[got]=0;
        if(!strstr(response,ud_mode?"503 ":"200 ")) return 13;
        close(sv[1]);cases++;if(ud_fds()!=before) return 14;
    }
    free(script);free(wire);uh_init();
    printf("upload declaration rounds=10 cases=%d full_matches=200 fd_stable=1\n",cases);return 0;
}
#endif
