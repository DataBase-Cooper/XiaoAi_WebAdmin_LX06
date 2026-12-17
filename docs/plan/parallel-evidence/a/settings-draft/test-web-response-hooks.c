/* Observe actual socket sends. Original serialization and EINTR loop retained.
 * Faults below affect only this sender, never managed-file writes. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "response hooks are fixture-only"
#endif
#include <signal.h>
static conn_t *response_connection;
static struct ctl_http_request *response_request;
static int response_attempts,response_logs,response_calls,response_bytes;
static int response_fault,response_at,response_limit,response_errno,response_errors;
static int response_expected_borrow,response_unavailable;
static int response_retire;
static void response_test_log(const char *ip,const char *method,const char *path,int code) {
    (void)ip;(void)method;(void)path;(void)code;response_logs++;
}
static ssize_t response_test_write(int fd,const char *data,size_t n) {
    response_calls++;
    conn_t *c=response_connection;
    /* Header rejection is emitted by original receive before route exists. */
    if(!c) for(size_t i=0;i<MAXCONN;i++) if(conns[i].fd==fd) { c=&conns[i];break; }
    if(!c||fd!=c->fd||fcntl(fd,F_GETFD)<0) response_errors++;
    if(response_expected_borrow&&response_request&&response_request->state) {
        struct web_conn_owner *o=web_conn_owner_for(c);
        if(!o||!o->borrowed||!web_conn_dispatching||!c->buf) response_errors++;
        /* Both original managed/deploy cleanup scopes must already be free. */
        int d=cfg_store_open(0),lock=d<0?-1:openat(d,".lock",O_WRONLY|O_CLOEXEC);
        if(lock<0||flock(lock,LOCK_EX|LOCK_NB)) response_errors++;
        if(lock>=0) close(lock);
        if(d>=0) close(d);
#ifndef LX06_UNINSTALL_PATHS_FIXTURE
        if(access(WEB_META_DIR "/.deploy.lock",F_OK)==0) response_errors++;
#endif
        /* Guarded fixtures verify marker identity/refusal after owner return.
         * A preparation failure can leave a pre-existing unknown marker;
         * responding must not adopt it or treat it as an owned lock. */
    }
    if(response_retire) {
        char *buffer=c->buf;int original=c->fd;
        if(response_retire==1) conn_close(c);else conn_reset(c);
        response_retire=0;
        if(c->buf!=buffer||c->fd!=original||!web_conn_owner_for(c)->borrowed) response_errors++;
    }
    if(response_calls==response_at&&response_fault) {
        errno=response_fault;response_errno=errno;return -1;
    }
    if(response_limit>0&&n>(size_t)response_limit) n=(size_t)response_limit;
    ssize_t rc=write(fd,data,n);
    if(rc>0) response_bytes+=(int)rc;
    else response_errno=errno;
    return rc;
}
#include "web-response.generated.h"
static void response_json(int fd,const char *body) {
    if(response_unavailable) {
        response_attempts++;u_status=501;
        response_original_send_err(fd,501,"Not Implemented","{\"fixture_unavailable\":true}");
        return;
    }
    response_attempts++;u_status=200;
    snprintf(u_response,sizeof(u_response),"%s",body);
    response_original_send_json(fd,body);
}
static void response_error(int fd,int code,const char *title,const char *body) {
    response_attempts++;u_status=code;
    snprintf(u_response,sizeof(u_response),"%s",body);
    response_original_send_err(fd,code,title,body);
}
static void response_app_error(int fd,int code,const char *message) {
    response_attempts++;u_status=code;
    response_original_app_http_error(fd,code,message);
}
/* Macros only redirect calls in private extracted bodies, no second sender. */
#define send_json response_json
#define app_http_error response_app_error
#define send_err response_error
