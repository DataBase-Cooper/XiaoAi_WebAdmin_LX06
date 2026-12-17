/* Separate disclosure lifetime, owned until the original result sink returns.
 * The finished mutation request is only inspected, never gated/restarted. */
static int ubs_calls,ubs_bytes,ubs_logs,ubs_status,ubs_errors,ubs_fault,ubs_at,ubs_limit,ubs_retire;
static struct rec_uninstall_response ubs_response;
static ssize_t response_test_write(int fd,const char *data,size_t n) {
    ubs_calls++;
    if(uc_current&&uc_running) {
        struct web_conn_owner *o=web_conn_owner_for(uc_current);
        if(!o||!o->borrowed||o->borrowed_request!=uc_running||!uc_current->buf||
           uc_current->fd!=fd||!ctl_http_request_finished(uc_running)||o->slot.active||
           rec_uninstall_active||uninstall_active||!rec_uninstall_binding_active||
           ro_memory(1)||ro_memory(2)) ubs_errors++;
        if(ubs_retire) {
            char *buffer=uc_current->buf;
            if(ubs_retire==1) conn_close(uc_current);else conn_reset(uc_current);
            ubs_retire=0;
            if(uc_current->buf!=buffer||uc_current->fd!=fd||!o->borrowed) ubs_errors++;
        }
    }
    if(ubs_fault&&ubs_calls==ubs_at) {errno=ubs_fault;return -1;}
    if(ubs_limit>0&&n>(size_t)ubs_limit) n=(size_t)ubs_limit;
    ssize_t rc=send(fd,data,n,MSG_NOSIGNAL);
    if(rc>0) ubs_bytes+=(int)rc;
    return rc;
}
static void response_test_log(const char *ip,const char *method,const char *path,int code) {
    (void)ip;(void)method;(void)path;ubs_logs++;ubs_status=code;
}
#include "web-response.generated.h"
#include "recognition-uninstall-response.inc"
struct ubs_scope {
    struct web_session_gate session;
    conn_t *c;
    struct ctl_http_request *request;
    web_uninstall_http_result observer;
    void *context;
    ctl_request_clock clock;
    void *clock_context;
    struct timespec deadline;
};
static int ubs_current(void *context) {
    struct ubs_scope *s=context;struct timespec now;struct stat st;
    struct web_conn_owner *o=web_conn_owner_for(s->c);
    if(!o||!o->borrowed||o->pending||s->request->reason||
       s->clock(s->clock_context,&now)||now.tv_sec>s->deadline.tv_sec||
       (now.tv_sec==s->deadline.tv_sec&&now.tv_nsec>=s->deadline.tv_nsec)||
       fstat(s->c->fd,&st)||st.st_dev!=s->request->device||st.st_ino!=s->request->inode)
        return -1;
    return 0;
}
static int ubs_disclose(void *context) {
    struct ubs_scope *s=context;
    if(ubs_current(s)||web_session_gate_current(&s->session)||ubs_current(s)) return -1;
    return 0;
}
static void ubs_sink(int fd,int rc,void *context);
static int ubs_body_run(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed,
        web_uninstall_http_result result,void *result_ctx,
        struct web_uninstall_http_observation *observation,
        const struct rec_uninstall_options *options,const char *wake,const char *locks,
        struct rec_uninstall_binding_receipt *receipt) {
    struct ubs_scope s={.c=c,.request=request,.observer=result,.context=result_ctx,
        .clock=clock,.clock_context=clock_ctx,.deadline=*deadline};
    char cookie[512];const char *header=hdr_get(c->buf,"Cookie",cookie,sizeof(cookie));
    int auth=web_session_gate_begin(&s.session,header,dependency,dependency_ctx);
    web_session_gate_erase(cookie,sizeof(cookie));
    if(auth) {web_session_gate_end(&s.session);return CTL_REQUEST_DEPENDENCY;}
    int rc=rec_conn_uninstall_binding_body_run_observed(c,request,deadline,clock,clock_ctx,
        dependency,dependency_ctx,body,review,review_ctx,removed,sync_failed,ubs_sink,&s,
        observation,options,wake,locks,receipt);
    web_session_gate_end(&s.session);return rc;
}
/* Only two test composition substitutions: same previous HTTP call is wrapped
 * for disclosure, and route is wrapped to send static pre-owner refusals. */
