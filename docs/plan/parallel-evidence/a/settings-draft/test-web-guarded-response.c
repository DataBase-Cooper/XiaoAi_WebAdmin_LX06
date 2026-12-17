/* Composition only: pinned original HTTP/owner/sender and opt-in path guards.
 * Faults and observations are host-only; no user script or device action. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UNINSTALL_PATHS_FIXTURE)
#error "guarded response is fixture-only"
#endif
static int guarded_kind,guarded_seen,guarded_errors;
static uninstall_test_event guarded_callback;
static void guarded_event(int stage) {
    uc_inject(stage);
    if(guarded_callback) guarded_callback(stage);
    int target=guarded_kind==1?1004:10;
    if(!guarded_kind||stage!=target||guarded_seen) return;
    guarded_seen++;
    if(rename(WEB_META_DIR "/.deploy.lock",WEB_META_DIR "/retained-marker")||
       u_write(WEB_META_DIR "/.deploy.lock","uninstall.sh\n",0600)) guarded_errors++;
}
void guarded_config(int kind) {
    guarded_kind=kind;guarded_seen=guarded_errors=0;guarded_callback=NULL;
    u_event=guarded_event;
}
void guarded_events(uninstall_test_event callback) { guarded_callback=callback; }
void guarded_expire(void) { uc_now=uc_deadline; }
int guarded_attach(int index,int fd,int peer) {
    int rc=uc_attach(index,fd,peer);
    if(!rc) memset(&response_observation,0,sizeof(response_observation));
    return rc;
}
int guarded_value(int key) {
    if(key==0) return guarded_seen;
    if(key==1) return guarded_errors;
    return -999;
}
#ifndef WEB_RESPONSE_NO_GUARDED_MAIN
static int guarded_cycle(int mode,int fault,int *maximum) {
    response_init();if(u_seed()) return 10;
    guarded_config(mode==1?1:mode==2?2:0);
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||guarded_attach(0,sv[0],sv[1])) return 11;
    const char *body="{\"name\":\"uninstall.sh\"}";
    char wire[512];int n=snprintf(wire,sizeof(wire),
        "POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Length: %zu\r\n\r\n%s",strlen(body),body);
    if(write(sv[1],wire,(size_t)n)!=n) return 12;
    if(mode==3) uc_config(8,1,0);
    if(mode==4) uc_config(10,1,0);
    if(mode==5) response_config(EAGAIN,1,0,0);
    if(mode==6) response_config(0,0,11,1);
    if(mode==7) response_config(0,0,13,2);
    if(mode==8) response_config(EINTR,1,7,0);
    if(mode==9) response_config(EPIPE,2,0,0);
    u_fault=fault;uc_receive(0);*maximum=u_syncs;
    int status=(mode==1||mode==3)?503:200;
    if(!fault&&u_status!=status) return 13;
    if(response_attempts!=1||response_errors||uc_errors||u_lock_errors||guarded_errors||
       !response_observation.owner_called||response_observation.handler_returned!=(uc_result==0)||
       conns[0].fd!=-1||conns[0].buf||web_conn_dispatching||
       web_conn_owners[0].borrowed||web_conn_owners[0].slot.active) {
        fprintf(stderr,"guarded mode=%d fault=%d rc=%d status=%d response_errors=%d owner=%d returned=%d\n",
            mode,fault,uc_result,u_status,response_errors,response_observation.owner_called,
            response_observation.handler_returned);return 14;
    }
    int retained=mode==1||mode==2;
    if(response_observation.marker_release_refused!=retained||
       (access(WEB_META_DIR "/.deploy.lock",F_OK)==0)!=retained) return 15;
    if(!fault&&response_observation.settings_removed!=(mode!=1&&mode!=3)) return 16;
    if(retained) {
        if(guarded_seen!=1||unlink(WEB_META_DIR "/.deploy.lock")||
           unlink(WEB_META_DIR "/retained-marker")) return 17;
    }
    if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]); /* Host closes original reset's old fd. */
    close(sv[1]);return 0;
}
int main(void) {
    uc_first_init();if(u_write(SESSFILE,"offline-session-a\n",0600)) return 1;
    int before=u_fdcount(),cases=0;
    for(int round=0;round<20;round++) {
        int maximum=0,ignored=0;
        for(int mode=0;mode<10;mode++) {
            int rc=guarded_cycle(mode,0,mode?&ignored:&maximum);if(rc) return rc;
            cases++;if(u_fdcount()!=before) return 20;
        }
        for(int fault=1;fault<=maximum;fault++) {
            int rc=guarded_cycle(0,fault,&ignored);if(rc) return rc;
            cases++;if(u_fdcount()!=before) return 21;
        }
    }
    response_init();printf("guarded response rounds=20 cases=%d fd_stable=1\n",cases);return 0;
}
#endif
