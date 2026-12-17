/* Synthetic keeper RPC boundary; original cache/status/admission execute.
 * No socket or keeper transport is included; only LK_STATUS is accepted. */
static int ua_available=1,ua_running,ua_calls,ua_invalid;
static void (*ua_rpc_event)(int);
static int lk_call(const struct lk_request *q,struct lk_reply *r,int timeout) {
    ua_calls++;
    if(!web_active||web_active->operation!=1||web_writer_current()||
       q->magic!=LK_MAGIC||q->action!=LK_STATUS||q->flags||q->argc||q->name[0]||timeout!=500)
        ua_invalid++;
    if(ua_rpc_event) ua_rpc_event(ua_calls);
    if(!ua_available) { errno=ETIMEDOUT;return -1; }
    memset(r,0,sizeof(*r));r->magic=LK_MAGIC;
    if(ua_running) {
        r->jobs=1;r->job[0].members=0;r->job[0].pid=0;
        strcpy(r->job[0].name,ua_running==1?"upload.sh":"other.sh");
    }
    return 0;
}
#ifndef WEB_UPLOAD_HTTP_NO_MAIN
#define UPLOAD_ADMISSION_MAIN 1
#define WEB_UPLOAD_HTTP_NO_MAIN
#endif
#include "test-web-upload-marker.c"
void ua_init(void) {
    uh_init();um_faults(0,0);
    ua_available=1;ua_running=ua_calls=ua_invalid=0;ua_rpc_event=NULL;
    upload_admission_passes=0;upload_admission_status=upload_admission_errno=0;upload_admission_error=NULL;
    memset(&keeper_cached,0,sizeof(keeper_cached));memset(&keeper_last,0,sizeof(keeper_last));
    keeper_ever_ok=keeper_cached_until=keeper_cached_ok=keeper_batch=0;
}
void ua_config(int available,int running) { ua_available=available;ua_running=running; }
void ua_set_rpc_event(void (*event)(int)) { ua_rpc_event=event; }
long ua_value(int key) {
    switch(key) {
    case 0:return ua_calls;case 1:return ua_invalid;case 2:return upload_admission_passes;
    case 3:return upload_admission_status;case 4:return keeper_cached_ok;case 5:return keeper_ever_ok;
    case 6:return upload_admission_errno;
    default:return -999;
    }
}
#ifdef UPLOAD_ADMISSION_MAIN
static int ua_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
static int ua_mode;
static int ua_review(void *scope,int op,const char *name,const unsigned char *data,size_t n,void *ctx) {
    (void)op;(void)name;(void)data;(void)n;(void)ctx;
    if(ua_mode==4) ua_running=1;
    if(ua_mode==5) ua_available=0;
    return ctl_writer_current(scope);
}
static void ua_rpc_cancel(int call) { if(call==1) ctl_http_request_cancel(uh_request); }
static int ua_attempt(void) {
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return -1;
    const char body[]="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n#!/bin/sh\r\nexit 2\r\n\r\n--synthetic--\r\n";
    char wire[1024];int n=snprintf(wire,sizeof(wire),"POST /api/apps?run=1 HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s",sizeof(body)-1,body);
    if(write(sv[1],wire,(size_t)n)!=n) return -1;
    uh_receive();if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    char response[2048];ssize_t got=read(sv[1],response,sizeof(response));close(sv[1]);
    return got<=0||ua_invalid||uh_errors||uh_lock_errors||upload_marker_active||upload_preparing||
        web_active||conns[0].fd!=-1||conns[0].buf||web_conn_dispatching||
        web_conn_owners[0].borrowed||web_conn_owners[0].slot.active?-1:0;
}
static int ua_prepare(void) {
    ua_init();unlink(LOCKFILE);unlink(APPDIR "/upload.sh");unlink(APPPERSIST "/upload.sh");
    unlink(WEB_META_DIR "/.appmeta");unlink(BKDIR "/upload.sh/deploy.sh");
    int fd=open(APPPERSIST "/upload.sh",O_WRONLY|O_CREAT|O_TRUNC,0755);
    return fd<0||write(fd,"old",3)!=3||close(fd)?-1:0;
}
int main(void) {
    uh_first_init();int token=open(SESSFILE,O_WRONLY|O_CREAT|O_TRUNC,0600);
    if(token<0||write(token,"offline-session-a\n",18)!=18||close(token)) return 1;
    int before=ua_fds(),cases=0;
    for(int round=0;round<20;round++) for(ua_mode=0;ua_mode<8;ua_mode++) {
        if(ua_prepare()) return 2;
        if(ua_mode==1) ua_available=0;
        if(ua_mode==2) ua_running=1;
        if(ua_mode==3) ua_running=2;
        if(ua_mode==6) ua_rpc_event=ua_rpc_cancel;
        if(ua_mode==7) {
            if(mkdir(BKDIR,0700)&&errno!=EEXIST) return 3;
            if(mkdir(BKDIR "/upload.sh",0700)&&errno!=EEXIST) return 3;
            int fd=open(BKDIR "/upload.sh/deploy.sh",O_WRONLY|O_CREAT,0600);
            if(fd<0||close(fd)) return 3;
        }
        uh_review_hook=ua_review;
        if(ua_attempt()) return 4;
        int saved=!uh_out.writer_status&&!uh_out.managed_result;
        if(saved!=(ua_mode==0||ua_mode==3)) return 5;
        if(ua_mode==7&&ua_calls) return 6;
        if((ua_mode==4||ua_mode==5)&&ua_calls!=2) return 7;
        if(access(LOCKFILE,F_OK)==0||ua_fds()!=before) return 8;
        cases++;
    }
    int injected=0;
    for(int round=0;round<20;round++) {
        if(ua_prepare()||ua_attempt()) return 9;
        int syncs=uh_syncs;
        for(int fault=1;fault<=syncs;fault++) {
            if(ua_prepare()) return 10;
            uh_fault=fault;
            if(ua_attempt()||access(LOCKFILE,F_OK)==0||ua_fds()!=before) return 11;
            injected++;
            for(int action=1;action<=5;action++) {
                if(ua_prepare()) return 12;
                uh_config(100+fault,action,0,0);
                int attempt=ua_attempt(),left=access(LOCKFILE,F_OK)==0,after=ua_fds();
                if(attempt||!uh_seen||left||after!=before) {
                    fprintf(stderr,"admission injection fault=%d action=%d attempt=%d seen=%d left=%d fds=%d/%d syncs=%d invalid=%d errors=%d\n",
                        fault,action,attempt,uh_seen,left,after,before,uh_syncs,ua_invalid,uh_errors);
                    return 13;
                }
                injected++;
            }
        }
    }
    unlink(BKDIR "/upload.sh/deploy.sh");
    printf("admission rounds=20 cases=%d fd_stable=1 injected=%d\n",cases,injected);return 0;
}
#endif
