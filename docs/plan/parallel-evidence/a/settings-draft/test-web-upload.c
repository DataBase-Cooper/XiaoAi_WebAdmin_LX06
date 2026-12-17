/* Synthetic host owner for the pinned original upload preflight. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "upload tests are fixture-only"
#endif
#include <sys/socket.h>
#include <dirent.h>
struct upload_fixture {
    struct ctl_http_slot slot;
    struct ctl_http_request request;
    struct timespec now;
    int sockets[2],busy,exit_bad,conflict,space_bad,official;
    long tmp_free,data_free;
    int status,preflight[4],dependencies,reviews,syncs,fault,lock_errors;
    int at,action,dep_action,review_action;
    int adapter_rc;
    struct web_upload_outcome outcome;
    void (*event)(int);
    web_writer_review review;
    void *review_ctx;
};
static struct upload_fixture up={.sockets={-1,-1}};
static int ext_running(const char *name) { (void)name; up.preflight[0]++; return up.busy; }
static int lx06_official_kws_enabled(void) { return up.official; }
static int lx06_exit_phrases_ok(const char *data,size_t n,int official,const char **why) {
    (void)data; (void)n; (void)official; up.preflight[1]++;
    if(up.exit_bad) *why="synthetic required exit refusal";
    return up.exit_bad;
}
static int lx06_phrase_conflicts(const char *data,size_t n,const char *name,const char *dir) {
    (void)data; (void)n; (void)name; (void)dir; up.preflight[2]++; return up.conflict;
}
static int fs_space_kb(const char *path,long *a,long *b,long *out) {
    (void)path; (void)a; (void)b; up.preflight[3]++; *out=up.tmp_free;
    return up.space_bad;
}
static long data_free_kb(void) { return up.data_free; }
static void app_http_error(int fd,int status,const char *message) {
    (void)fd; (void)message; up.status=status;
}
/* Include the generated original preflight only after its owner hooks. */
#include "web-upload.generated.h"
#define WEB_UPLOAD_IMPLEMENTATION
#include "ctl-web-upload.inc"
#undef WEB_UPLOAD_IMPLEMENTATION

