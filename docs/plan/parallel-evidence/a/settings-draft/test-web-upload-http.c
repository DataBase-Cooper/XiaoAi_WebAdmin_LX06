/* Actual host socketpair + pinned original receive/route/auth/preflight/send.
 * External runtime owners remain synthetic. No listener or script execution. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "upload HTTP tests are fixture-only"
#endif
#include <dirent.h>
#include <signal.h>
#ifdef LX06_WEB_SESSION_FIXTURE
#include "ctl-web-session.inc"
#endif
static conn_t *uh_current;
static struct ctl_http_request *uh_request;
static struct timespec uh_now,uh_deadline={10,0};
static struct web_upload_outcome uh_out;
static int uh_peer=-1,uh_routes,uh_dispatches,uh_rc,uh_reason;
static int uh_reviews,uh_dependencies,uh_syncs,uh_lock_errors,uh_errors;
static int uh_busy,uh_exit_bad,uh_conflict,uh_space_bad,uh_preflight[4];
static long uh_tmp_free=65536,uh_data_free=65536;
static int uh_stage,uh_action,uh_seen,uh_fault,uh_dep_fail,uh_review_fail;
static int uh_attempts,uh_logs,uh_calls,uh_bytes,uh_send_fault,uh_send_at,uh_send_limit,uh_send_errno;
static int uh_retire_send,uh_unavailable;
static web_writer_review uh_review_hook;
static void *uh_review_ctx;
static void (*uh_event)(int);
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
static void up_complete(const struct web_upload_outcome *);
#endif
#ifdef LX06_UPLOAD_REPORT_FIXTURE
static void ur_complete(int,int,const struct web_upload_outcome *);
#endif
static int64_t lk_now_ms(void) { return 0; }
static void ota_stream_free(ota_stream *p) { if(p) abort(); }
static void ota_http_data(conn_t *c,const char *p,size_t n) { (void)c;(void)p;(void)n;abort(); }
static int ota_http_begin(conn_t *c) { (void)c;return 0; }
static void uh_inject(int);
#ifdef LX06_UPLOAD_DIRECTORIES_FIXTURE
static void upload_directories_event(unsigned stage) { uh_inject(200+(int)stage); }
#endif
static int uh_clock(void *ctx,struct timespec *out) { (void)ctx;*out=uh_now;return 0; }
static int uh_dependency(void *ctx) { (void)ctx;uh_dependencies++;uh_inject(14);return uh_dep_fail; }
static void uh_check_borrow(conn_t *c) {
    struct web_conn_owner *owner=web_conn_owner_for(c);
    if(!owner||!owner->borrowed||!web_conn_dispatching||!c->buf||c->fd<0||fcntl(c->fd,F_GETFD)<0)
        uh_errors++;
}
static void response_test_log(const char *ip,const char *method,const char *path,int code) {
    (void)ip;(void)method;(void)path;(void)code;uh_logs++;
}
static ssize_t response_test_write(int fd,const char *data,size_t n) {
    uh_calls++;
    if(uh_current&&uh_dispatches) {
        uh_check_borrow(uh_current);
        if(uh_retire_send) {
            int oldfd=uh_current->fd;char *oldbuf=uh_current->buf;
            if(uh_retire_send==1) conn_close(uh_current);else conn_reset(uh_current);
            uh_retire_send=0;
            if(oldfd!=uh_current->fd||oldbuf!=uh_current->buf) uh_errors++;
        }
    }
    if(uh_calls==uh_send_at&&uh_send_fault) { errno=uh_send_fault;uh_send_errno=errno;return -1; }
    if(uh_send_limit>0&&n>(size_t)uh_send_limit) n=(size_t)uh_send_limit;
    ssize_t rc=write(fd,data,n);
    if(rc>0) uh_bytes+=(int)rc;else uh_send_errno=errno;
    return rc;
}
#include "web-response.generated.h"
static void send_err(int fd,int code,const char *title,const char *body) {
    uh_attempts++;response_original_send_err(fd,code,title,body);
}
static void send_json(int fd,const char *body) {
    uh_attempts++;
    if(uh_unavailable) response_original_send_err(fd,501,"Not Implemented","{\"fixture_unavailable\":true}");
    else response_original_send_json(fd,body);
}
static void app_http_error(int fd,int code,const char *message) {
    uh_attempts++;response_original_app_http_error(fd,code,message);
}
static int ext_running(const char *name) { (void)name;uh_preflight[0]++;uh_inject(10);return uh_busy; }
static int lx06_official_kws_enabled(void) { return 1; }
static int lx06_exit_phrases_ok(const char *p,size_t n,int enabled,const char **why) {
    (void)p;(void)n;(void)enabled;uh_preflight[1]++;uh_inject(11);
    if(uh_exit_bad) *why="synthetic exit refusal";
    return uh_exit_bad;
}
static int lx06_phrase_conflicts(const char *p,size_t n,const char *name,const char *dir) {
    (void)p;(void)n;(void)name;(void)dir;uh_preflight[2]++;uh_inject(12);return uh_conflict;
}
static int fs_space_kb(const char *path,long *a,long *b,long *out) {
    (void)path;(void)a;(void)b;uh_preflight[3]++;uh_inject(13);*out=uh_tmp_free;return uh_space_bad;
}
static long data_free_kb(void) { return uh_data_free; }
#include "web-upload.generated.h"
#define WEB_UPLOAD_IMPLEMENTATION
#include "ctl-web-upload.inc"
#undef WEB_UPLOAD_IMPLEMENTATION
#include "ctl-web-upload-http.inc"
static void uh_inject(int stage) {
    if(uh_event) uh_event(stage);
    if(stage!=uh_stage||!uh_action||!uh_current) return;
    uh_seen++;
    int fd=uh_current->fd;char *buffer=uh_current->buf;size_t length=uh_current->buflen;
    switch(uh_action) {
    case 1:conn_close(uh_current);break;
    case 2:conn_reset(uh_current);break;
    case 3:
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
        ctl_http_slot_cancel(&web_conn_owner_for(uh_current)->slot);
#else
        ctl_http_request_cancel(uh_request);
#endif
        break;
    case 4:uh_now=uh_deadline;break;
    case 5:uh_dep_fail=1;break;
    case 6:if(shutdown(uh_peer,SHUT_RDWR)) abort();break;
    case 7: {
        struct ctl_http_request nested={0};struct web_upload_outcome out={.start_status=777};
        if(web_conn_upload_run(uh_current,&nested,&uh_deadline,uh_clock,NULL,NULL,NULL,
            "","",0,NULL,uh_review_hook,uh_review_ctx,&out,NULL,NULL)!=CTL_REQUEST_CONTROL||
            nested.state||out.start_status!=777) uh_errors++;
        break;
    }
    default:abort();
    }
    if(uh_current->fd!=fd||uh_current->buf!=buffer||uh_current->buflen!=length||fcntl(fd,F_GETFD)<0)
        uh_errors++;
    uh_check_borrow(uh_current);
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    int rc=__real_fsync(fd);uh_syncs++;
    if(web_active) {
        int d=cfg_store_open(0),lock=d<0?-1:openat(d,".lock",O_WRONLY|O_CLOEXEC);
        if(lock<0||flock(lock,LOCK_EX|LOCK_NB)==0||errno!=EWOULDBLOCK) uh_lock_errors++;
        if(lock>=0) close(lock);
        if(d>=0) close(d);
    }
    uh_inject(100+uh_syncs);
    if(uh_syncs==uh_fault) { errno=EIO;return -1; }
    return rc;
}
static int uh_review(void *scope,int op,const char *name,const unsigned char *data,size_t n,void *ctx) {
    (void)ctx;uh_reviews++;uh_inject(20);
    return uh_review_fail||(uh_review_hook?uh_review_hook(scope,op,name,data,n,uh_review_ctx):ctl_writer_current(scope));
}
static void uh_complete(int fd,int rc,const struct web_upload_outcome *out,void *ctx) {
    (void)ctx;uh_check_borrow(uh_current);
    if(web_active||upload_preparing||web_conn_owner_for(uh_current)->slot.active) uh_errors++;
#ifdef LX06_UPLOAD_DIRECTORIES_FIXTURE
    if(upload_directories_active) uh_errors++;
#endif
#ifdef LX06_UPLOAD_MARKER_FIXTURE
    if(upload_marker_active) uh_errors++;
#endif
    /* A host sink only. No product upload success contract, optional run,
     * retry, or rollback inferred from these layered outcomes. */
    uh_inject(30);
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    if(!rc&&out) up_complete(out);
#endif
    if(uh_attempts) return;
