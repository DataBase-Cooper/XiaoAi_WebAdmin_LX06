/* Private host harness. All content/paths are synthetic class-owned TMP. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "web request tests are fixture-only"
#endif
#include <sys/socket.h>
#include <dirent.h>
struct wr_fixture {
    struct ctl_http_slot slot;
    struct ctl_http_request request[2];
    struct timespec now;
    int running,peer,replacement,at,action,review_action,syncs,fault;
    int clock_fail,dependency_fail,recursive,reviewed,locks,observed,dep_calls;
    web_writer_review review;
    void *review_ctx;
};
static struct wr_fixture *wr_active;
static int wr_clock(void *ctx,struct timespec *out) {
    struct wr_fixture *f=ctx; *out=f->now; return f->clock_fail?-1:0;
}
static int wr_dependency(void *ctx) {
    struct wr_fixture *f=ctx; f->dep_calls++;
    if(f->recursive) return ctl_http_request_gate(&f->request[f->running]);
    return f->dependency_fail;
}
void *wr_new(void) {
    struct wr_fixture *f=calloc(1,sizeof(*f));
    if(f) { f->peer=-1; f->replacement=-1; }
    return f;
}
void wr_drop(struct wr_fixture *f) {
    if(!f) return;
    ctl_http_slot_cancel(&f->slot);
    ctl_http_request_finish(&f->request[0]); ctl_http_request_finish(&f->request[1]);
    free(f);
}
int wr_begin(struct wr_fixture *f,int i,int fd) {
    struct timespec deadline={10,0};
    return ctl_http_request_begin(&f->request[i],&f->slot,fd,&deadline,
                                  wr_clock,f,wr_dependency,f);
}
void wr_time(struct wr_fixture *f,long sec,long nsec) { f->now=(struct timespec){sec,nsec}; }
void wr_config(struct wr_fixture *f,int at,int action,int review_action,int fault,
                int peer,int replacement) {
    f->at=at; f->action=action; f->review_action=review_action;
    f->fault=fault; f->peer=peer; f->replacement=replacement;
}
static void wr_action(struct wr_fixture *f,int action) {
    struct ctl_http_request *r=&f->request[f->running];
    if(action) f->observed++;
    switch(action) {
    case 1: ctl_http_request_cancel(r); break;
    case 2: f->now=(struct timespec){10,0}; break;
    case 3: (void)shutdown(f->peer,SHUT_RDWR); break;
    case 4: if(dup2(f->replacement,r->fd)<0) abort(); break;
    case 5: if(wr_begin(f,1,r->fd)) abort(); break;
    case 6: f->dependency_fail=1; break;
    case 7: f->clock_fail=1; break;
    case 8: f->recursive=1; break;
    case 9: ctl_http_request_finish(r); break;
    default: break;
    }
}
void wr_cancel(struct wr_fixture *f) { ctl_http_slot_cancel(&f->slot); }
int wr_reason(struct wr_fixture *f,int i) { return f->request[i].reason; }
int wr_active_slot(struct wr_fixture *f,int i) { return f->slot.active==&f->request[i]; }
int wr_observed(struct wr_fixture *f) { return f->observed; }
int wr_calls(struct wr_fixture *f) { return f->dep_calls; }
int wr_locks(struct wr_fixture *f) { return f->locks; }
static void wr_locked(struct wr_fixture *f) {
    int d=cfg_store_open(0),fd=d<0?-1:openat(d,".lock",O_WRONLY|O_CLOEXEC);
    if(fd<0||flock(fd,LOCK_EX|LOCK_NB)==0||errno!=EWOULDBLOCK) f->locks++;
    if(fd>=0) close(fd);
    if(d>=0) close(d);
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct wr_fixture *f=wr_active;
    int rc=__real_fsync(fd);
    if(f) {
        f->syncs++;
        if(web_active) wr_locked(f);
        if(f->syncs==f->at) wr_action(f,f->action);
        if(f->syncs==f->fault) { errno=EIO; return -1; }
    }
    return rc;
}
static int wr_review(void *scope,int op,const char *name,const unsigned char *data,
                      size_t length,void *ctx) {
    struct wr_fixture *f=ctx; f->reviewed++; wr_locked(f);
    wr_action(f,f->review_action);
    return f->review?f->review(scope,op,name,data,length,f->review_ctx):ctl_writer_current(scope);
}
int wr_run(struct wr_fixture *f,int index,int op,const char *name,const unsigned char *data,
            size_t length,web_writer_review review,void *ctx,int *status,int *managed) {
    struct wr_fixture *previous=wr_active;
    /* A repeated call on the SAME running request must not finish its owner.
     * The adapter refuses before reaching this synthetic review context. */
    f->running=index; f->review=review; f->review_ctx=ctx; wr_active=f;
    int rc=web_writer_request_run(&f->request[index],op,name,data,length,wr_review,f,status,managed);
    wr_active=previous; return rc;
}
int wr_direct(struct wr_fixture *f,int op,const char *name,const unsigned char *data,
               size_t length,int *status,int *managed) {
    return web_writer_request_run(&f->request[0],op,name,data,length,wr_review,f,status,managed);
}
#ifndef WEB_REQUEST_NO_MAIN
static int wr_fd_count(void) {
    DIR *d=opendir("/proc/self/fd"); if(!d) return -1;
    int count=0; while(readdir(d)) count++;
    closedir(d); return count;
}
static int wr_exists(const char *directory,const char *name) {
    int d=open(directory,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    struct stat st; int result=d>=0&&fstatat(d,name,&st,AT_SYMLINK_NOFOLLOW)==0;
    if(d>=0) close(d);
    return result;
}
static void wr_clear(void) {
    const char *paths[]={APPDIR,APPPERSIST,WEB_META_DIR};
    const char *names[]={"request.sh","request.sh",".appmeta"};
    for(size_t i=0;i<3;i++) {
        int d=open(paths[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
        if(d<0) abort();
        if(unlinkat(d,names[i],0)&&errno!=ENOENT) abort();
        close(d);
    }
}
static int wr_cycle(int at,int action,int fault,int upload,int persistent,int metadata,int managed_expected) {
    const unsigned char content[]="#!/bin/sh\r\n# synthetic request\r\nexit 2\r\n";
    int sockets[2],replacement[2],status=777,managed=888;
    if(socketpair(AF_UNIX,SOCK_STREAM,0,sockets)||socketpair(AF_UNIX,SOCK_STREAM,0,replacement)) return 10;
    struct wr_fixture *f=wr_new(); if(!f) return 11;
    wr_clear(); wr_config(f,at,action,0,fault,sockets[1],replacement[0]);
    if(wr_begin(f,0,sockets[0])) return 12;
    int rc=wr_run(f,0,1,"request.sh",content,sizeof(content)-1,NULL,NULL,&status,&managed);
    int ok=rc==0&&status==0&&managed==managed_expected&&f->locks==0&&f->reviewed==1&&
        f->observed==(action?1:0)&&wr_exists(APPDIR,"request.sh")==upload&&
        wr_exists(APPPERSIST,"request.sh")==persistent&&wr_exists(WEB_META_DIR,".appmeta")==metadata;
    if(ctl_http_request_gate(&f->request[0])!=CTL_REQUEST_USED) ok=0;
    wr_drop(f);
    for(int i=0;i<2;i++) { close(sockets[i]); close(replacement[i]); }
    return ok?0:13;
}
int main(void) {
    int baseline=wr_fd_count();
    for(int i=0;i<20;i++) {
        if(wr_cycle(0,0,0,0,1,1,0)) return 20;
        /* Each real upload commit boundary, plus cancellation after FINAL commit. */
        for(int action=1;action<=9;action++) {
            if(wr_cycle(6,action,0,0,0,0,-1)) return 21;
            if(wr_cycle(8,action,0,1,0,0,-1)) return 22;
            if(wr_cycle(10,action,0,1,1,0,-1)) return 23;
            if(wr_cycle(11,action,0,1,1,1,-1)) return 24;
            if(wr_cycle(12,action,0,0,1,1,0)) return 25;
        }
        /* Original post-rename fsync error stays failure WITH committed bytes. */
        if(wr_cycle(7,1,7,1,0,0,-1)||wr_cycle(9,1,9,1,1,0,-1)||
           wr_cycle(11,1,11,1,1,1,-1)||wr_cycle(12,1,12,0,1,1,-1)) return 26;
        if(wr_fd_count()!=baseline) return 27;
    }
    wr_clear(); puts("20 cycles x 50 native request/upload boundary scenarios; no fd growth");
    return 0;
}
#endif
