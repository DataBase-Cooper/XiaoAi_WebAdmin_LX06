/* Synthetic owner/route only; actual receive/parser/loop/writers are extracted. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "connection tests are fixture-only"
#endif
#include <dirent.h>
static struct ctl_http_request wc_pending[MAXCONN],*wc_running;
static struct timespec wc_now,wc_deadline={10,0};
static int wc_routes,wc_errors,wc_error_code,wc_status,wc_managed,wc_result,wc_reason;
static int wc_at,wc_action,wc_syncs,wc_fault,wc_seen,wc_borrow_errors,wc_maintenance[4];
static int wc_dependency_fail,wc_operation=1;
static int wc_reenter_fd=-1,wc_reenter_result;
static unsigned char *wc_body;
static size_t wc_length;
static conn_t *wc_current;
static void wc_tick0(void) { wc_maintenance[0]++; }
static void wc_tick1(void) { wc_maintenance[1]++; }
static void wc_tick2(void) { wc_maintenance[2]++; }
static const webd_loop_callbacks wc_callbacks;
static void wc_tick3(void) {
    wc_maintenance[3]++;
    if(wc_reenter_fd>=0) wc_reenter_result=web_conn_loop_once(wc_reenter_fd,&wc_callbacks);
}
static const webd_loop_callbacks wc_callbacks={wc_tick0,wc_tick1,wc_tick2,wc_tick3};
static void ota_stream_free(ota_stream *p) { if(p) abort(); }
static void ota_http_data(conn_t *c,const char *p,size_t n) { (void)c;(void)p;(void)n;abort(); }
static int ota_http_begin(conn_t *c) { (void)c;return 0; } /* no live OTA tests */
static void send_err(int fd,int code,const char *title,const char *body) {
    (void)fd;(void)title;(void)body;wc_errors++;wc_error_code=code;
}
static int64_t lk_now_ms(void) { return (int64_t)time(NULL)*1000; }
static int wc_clock(void *ctx,struct timespec *out) { (void)ctx;*out=wc_now;return 0; }
static int wc_dependency(void *ctx) { (void)ctx;return wc_dependency_fail; }
static void wc_inject(void) {
    if(!wc_running||!wc_action) return;
    wc_seen++;
    int fd=wc_current->fd; char *body=wc_current->buf;
    switch(wc_action) {
    case 1: conn_close(wc_current); break;
    case 2: conn_reset(wc_current); break;
    case 3: conn_expire_idle(wc_current->last_act+CONN_IDLE_TIMEOUT+1); break;
    case 4: ctl_http_slot_cancel(&web_conn_owner_for(wc_current)->slot); break;
    case 5: wc_now=wc_deadline; break;
    case 6: wc_dependency_fail=1; break;
    case 7: {
        struct ctl_http_request nested={0}; int a=777,b=888;
        int rc=web_conn_writer_run(wc_current,&nested,&wc_deadline,wc_clock,NULL,NULL,NULL,
            1,"nested.sh",wc_body,wc_length,NULL,NULL,&a,&b);
        if(rc!=CTL_REQUEST_CONTROL||a!=777||b!=888) wc_borrow_errors++;
        break;
    }
    case 8: if(web_conn_loop_once(wc_current->fd,&wc_callbacks)!=CTL_REQUEST_CONTROL) wc_borrow_errors++; break;
    case 9: conn_reset(wc_current);conn_close(wc_current);conn_reset(wc_current);break;
    case 10: ctl_http_request_finish(&wc_pending[0]);break;
    default: abort();
    }
    /* A retirement notification must not free a writer's borrowed body or fd.
     * In particular ELF normalization aliases its original input. */
    if(wc_current->fd!=fd||wc_current->buf!=body||fcntl(fd,F_GETFD)<0||
       (wc_length&&memcmp(wc_body,body+wc_current->head_end,wc_length))) wc_borrow_errors++;
    if((wc_action==1||wc_action==2||wc_action==3||wc_action==9)&&
       (!wc_running->reason||web_conn_owner_for(wc_current)->slot.active)) wc_borrow_errors++;
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    int rc=__real_fsync(fd);
    if(wc_running) {
        wc_syncs++;
        if(wc_syncs==wc_at) wc_inject();
        if(wc_syncs==wc_fault) { errno=EIO;return -1; }
    }
    return rc;
}
static int wc_review(void *scope,int op,const char *name,const unsigned char *data,size_t n,void *ctx) {
    (void)scope;(void)op;(void)name;(void)data;(void)n;(void)ctx;
    if(wc_at==-1) wc_inject();
    return 0; /* synthetic acceptance; not K3/matcher/real owner approval */
}
static void route(conn_t *c) {
    struct ctl_http_request request={0};
    wc_routes++;wc_status=777;wc_managed=888;wc_running=&request;wc_current=c;
    wc_body=(unsigned char *)c->buf+c->head_end;wc_length=(size_t)c->bodywant;
    wc_result=web_conn_writer_run(c,&request,&wc_deadline,wc_clock,NULL,wc_dependency,NULL,
        wc_operation,"connection.sh",wc_body,wc_length,wc_review,NULL,&wc_status,&wc_managed);
    wc_reason=request.reason;wc_running=NULL;wc_current=NULL;wc_body=NULL;
}
void wc_init(void) {
    for(size_t i=0;i<MAXCONN;i++) {
        conn_close(&conns[i]);ctl_http_request_finish(&wc_pending[i]);
        memset(&wc_pending[i],0,sizeof(wc_pending[i]));
    }
    wc_routes=wc_errors=wc_error_code=wc_result=wc_reason=0;wc_status=777;wc_managed=888;
    wc_at=wc_action=wc_syncs=wc_fault=wc_seen=wc_borrow_errors=wc_dependency_fail=0;
    wc_now=(struct timespec){0,0};wc_operation=1;http_buffer_budget=32768;
    wc_reenter_fd=-1;wc_reenter_result=777;
    memset(wc_maintenance,0,sizeof(wc_maintenance));
}
/* Only once, before wc_init: original static conns start with fd=0, not -1. */
void wc_first_init(void) {
    for(size_t i=0;i<MAXCONN;i++) { conns[i].fd=-1;conns[i].ota_fd=-1;conns[i].ota_lock_fd=-1; }
    wc_init();
}
int wc_attach(int index,int fd,long last_act) {
    if(index<0||index>=MAXCONN||conns[index].fd>=0) return -1;
    conn_reset(&conns[index]);conns[index].fd=fd;conns[index].last_act=last_act;return 0;
}
int wc_bind_pending(int index) {
    return ctl_http_request_begin(&wc_pending[index],&web_conn_owners[index].slot,conns[index].fd,
                                  &wc_deadline,wc_clock,NULL,NULL,NULL);
}
void wc_finish_pending(int index) { ctl_http_request_finish(&wc_pending[index]); }
int wc_pending_reason(int index) { return wc_pending[index].reason; }
void wc_close(int index) { conn_close(&conns[index]); }
void wc_reset(int index) { conn_reset(&conns[index]); }
void wc_expire(long now) { conn_expire_idle(now); }
void wc_receive(int index) { conn_receive_ready(&conns[index]); }
int wc_step(int fd) { return web_conn_loop_once(fd,&wc_callbacks); }
void wc_config(int at,int action,int fault,int op) { wc_at=at;wc_action=action;wc_fault=fault;wc_operation=op; }
void wc_time(long sec) { wc_now.tv_sec=sec; }
void wc_budget(size_t bytes) { http_buffer_budget=bytes; }
void wc_reenter(int fd) { wc_reenter_fd=fd; }
int wc_value(int key,int index) {
    switch(key) {
    case 0:return conns[index].fd;case 1:return wc_routes;case 2:return wc_result;
    case 3:return wc_status;case 4:return wc_managed;case 5:return wc_reason;
    case 6:return wc_errors;case 7:return wc_error_code;case 8:return wc_seen;
    case 9:return wc_borrow_errors;case 10:return wc_syncs;
    case 11:return web_conn_owners[index].slot.active!=NULL;
    case 12:return wc_maintenance[index];case 13:return conns[index].buf!=NULL;
    case 14:return wc_reenter_result;
    default:return -999;
    }
}
#ifndef WEB_CONNECTION_NO_MAIN
static int wc_count_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) abort();int n=0;
    while(readdir(d)) n++;
    closedir(d);return n;
}
static int wc_exists(const char *path) { struct stat st;return stat(path,&st)==0; }
static void wc_clear(void) {
    const char *paths[]={APPDIR "/connection.sh",APPPERSIST "/connection.sh",WEB_META_DIR "/.appmeta"};
    for(size_t i=0;i<3;i++) if(unlink(paths[i])&&errno!=ENOENT) abort();
}
static int wc_cycle(int at,int action,int fault,int elf,int tmp,int persistent,int meta,int expected) {
    int sv[2];wc_init();wc_clear();
    if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)) return 10;
    const unsigned char shell[]="#!/bin/sh\r\nexit 2\r\n",binary[]={0x7f,'E','L','F',13,10,0,3};
    const unsigned char *body=elf?binary:shell;size_t n=elf?sizeof(binary):sizeof(shell)-1;
    char head[128];int h=snprintf(head,sizeof(head),"POST /synthetic HTTP/1.1\r\nContent-Length: %zu\r\n\r\n",n);
    if(wc_attach(0,sv[0],time(NULL))||write(sv[1],head,(size_t)h)!=h||write(sv[1],body,n)!=(ssize_t)n) return 11;
    wc_config(at,action,fault,1);wc_receive(0);
    int ok=wc_routes==1&&wc_result==0&&wc_status==0&&wc_managed==expected&&
        wc_borrow_errors==0&&wc_seen==(action?1:0)&&conns[0].fd==-1&&conns[0].buf==NULL&&
        !web_conn_owners[0].slot.active&&wc_exists(APPDIR "/connection.sh")==tmp&&
        wc_exists(APPPERSIST "/connection.sh")==persistent&&wc_exists(WEB_META_DIR "/.appmeta")==meta;
    /* reset preserves the original 'does not close fd' contract. */
    if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    close(sv[1]);return ok?0:12;
}
int main(void) {
    wc_first_init();int baseline=wc_count_fds();
    for(int round=0;round<20;round++) {
        for(int elf=0;elf<2;elf++) {
            if(wc_cycle(0,0,0,elf,0,1,1,0)) return 20;
            for(int action=1;action<=9;action++) {
                int cancel=action<=6||action==9;
                if(wc_cycle(6,action,0,elf,0,1-cancel,1-cancel,cancel?-1:0)) return 21;
                if(wc_cycle(8,action,0,elf,cancel,1-cancel,1-cancel,cancel?-1:0)) return 22;
                if(wc_cycle(10,action,0,elf,cancel,1,1-cancel,cancel?-1:0)) return 23;
                if(wc_cycle(12,action,0,elf,0,1,1,0)) return 24;
            }
            if(wc_cycle(7,1,7,elf,1,0,0,-1)) return 25;
        }
        if(wc_count_fds()!=baseline) return 26;
    }
    wc_init();wc_clear();puts("20 x 76 original receive/writer/retirement cases; shell+ELF; stable fds");return 0;
}
#endif
