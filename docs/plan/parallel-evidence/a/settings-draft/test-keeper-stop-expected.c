/* HOST ONLY: original daemon request/STOP code; inert /proc and signal seams. */
#ifndef LX06_KEEPER_STOP_EXPECTED_FIXTURE
#error "expected keeper stop driver is fixture-only"
#endif
#define _GNU_SOURCE
#include "keeper_client.h"
#include <assert.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#define UID_BASE LK_UID_BASE
#define NCLIENT 16
#define LK_EXT_MAX 512
#define LK_STOP_EXPECTED 6U
#include "declarations.h"
static struct job jobs[LK_MAX_SLOTS];
static struct client clients[NCLIENT];
static char slots[LK_MAX_SLOTS][LK_NAME_LEN],reason[160];
static int slot_root[LK_MAX_SLOTS],safe_mode;
static uint64_t budget=32768;
static pid_t stop_pre[LK_EXT_MAX];
static int stop_pre_n;static int64_t stop_pre_at;
static int mode,signals,scans,orphans,proc_reads,sends,latches;
static int64_t fixture_now=12345;
static int64_t fixture_clock(void) {return fixture_now;}
static int read_proc(pid_t pid,struct procinfo *p) {
    proc_reads++;memset(p,0,sizeof(*p));p->pid=pid;
    if(pid==getpid()) {
        if(mode==1) return -1;
        p->ticks=UINT64_C(0x300000001)+(mode==2);
        p->uid=mode==3?61000:0;return 1;
    }
    p->ticks=UINT64_C(0x100000001);p->uid=jobs[0].uid;
    if(mode==4) p->ticks++;
    if(mode==5) return 0;
    if(mode==6) p->uid=61001;
    if(mode==7) p->uid=0; /* pre-exec identity allowed by ORIGINAL launcher */
    if(mode==10&&proc_reads>=3) p->ticks++;
    if(mode==11&&proc_reads>=3) p->uid=61001;
    return 1;
}
static int fixture_kill(pid_t pid,int sig) {
    assert(pid==1234&&sig==SIGTERM);signals++;return 0;
}
static int scan(int sig,uid_t uid,unsigned *count,uint64_t *rss) {
    assert(!rss);scans++;
    if(sig) {assert(sig==SIGTERM&&uid==jobs[0].uid&&!count);return mode==8?-1:0;}
    assert(count);*count=0;return 0;
}
static void latch_safe(const char *why) {assert(why[0]);safe_mode=1;latches++;}
static int list_ppid_procs(pid_t *exclude,int count,pid_t *out,int capacity,int *length) {
    (void)out;assert(exclude[0]==1234&&count>=1&&capacity==LK_EXT_MAX);*length=0;return 0;
}
static int scan_new_orphans(int sig,void *unused) {
    assert(sig==SIGTERM&&!unused);orphans++;return 0;
}
static int ext_count_for(int slot) {assert(slot==0);return 0;}
static ssize_t fixture_send(int fd,const void *buf,size_t size,int flags) {
    sends++;
    if(mode==9) {errno=EPIPE;return -1;} /* stop may have happened, reply lost */
    return send(fd,buf,size,flags);
}
#define kill fixture_kill
#define send fixture_send
#define lk_now_ms fixture_clock
#ifdef LKSE_LEGACY
#include "legacy-body.h"
#else
#include "stop-body.h"
#endif
#undef lk_now_ms
#undef send
#undef kill
void lkset_reset(int fault,int root) {
    mode=fault;signals=scans=orphans=proc_reads=sends=latches=0;fixture_now=12345;
    safe_mode=stop_pre_n=0;stop_pre_at=0;
    memset(jobs,0,sizeof(jobs));memset(clients,0,sizeof(clients));memset(slots,0,sizeof(slots));
    for(int i=0;i<NCLIENT;i++) clients[i].fd=-1;
    jobs[0].used=1;jobs[0].pid=1234;jobs[0].ticks=UINT64_C(0x100000001);
    jobs[0].uid=root?0:61000;jobs[0].client=-1;jobs[0].exec_ready=1;
    strcpy(jobs[0].name,"ext-example");strcpy(slots[0],jobs[0].name);slot_root[0]=root;
    /* A different concurrent identity must never be stopped. */
    jobs[1]=jobs[0];jobs[1].pid=4567;strcpy(jobs[1].name,"ext-other");
}
void lkset_change(int field,uint64_t value) {
    if(field==0) jobs[0].pid=(pid_t)value;
    else if(field==1) jobs[0].ticks=value;
    else if(field==2) jobs[0].uid=(uid_t)value;
    else if(field==3) jobs[0].used=(int)value;
    else if(field==4) jobs[1]=jobs[0];
    else if(field==5) fixture_now=(int64_t)value;
    else if(field==6) jobs[0].reaped=(int)value;
    else if(field==7) jobs[0].exec_ready=(int)value;
    else abort();
}
uint64_t lkset_metric(int metric) {
    switch(metric) {
    case 0:return signals;case 1:return scans;case 2:return orphans;case 3:return proc_reads;
    case 4:return sends;case 5:return jobs[0].stopping;case 6:return jobs[1].stopping;
    case 7:return jobs[0].kill_at;case 8:return latches;default:abort();
    }
}
void lkset_serve(int fd) {
    struct ucred peer;socklen_t length=sizeof(peer);
    assert(!getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&length)&&peer.uid==0);
    struct pollfd ready={fd,POLLIN,0};assert(poll(&ready,1,2000)>0);
    clients[0].fd=fd;request(0);assert(clients[0].fd==-1);
}
#ifdef LKSE_NATIVE
int main(void) {
    lkset_reset(0,0);
    struct lk_request q={0};q.magic=LK_MAGIC;q.action=LK_STOP_EXPECTED;q.argc=5;
    strcpy(q.name,"ext-example");strcpy(q.argv[0],"1234");strcpy(q.argv[1],"4294967297");
    strcpy(q.argv[2],"61000");snprintf(q.argv[3],LK_ARG_LEN,"%ld",(long)getpid());
    strcpy(q.argv[4],"12884901889");
    for(unsigned attempt=0;attempt<64;attempt++) {
        int pair[2];struct lk_reply reply;
        assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,pair));
        assert(send(pair[0],&q,sizeof(q),0)==sizeof(q));lkset_serve(pair[1]);
        assert(recv(pair[0],&reply,sizeof(reply),MSG_TRUNC)==sizeof(reply)&&!reply.error);
        assert(!close(pair[0]));
    }
#ifdef LKSE_LEGACY
    abort();
#else
    assert(signals==1&&scans==1&&jobs[0].stopping&&!jobs[1].stopping);
    puts("expected_stop_native=1 same_job=1 stop_requests=64 signal_seams=1 actual_signals=0 reaped_proven=0");
#endif
    return 0;
}
#endif