#include "ubs-binding-http.generated.c"
static void ubs_sink(int fd,int rc,void *context) {
    struct ubs_scope *s=context;
    s->observer(fd,rc,s->context); /* prior sink asserts borrow/reentry; injects retirement */
    if(rec_uninstall_response_send(fd,rc,&ubh_observation,&ubh_receipt,&uninstall_report_last,
        ubs_disclose,s,&ubs_response)) ubs_errors++;
    /* Used result object cannot emit another response, even via reentry. */
    int calls=ubs_calls;
    if(rec_uninstall_response_send(fd,rc,&ubh_observation,&ubh_receipt,&uninstall_report_last,
        ubs_disclose,s,&ubs_response)!=-1||calls!=ubs_calls) ubs_errors++;
}
static void route(conn_t *c) {
    ubs_captured_route(c);
    if(!ubs_response.attempted) {
        int status=u_status>=400&&u_status<=599?u_status:503;
        response_original_send_err(c->fd,status,"Fixture Refused","{\"fixture_result_unavailable\":true}");
    }
}
void ubs_init(const char *wake,const char *locks,int mode) {
    ubh_init(wake,locks,mode);ubs_response=(struct rec_uninstall_response){0};
    ubs_calls=ubs_bytes=ubs_logs=ubs_status=ubs_errors=ubs_fault=ubs_at=ubs_limit=ubs_retire=0;
}
void ubs_config(int fault,int at,int limit,int retire) {
    ubs_fault=fault;ubs_at=at;ubs_limit=limit;ubs_retire=retire;
}
int ubs_value(int key) {
    int values[]={ubs_calls,ubs_bytes,ubs_logs,ubs_status,ubs_errors,ubs_response.attempted,ubs_response.withheld};
    return key<0||key>=7?-999:values[key];
}
#ifdef UNINSTALL_RESPONSE_RUNNER
int main(void) {
    uc_first_init();char wake[4096],locks[4096],binding[4200],lock[4200];
    snprintf(wake,sizeof(wake),"%s/response-wake",BKDIR);snprintf(locks,sizeof(locks),"%s/response-locks",BKDIR);
    assert(!mkdir(wake,0700));assert(!mkdir(locks,0700));
    snprintf(binding,sizeof(binding),"%s/official_bind",wake);snprintf(lock,sizeof(lock),"%s/lx06-ww-mutate.lock",locks);
    assert(!u_write(lock,"",0600));int before=u_fdcount(),cases=0;
    for(int round=0;round<20;round++) for(int mode=0;mode<10;mode++) {
        ubs_init(wake,locks,mode<4?mode:0);assert(!u_seed());assert(!u_write(binding,"uninstall.sh\n",0600));
        assert(!u_write(SESSFILE,"offline-session-a\noffline-session-b\n",0600));
        int sv[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sv));assert(!uc_attach(0,sv[0],sv[1]));
        const char wire[]="POST /api/apps/uninstall HTTP/1.1\r\nCookie: webd=offline-session-a\r\n"
            "Content-Length: 23\r\n\r\n{\"name\":\"uninstall.sh\"}";
        if(mode==4) uc_config(4001,10,0);
        if(mode==5) uc_config(5000,1,0);
        if(mode==6) ubs_config(EINTR,1,7,1);
        if(mode==7) ubs_config(EPIPE,1,0,0);
        if(mode==8) ubs_config(EAGAIN,2,0,0);
        if(mode==9) ubs_config(0,0,11,2);
        assert(write(sv[1],wire,sizeof(wire)-1)==sizeof(wire)-1);uc_receive(0);
        assert(ubs_logs==(mode==7||mode==8?0:1)&&ubs_response.attempted&&!ubs_errors&&!ubh_errors&&!uc_errors&&!u_lock_errors);
        assert(!web_conn_dispatching&&!rec_uninstall_binding_active&&!rec_uninstall_options&&!ru_live());
        assert(!ro_memory(1)&&!ro_memory(2)&&conns[0].fd==-1&&!conns[0].buf&&!rec_test_calls());
        char bytes[2048];ssize_t n=recv(sv[1],bytes,sizeof(bytes),MSG_DONTWAIT);assert(n>=0);
        if(mode==7) assert(!n);
        else assert(n>0);
        if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
        close(sv[1]);cases++;assert(u_fdcount()==before);
    }
    http_init();printf("joint uninstall response rounds=20 cases=%d fd_stable=1 no_matcher=1\n",cases);
    return 0;
}
#endif
