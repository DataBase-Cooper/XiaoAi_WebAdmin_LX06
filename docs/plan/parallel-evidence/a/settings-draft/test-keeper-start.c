/* Host fixture: original START dispatch and reply through a real private socket.
 * Child creation/identity/handshake, memory/policy and metadata are inert seams.
 * Never run the daemon, business argv, signal a process or change a UID. */
#ifndef LX06_KEEPER_START_FIXTURE
#error "keeper START driver is fixture-only"
#endif
#define _GNU_SOURCE
#include "keeper_client.h"
#include <assert.h>
#include <dirent.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/wait.h>
#define UID_BASE LK_UID_BASE
#define NCLIENT 16
#include "keeper-start.generated.h"
static struct job jobs[LK_MAX_SLOTS];
static char slots[LK_MAX_SLOTS][LK_NAME_LEN];
static int slot_root[LK_MAX_SLOTS];
static struct client clients[NCLIENT];
static int safe_mode,persist_broken,active_state,quitting,userfd=-1,logdirfd=-1;
static uint64_t budget=32768,reserve_kb=8192;
static char reason[160];
static const char *scenario;
static int forks,stops,metadata_calls,latches,reads,waits,persist_calls,loglinks;
static int reply_sends,request_reads;
ssize_t __real_send(int,const void *,size_t,int);
ssize_t __real_recv(int,void *,size_t,int);
ssize_t __wrap_send(int fd,const void *bytes,size_t size,int flags) {
    assert(size==sizeof(struct lk_reply)&&flags==(MSG_DONTWAIT|MSG_NOSIGNAL));
    reply_sends++;return __real_send(fd,bytes,size,flags);
}
ssize_t __wrap_recv(int fd,void *bytes,size_t size,int flags) {
    if(flags==(MSG_TRUNC|MSG_DONTWAIT))request_reads++;
    return __real_recv(fd,bytes,size,flags);
}
static int mode(const char *s) {return !strcmp(scenario,s);}
static int lx06_scripts_allowed(void) {return !mode("policy");}
static int meminfo(uint64_t *total,uint64_t *available) {
    *total=131072;*available=mode("low-memory")?1:65536;
    return mode("meminfo-error")?-1:0;
}
static void latch_safe(const char *s) {
    assert(strlen(s)<sizeof(reason));strcpy(reason,s);safe_mode=1;latches++;
}
static int raw_uid_exists(uid_t uid) {assert(uid==UID_BASE);return 0;}
static int raw_gid_exists(gid_t gid) {assert(gid==UID_BASE);return 0;}
static int scan(int sig,uid_t uid,unsigned *count,uint64_t *rss) {
    assert(!sig&&uid==UID_BASE&&!rss);*count=mode("residual")?1:0;return 0;
}
static int auto_latch(void) {abort();}
static int lk_fstatat(int dir,const char *s,struct stat *st,int flags) {
    (void)dir;(void)s;(void)st;(void)flags;abort();
}
static int save_slots(void) {abort();}
static int prepare_home(struct job *j) {
    assert(j==&jobs[0]);return open("/dev/null",O_RDONLY|O_CLOEXEC);
}
static void ensure_loglink(struct lk_request *q,const struct job *j) {
    assert(q->flags==LK_LOG_OFF&&j==&jobs[0]);loglinks++;
}
static int lk_fstat(int fd,struct stat *st) {(void)fd;(void)st;abort();}
static int persist_state(void) {
    persist_calls++;if(mode("persist-error")){errno=EIO;return -1;}return 0;
}
static pid_t ks_fork(void) {forks++;if(mode("fork-error")){errno=EAGAIN;return -1;}return 1234;}
static void ks_child_exec(struct lk_request *q,struct job *j,int home,int out,int ex,pid_t keeper) {
    (void)q;(void)j;(void)home;(void)out;(void)ex;(void)keeper;abort();
}
static int read_proc(pid_t pid,struct procinfo *p) {
    assert(pid==1234);if(mode("identity-error"))return -1;
    memset(p,0,sizeof(*p));p->pid=pid;p->ticks=UINT64_C(0x100000001);return 1;
}
static ssize_t ks_read(int fd,void *out,size_t length) {
    assert(fd==jobs[0].execfd&&length==sizeof(int));reads++;
    if(mode("pending")||mode("pending-expired")){errno=EAGAIN;return -1;}
    if(mode("short-handshake"))return 1;
    if(mode("interrupt")){errno=EINTR;return -1;}
    if(mode("incomplete"))return 0;
    if(mode("negative-handshake")){*(int *)out=-1;return sizeof(int);}
    if(mode("exec-error")){*(int *)out=ENOEXEC;return sizeof(int);}
    if(reads==1||mode("duplicate-ready")){*(int *)out=0;return sizeof(int);}
    return 0;
}
static int ks_waitid(idtype_t type,id_t id,siginfo_t *si,int options) {
    assert(type==P_PID&&id==1234&&options==(WEXITED|WNOHANG|WNOWAIT));waits++;
    memset(si,0,sizeof(*si));
    if(mode("wait-error")){errno=ECHILD;return -1;}
    if(mode("killed")){si->si_pid=1234;si->si_code=CLD_KILLED;}
    return 0;
}
static int metadata(const char *name,const char *suffix,const char *value) {
    assert(!strcmp(name,slots[0])&&(!strcmp(suffix,"pid")||!strcmp(suffix,"st"))&&value[0]);
    metadata_calls++;return mode("metadata-error")||
        (mode("metadata-state-error")&&metadata_calls==2)?-1:0;
}
static void stop_job(struct job *j,int64_t now) {
    assert(j==&jobs[0]&&now>0);stops++;j->stopping=1;
}
#define KS_INCLUDE_BODY
#include "keeper-start.generated.h"

