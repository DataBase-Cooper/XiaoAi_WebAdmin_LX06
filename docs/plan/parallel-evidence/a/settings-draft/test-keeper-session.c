/* Private host session. Reuse the original START fixture's inert seams. */
#ifndef LX06_KEEPER_SESSION_FIXTURE
#error "keeper session is fixture-only"
#endif
#define main ks_unused_main
#define __wrap_recv ks_unused_wrap_recv
#include "start-source.generated.c"
#undef main
#undef __wrap_recv
static int starts,statuses,post_statuses,control_fd;
static char session_mode[64];
static struct lk_request first_start;
ssize_t __wrap_recv(int fd,void *bytes,size_t size,int flags) {
    ssize_t n=__real_recv(fd,bytes,size,flags);
    if(flags==(MSG_TRUNC|MSG_DONTWAIT)) {
        request_reads++;assert(n==(ssize_t)sizeof(struct lk_request));
        if(((const struct lk_request *)bytes)->action==LK_START)
            assert(!memcmp(bytes,&first_start,sizeof(first_start)));
    }
    return n;
}
static void reset_session(const char *name) {
    for(int i=0;i<LK_MAX_SLOTS;i++) {
        if(jobs[i].pipefd>=0)assert(!close(jobs[i].pipefd));
        if(jobs[i].execfd>=0)assert(!close(jobs[i].execfd));
    }
    memset(jobs,0,sizeof(jobs));memset(clients,0,sizeof(clients));
    for(int i=0;i<LK_MAX_SLOTS;i++)jobs[i].pipefd=jobs[i].execfd=jobs[i].logfd=jobs[i].client=-1;
    for(int i=0;i<NCLIENT;i++)clients[i].fd=-1;
    slots[0][0]=0; /* caller supplies the original ext_job identity */
    assert(strlen(name)<sizeof(session_mode));strcpy(session_mode,name);scenario=session_mode;
    safe_mode=persist_broken=active_state=quitting=0;reason[0]=0;
    forks=stops=metadata_calls=latches=reads=waits=persist_calls=loglinks=0;
    reply_sends=request_reads=starts=statuses=post_statuses=0;memset(&first_start,0,sizeof(first_start));
}
static void session_request(int fd) {
    clients[0].fd=fd;clients[0].pending=0;
    struct pollfd p={fd,POLLIN,0};assert(poll(&p,1,2000)>0);
    struct lk_request peek;assert(recv(fd,&peek,sizeof(peek),MSG_PEEK|MSG_TRUNC)==sizeof(peek));
    assert(peek.action==LK_STATUS||peek.action==LK_START);
    if(peek.action==LK_START) {
        starts++;assert(starts==1);first_start=peek;
        assert(!validate(&peek)&&peek.argc==5&&(peek.flags==LK_LOG_OFF||peek.flags==(LK_LOG_OFF|LK_ROOT)));
        assert(!strcmp(peek.name,slots[0])&&!strcmp(peek.argv[1],"--extension-run")&&
               !strcmp(peek.argv[4],"connect"));
        if(mode("busy-at-start")) {
            jobs[0].used=1;jobs[0].pid=4321;jobs[0].ticks=7;strcpy(jobs[0].name,slots[0]);
        }
    } else {
        struct lk_request expected={0};expected.magic=LK_MAGIC;expected.action=LK_STATUS;
        assert(!memcmp(&expected,&peek,sizeof(peek)));statuses++;
        if(starts) {
            post_statuses++;
            if(mode("status-lost")){close_client(0);return;}
            if(mode("pid-change"))jobs[0].pid=4321;
            if(mode("ticks-change"))jobs[0].ticks=UINT64_C(0x200000001);
            if(mode("uid-change"))jobs[0].uid=UID_BASE+1;
            if(mode("missing"))jobs[0].used=0;
            if(mode("status-safe"))safe_mode=1;
        }
        if(mode("idle-busy")) {
            jobs[0].used=1;jobs[0].pid=4321;strcpy(jobs[0].name,slots[0]);
        }
    }
    request(0); /* original START/STATUS dispatch, recv/validate and answer */
    if(peek.action==LK_START&&jobs[0].used&&jobs[0].client==0&&clients[0].pending) {
        if(mode("lost"))close_client(0);
        exec_progress(&jobs[0],lk_now_ms());
    }
    if(clients[0].fd>=0)close_client(0);
}
int main(int argc,char **argv) {
    assert(argc==4);int listener=atoi(argv[1]);control_fd=atoi(argv[2]);
    /* Actual ext_job target from the original caller, not a second hash implementation. */
    assert(strlen(argv[3])<LK_NAME_LEN);
    for(int i=0;i<LK_MAX_SLOTS;i++)jobs[i].pipefd=jobs[i].execfd=-1;
    reset_session("normal");strcpy(slots[0],argv[3]);
    int baseline=fd_count(),done=0;
    while(!done) {
        struct pollfd p[2]={{control_fd,POLLIN,0},{listener,POLLIN,0}};
        assert(poll(p,2,5000)>0);
        if(p[0].revents) {
            char command[96]={0},reply[512];ssize_t n=recv(control_fd,command,sizeof(command)-1,0);assert(n>0);
            if(!strncmp(command,"reset:",6)) {reset_session(command+6);strcpy(slots[0],argv[3]);}
            else if(!strncmp(command,"mode:",5)) {assert(strlen(command+5)<sizeof(session_mode));strcpy(session_mode,command+5);}
            else {assert(!strcmp(command,"stats")||!strcmp(command,"quit"));done=!strcmp(command,"quit");}
            snprintf(reply,sizeof(reply),"starts=%d statuses=%d post=%d forks=%d stops=%d metadata=%d sends=%d reads=%d pid=%d ticks=%llu uid=%u fd_delta=%d",
                starts,statuses,post_statuses,forks,stops,metadata_calls,reply_sends,request_reads,
                jobs[0].pid,(unsigned long long)jobs[0].ticks,jobs[0].uid,
                fd_count()-baseline-(jobs[0].pipefd>=0)-(jobs[0].execfd>=0));
            /* Control is a separate fixture socket, never an LK action. */
            assert(__real_send(control_fd,reply,strlen(reply),MSG_NOSIGNAL)==(ssize_t)strlen(reply));
        } else if(p[1].revents&POLLIN) {
            int fd=accept4(listener,NULL,NULL,SOCK_CLOEXEC);assert(fd>=0);
            struct ucred peer;socklen_t size=sizeof(peer);
            assert(!getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&size)&&peer.uid==0);
            session_request(fd);
        }
    }
    reset_session("normal");assert(fd_count()==baseline);
    assert(!close(listener)&&!close(control_fd));return 0;
}
