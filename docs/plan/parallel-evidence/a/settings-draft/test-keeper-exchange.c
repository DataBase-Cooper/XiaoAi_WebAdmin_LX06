/* Host-only client of the existing private test Peer. Never start a keeper.
 * Syscall wrappers inject clock/readiness failures; unmodified cases use real
 * AF_UNIX SOCK_SEQPACKET, credentials, poll, send, recv and close. */
#ifndef LX06_KEEPER_EXCHANGE_FIXTURE
#error "keeper exchange driver is fixture-only"
#endif
#define _GNU_SOURCE
#include "keeper_client.h"
#include <assert.h>
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>

static const char *scenario;
static int64_t advance_ms;
static int clock_failed,polls,sends,receives,client_fd=-1,closes;
int __real_clock_gettime(clockid_t,struct timespec *);
int __real_poll(struct pollfd *,nfds_t,int);
ssize_t __real_send(int,const void *,size_t,int);
ssize_t __real_recv(int,void *,size_t,int);
int __real_getsockopt(int,int,int,void *,socklen_t *);
int __real_close(int);

static int mode(const char *name) {return !strcmp(scenario,name);}
int __wrap_clock_gettime(clockid_t clock,struct timespec *out) {
    assert(clock==CLOCK_MONOTONIC);
    if(clock_failed) {errno=EFAULT;return -1;}
    if(mode("overflow")) {
        int64_t value=INT64_MAX-20;
        out->tv_sec=value/1000;out->tv_nsec=(value%1000)*1000000;return 0;
    }
    int rc=__real_clock_gettime(clock,out);
    if(!rc) {
        out->tv_sec+=advance_ms/1000;out->tv_nsec+=(advance_ms%1000)*1000000;
        if(out->tv_nsec>=1000000000) {out->tv_nsec-=1000000000;out->tv_sec++;}
    }
    return rc;
}
int __wrap_poll(struct pollfd *fds,nfds_t count,int timeout) {
    assert(count==1&&timeout>0&&timeout<=1000);polls++;
    if(mode("interrupt-budget")) {
        advance_ms+=40;errno=EINTR;return -1;
    }
    int rc=__real_poll(fds,count,timeout);
    if(rc>0&&(fds[0].revents&POLLOUT)&&polls==1) {
        if(mode("ready-expired")) advance_ms+=1000;
        if(mode("ready-clock-failed")) clock_failed=1;
    }
    return rc;
}
ssize_t __wrap_send(int fd,const void *buf,size_t size,int flags) {
    assert(size==sizeof(struct lk_request)&&flags==MSG_NOSIGNAL);
    sends++;client_fd=fd;
    if(mode("send-interrupt")) {errno=EINTR;return -1;}
    if(mode("send-again")) {errno=EAGAIN;return -1;}
    return __real_send(fd,buf,size,flags);
}
ssize_t __wrap_recv(int fd,void *buf,size_t size,int flags) {
    assert(size==sizeof(struct lk_reply)&&flags==MSG_TRUNC);receives++;
    if(mode("recv-interrupt")) {errno=EINTR;return -1;}
    ssize_t n=__real_recv(fd,buf,size,flags);
    if(n>=0&&mode("reply-expired")) advance_ms+=1000;
    if(n>=0&&mode("reply-clock-failed")) clock_failed=1;
    return n;
}
int __wrap_getsockopt(int fd,int level,int option,void *value,socklen_t *size) {
    int rc=__real_getsockopt(fd,level,option,value,size);
    if(!rc&&option==SO_PEERCRED&&mode("wrong-peer")) ((struct ucred *)value)->uid=62000;
    return rc;
}
int __wrap_close(int fd) {
    int rc=__real_close(fd);closes++;
    if(fd==client_fd&&mode("close-expired")) advance_ms+=1000;
    return rc;
}
static int cleared(const void *ptr,size_t size) {
    const unsigned char *p=ptr;
    for(size_t i=0;i<size;i++) if(p[i])return 0;
    return 1;
}
static int fd_count(void) {
    DIR *directory=opendir("/proc/self/fd");assert(directory);
    int count=0;struct dirent *entry;
    while((entry=readdir(directory)))if(entry->d_name[0]!='.')count++;
    assert(!closedir(directory));return count;
}
int main(int argc,char **argv) {
    assert(argc==2);scenario=argv[1];
    struct lk_request q={0},before;
    struct lk_reply r;
    memset(&r,0xa5,sizeof(r));
    q.magic=LK_MAGIC;q.action=LK_START;q.argc=5;q.flags=LK_LOG_OFF;
    strcpy(q.name,"ext-00000000000000000000000000000000");
    const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/example/input.json",
                        "/data/uploads/example.sh","example-action"};
    for(unsigned i=0;i<5;i++)strcpy(q.argv[i],args[i]);
    memcpy(&before,&q,sizeof(q));
    if(mode("initial-clock-failed"))clock_failed=1;
    int budget=mode("bad-budget")?0:60;
    int before_fds=fd_count();
    int rc=lk_call(&q,&r,budget),error=rc?errno:0;
    int fd_delta=fd_count()-before_fds;assert(!fd_delta);
    assert(!memcmp(&before,&q,sizeof(q)));
    printf("rc=%d error=%d sends=%d receives=%d polls=%d closes=%d cleared=%d fd_delta=%d pid=%lld ticks=%llu uid=%u\n",
        rc,error,sends,receives,polls,closes,cleared(&r,sizeof(r)),fd_delta,
        (long long)r.pid,(unsigned long long)r.start_ticks,r.job[0].uid);
    assert(sends<=1&&receives<=1);
    return 0;
}
