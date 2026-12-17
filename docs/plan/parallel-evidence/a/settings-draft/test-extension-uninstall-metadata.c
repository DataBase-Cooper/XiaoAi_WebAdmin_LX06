/* Test-only syscall injection; no device or product path. */
static int rkt_test_mode,rkt_test_renames;
void rkt_test_config(int mode) {rkt_test_mode=mode;rkt_test_renames=0;}
int rkt_test_commits(void) {return rkt_test_renames;}
int rkt_test_published(void) {return uninstall_report_last.steps[DR_META].published;}
int rkt_test_parent_sync(void) {return uninstall_report_last.steps[DR_META].parent_sync;}
int rkt_test_sync_error(void) {return !!uninstall_report_last.steps[DR_META].sync_error;}
static void rkt_test_before_rename(void) {
    if(rkt_test_mode!=3) return;
    int fd=open(WEB_META_DIR "/.appmeta",O_WRONLY|O_APPEND|O_CLOEXEC|O_NOFOLLOW);assert(fd>=0);
    const char raw[]="late.sh|4\n";assert(write(fd,raw,sizeof(raw)-1)==sizeof(raw)-1);assert(!close(fd));
}
static int rkt_test_rename(int a,const char *from,int b,const char *to) {
    if(rkt_test_mode==1) {errno=EIO;return -1;}
    int rc=renameat(a,from,b,to);
    if(!rc) {
        rkt_test_renames++;
        if(rkt_test_mode==2) {
            assert(!unlinkat(b,to,0));int fd=openat(b,to,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
            assert(fd>=0);const char raw[]="foreign after metadata rename\n";
            assert(write(fd,raw,sizeof(raw)-1)==sizeof(raw)-1);assert(!close(fd));
        }
    }
    return rc;
}
#ifdef UNINSTALL_BINDING_HTTP_RUNNER
static int rkt_native_mode,rkt_native_changed;
static void rkt_native_event(int stage) {
    if(rkt_native_changed) return;
    if(rkt_native_mode==4) {
        if(stage<1000) return;
        int dir=open(WEB_META_DIR,O_DIRECTORY|O_RDONLY|O_CLOEXEC);assert(dir>=0);
        DIR *stream=fdopendir(dir);assert(stream);struct dirent *entry;
        while((entry=readdir(stream))) if(!strncmp(entry->d_name,".webd-",6)) {
            int fd=openat(dir,entry->d_name,O_WRONLY|O_TRUNC|O_CLOEXEC);assert(fd>=0);
            assert(write(fd,"foreign\n",8)==8);assert(!close(fd));rkt_native_changed=1;break;
        }
        closedir(stream);return;
    }
    if(stage!=1) return;
    if(rkt_native_mode==2) assert(!unlink(WEB_META_DIR "/.appmeta"));
    else if(rkt_native_mode==3) {
        assert(!u_write(WEB_META_DIR "/replacement","uninstall.sh|1\nkeep.sh|2\n",0600));
        assert(!rename(WEB_META_DIR "/replacement",WEB_META_DIR "/.appmeta"));
    } else assert(!u_write(WEB_META_DIR "/.appmeta","uninstall.sh|1\npeer.sh|2\n",0600));
    rkt_native_changed=1;
}
static void rkt_native_cases(const char *wake,const char *locks,const char *binding) {
    int before=u_fdcount(),cases=0;
    for(int round=0;round<10;round++) for(int mode=1;mode<=4;mode++) {
        ubh_init(wake,locks,0);assert(!u_seed());assert(!u_write(binding,"uninstall.sh\n",0600));
        assert(!u_write(SESSFILE,"offline-session-a\noffline-session-b\n",0600));
        rkn_test_config(0);rkt_test_config(0);rkt_native_mode=mode;rkt_native_changed=0;ubh_extra=rkt_native_event;
        int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
        const char wire[]="POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\n"
            "Content-Length: 23\r\n\r\n{\"name\":\"uninstall.sh\"}";
        assert(write(sv[1],wire,sizeof(wire)-1)==sizeof(wire)-1);uc_receive(0);
        assert(rkt_native_changed&&u_status==503&&ubh_sinks==1&&!ubh_errors&&!uc_errors&&!u_lock_errors);
        assert(!rkt_test_renames&&!rkn_test_active()&&!rec_uninstall_active&&!rec_uninstall_binding_active&&
            !ro_memory(1)&&!ro_memory(2)&&!web_conn_dispatching&&conns[0].fd==-1&&!conns[0].buf);
        if(mode!=4) assert(!ubh_receipt.attempted&&!ubh_observation.settings_removed);
        else assert(ubh_receipt.renamed&&ubh_observation.settings_removed);
        close(sv[1]);assert(u_fdcount()==before);cases++;
    }
    http_init();printf("metadata_sources cases=%d borrowed_clean=1 fd_stable=1\n",cases);
}
#endif
