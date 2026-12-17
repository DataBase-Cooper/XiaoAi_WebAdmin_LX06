/* Test hooks only: production routes and dependency owners are unchanged. */
static struct web_review_bundle_owner wb_owner;
static int wb_legacy;
void wb_config(const struct web_review_bundle_owner *owner) {
    if(web_bundle) abort();
    wb_owner=*owner;
    wb_legacy=0;
}
void wb_bypass(int enabled) { wb_legacy=enabled; }
void uh_set_review(web_writer_review review,void *ctx) {
    if(review==web_upload_review_header&&ctx) {
        wb_owner.plan.header=*(struct web_upload_header_owner *)ctx;
        if(wb_legacy) wb_original_set_review(web_upload_review_plan,&wb_owner.plan);
        else wb_original_set_review(web_upload_review_bundle,&wb_owner);
    } else wb_original_set_review(review,ctx);
}
int wb_active(void) { return web_bundle!=NULL; }
int wb_current(void) { return web_writer_current(); }
int wb_reenter(void) {
    if(!web_active) return -2;
    struct web_writer_call *c=web_active;
    return web_upload_review_bundle(c->scope,1,c->name,c->data,c->length,&wb_owner);
}
int wb_plan_active(void) { return upload_plan.active||upload_plan.reviewing||upload_plan.approved; }
#ifdef WEB_REVIEW_BUNDLE_RUNNER
static int br_mode,br_valid,br_acquires,br_releases,br_finishes,br_matches;
static void *br_acquire(void *scope,void *ctx) {
    (void)ctx;br_acquires++;
    if(ctl_writer_current(scope)) return NULL;
    if(br_mode==6) return NULL;
#ifdef WAKE_REVIEW_RUNNER
    if(wr_acquire(scope,br_wake_path,br_lock_path)||wr_count()!=2||wr_official()!=0) abort();
#endif
    return &br_valid;
}
static int br_current(void *lease,void *ctx) {
    (void)ctx;
    if(br_mode==7) (void)wb_current(); /* ignoring recursion cannot restore it */
#ifdef WAKE_REVIEW_RUNNER
    if(wr_current()) return -1;
#endif
    return lease==&br_valid&&br_valid?0:-1;
}
static int br_release(void *lease,void *ctx) {
    (void)ctx;br_releases++;
    if(lease!=&br_valid||wc_active()) abort();
#ifdef WAKE_REVIEW_RUNNER
    if(wr_release()||wr_active()) abort();
#endif
    return br_mode==5?-1:0;
}
static int br_finish(void *scope,void *lease,void *ctx) {
    (void)lease;(void)ctx;br_finishes++;
    if(br_mode==1) br_valid=0;
    if(br_mode==2) wc_fault(1);
    return br_mode==4?-1:ctl_writer_current(scope);
}
static int br_original(void *scope,int op,const char *name,const unsigned char *p,size_t n,void *ctx) {
    (void)op;(void)name;(void)p;(void)n;(void)ctx;
    return br_mode==9?-1:ctl_writer_current(scope);
}
static int br_official(void *scope,int *enabled,void *ctx) {
    (void)ctx;*enabled=1;return ctl_writer_current(scope);
}
static int br_policy(void *scope,const char *name,const unsigned char *p,size_t n,
        size_t extent,unsigned flags,void *ctx) {
    (void)name;(void)p;(void)n;(void)extent;(void)flags;(void)ctx;return ctl_writer_current(scope);
}
static int br_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)app;(void)ctx;*kind=CFG_SESSION_COMMAND;return 0;
}
static int br_peer_session(const char *name,const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)name;
    return br_mode==8?-1:br_session(app,kind,ctx);
}
static int br_review(const char *name,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)defaults;(void)metadata;(void)app;(void)ctx;
    if(table->source!=effective) return -1;
    for(int i=0;i<DECL_SCOPES;i++) {
        struct lx06_match_result r;
        if(decl_match(table,(enum decl_scope)i,name,"点播晴天",&r)||r.kind!=LX06_MATCH_TEMPLATE||r.index!=223) return -1;
        br_matches++;
    }
    return 0;
}
static int br_original_review(const char *name,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)name;(void)defaults;(void)effective;(void)metadata;(void)app;(void)table;(void)ctx;return 0;
}
static int br_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
#ifdef WAKE_REVIEW_RUNNER
    if(argc!=4) return 1;
    br_wake_path=argv[2];br_lock_path=argv[3];
