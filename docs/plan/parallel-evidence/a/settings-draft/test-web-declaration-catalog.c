/* Private test hooks: mutate a peer at the actual original file-fsync
 * boundary, AFTER review and BEFORE the first guarded rename. */
static int wc_sync_fault;
void wc_fault(int fault) { wc_sync_fault=fault; }
int wc_active(void) { return web_active&&web_active->catalog; }
int __wrap_fsync(int fd) {
    int rc=wc_original_fsync(fd);
    if(wc_sync_fault&&web_active&&web_active->catalog) {
        struct stat st;
        if(!fstat(fd,&st)&&S_ISREG(st.st_mode)) {
            wc_sync_fault=0;
            const struct web_declaration_catalog *c=web_active->catalog;
            if(!c->count) abort();
            int dir=c->entries[0].copies[0]?web_active->dirs[1]:web_active->dirs[0];
            int p=openat(dir,c->entries[0].name,O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC);
            if(p<0||write(p,"changed tail\n",13)!=13||close(p)) abort();
        }
    }
    return rc;
}
#ifdef WEB_CATALOG_RUNNER
static int wc_mode,wc_matches;
static struct web_catalog_summary wc_summary;
static struct web_declaration_summary wc_target_summary;
static int wc_session(const char *script,const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;
    if(strcmp(script,"peer.sh")||strcmp(app,"qishui")) return -1;
    *kind=CFG_SESSION_COMMAND;return wc_mode==3?-1:0;
}
static int wc_target_session(const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;if(strcmp(app,"qishui")) return -1;*kind=CFG_SESSION_COMMAND;return 0;
}
static int wc_peer_review(const char *script,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)defaults;(void)metadata;(void)app;(void)ctx;
    if(table->source!=effective||table->count[0]!=280||table->count[3]!=292) return -1;
    int dir=cfg_store_open(0),lock=dir<0?-1:openat(dir,".lock",O_WRONLY|O_CLOEXEC);
    if(lock<0||flock(lock,LOCK_EX|LOCK_NB)==0||errno!=EWOULDBLOCK) uh_lock_errors++;
    if(lock>=0) close(lock);
    if(dir>=0) close(dir);
    for(int s=0;s<DECL_SCOPES;s++) {
        struct lx06_match_result result;
        if(decl_match(table,(enum decl_scope)s,script,"点播晴天",&result)||
           result.kind!=LX06_MATCH_TEMPLATE||result.index!=223) return -1;
        wc_matches++;
    }
    return wc_mode==1?-1:0;
}
static int wc_target_review(const char *script,const struct cfg *defaults,const struct cfg *effective,
        const struct cfg_metadata *metadata,const struct cfg_bridge_app *app,
        const struct decl_table *table,void *ctx) {
    (void)script;(void)defaults;(void)metadata;(void)app;(void)ctx;
    if(table->source!=effective||table->count[3]!=292) return -1;
    if(wc_mode==2) wc_fault(1);
    return 0;
}
static int wc_owner(void *scope,int op,const char *name,const unsigned char *data,size_t size,void *ctx) {
    (void)op;(void)name;(void)data;(void)size;(void)ctx;
    if(web_catalog_begin(scope)||web_catalog_visit(scope,wc_session,wc_peer_review,NULL,&wc_summary)) return -1;
    return web_writer_review_declaration(scope,wc_target_session,wc_target_review,NULL,&wc_target_summary);
}
static int wc_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
static int wc_peer_reset(const unsigned char *data,size_t size) {
    int d=app_trusted_dir(APPPERSIST,0755,0);if(d<0) return -1;
    int fd=openat(d,"peer.sh",O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,0755);close(d);
    if(fd<0) return -1;
    int rc=write_all(fd,(const char *)data,size)||fchmod(fd,0755);if(close(fd)) rc=-1;return rc;
}
int main(int argc,char **argv) {
    if(argc!=2) return 1;
    FILE *f=fopen(argv[1],"rb");if(!f||fseek(f,0,SEEK_END)) return 2;
    long n=ftell(f);if(n<=0||fseek(f,0,SEEK_SET)) return 3;
    unsigned char *raw=malloc((size_t)n);
    if(!raw||fread(raw,1,(size_t)n,f)!=(size_t)n||fclose(f)) return 4;
    int baseline=wc_fds(),cases=0;wc_matches=0;
    for(int round=0;round<20;round++) for(wc_mode=0;wc_mode<4;wc_mode++) {
        wc_fault(0);uh_syncs=uh_fault=uh_lock_errors=0;
        if(wc_peer_reset(raw,(size_t)n)) return 5;
        memset(&wc_summary,0x5a,sizeof(wc_summary));
        struct web_catalog_summary prior=wc_summary;
        int result=777;
        int rc=web_writer_run(1,"catalog.sh",raw,(size_t)n,wc_owner,NULL,NULL,NULL,&result);
        if(rc||result!=(wc_mode?-1:0)||uh_lock_errors||wc_active()) return 6;
        if((wc_mode==1||wc_mode==3)&&memcmp(&wc_summary,&prior,sizeof(prior))) return 7;
        if(!wc_mode&&(wc_summary.scripts!=1||wc_summary.apps!=1)) return 8;
        if(wc_fds()!=baseline||access(LOCKFILE,F_OK)==0) return 9;
        cases++;
    }
    free(raw);
    /* Modes 0,1,2 each enter all four native domain matches. */
    if(wc_matches!=240) return 10;
    printf("catalog rounds=20 cases=%d peer_matches=%d fd_stable=1\n",cases,wc_matches);
    return 0;
}
#endif
