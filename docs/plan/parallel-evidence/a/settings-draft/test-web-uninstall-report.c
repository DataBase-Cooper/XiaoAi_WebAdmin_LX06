/* Private observations only. Original HTTP response is left byte-identical. */
#ifndef LX06_UNINSTALL_REPORT_FIXTURE
#error "uninstall report tests are fixture-only"
#endif
int delete_report_value(int phase,int field) {
    /* Bind reads to this connection's existing owner observation. A rejected
     * HTTP request must never expose the previous owner's saved trace. */
    if(!response_observation.owner_called) return -999;
    if(phase<0) {
        struct uninstall_report_summary s=uninstall_report_describe(&uninstall_report_last);
        switch(field) {
        case 0:return s.complete;case 1:return s.changed;case 2:return s.sync_uncertain;
        case 3:return s.cleanup_warning;case 4:return s.needs_reread;
        case 5:return uninstall_report_last.owner_entered;
        case 6:return uninstall_report_last.request_result;
        case 7:return uninstall_report_last.marker_refused;
        case 8:return uninstall_report_last.cleanup_attempted;
        case 9:return uninstall_report_last.cleanup_result;
        case 10:return uninstall_report_active!=NULL;
        default:return -999;
        }
    }
    if(phase>=DR_PHASES) return -999;
    const struct uninstall_report_step *p=&uninstall_report_last.steps[phase];
    switch(field) {
    case 0:return p->entered;case 1:return p->returned;case 2:return p->failed;
    case 3:return p->error;case 4:return p->removed;case 5:return p->absent;
    case 6:return p->published;case 7:return p->file_sync;case 8:return p->parent_sync;
    case 9:return p->sync_error;case 10:return p->scratch_error;default:return -999;
    }
}
#ifndef WEB_UNINSTALL_REPORT_NO_MAIN
/* Cancel at the real original syscall/external/review boundary. The report
 * observes what already happened; the existing gate alone stops later work. */
static int delete_report_injected(int at,int action) {
    response_init();if(u_seed()) return 60;
    guarded_config(0);
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||guarded_attach(0,sv[0],sv[1])) return 61;
    const char *body="{\"name\":\"uninstall.sh\"}";
    char wire[512];int n=snprintf(wire,sizeof(wire),
        "POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Length: %zu\r\n\r\n%s",strlen(body),body);
    if(write(sv[1],wire,(size_t)n)!=n) return 62;
    uc_config(at,action,0);uc_receive(0);
    struct uninstall_report_summary s=uninstall_report_describe(&uninstall_report_last);
    int changed=0;
    for(int i=0;i<DR_PHASES;i++) {
        const struct uninstall_report_step *p=&uninstall_report_last.steps[i];
        if(i!=DR_TAKE&&i!=DR_RELEASE&&(p->removed||p->published)) changed=1;
        if(p->sync_error) return 63; /* Cancellation is not an fsync error. */
    }
    if(uc_seen!=1||uc_errors||u_lock_errors||response_errors||response_attempts!=1||
       !response_observation.owner_called||uninstall_report_active||uninstall_report_name||
       uninstall_report_last.request_result!=uc_result||s.changed!=changed||
       s.complete!=(u_status==200)||(!s.complete&&!s.needs_reread)||
       conns[0].fd!=-1||conns[0].buf||web_conn_dispatching||
       web_conn_owners[0].borrowed||web_conn_owners[0].slot.active||
       access(WEB_META_DIR "/.deploy.lock",F_OK)==0) return 64;
    if(s.complete&&(!uninstall_report_last.steps[DR_SETTINGS].removed||
                   !uninstall_report_last.steps[DR_META].published)) return 65;
    if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]); /* Original reset retains old fd. */
    close(sv[1]);return 0;
}
int main(void) {
    uc_first_init();if(u_write(SESSFILE,"offline-session-a\n",0600)) return 1;
    int before=u_fdcount(),cases=0;
    for(int round=0;round<20;round++) {
        int maximum=0,ignored=0;
        for(int mode=0;mode<10;mode++) {
            int rc=guarded_cycle(mode,0,mode?&ignored:&maximum);if(rc) return rc;
            if(uninstall_report_active||uninstall_report_name||
               uninstall_report_last.request_result!=uc_result||
               uninstall_report_last.marker_refused!=response_observation.marker_release_refused||
               uninstall_report_last.owner_complete!=(mode!=1&&mode!=3)) return 51;
            if(mode!=1&&mode!=3&&(!delete_report_value(DR_SETTINGS,4)||
               !delete_report_value(DR_META,6))) return 52;
            cases++;if(u_fdcount()!=before) return 53;
        }
        for(int fault=1;fault<=maximum;fault++) {
            int rc=guarded_cycle(0,fault,&ignored);if(rc) return rc;
            if(uninstall_report_active||uninstall_report_name||
               uninstall_report_last.request_result!=uc_result) return 54;
            if(uninstall_report_last.owner_complete&&
               !uninstall_report_describe(&uninstall_report_last).needs_reread) return 55;
            cases++;if(u_fdcount()!=before) return 56;
        }
        const int actions[]={1,2,5,6,9,10}; /* close/reset/deadline/dependency/peer/cancel */
        for(size_t k=0;k<sizeof(actions)/sizeof(actions[0]);k++) {
            for(int at=1;at<=maximum;at++) {
                int rc=delete_report_injected(1000+at,actions[k]);if(rc) return rc;
                cases++;if(u_fdcount()!=before) return 66;
            }
            for(int at=1;at<=6;at++) { /* All managed reviews under original lock. */
                int rc=delete_report_injected(2000+at,actions[k]);if(rc) return rc;
                cases++;if(u_fdcount()!=before) return 67;
            }
        }
    }
    response_init();printf("uninstall report rounds=20 cases=%d fd_stable=1\n",cases);return 0;
}
#endif
