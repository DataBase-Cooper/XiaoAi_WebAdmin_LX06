/* Synthetic dispatch only. Actual receive/session/response/request code is
 * mechanically extracted from the pinned webd, never a listener or device. */
#ifndef LX06_RECOGNITION_JOINT_HTTP_FIXTURE
#error "joint HTTP tests are fixture-only"
#endif
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>
#include "ctl-request.h"
#include "web-joint-http.generated.h"
#include "web-connections.generated.h"
/* Unused legacy writer entry remains unavailable, never executed. */
typedef int (*web_writer_review)(void *,int,const char *,const unsigned char *,size_t,void *);
static int web_writer_request_run(struct ctl_http_request *r,int op,const char *name,
        const unsigned char *data,size_t n,web_writer_review review,void *ctx,int *a,int *b) {
    (void)r;(void)op;(void)name;(void)data;(void)n;(void)review;(void)ctx;(void)a;(void)b;
    abort();
}
#include "ctl-web-connection.inc"
#include "ctl-web-session.inc"
static struct ctl_http_request *jh_request;
static conn_t *jh_connection;
static struct web_session_gate jh_editor;
static struct timespec jh_now,jh_deadline={10,0};
static int jh_send_calls,jh_bytes,jh_logs,jh_fault,jh_limit,jh_retire,jh_errors,jh_routes,jh_operation;
static int jh_dependency_fail,jh_route_result,jh_status;
static int jh_initialized;
static ssize_t response_test_write(int fd,const char *data,size_t n) {
    jh_send_calls++;
    if(jh_connection) {
        struct web_conn_owner *o=web_conn_owner_for(jh_connection);
        if(!o->borrowed||!jh_connection->buf||jh_connection->fd!=fd||
           !ctl_http_request_finished(jh_request)||o->slot.active) jh_errors++;
        if(jh_retire) {
            char *body=jh_connection->buf;
            if(jh_retire==1) conn_close(jh_connection);else conn_reset(jh_connection);
            jh_retire=0;
            if(jh_connection->buf!=body||jh_connection->fd!=fd) jh_errors++;
        }
    }
    if(jh_fault&&jh_send_calls==1) {errno=jh_fault;return -1;}
    if(jh_limit>0&&n>(size_t)jh_limit) n=(size_t)jh_limit;
    ssize_t rc=send(fd,data,n,MSG_NOSIGNAL);
    if(rc>0) jh_bytes+=(int)rc;
    return rc;
}
static void response_test_log(const char *ip,const char *method,const char *path,int code) {
    (void)ip;(void)method;(void)path;jh_logs++;jh_status=code;
}
#include "web-response.generated.h"
#ifdef LX06_RECOGNITION_EXTENSION_HTTP_FIXTURE
static void ea_send_projection(int,const char *);
#define JOINT_HTTP_SEND_PROJECTION(fd,output) ea_send_projection(fd,output)
#endif
#include "recognition-joint-http.inc"
static struct joint_http_result jh_result;
static joint_http_service jh_service;
#ifdef LX06_RECOGNITION_EXTENSION_HTTP_FIXTURE
#include "recognition-extension-http.inc"
#define JH_SERVICE ea_transport_service
#else
#define JH_SERVICE jh_service
#endif
static int64_t lk_now_ms(void) {return 0;}
static void ota_stream_free(ota_stream *s) {if(s) abort();}
static void ota_http_data(conn_t *c,const char *p,size_t n) {(void)c;(void)p;(void)n;abort();}
static int ota_http_begin(conn_t *c) {(void)c;return 0;}
static void send_err(int fd,int code,const char *title,const char *body) {
    response_original_send_err(fd,code,title,body);
}
static int jh_clock(void *ctx,struct timespec *now) {(void)ctx;*now=jh_now;return 0;}
static int jh_dependency(void *ctx) {
    (void)ctx;
#ifdef LX06_RECOGNITION_EXTENSION_HTTP_FIXTURE
    /* Injected HOST policy facts remain live at the same native request gate.
     * They do not implement the missing shared production runtime owner. */
    if(ea_guard_active&&(!ea_allowed||ea_busy||ea_running)) return -1;
#endif
    return jh_dependency_fail;
}
static void route(conn_t *c) {
    struct ctl_http_request request={0};jh_routes++;
    jh_request=&request;jh_connection=c;
    jh_route_result=joint_http_run(c,&request,&jh_editor,&jh_deadline,jh_clock,NULL,
                                  jh_operation,JH_SERVICE,NULL,&jh_result);
#ifdef LX06_RECOGNITION_EXTENSION_HTTP_FIXTURE
    ea_guard_active=0;
#endif
    /* Adapter rejection did not borrow/start/send. Fixed test error only. */
    if(!jh_result.response_attempted) {
        jh_connection=NULL;
        int code=jh_route_result==CTL_REQUEST_DEPENDENCY?401:503;
        response_original_send_err(c->fd,code,"Fixture Refused","{\"fixture_refused\":true}");
    }
    jh_request=NULL;jh_connection=NULL;
}
int jh_gate(void) {return jh_request?ctl_http_request_gate(jh_request):-1;}
int jh_begin(const char *cookie,joint_http_service service) {
    if(web_conn_dispatching||!service) return -1;
    if(jh_initialized) for(size_t i=0;i<MAXCONN;i++)
        if(conns[i].fd>=0||conns[i].buf||web_conn_owners[i].borrowed) return -1;
    for(size_t i=0;i<MAXCONN;i++) {
        conns[i].fd=conns[i].ota_fd=conns[i].ota_lock_fd=-1;
        memset(&web_conn_owners[i],0,sizeof(web_conn_owners[i]));
    }
    jh_initialized=1;
    web_session_gate_end(&jh_editor);
    jh_service=service;jh_now=(struct timespec){0,0};jh_dependency_fail=0;
    return web_session_gate_begin(&jh_editor,cookie,jh_dependency,NULL);
}
int jh_attach(int fd,int operation) {
    if(web_conn_dispatching||conns[0].fd>=0||operation<0||operation>4) return -1;
    memset(&conns[0],0,sizeof(conns[0]));conns[0].fd=fd;conns[0].last_act=time(NULL);
    conns[0].ota_fd=conns[0].ota_lock_fd=-1;
    snprintf(conns[0].cip,sizeof(conns[0].cip),"fixture");
    jh_operation=operation;jh_send_calls=jh_bytes=jh_logs=jh_errors=jh_routes=jh_status=0;
    jh_result=(struct joint_http_result){0,-777,0,0};jh_route_result=-777;
    http_buffer_budget=65536;return 0;
}
void jh_receive(void) {if(!web_conn_dispatching) conn_receive_ready(&conns[0]);}
void jh_close(void) {conn_close(&conns[0]);}
void jh_end(void) {web_session_gate_end(&jh_editor);if(jh_initialized&&!web_conn_dispatching) conn_close(&conns[0]);}
void jh_config(int fault,int limit,int retire) {jh_fault=fault;jh_limit=limit;jh_retire=retire;}
void jh_cancel(int kind) {
    if(kind==1) conn_close(&conns[0]);
    else if(kind==2) conn_reset(&conns[0]);
    else if(kind==3) jh_now=jh_deadline;
    else if(kind==4) jh_dependency_fail=1;
    else if(kind==5) web_session_gate_end(&jh_editor);
}
int jh_value(int key) {
    switch(key) {
    case 0:return jh_result.entered;case 1:return jh_result.service_result;
    case 2:return jh_result.projection_withheld;case 3:return jh_result.response_attempted;
    case 4:return jh_routes;case 5:return jh_send_calls;case 6:return jh_bytes;
    case 7:return jh_logs;case 8:return jh_errors;case 9:return jh_route_result;
    case 10:return conns[0].fd;case 11:return conns[0].buf!=NULL;
    case 12:return web_conn_owners[0].borrowed;case 13:return web_conn_owners[0].slot.active!=NULL;
    case 14:return jh_status;default:return -1;
    }
}
#ifdef JOINT_HTTP_RUNNER
static int jh_runner_kind,jh_runner_calls;
static int jh_runner_service(int operation,const char *body,size_t length,
        char *output,size_t capacity,void *context) {
    (void)context;
    if(operation!=3||length!=2||memcmp(body,"{}",2)||capacity<64||jh_gate()) abort();
    jh_runner_calls++;
    if(jh_begin("webd=fixture-native",jh_runner_service)!=-1||jh_attach(-1,3)!=-1) abort();
    if(jh_runner_kind==1) return -1;
    if(jh_runner_kind>=2) jh_cancel(jh_runner_kind-1);
    memcpy(output,"{\"fixture_only\":true}",22);
    return 0;
}
int main(void) {
    for(int round=0;round<20;round++) for(int kind=0;kind<7;kind++) {
        FILE *sessions=fopen(SESSFILE,"w");
        if(!sessions) return 10;
        fputs("fixture-native\n",sessions);fclose(sessions);
        if(jh_begin("webd=fixture-native",jh_runner_service)) return 11;
        int pair[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,pair)) return 12;
        jh_runner_kind=kind;jh_runner_calls=0;
        if(jh_attach(pair[0],3)) return 13;
        jh_config(kind==0?EINTR:0,kind==0?3:0,0);
        const char raw[]="POST /fixture HTTP/1.1\r\nCookie: webd=fixture-native\r\nContent-Length: 2\r\n\r\n{}";
        if(write(pair[1],raw,sizeof(raw)-1)!=(ssize_t)(sizeof(raw)-1)) return 14;
        jh_receive();
        /* Preserve original reset's caller-owned descriptor contract. */
        if(kind==3) close(pair[0]);
        char received[1024];ssize_t count=read(pair[1],received,sizeof(received)-1);
        close(pair[1]);if(count<=0) return 15;received[count]=0;
        if(!strstr(received,kind==0?"200 OK":"503 Service Unavailable")||
           jh_runner_calls!=1||jh_result.entered!=1||jh_result.response_attempted!=1||
           jh_errors||conns[0].fd!=-1||conns[0].buf||web_conn_owners[0].borrowed||
           web_conn_owners[0].slot.active) return 16;
        if(jh_result.service_result!=(kind==1?-1:0)||
           jh_result.projection_withheld!=(kind>=2)) return 17;
        jh_end();
    }
    puts("joint HTTP transport rounds=20 cases=140; original sender/session/receive; no native settings callback");
    return 0;
}
#endif
