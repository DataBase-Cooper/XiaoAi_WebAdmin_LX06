/* Same-process HTTP/source mutation cases; no device or script execution. */
#ifdef RKS_TEST_IO
/* Add fault injection to the ORIGINAL unlink wrapper in this TU only. */
static int rks_delete_errno,rks_delete_reappear,rks_delete_commits;
static int rks_late_kind,rks_late_hits;
void rks_test_late(int kind) {rks_late_kind=kind;rks_late_hits=0;}
int rks_test_late_hits(void) {return rks_late_hits;}
static void rks_test_before_commit(int kind) {
    if(!rks_late_kind||rks_late_kind!=kind||rks_late_hits) return;
    char path[4096];snprintf(path,sizeof(path),"%s/peer.sh",APPDIR);
    int fd=open(path,O_WRONLY|O_TRUNC|O_CLOEXEC|O_NOFOLLOW);assert(fd>=0);
    const char bytes[]="#!/bin/sh\n# changed at writer gate\nexit 2\n";
    assert(write(fd,bytes,sizeof(bytes)-1)==sizeof(bytes)-1);assert(!close(fd));rks_late_hits++;
}
void rks_test_fault(int error,int reappear) {
    rks_delete_errno=error;rks_delete_reappear=reappear;rks_delete_commits=0;
}
int rks_test_commits(void) {return rks_delete_commits;}
int __wrap_unlinkat(int dir,const char *name,int flags) {
    if(flags||strcmp(name,"uninstall.sh")) return rks_original_wrap_unlinkat(dir,name,flags);
    if(rks_delete_errno) {errno=rks_delete_errno;return -1;}
    int rc=rks_original_wrap_unlinkat(dir,name,flags);
    if(!rc) {
        rks_delete_commits++;
        if(rks_delete_reappear) {
            int fd=openat(dir,name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0755);
            assert(fd>=0);const char bytes[]="foreign after unlink\n";
            assert(write(fd,bytes,sizeof(bytes)-1)==sizeof(bytes)-1);assert(!close(fd));
        }
    }
    return rc;
}
#elif defined(UNINSTALL_BINDING_HTTP_RUNNER)
static int rks_native_mode,rks_native_changed;
static void rks_native_event(int stage) {
    char path[4096];
    if(rks_native_changed) return;
    if(rks_native_mode==3) {
        snprintf(path,sizeof(path),"%s/uninstall.sh",APPDIR);
        if(stage<1000||!access(path,F_OK)) return;
    } else {
        if(stage!=1) return;
        snprintf(path,sizeof(path),"%s/%s",rks_native_mode==1?APPPERSIST:APPDIR,
            rks_native_mode==1?"uninstall.sh":(rks_native_mode==2?"peer.sh":"late.sh"));
    }
    assert(!u_write(path,"#!/bin/sh\n# changed source\nexit 2\n",0755));rks_native_changed=1;
}
static void rks_native_cases(const char *wake,const char *locks,const char *binding) {
    int before=u_fdcount(),cases=0;
    for(int round=0;round<10;round++) for(int mode=1;mode<=4;mode++) {
        ubh_init(wake,locks,0);assert(!u_seed());assert(!u_write(binding,"uninstall.sh\n",0600));
        assert(!u_write(SESSFILE,"offline-session-a\noffline-session-b\n",0600));
        char path[4096];snprintf(path,sizeof(path),"%s/peer.sh",APPPERSIST);
        assert(!u_write(path,"#!/bin/sh\nexit 2\n",0755));
        if(mode==2) {snprintf(path,sizeof(path),"%s/peer.sh",APPDIR);assert(!u_write(path,"#!/bin/sh\nexit 2\n",0755));}
        rkn_test_config(0);rks_native_mode=mode;rks_native_changed=0;ubh_extra=rks_native_event;
        int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
        const char wire[]="POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\n"
            "Content-Length: 23\r\n\r\n{\"name\":\"uninstall.sh\"}";
        assert(write(sv[1],wire,sizeof(wire)-1)==sizeof(wire)-1);uc_receive(0);
        assert(rks_native_changed&&u_status==503&&ubh_sinks==1&&!ubh_errors&&!uc_errors&&!u_lock_errors);
        assert(!rkn_test_active()&&!rec_uninstall_active&&!rec_uninstall_binding_active&&
            !ro_memory(1)&&!ro_memory(2)&&!web_conn_dispatching&&conns[0].fd==-1&&!conns[0].buf);
        assert(!ubh_receipt.attempted&&!ubh_observation.settings_removed);
        snprintf(path,sizeof(path),"%s/uninstall.sh.json",LX06_SETTINGS_DIR);assert(!access(path,F_OK));
        close(sv[1]);assert(u_fdcount()==before);cases++;
    }
    http_init();printf("script_sources cases=%d borrowed_clean=1 fd_stable=1\n",cases);
}
#endif