static void up_action(int action) {
    switch(action) {
    case 1: ctl_http_request_cancel(&up.request); break;
    case 2: up.now=(struct timespec){10,0}; break;
    case 3: if(shutdown(up.sockets[1],SHUT_RDWR)) abort(); break;
    default: break;
    }
}
static int up_clock(void *ctx,struct timespec *out) { (void)ctx; *out=up.now; return 0; }
static int up_dependency(void *ctx) {
    (void)ctx; up.dependencies++;
    if(up.event) up.event(1);
    up_action(up.dep_action);
    return 0;
}
static void up_locked(void) {
    int d=cfg_store_open(0),f=d<0?-1:openat(d,".lock",O_WRONLY|O_CLOEXEC);
    if(f<0||flock(f,LOCK_EX|LOCK_NB)==0||errno!=EWOULDBLOCK) up.lock_errors++;
    if(f>=0) close(f);
    if(d>=0) close(d);
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    int rc=__real_fsync(fd);
    up.syncs++;
    if(web_active) up_locked();
    if(up.event) up.event(100+up.syncs);
    if(up.syncs==up.at) up_action(up.action);
    if(up.syncs==up.fault) { errno=EIO; return -1; }
    return rc;
}
static int up_review(void *scope,int operation,const char *name,const unsigned char *data,
                     size_t length,void *ctx) {
    (void)ctx; up.reviews++; up_locked(); up_action(up.review_action);
    if(up.event) up.event(2);
    return up.review?up.review(scope,operation,name,data,length,up.review_ctx):ctl_writer_current(scope);
}
void up_close(void) {
    ctl_http_slot_cancel(&up.slot); ctl_http_request_finish(&up.request);
    for(int i=0;i<2;i++) { if(up.sockets[i]>=0) close(up.sockets[i]); up.sockets[i]=-1; }
}
int up_reset(void) {
    up_close(); memset(&up,0,sizeof(up)); up.sockets[0]=up.sockets[1]=-1;
    up.tmp_free=up.data_free=65536; up.official=1;
    up.outcome.start_status=up.outcome.writer_status=up.outcome.managed_result=777;
    if(socketpair(AF_UNIX,SOCK_STREAM,0,up.sockets)) return -1;
    const struct timespec deadline={10,0};
    return ctl_http_request_begin(&up.request,&up.slot,up.sockets[0],&deadline,up_clock,NULL,up_dependency,NULL);
}
void up_config(int busy,int exit_bad,int conflict,int space_bad,long tmp_free,long data_free) {
    up.busy=busy; up.exit_bad=exit_bad; up.conflict=conflict; up.space_bad=space_bad;
    up.tmp_free=tmp_free; up.data_free=data_free;
}
void up_inject(int at,int action,int dep_action,int review_action,int fault) {
    up.at=at; up.action=action; up.dep_action=dep_action; up.review_action=review_action; up.fault=fault;
}
void up_event(void (*event)(int)) { up.event=event; }
int up_run(const char *head,const char *body,size_t length,const char *query,
           web_writer_review review,void *ctx) {
    up.review=review; up.review_ctx=ctx;
    up.adapter_rc=web_upload_request_run(&up.request,up.sockets[0],head,body,length,query,
                                        up_review,NULL,&up.outcome);
    return up.adapter_rc;
}
long up_value(int key) {
    switch(key) {
    case 0: return up.status;
    case 1: return up.outcome.start_status;
    case 2: return up.outcome.writer_status;
    case 3: return up.outcome.managed_result;
    case 4: return up.dependencies;
    case 5: return up.reviews;
    case 6: return up.syncs;
    case 7: return up.lock_errors;
    case 8: return up.slot.active!=NULL;
    case 9: return up.outcome.run_requested;
    case 10: return up.outcome.run_flags;
    case 11: return up.outcome.marker_flags;
    case 12: return up.outcome.uploaded_length;
    case 13: return up.outcome.data_free_kb;
    case 14: return up.request.state;
    case 15: return up.request.reason;
    case 16: return upload_preparing;
    default: return key>=20&&key<24?up.preflight[key-20]:-999;
    }
}
int up_reenter(void) {
    struct web_upload_outcome out={.start_status=777};
    int rc=web_upload_request_run(&up.request,-1,"","",0,NULL,up_review,NULL,&out);
    return rc==-1&&out.start_status==777?0:-1;
}
#ifndef WEB_UPLOAD_NO_MAIN
static int up_fd_count(void) {
    DIR *d=opendir("/proc/self/fd"); if(!d) return -1;
    int n=0; while(readdir(d)) n++; closedir(d); return n;
}
int main(void) {
    const char head[]="Content-Type: multipart/form-data; boundary=synthetic\r\n";
    const char body[]="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n"
        "\r\n#!/bin/sh\r\nexit 2\r\n\r\n--synthetic--\r\n";
    int before=up_fd_count();
    for(int cycle=0;cycle<20;cycle++) {
        if(up_reset()||up_run(head,body,sizeof(body)-1,"run=1&profile=resident",NULL,NULL)||
           up.outcome.start_status||up.outcome.writer_status||up.outcome.managed_result||
           up.slot.active||up.lock_errors||!up.outcome.run_requested||!up.outcome.run_flags) return 10;
        int total=up.syncs;
        for(int action=1;action<=3;action++) {
            if(up_reset()) return 11;
            up_inject(6,action,0,0,0); /* after original tmp-file fsync */
            if(up_run(head,body,sizeof(body)-1,NULL,NULL,NULL)||!up.outcome.managed_result||
               up.slot.active||up.lock_errors||upload_preparing) return 12;
        }
        for(int at=1;at<=total;at++) {
            if(up_reset()) return 13;
            up_inject(0,0,0,0,at);
            if(up_run(head,body,sizeof(body)-1,NULL,NULL,NULL)||up.slot.active||
               up.lock_errors||upload_preparing) return 14;
        }
        if(up_reset()||up_run(head,body,sizeof(body)-2,NULL,NULL,NULL)!=-1||
           up.status!=400||up.dependencies||up.reviews||!up.slot.active) return 15;
        up_close();
        if(up_fd_count()!=before) return 16;
    }
    puts("20 original upload preflight/request/writer cycles, cancellation/fault matrix and stable fd count");
    return 0;
}
#endif
