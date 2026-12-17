/* Real original HTTP fixture + renamed original full-header checks. */
#include "test-web-upload-declaration.c"
#include "upload-header.generated.h"
#include "ctl-web-upload-header.inc"
static int hdr_parses;
int __real_cfg_parse_script(const char *,size_t,struct cfg *,size_t *);
int __wrap_cfg_parse_script(const char *p,size_t n,struct cfg *c,size_t *extent) {
    hdr_parses++;return __real_cfg_parse_script(p,n,c,extent);
}
void uh_header_reset(void) { hdr_parses=0; }
int uh_header_parse_count(void) { return hdr_parses; }
unsigned uh_legacy_markers(const unsigned char *p,size_t n) { return app_marker_flags(p,n); }
unsigned uh_full_markers(const unsigned char *p,size_t n) { return upload_header_marker_flags(p,n); }
int uh_full_exit(const char *p,size_t n,int enabled) {
    const char *why=NULL;return upload_header_exit_ok(p,n,enabled,&why);
}
int uh_legacy_exit(const char *p,size_t n,int enabled) {
    const char *why=NULL;return upload_header_legacy_exit_ok(p,n,enabled,&why);
}
#ifdef UPLOAD_HEADER_RUNNER
#include <sys/mman.h>
static int hdr_guard_pages(void) {
    long page=sysconf(_SC_PAGESIZE);if(page<1024) return -1;
    char *map=mmap(NULL,(size_t)page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(map==MAP_FAILED) return -1;
    if(mprotect(map+page,(size_t)page,PROT_NONE)) { munmap(map,(size_t)page*2);return -1; }
    const char text[]="# LX06-PHONE-APPS: demo\n# LX06-EXIT-DEMO: bye\n# LX06-RUN: root\n";
    size_t n=sizeof(text)-1;char *p=map+page-n;memcpy(p,text,n);
    int rc=0;
    for(int i=0;i<100;i++) {
        if(upload_header_marker_flags((unsigned char *)p,n)!=APP_RUN_ROOT||
           uh_full_exit(p,n,0)||uh_legacy_exit(p,n,0)) { rc=-1;break; }
    }
    if(munmap(map,(size_t)page*2)) rc=-1;
    return rc;
}
#endif
#ifdef UPLOAD_HEADER_RUNNER
static int hdr_mode,hdr_originals,hdr_officials,hdr_policies,hdr_reviews;
static unsigned hdr_flags;
static int hdr_original(void *scope,int op,const char *name,const unsigned char *p,size_t n,void *ctx) {
    (void)op;(void)name;(void)p;(void)n;(void)ctx;hdr_originals++;
    return ctl_writer_current(scope);
}
static int hdr_official(void *scope,int *enabled,void *ctx) {
    (void)ctx;hdr_officials++;*enabled=hdr_mode==2?7:(hdr_mode==1?1:0);return ctl_writer_current(scope);
}
static int hdr_policy(void *scope,const char *name,const unsigned char *p,size_t n,
        size_t extent,unsigned flags,void *ctx) {
    (void)name;(void)ctx;hdr_policies++;hdr_flags=flags;
    if(n!=extent+7||memcmp(p+extent,"exit 2\n",7)||extent<=8192) return -1;
    if(hdr_mode==3) return -1;
    if(hdr_mode==4) uh_now=uh_deadline;
    return ctl_writer_current(scope);
}
static int hdr_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;if(strcmp(app,"qishui")) return -1;*kind=CFG_SESSION_COMMAND;return 0;
}
static int hdr_review(const char *name,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)defaults;(void)metadata;(void)app;(void)ctx;hdr_reviews++;
    if(table->source!=effective||table->count[3]!=292) return -1;
    for(int s=0;s<DECL_SCOPES;s++) {
        struct lx06_match_result result;
        if(decl_match(table,(enum decl_scope)s,name,"点播晴天",&result)||
           result.kind!=LX06_MATCH_TEMPLATE||result.index!=223) return -1;
    }
    if(hdr_mode==5) uh_fault=uh_syncs+1;
    return 0;
}
static int hdr_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    if(argc!=2||hdr_guard_pages()) return 1;
    FILE *f=fopen(argv[1],"rb");if(!f||fseek(f,0,SEEK_END)) return 2;
    long length=ftell(f);if(length<1||fseek(f,0,SEEK_SET)) return 3;
    char *script=malloc((size_t)length+1),*wire=malloc((size_t)length+2048);
    if(!script||!wire||fread(script,1,(size_t)length,f)!=(size_t)length||fclose(f)) return 4;
    script[length]=0;uh_first_init();int before=hdr_fds(),cases=0;
    for(int round=0;round<10;round++) for(hdr_mode=0;hdr_mode<6;hdr_mode++) {
        uh_init();ud_budget(262144);uh_header_reset();hdr_originals=hdr_officials=hdr_policies=hdr_reviews=0;hdr_flags=0;
        f=fopen(SESSFILE,"w");if(!f||fputs("offline-session-a\n",f)<0||fclose(f)) return 5;
        struct web_declaration_summary summary,prior;
        memset(&summary,0x5a,sizeof(summary));prior=summary;
        struct web_upload_header_owner owner={{hdr_original,hdr_session,hdr_review,NULL,&summary},hdr_official,hdr_policy};
        uh_set_review(web_upload_review_header,&owner);
        const char *begin="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n";
        const char *end="\r\n--synthetic--\r\n";
        int n=snprintf(wire,(size_t)length+2048,"POST /api/apps?run=1 HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s%s%s",
            strlen(begin)+(size_t)length+strlen(end),begin,script,end);
        if(n<1||(size_t)n>=(size_t)length+2048) return 6;
        int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return 7;
        if(write(sv[1],wire,(size_t)n)!=n) return 8;
        for(int step=0;step<32&&!uh_routes&&conns[0].fd>=0;step++) uh_receive();
        int refused=hdr_mode>=2;
        if(uh_rc||uh_out.start_status||uh_out.writer_status||uh_out.managed_result!=(refused?-1:0)||
           hdr_parses!=1||hdr_originals!=1||hdr_officials!=1||hdr_policies!=(hdr_mode==2?0:1)||
           hdr_reviews!=((hdr_mode==0||hdr_mode==1||hdr_mode==5)?1:0)||
           uh_errors||uh_lock_errors||ud_busy()||conns[0].fd!=-1||conns[0].buf||
           web_conn_dispatching||web_conn_owners[0].borrowed||web_conn_owners[0].slot.active) return 9;
        if(hdr_mode>=2&&hdr_mode<=4&&memcmp(&summary,&prior,sizeof(summary))) return 10;
        if(hdr_mode!=2&&!(hdr_flags&APP_RUN_ROOT)) return 11;
        char response[2048];ssize_t got=read(sv[1],response,sizeof(response)-1);
        if(got<=0) return 12;
        response[got]=0;
        if(!strstr(response,refused?"503 ":"200 ")) return 13;
        close(sv[1]);cases++;if(hdr_fds()!=before) return 14;
    }
    free(script);free(wire);uh_init();
    printf("upload header rounds=10 cases=%d full_matches=120 fd_stable=1\n",cases);return 0;
}
#endif
