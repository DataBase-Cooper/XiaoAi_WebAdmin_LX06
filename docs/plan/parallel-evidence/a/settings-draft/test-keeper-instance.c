/* Private root host peer only: no daemon, signals, uid changes or execution. */
#ifndef LX06_KEEPER_INSTANCE_FIXTURE
#error "keeper instance driver is fixture-only"
#endif
#define _GNU_SOURCE
#include <time.h>
#include <sys/socket.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <dirent.h>
#include <assert.h>
static int lkit_clock(clockid_t,struct timespec *);
static ssize_t lkit_send(int,const void *,size_t,int);
static ssize_t lkit_recv(int,void *,size_t,int);
static int lkit_peer(int,int,int,void *,socklen_t *);
static int lkit_close(int);
#define clock_gettime lkit_clock
#define send lkit_send
#define recv lkit_recv
#define getsockopt lkit_peer
#define close lkit_close
#include "keeper_client.h"
#undef clock_gettime
#undef send
#undef recv
#undef getsockopt
#undef close
#include "proc-body.h"

static int mode,reads,sends,receives,closes;
static int64_t advance_ms;
static int lkit_clock(clockid_t clock,struct timespec *out) {
    if(mode==13) {errno=EFAULT;return -1;}
    int rc=clock_gettime(clock,out);
    if(!rc) {out->tv_sec+=advance_ms/1000;out->tv_nsec+=(advance_ms%1000)*1000000;
        if(out->tv_nsec>=1000000000) {out->tv_sec++;out->tv_nsec-=1000000000;}}
    return rc;
}
static ssize_t lkit_send(int fd,const void *p,size_t n,int flags) {
    sends++;
    if(mode==14) {errno=EINTR;return -1;}
    return send(fd,p,n,flags);
}
static ssize_t lkit_recv(int fd,void *p,size_t n,int flags) {
    receives++;
    ssize_t rc=recv(fd,p,n,flags);
    if(rc>=0&&mode==15) advance_ms+=10000;
    return rc;
}
static int lkit_peer(int fd,int level,int option,void *p,socklen_t *n) {
    int rc=getsockopt(fd,level,option,p,n);
    if(!rc&&option==SO_PEERCRED) {
        if(mode==9) ((struct ucred *)p)->uid=61000;
        if(mode==10) *n=sizeof(struct ucred)-1;
        if(mode==18) ((struct ucred *)p)->pid=0;
    }
    return rc;
}
static int lkit_close(int fd) {
    int rc=close(fd);closes++;
    if(mode==16) advance_ms+=10000;
    return rc;
}
static int reader(int64_t pid,struct lk_instance *out,void *opaque) {
    assert(opaque==&mode);reads++;
    if(mode==1||(mode==7&&reads==2)||(mode==8&&reads==3)) return -1;
    struct procinfo p={0};
    if(pid<=0||pid>INT32_MAX||read_proc((pid_t)pid,&p)!=1) return -1;
    *out=(struct lk_instance){p.pid,p.ticks,p.uid};
    if(mode==2) out->pid++;
    if(mode==3) out->uid=61000;
    if(mode==4) out->start_ticks=0;
    if((mode==5&&reads==2)||(mode==6&&reads==3)) out->start_ticks^=UINT64_C(1)<<40;
    if(mode==11||mode==12) out->start_ticks|=UINT64_C(1)<<50;
    /* Composition with the prior explicitly synthetic daemon identity seam. */
    if(mode==20) out->start_ticks=UINT64_C(0x300000001);
    if(mode==12&&reads==2) out->start_ticks^=UINT64_C(1)<<40;
    if(mode==17&&reads==1) advance_ms+=10000;
    if(mode==19&&reads==1) mode=13;
    return 0;
}
void lkit_reset(int value) {mode=value;reads=sends=receives=closes=0;advance_ms=0;}
int lkit_probe(struct lk_instance *identity,struct lk_reply *reply,int timeout_ms) {
    return lk_probe_instance(reply,identity,reader,&mode,timeout_ms);
}
int lkit_call(const struct lk_instance *identity,struct lk_reply *reply,int action,int timeout_ms) {
    struct lk_request q={0};q.magic=LK_MAGIC;q.action=(uint32_t)action;
    if(action==LK_START) {
        q.flags=LK_LOG_OFF;q.argc=5;strcpy(q.name,"ext-example");
        const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/example/input.json",
            "/data/uploads/example.sh","example-action"};
        for(unsigned i=0;i<5;i++) strcpy(q.argv[i],args[i]);
    } else if(action==6) {
        q.argc=5;strcpy(q.name,"ext-example");
        const uint64_t fields[]={1234,UINT64_C(0x100000001),61000,
            identity?(uint64_t)identity->pid:0,identity?identity->start_ticks:0};
        for(unsigned i=0;i<5;i++) snprintf(q.argv[i],LK_ARG_LEN,"%llu",(unsigned long long)fields[i]);
    }
    struct lk_request before=q;
    int rc=lk_call_expected(&q,reply,identity,reader,&mode,timeout_ms);
    assert(!memcmp(&q,&before,sizeof(q)));return rc;
}
int lkit_legacy(struct lk_reply *reply,int timeout_ms) {
    struct lk_request q={0};q.magic=LK_MAGIC;q.action=LK_STATUS;
    return lk_call(&q,reply,timeout_ms);
}
int lkit_bad_probe(struct lk_instance *identity,struct lk_reply *reply,int which) {
    return lk_probe_instance(reply,which?identity:NULL,which?NULL:reader,&mode,500);
}
int lkit_metric(int field) {const int n[]={reads,sends,receives,closes};return n[field];}
#ifdef LKIT_NATIVE
static int fd_count(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;struct dirent *e;
    while((e=readdir(d)))if(e->d_name[0]!='.')n++;
    assert(!closedir(d));return n;
}
int main(void) {
    assert(getuid()==0);struct lk_instance identity={0};struct lk_reply reply;
    int before=fd_count();lkit_reset(0);
    assert(!lkit_probe(&identity,&reply,1000)&&lki_valid(&identity));
    for(unsigned i=0;i<64;i++) assert(!lkit_call(&identity,&reply,LK_STATUS,1000));
    assert(fd_count()==before&&sends==65&&receives==65&&reads==195);
    printf("instance_native requests=%d reads=%d fd_delta=0 business_execution=0\n",sends,reads);
    return 0;
}
#endif
