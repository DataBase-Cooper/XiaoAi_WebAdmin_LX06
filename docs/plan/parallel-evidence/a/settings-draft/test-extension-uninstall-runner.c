/* After the unchanged original binding HTTP runner, in the same process. */
int rkn_test_invalid(void) {
    int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
    struct ctl_http_request old={0},next={0};int a=777,b=888;
    assert(!ctl_http_request_begin(&old,&web_conn_owners[0].slot,sv[0],&uc_deadline,uc_clock,NULL,NULL,NULL));
    struct rec_uninstall_binding_receipt receipt={777,777,777,777,777,777,777};
    struct web_uninstall_http_observation observation={.owner_called=777};
    assert(rkn_conn_run(&conns[0],&next,&uc_deadline,uc_clock,NULL,NULL,NULL,
        "{\"name\":\"uninstall.sh\"}",u_review,NULL,&a,&b,ubh_result,NULL,&observation,
        &ubh_options,ub_wake,ubh_locks,&receipt,NULL,NULL)==CTL_REQUEST_CONTROL);
    assert(!next.state&&a==777&&b==888&&receipt.snapshots==777&&observation.owner_called==777&&
        web_conn_owners[0].slot.active==&old&&!rkn_test_active());
    ctl_http_request_finish(&old);conn_close(&conns[0]);close(sv[1]);return 0;
}
#ifdef UNINSTALL_BINDING_HTTP_RUNNER
static int rkn_native_version,rkn_native_external;
static void rkn_native_write(void) {
    char envelope[CFG_BYTES+1],raw[CFG_BYTES+1],path[4096];
    assert(!rkn_test_pending(rkn_native_version,envelope));
    int n=snprintf(raw,sizeof(raw),"{\"lx06_extension_intent_v1\":\"%s\"}",envelope);
    assert(n>0&&(size_t)n<sizeof(raw));
    snprintf(path,sizeof(path),"%s/native-orphan.json",LX06_SETTINGS_DIR);
    assert(!u_write(path,raw,0600));
}
static void rkn_native_event(int stage) {
    if(stage>=1&&stage<=12) rkn_native_external++;
    if(stage==1) rkn_native_write();
}
static void rkn_native_cases(const char *wake,const char *locks,const char *binding) {
    int before=u_fdcount(),cases=0;char file[4096],target[4096];
    snprintf(file,sizeof(file),"%s/native-orphan.json",LX06_SETTINGS_DIR);
    snprintf(target,sizeof(target),"%s/uninstall.sh.json",LX06_SETTINGS_DIR);
    for(int round=0;round<10;round++) for(int version=1;version<=2;version++)
      for(int arrival=0;arrival<=1;arrival++) {
        ubh_init(wake,locks,0);assert(!u_seed());assert(!u_write(binding,"uninstall.sh\n",0600));
        assert(!u_write(SESSFILE,"offline-session-a\noffline-session-b\n",0600));
        rkn_test_config(0);rkn_native_version=version;rkn_native_external=0;
        ubh_extra=rkn_native_event;if(!arrival) rkn_native_write();
        int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
        const char wire[]="POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\n"
            "Content-Length: 23\r\n\r\n{\"name\":\"uninstall.sh\"}";
        assert(write(sv[1],wire,sizeof(wire)-1)==sizeof(wire)-1);uc_receive(0);
        assert(u_status==503&&ubh_sinks==1&&!ubh_errors&&!uc_errors&&!u_lock_errors);
        assert(!rkn_test_active()&&!rec_uninstall_active&&!rec_uninstall_binding_active&&
            !ro_memory(1)&&!ro_memory(2)&&!web_conn_dispatching&&conns[0].fd==-1&&!conns[0].buf);
        assert(!ubh_receipt.attempted&&!ubh_receipt.snapshots&&!ubh_observation.settings_removed);
        assert(!access(target,F_OK)&&rkn_native_external==arrival);
        assert(!unlink(file));close(sv[1]);assert(u_fdcount()==before);cases++;
    }
    http_init();printf("extension_uninstall pending_v1_v2_cases=%d borrowed_clean=1 fd_stable=1\n",cases);
}
#endif
