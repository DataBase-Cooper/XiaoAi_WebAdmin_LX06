/* Host-only injections after original gates and around the original rename. */
static int rku_test_kind,rku_test_hits;
void rku_test_config(int kind) {rku_test_kind=kind;rku_test_hits=0;}
int rku_test_count(void) {return rku_test_hits;}
static void rku_test_before_commit(int kind) {
    if(rku_test_kind!=kind||rku_test_hits) return;
    char path[4200];snprintf(path,sizeof(path),"%s/official_xiaoai",ub_wake);
    assert(!u_write(path,"0\n",0600));rku_test_hits++;
}
#ifdef UNINSTALL_BINDING_HTTP_RUNNER
static int rku_native_mode,rku_native_changed;
static void rku_native_event(int stage) {
    if(rku_native_changed) return;
    if(rku_native_mode==4) {
        if(stage!=4001) return; /* successful original binding rename */
    } else if(stage!=1) return;
    char path[4200],replacement[4200];
    const char *name=rku_native_mode==2?"official_bind":
        (rku_native_mode==3?"lx06-ww-mutate.lock":"official_xiaoai");
    const char *root=rku_native_mode==3?ubh_locks:ub_wake;
    snprintf(path,sizeof(path),"%s/%s",root,name);
    if(rku_native_mode==1||rku_native_mode==3) {
        snprintf(replacement,sizeof(replacement),"%s/replacement",root);
        assert(!u_write(replacement,rku_native_mode==3?"":"1\n",0600));
        assert(!rename(replacement,path));
    } else assert(!u_write(path,rku_native_mode==2?"peer.sh\n":"0\n",0600));
    rku_native_changed=1;
}
static void rku_native_cases(const char *wake,const char *locks,const char *binding) {
    int before=u_fdcount(),cases=0;
    for(int round=0;round<10;round++) for(int mode=1;mode<=4;mode++) {
        ubh_init(wake,locks,0);assert(!u_seed());assert(!u_write(binding,"uninstall.sh\n",0600));
        assert(!u_write(SESSFILE,"offline-session-a\noffline-session-b\n",0600));
        char path[4200];snprintf(path,sizeof(path),"%s/official_xiaoai",wake);
        assert(!u_write(path,"1\n",0600));
        rkn_test_config(0);rkt_test_config(0);rku_test_config(0);
        rku_native_mode=mode;rku_native_changed=0;ubh_extra=rku_native_event;
        int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
        const char wire[]="POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\n"
            "Content-Length: 23\r\n\r\n{\"name\":\"uninstall.sh\"}";
        assert(write(sv[1],wire,sizeof(wire)-1)==sizeof(wire)-1);uc_receive(0);
        assert(rku_native_changed&&u_status==503&&ubh_sinks==1&&!ubh_errors&&!uc_errors&&!u_lock_errors);
        assert(!rkt_test_commits()&&!rkn_test_active()&&!rec_uninstall_active&&!rec_uninstall_binding_active&&
            !ro_memory(1)&&!ro_memory(2)&&!web_conn_dispatching&&conns[0].fd==-1&&!conns[0].buf);
        if(mode!=4) assert(!ubh_receipt.attempted&&!ubh_observation.settings_removed);
        else assert(ubh_receipt.renamed&&ubh_observation.settings_removed);
        close(sv[1]);assert(u_fdcount()==before);cases++;
    }
    http_init();printf("wake_sources cases=%d borrowed_clean=1 fd_stable=1\n",cases);
}
#endif