static int fd_count(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;struct dirent *e;
    while((e=readdir(d)))if(e->d_name[0]!='.')n++;
    assert(!closedir(d));return n;
}
static void receive_reply(int fd,struct lk_reply *r) {
    struct pollfd p={fd,POLLIN,0};assert(poll(&p,1,100)>0);
    assert(recv(fd,r,sizeof(*r),MSG_TRUNC)==(ssize_t)sizeof(*r));
}
/* Exercise old-client retirement and same numeric fd/client-slot reuse with
 * actual socketpairs. Only the child identity and handshake remain synthetic. */
static void reuse_case(void) {
    int old[2],fresh[2];struct lk_reply r;
    assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,old));
    clients[0].fd=old[0];clients[0].pending=1;
    jobs[0].used=1;jobs[0].client=0;jobs[0].pid=1234;
    jobs[0].ticks=UINT64_C(0x100000001);strcpy(jobs[0].name,slots[0]);
    jobs[0].execfd=open("/dev/null",O_RDONLY|O_CLOEXEC);assert(jobs[0].execfd>=0);
    int retired=old[0];close_client(0);
    assert(jobs[0].client==-1&&clients[0].fd==-1&&!clients[0].pending);
    assert(!close(old[1]));assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,fresh));
    /* Linux assigns the lowest free fd; explicitly assert the ABA fixture. */
    assert(fresh[0]==retired);clients[0].fd=fresh[0];
    exec_progress(&jobs[0],lk_now_ms());
    assert(jobs[0].execfd==-1);assert(jobs[0].client==-1);
    struct pollfd p={fresh[1],POLLIN,0};assert(poll(&p,1,0)==0);
    /* A later STATUS-shaped reply has no top-level START identity. */
    answer(0,0,NULL);receive_reply(fresh[1],&r);
    assert(r.magic==LK_MAGIC&&!r.error&&!r.pid&&!r.start_ticks&&r.jobs==1);
    assert(r.job[0].pid==1234&&r.job[0].start_ticks==UINT64_C(0x100000001));
    assert(!close(fresh[1]));
}
static void serve(int fd) {
    clients[0].fd=fd;
    if(mode("busy")){jobs[0].used=1;jobs[0].pid=4321;strcpy(jobs[0].name,slots[0]);}
    if(mode("full"))for(int i=0;i<LK_MAX_JOBS;i++)jobs[i].used=1;
    if(mode("safe-mode"))safe_mode=1;
    if(mode("persist-broken"))persist_broken=1;
    if(mode("quitting"))quitting=1;
    /* This peer handles precisely the request bytes emitted by our client,
     * including zero padding and unchanged argv; it never executes argv. */
    struct lk_request peek,expected={0};
    struct pollfd ready={fd,POLLIN,0};assert(poll(&ready,1,2000)>0);
    assert(recv(fd,&peek,sizeof(peek),MSG_PEEK|MSG_TRUNC)==(ssize_t)sizeof(peek));
    expected.magic=LK_MAGIC;expected.action=LK_START;expected.flags=LK_LOG_OFF;expected.argc=5;
    strcpy(expected.name,slots[0]);
    const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/example/input.json",
                        "/data/uploads/example.sh","example-action"};
    for(unsigned i=0;i<5;i++)strcpy(expected.argv[i],args[i]);
    if(mode("invalid"))expected.reserved=1;
    assert(!memcmp(&peek,&expected,sizeof(peek)));
    request(0);
    if(jobs[0].used&&jobs[0].client==0&&clients[0].pending) {
        if(mode("revoked"))safe_mode=1;
        if(mode("lost"))close_client(0); /* no reply, never resend/adopt by name */
        int64_t now=lk_now_ms();
        if(mode("interrupt")||mode("pending-expired"))now=jobs[0].exec_until;
        exec_progress(&jobs[0],now);
        if(mode("pending")) {
            assert(clients[0].pending&&jobs[0].execfd>=0&&jobs[0].client==0&&!metadata_calls);
            close_client(0); /* no successful completion evidence */
        }
    }
    if(clients[0].fd>=0)close_client(0);
    for(int i=0;i<LK_MAX_SLOTS;i++) {
        if(jobs[i].pipefd>=0)assert(!close(jobs[i].pipefd));
        if(jobs[i].execfd>=0)assert(!close(jobs[i].execfd));
    }
}
int main(int argc,char **argv) {
    assert(argc==2||argc==3);scenario=argv[1];
    for(int i=0;i<NCLIENT;i++)clients[i].fd=-1;
    for(int i=0;i<LK_MAX_SLOTS;i++)jobs[i].pipefd=jobs[i].execfd=jobs[i].logfd=jobs[i].client=-1;
    strcpy(slots[0],"ext-00000000000000000000000000000000");
    int before=fd_count();
    if(mode("reuse"))reuse_case();else {assert(argc==3);serve(atoi(argv[2]));}
    int delta=fd_count()-before+(mode("reuse")?0:1);assert(!delta);
    printf("fork_seams=%d stops=%d metadata=%d latches=%d reads=%d waits=%d persist=%d loglinks=%d reply_sends=%d request_reads=%d fd_delta=%d\n",
        forks,stops,metadata_calls,latches,reads,waits,persist_calls,loglinks,reply_sends,request_reads,delta);
    return 0;
}
