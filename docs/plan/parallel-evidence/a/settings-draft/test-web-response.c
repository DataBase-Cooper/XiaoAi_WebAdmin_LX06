/* Original HTTP route/uninstall/response over an actual host socketpair.
 * External owners are synthetic. No device operations or listener. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "response runner is fixture-only"
#endif
#ifdef LX06_WEB_SESSION_FIXTURE
#include "ctl-web-session.inc"
#endif
static int response_dispatches;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
static struct web_uninstall_http_observation response_observation;
#endif
static void response_complete(int fd,int rc,void *ctx) {
    (void)ctx;
    /* Preparation/control failures have no original handler response. Map only
     * that absence. A failed/partial send is an attempt and MUST NOT be retried.
     * This is fixture policy, not a new product status/error contract. */
    if(!response_attempts) {
        if(!rc) response_errors++;
        int saved=errno;
        response_app_error(fd,503,"离线准备未完成");
        errno=saved;
    }
}
static void http_unavailable(void) { response_unavailable++; }
static void http_uninstall_dispatch(int fd,const char *body) {
    if(!uc_current||fd!=uc_current->fd||body!=uc_current->buf+uc_current->head_end) abort();
    response_dispatches++;response_expected_borrow=1;
#ifdef LX06_WEB_SESSION_FIXTURE
    struct web_session_gate session={0};char cookie[512];
    hdr_get(uc_current->buf,"Cookie",cookie,sizeof(cookie));
    int session_rc=web_session_gate_begin(&session,cookie,uc_dependency,NULL);
    web_session_gate_erase(cookie,sizeof(cookie));
    if(session_rc) {
        response_expected_borrow=0;response_app_error(fd,401,"Unauthorized");return;
    }
#define RESPONSE_DEPENDENCY web_session_gate_current,&session
#else
#define RESPONSE_DEPENDENCY uc_dependency,NULL
#endif
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    uc_result=web_conn_uninstall_body_run_observed(uc_current,uc_running,&uc_deadline,uc_clock,NULL,
        RESPONSE_DEPENDENCY,body,uc_review,NULL,&uc_removed,&uc_sync_failed,response_complete,NULL,
        &response_observation);
#else
    uc_result=web_conn_uninstall_body_run_response(uc_current,uc_running,&uc_deadline,uc_clock,NULL,
        RESPONSE_DEPENDENCY,body,uc_review,NULL,&uc_removed,&uc_sync_failed,response_complete,NULL);
#endif
#undef RESPONSE_DEPENDENCY
#ifdef LX06_WEB_SESSION_FIXTURE
    web_session_gate_end(&session);
#endif
    response_expected_borrow=0;
    /* Invalid JSON or borrow refusal can exit before entering the borrow. */
    if(!response_attempts) response_complete(fd,uc_result,NULL);
}
#define WEB_UNINSTALL_HTTP_ROUTE
#include "web-uninstall-http.generated.h"
#undef WEB_UNINSTALL_HTTP_ROUTE
static void route(conn_t *c) {
    struct ctl_http_request request={0};
    /* Per-request observations: an unavailable route cannot poison the next
     * explicitly supplied connection in the same process. Keep fault config. */
    response_dispatches=response_attempts=response_logs=response_calls=response_bytes=0;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    memset(&response_observation,0,sizeof(response_observation));
#endif
    response_errno=response_errors=response_unavailable=response_expected_borrow=0;
    uc_current=c;uc_running=&request;response_request=&request;response_connection=c;uc_routes++;
    http_original_route(c);
    if(response_unavailable&&!response_attempts)
        response_error(c->fd,501,"Not Implemented","{\"fixture_unavailable\":true}");
    uc_reason=request.reason;
    response_connection=NULL;response_request=NULL;uc_running=NULL;uc_current=NULL;
}
void response_init(void) {
    uc_init();signal(SIGPIPE,SIG_IGN); /* Same disposition as original webd main. */
    response_connection=NULL;response_request=NULL;response_dispatches=response_attempts=response_logs=0;
    response_calls=response_bytes=response_fault=response_at=response_limit=0;
    response_errno=response_errors=response_expected_borrow=response_unavailable=response_retire=0;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    memset(&response_observation,0,sizeof(response_observation));
#endif
}
void response_config(int fault,int at,int limit,int retire) {
    response_fault=fault;response_at=at;response_limit=limit;response_retire=retire;
}
int response_value(int key) {
    switch(key) {
    case 0:return response_attempts;case 1:return response_logs;case 2:return response_calls;
    case 3:return response_bytes;case 4:return response_errno;case 5:return response_errors;
    case 6:return response_dispatches;default:return -999;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    case 7:return response_observation.owner_called;
    case 8:return response_observation.handler_returned;
    case 9:return response_observation.settings_removed;
    case 10:return response_observation.settings_sync_failed;
    case 11:return response_observation.marker_release_refused;
#endif
    }
}
#ifndef WEB_RESPONSE_NO_MAIN
int main(void) {
    uc_first_init();
    if(u_write(SESSFILE,"offline-session-a\n",0600)) return 1;
    int before=u_fdcount(),cases=0;
    for(int round=0;round<20;round++) {
        for(int mode=0;mode<9;mode++) {
            response_init();if(u_seed()) return 2;
            int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uc_attach(0,sv[0],sv[1])) return 3;
            const char *body="{\"name\":\"uninstall.sh\"}";
            char wire[512];int n=snprintf(wire,sizeof(wire),
                "POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Length: %zu\r\n\r\n%s",strlen(body),body);
            if(write(sv[1],wire,(size_t)n)!=n) return 4;
            if(mode==1) response_config(EINTR,1,7,0);
            if(mode==2) response_config(EAGAIN,1,0,0);
            if(mode==3) response_config(EPIPE,2,0,0);
            if(mode==4) response_config(0,0,11,1);
            if(mode==5) response_config(0,0,13,2);
            if(mode==6) uc_config(8,1,0);
            if(mode==7) uc_config(10,1,0);
            if(mode==8) u_fault=1;
            uc_receive(0);
            char out[2048];ssize_t got=recv(sv[1],out,sizeof(out),MSG_DONTWAIT);
            if(response_attempts!=1||response_errors||uc_errors||u_lock_errors||
               conns[0].fd!=-1||conns[0].buf||web_conn_dispatching||
               web_conn_owners[0].borrowed||web_conn_owners[0].slot.active) return 5;
            if(mode!=2&&got<=0) return 6;
            if((mode==2||mode==3)&&response_logs) return 7;
            if(mode!=6&&mode!=8&&access(LX06_SETTINGS_DIR "/uninstall.sh.json",F_OK)==0) return 8;
            if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]); /* Original reset retains old fd. */
            close(sv[1]);cases++;
            if(u_fdcount()!=before) return 9;
        }
    }
    response_init();printf("response rounds=20 cases=%d fd_stable=1\n",cases);return 0;
}
#endif
