/* Real route/session/JSON -> original connection and uninstall owners.
 * Response and external services remain explicit host capture/stubs. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "HTTP tests are fixture-only"
#endif
static int http_dispatches,http_unavailable_calls,http_started,http_mutate;
static int http_dependency(void *ctx) {
    if(http_mutate&&uc_current) {
        /* Same-length valid JSON: a gate must not redirect the fixed review
         * name by changing the connection's borrowed body during preparation. */
        char *body=uc_current->buf+uc_current->head_end;
        char *name=strstr(body,"uninstall.sh");
        if(name) memcpy(name,"different.sh",12);
        http_mutate=0;
    }
    return uc_dependency(ctx);
}
static void http_unavailable(void) { http_unavailable_calls++;u_status=501; }
static void http_uninstall_dispatch(int fd,const char *body) {
    if(!uc_current||!uc_running||fd!=uc_current->fd||body!=uc_current->buf+uc_current->head_end) abort();
    http_dispatches++;
    uc_result=web_conn_uninstall_body_run(uc_current,uc_running,&uc_deadline,uc_clock,NULL,
        http_dependency,NULL,body,uc_review,NULL,&uc_removed,&uc_sync_failed);
    http_started=uc_running->state!=0;
}
#define WEB_UNINSTALL_HTTP_ROUTE
#include "web-uninstall-http.generated.h"
#undef WEB_UNINSTALL_HTTP_ROUTE
static void route(conn_t *c) {
    struct ctl_http_request request={0};
    int unavailable_before=http_unavailable_calls;
    uc_current=c;uc_running=&request;uc_routes++;
    http_original_route(c);
    /* Logout has an inline success response after sess_remove. Its session
     * mutation is unavailable here too: never expose that synthetic success
     * as if this fixture had executed another product handler. */
    if(http_unavailable_calls!=unavailable_before) {
        u_status=501;strcpy(u_response,"{\"fixture_unavailable\":true}");
    }
    uc_reason=request.reason;
    uc_running=NULL;uc_current=NULL;
}
void http_init(void) { uc_init();http_dispatches=http_unavailable_calls=http_started=http_mutate=0; }
void http_mutate_body(void) { http_mutate=1; }
int http_value(int key) {
    if(key==0) return http_dispatches;
    if(key==1) return http_unavailable_calls;
    if(key==2) return http_started;
    return -999;
}
#ifndef WEB_UNINSTALL_HTTP_NO_MAIN
static int http_cycle(const char *target,const char *cookie,const char *body,int status,
                      int dispatch,int started,int at,int action,int fault) {
    http_init();if(u_seed()) return 10;
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)) return 11;
    if(uc_attach(0,sv[0],sv[1])) return 12;
    char wire[2048];
    int n=snprintf(wire,sizeof(wire),"POST %s HTTP/1.1\r\nCookie: %s\r\nContent-Length: %zu\r\n\r\n%s",
                   target,cookie,strlen(body),body);
    if(n<0||(size_t)n>=sizeof(wire)||write(sv[1],wire,(size_t)n)!=n) return 13;
    uc_config(at,action,0);u_fault=fault;
    uc_receive(0);
    int ok=uc_routes==1&&http_dispatches==dispatch&&http_started==started&&
        (!status||u_status==status)&&!uc_errors&&!u_lock_errors&&
        conns[0].fd==-1&&!conns[0].buf&&!web_conn_dispatching&&
        !web_conn_owners[0].borrowed&&!web_conn_owners[0].pending&&
        !web_conn_owners[0].slot.active&&access(WEB_META_DIR "/.deploy.lock",F_OK)!=0;
    if(action) ok=ok&&uc_seen==1;
    if(!started) ok=ok&&access(APPPERSIST "/uninstall.sh",F_OK)==0&&
                            access(LX06_SETTINGS_DIR "/uninstall.sh.json",F_OK)==0;
    if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    close(sv[1]);return ok?0:14;
}
int main(void) {
    uc_first_init();
    if(u_write(SESSFILE,"offline-session-a\noffline-session-b\n",0600)) return 1;
    int before=u_fdcount(),count=0;
    const char *good="{\"name\":\"uninstall.sh\"}";
    for(int round=0;round<20;round++) {
        if(http_cycle("/api/apps/uninstall?source=fixture","other=x; webd=offline-session-b",good,200,1,1,0,0,0)) return 20;
        int maximum=u_syncs;count++;
        if(http_cycle("/api/apps/uninstall","webd=wrong",good,401,0,0,0,0,0)||
           http_cycle("/api/apps/uninstall","webd=offline-session-a","{\"name\":\"../bad\"}",400,1,0,0,0,0)||
           http_cycle("/api/apps/uninstall","webd=offline-session-a","{\"name\":\"uninstall.sh\",\"name\":\"x\"}",400,1,0,0,0,0)||
           http_cycle("/api/apps/uninstall/extra","webd=offline-session-a",good,404,0,0,0,0,0)) return 21;
        count+=4;
        for(int action=1;action<=10;action++) {
            if(http_cycle("/api/apps/uninstall","webd=offline-session-a",good,0,1,1,7,action,0)) return 22;
            count++;
            for(int index=1;index<=maximum;index++) {
                if(http_cycle("/api/apps/uninstall","webd=offline-session-a",good,0,1,1,1000+index,action,0)) return 23;
                count++;
            }
        }
        for(int fault=1;fault<=maximum;fault++) {
            if(http_cycle("/api/apps/uninstall","webd=offline-session-a",good,0,1,1,0,0,fault)) return 24;
            count++;
        }
        if(u_fdcount()!=before) return 25;
    }
    http_init();printf("original HTTP uninstall rounds=20 cases=%d fd_stable=1\n",count);return 0;
}
#endif