#ifdef LX06_UPLOAD_REPORT_FIXTURE
    ur_complete(fd,rc,out);return;
#endif
    if(!rc&&out&&!out->start_status&&!out->writer_status&&!out->managed_result)
        send_json(fd,"{\"fixture_saved\":true,\"run_executed\":false}");
    else app_http_error(fd,503,"离线上传未完成");
}
static void http_unavailable(void) { uh_unavailable++; }
static void http_upload_dispatch(int fd,const char *head,const char *body,size_t n,const char *query) {
    if(!uh_current||fd!=uh_current->fd||head!=uh_current->buf||body!=head+uh_current->head_end||
       n!=uh_current->buflen-uh_current->head_end) abort();
    uh_dispatches++;
#ifdef LX06_WEB_SESSION_FIXTURE
    struct web_session_gate session={0};char cookie[512];
    hdr_get(head,"Cookie",cookie,sizeof(cookie));
    int session_rc=web_session_gate_begin(&session,cookie,uh_dependency,NULL);
    web_session_gate_erase(cookie,sizeof(cookie));
    if(session_rc) {
        app_http_error(fd,401,"Unauthorized");return;
    }
    uh_rc=web_conn_upload_run(uh_current,uh_request,&uh_deadline,uh_clock,NULL,
        web_session_gate_current,&session,head,body,n,query,uh_review,NULL,&uh_out,uh_complete,NULL);
    web_session_gate_end(&session);
#else
    uh_rc=web_conn_upload_run(uh_current,uh_request,&uh_deadline,uh_clock,NULL,
        uh_dependency,NULL,head,body,n,query,uh_review,NULL,&uh_out,uh_complete,NULL);
#endif
    if(!uh_attempts) app_http_error(fd,503,"离线借用未完成");
}
#define WEB_UPLOAD_HTTP_ROUTE
#include "web-http.generated.h"
#undef WEB_UPLOAD_HTTP_ROUTE
static void route(conn_t *c) {
    struct ctl_http_request request={0};uh_current=c;uh_request=&request;uh_routes++;
    http_original_route(c);
    if(uh_unavailable&&!uh_attempts) send_err(c->fd,501,"Not Implemented","{\"fixture_unavailable\":true}");
    uh_reason=request.reason;uh_request=NULL;uh_current=NULL;
}
void uh_init(void) {
    for(size_t i=0;i<MAXCONN;i++) conn_close(&conns[i]);
    uh_current=NULL;uh_request=NULL;uh_now=(struct timespec){0,0};uh_peer=-1;
    uh_routes=uh_dispatches=uh_reason=uh_reviews=uh_dependencies=uh_syncs=uh_lock_errors=uh_errors=0;
    uh_stage=uh_action=uh_seen=uh_fault=uh_dep_fail=uh_review_fail=0;
    uh_attempts=uh_logs=uh_calls=uh_bytes=uh_send_fault=uh_send_at=uh_send_limit=uh_send_errno=0;
    uh_retire_send=uh_unavailable=uh_busy=uh_exit_bad=uh_conflict=uh_space_bad=0;
    memset(uh_preflight,0,sizeof(uh_preflight));uh_tmp_free=uh_data_free=65536;
    memset(&uh_out,0,sizeof(uh_out));uh_out.start_status=uh_out.writer_status=uh_out.managed_result=777;
    uh_rc=777;uh_review_hook=NULL;uh_review_ctx=NULL;uh_event=NULL;http_buffer_budget=32768;
#ifdef LX06_UPLOAD_MARKER_FIXTURE
    if(upload_marker_active) abort();
    upload_marker_last_release_refused=0;
#endif
    signal(SIGPIPE,SIG_IGN);
}
void uh_first_init(void) {
    for(size_t i=0;i<MAXCONN;i++) conns[i].fd=conns[i].ota_fd=conns[i].ota_lock_fd=-1;
    uh_init();
}
int uh_attach(int fd,int peer) {
    if(conns[0].fd>=0) return -1;
    conn_reset(&conns[0]);conns[0].fd=fd;conns[0].last_act=time(NULL);uh_peer=peer;return 0;
}
void uh_receive(void) { conn_receive_ready(&conns[0]); }
void uh_config(int stage,int action,int fault,int reject) { uh_stage=stage;uh_action=action;uh_fault=fault;uh_review_fail=reject; }
void uh_send_config(int fault,int at,int limit,int retire) { uh_send_fault=fault;uh_send_at=at;uh_send_limit=limit;uh_retire_send=retire; }
void uh_preflight_config(int busy,int exit_bad,int conflict,int space_bad,long tmp_free,long data_free) {
    uh_busy=busy;uh_exit_bad=exit_bad;uh_conflict=conflict;uh_space_bad=space_bad;uh_tmp_free=tmp_free;uh_data_free=data_free;
}
void uh_set_review(web_writer_review review,void *ctx) { uh_review_hook=review;uh_review_ctx=ctx; }
void uh_set_event(void (*event)(int)) { uh_event=event; }
long uh_value(int key) {
    switch(key) {
    case 0:return uh_routes;case 1:return uh_dispatches;case 2:return uh_rc;
    case 3:return uh_out.start_status;case 4:return uh_out.writer_status;case 5:return uh_out.managed_result;
    case 6:return uh_reviews;case 7:return uh_dependencies;case 8:return uh_syncs;case 9:return uh_reason;
    case 10:return uh_attempts;case 11:return uh_logs;case 12:return uh_calls;case 13:return uh_errors;
    case 14:return conns[0].fd;case 15:return conns[0].buf!=NULL;case 16:return web_conn_owners[0].slot.active!=NULL;
    case 17:return web_conn_owners[0].borrowed;case 18:return web_conn_owners[0].pending;case 19:return web_conn_dispatching;
    case 20:return uh_out.run_requested;case 21:return uh_out.uploaded_length;case 22:return uh_send_errno;
    case 23:return upload_preparing;case 24:return uh_seen;case 25:return uh_lock_errors;
#ifdef LX06_UPLOAD_MARKER_FIXTURE
    case 26:return upload_marker_active!=NULL;case 27:return upload_marker_last_release_refused;
#endif
    default:return key>=30&&key<34?uh_preflight[key-30]:-999;
    }
}
#ifndef WEB_UPLOAD_HTTP_NO_MAIN
static int uh_fd_count(void) { DIR *d=opendir("/proc/self/fd");if(!d) return -1;int n=0;while(readdir(d)) n++;closedir(d);return n; }
int main(void) {
    uh_first_init();
    int token=open(SESSFILE,O_WRONLY|O_CREAT|O_TRUNC,0600);
    if(token<0||write(token,"offline-session-a\n",18)!=18||close(token)) return 1;
    int before=uh_fd_count(),cases=0;
    for(int round=0;round<20;round++) for(int mode=0;mode<12;mode++) {
        uh_init();int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return 2;
        const char body[]="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n#!/bin/sh\r\nexit 2\r\n\r\n--synthetic--\r\n";
        char wire[1024];int n=snprintf(wire,sizeof(wire),"POST /api/apps?run=1 HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s",sizeof(body)-1,body);
        if(write(sv[1],wire,(size_t)n)!=n) return 3;
        if(mode==1) uh_send_config(EINTR,1,7,0);
        if(mode==2) uh_send_config(EAGAIN,1,0,0);
        if(mode==3) uh_send_config(EPIPE,2,0,0);
        if(mode==4) uh_send_config(0,0,11,1);
        if(mode==5) uh_send_config(0,0,13,2);
        if(mode==6) uh_config(11,1,0,0);
        if(mode==7) uh_config(11,2,0,0);
        if(mode==8) uh_config(20,4,0,0);
        if(mode==9) uh_config(20,7,0,0);
        if(mode==10) uh_config(0,0,1,0);
        if(mode==11) uh_busy=1;
        uh_receive();
        if(uh_attempts!=1||uh_errors||uh_lock_errors||conns[0].fd!=-1||conns[0].buf||
           web_conn_dispatching||web_conn_owners[0].borrowed||web_conn_owners[0].slot.active||upload_preparing) return 4;
        if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]); /* Original reset retains old fd. */
        char out[2048];ssize_t got=read(sv[1],out,sizeof(out));
        if(mode!=2&&got<=0) return 5;
        close(sv[1]);cases++;if(uh_fd_count()!=before) return 6;
    }
    uh_init();printf("upload HTTP rounds=20 cases=%d fd_stable=1\n",cases);return 0;
}
#endif