#else
    if(argc!=2) return 1;
#endif
    FILE *f=fopen(argv[1],"rb");if(!f||fseek(f,0,SEEK_END)) return 2;
    long n=ftell(f);if(n<1||fseek(f,0,SEEK_SET)) return 3;
    char *header=malloc((size_t)n+1),*script=malloc((size_t)n+128),*wire=malloc((size_t)n+2048);
    if(!header||!script||!wire||fread(header,1,(size_t)n,f)!=(size_t)n||fclose(f)) return 4;
    header[n]=0;uh_first_init();int before=br_fds(),cases=0;br_matches=0;
    for(int round=0;round<10;round++) for(br_mode=0;br_mode<10;br_mode++) {
        uh_init();wc_fault(0);ud_budget(262144);uh_header_reset();
        br_valid=1;br_acquires=br_releases=br_finishes=0;
        f=fopen(SESSFILE,"w");if(!f||fputs("offline-session-a\n",f)<0||fclose(f)) return 5;
        int dir=app_trusted_dir(APPPERSIST,0755,0);
        int fd=dir<0?-1:openat(dir,"peer.sh",O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,0755);
        if(fd<0||write_all(fd,header,(size_t)n)||write_all(fd,"exit 2\n",7)||close(fd)) return 6;
        close(dir);
        int length=snprintf(script,(size_t)n+128,"%s%sexit 2\n",header,br_mode==3?"# LX06-RUN: root\n":"");
        if(length<1||(size_t)length>=(size_t)n+128) return 7;
        struct web_declaration_summary summary,prior;memset(&summary,0x5a,sizeof(summary));prior=summary;
        struct web_upload_plan_observation observed;memset(&observed,0x5a,sizeof(observed));
        struct web_catalog_summary catalog;memset(&catalog,0x5a,sizeof(catalog));
        struct web_review_bundle_receipt receipt;memset(&receipt,0x5a,sizeof(receipt));
        struct web_upload_header_owner owner={{br_original,br_session,br_original_review,NULL,&summary},br_official,br_policy};
        struct web_review_bundle_owner bundle={.plan={.observation=&observed},
            .peer_session=br_peer_session,.consume=br_review,.acquire=br_acquire,
            .current=br_current,.release=br_release,.finish=br_finish,.catalog=&catalog,.receipt=&receipt};
        wb_config(&bundle);uh_set_review(web_upload_review_header,&owner);
        const char *start="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n";
        const char *end="\r\n--synthetic--\r\n";
        int bytes=snprintf(wire,(size_t)n+2048,"POST /api/apps?run=1 HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s%s%s",
            strlen(start)+(size_t)length+strlen(end),start,script,end);
        if(bytes<1||(size_t)bytes>=(size_t)n+2048) return 8;
        int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return 9;
        if(write(sv[1],wire,(size_t)bytes)!=bytes) return 10;
        for(int step=0;step<32&&!uh_routes&&conns[0].fd>=0;step++) uh_receive();
        int saved=br_mode==0||br_mode==5,accepted=saved||br_mode==2;
        if(uh_rc||uh_out.start_status||uh_out.writer_status||uh_out.managed_result!=(saved?0:-1)||
           receipt.audit_accepted!=accepted||receipt.managed_result!=(saved?0:-1)||
           receipt.release_failed!=(br_mode==5)||br_acquires!=1||br_releases!=(br_mode!=6)||
           br_finishes!=(br_mode==0||br_mode==1||br_mode==2||br_mode==4||br_mode==5)||
           wb_active()||wc_active()||wb_plan_active()||uh_errors||uh_lock_errors||ud_busy()||
           conns[0].fd!=-1||conns[0].buf||web_conn_dispatching) return 11;
        if(!accepted&&memcmp(&summary,&prior,sizeof(summary))) return 12;
        char response[2048];ssize_t got=read(sv[1],response,sizeof(response)-1);if(got<=0) return 13;
        response[got]=0;if(!strstr(response,saved?"200 ":"503 ")) return 14;
        close(sv[1]);cases++;if(br_fds()!=before) return 15;
    }
    free(header);free(script);free(wire);uh_init();
    printf("review bundle rounds=10 cases=%d full_matches=%d fd_stable=1\n",cases,br_matches);return 0;
}
#endif
