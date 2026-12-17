/* Experimental private native TTS broker. Not installed in firmware.
 * The broker never loads the SDK, owns a player, or stores identity on disk.
 * One bounded snapshot is retained in RAM; each session gets a new worker.
 */
#define _GNU_SOURCE
#include "native-tts-ipc.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#ifdef NTTS_BROKER_TEST
#define LX06_SESSION_FILE (getenv("NTTS_TEST_OWNER_FILE"))
#endif
#include "../../../hooks/xiaoai/session-owner.h"
#ifdef __arm__
typedef struct stat64 ntts_stat;
extern int __fxstat64(int,int,struct stat64*);
extern int __lxstat64(int,const char*,struct stat64*);
#define N_FSTAT(fd,st) __fxstat64(3,fd,st)
#define N_LSTAT(path,st) __lxstat64(3,path,st)
#else
typedef struct stat ntts_stat;
#define N_FSTAT(fd,st) fstat(fd,st)
#define N_LSTAT(path,st) lstat(path,st)
#endif
#define CLIENTS 8
#define QUEUED_LIMIT 2
static volatile sig_atomic_t stopping;
static void stop_signal(int number){(void)number;stopping=1;}
static uint64_t millis(void){struct timespec ts;if(clock_gettime(CLOCK_MONOTONIC,&ts))return 0;return(uint64_t)ts.tv_sec*1000+(uint64_t)ts.tv_nsec/1000000;}
static void wipe(void*data,size_t bytes){volatile unsigned char*p=data;while(bytes--)*p++=0;}
static int nonblock(int fd){int flags=fcntl(fd,F_GETFL);return flags<0?-1:fcntl(fd,F_SETFL,flags|O_NONBLOCK);}
static int number(const char*text,uint64_t*out){
    if(!text||!*text||strlen(text)>20)return -1;uint64_t value=0;
    for(const char*p=text;*p;p++){if(*p<'0'||*p>'9'||value>(UINT64_MAX-(unsigned)(*p-'0'))/10)return -1;value=value*10+(unsigned)(*p-'0');}
    *out=value;return 0;
}
static int packet_send(int fd,const struct ntts_header*h,const void*payload){
    unsigned char data[NTTS_MAX_PACKET];if(h->payload_len>NTTS_MAX_PAYLOAD)return -1;
    ntts_encode(data,h);if(h->payload_len)memcpy(data+NTTS_HEADER_BYTES,payload,h->payload_len);
    ssize_t n=send(fd,data,NTTS_HEADER_BYTES+h->payload_len,MSG_NOSIGNAL|MSG_DONTWAIT);
    return n==(ssize_t)(NTTS_HEADER_BYTES+h->payload_len)?0:-1;
}
static ssize_t packet_recv(int fd,unsigned char*data){
    struct iovec part={data,NTTS_MAX_PACKET};struct msghdr msg={0};msg.msg_iov=&part;msg.msg_iovlen=1;
    ssize_t n=recvmsg(fd,&msg,MSG_DONTWAIT);if(n>=0&&(msg.msg_flags&MSG_TRUNC)){errno=EMSGSIZE;return -1;}return n;
}
static int status_send(int fd,uint64_t id,uint64_t generation,unsigned code){
    struct ntts_header h={NTTS_STATUS,id,generation,0,code};return packet_send(fd,&h,NULL);
}
struct process_identity{unsigned pid,parent,group,sid;uint64_t ticks;};
static int process_read(unsigned pid,struct process_identity*out){
    char path[64],data[2048];snprintf(path,sizeof(path),"/proc/%u/stat",pid);
    int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return -1;ssize_t bytes=read(fd,data,sizeof(data)-1);close(fd);
    if(bytes<=0)return -1;data[bytes]=0;char*p=strrchr(data,')');if(!p||p[1]!=' ')return -1;p+=2;
    memset(out,0,sizeof(*out));out->pid=pid;
    for(unsigned field=3;field<=22;field++){
        char*end=strchr(p,' ');if(field!=22&&!end)return -1;
        if(field==4||field==5||field==6||field==22){
            char saved=end?*end:0;if(end)*end=0;uint64_t value=0;int bad=number(p,&value);if(end)*end=saved;
            if(bad||(field!=22&&value>UINT32_MAX))return -1;
            if(field==4)out->parent=(unsigned)value;else if(field==5)out->group=(unsigned)value;
            else if(field==6)out->sid=(unsigned)value;else out->ticks=value;
        }
        if(end)p=end+1;
    }
    return out->ticks?0:-1;
}
static int owner_same(const struct lx06_session_record*a,const struct lx06_session_record*b){
    return a->supervisor==b->supervisor&&a->group==b->group&&a->supervisor_ticks==b->supervisor_ticks&&a->group_ticks==b->group_ticks;
}
static int owner_read(struct lx06_session_record*out){
    return lx06_session_read(out)&&out->magic==LX06_SESSION_MAGIC&&out->supervisor>1&&out->group>1&&
        out->supervisor_ticks&&out->group_ticks&&lx06_process_ticks(out->supervisor)==out->supervisor_ticks&&
        lx06_process_ticks(out->group)==out->group_ticks;
}
/* Synth jobs have their own PGID. Authenticate their immutable process birth
 * and bounded parent chain to the exact current session leader instead. */
static int peer_owned(int fd,const struct lx06_session_record*owner){
    struct ucred peer;socklen_t size=sizeof(peer);
    if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&size)||size!=sizeof(peer)||peer.uid!=0||peer.pid<2)return 0;
    struct process_identity leader,first,current,again;
    if(process_read(owner->group,&leader)||leader.ticks!=owner->group_ticks||process_read((unsigned)peer.pid,&first)||
       first.ticks<owner->group_ticks||first.sid!=leader.sid)return 0;
    current=first;int found=0;
    for(unsigned depth=0;depth<32;depth++){
        if(current.pid==owner->group){found=current.ticks==owner->group_ticks;break;}
        if(current.parent<2||current.parent==current.pid||current.sid!=leader.sid||current.ticks<owner->group_ticks)return 0;
        unsigned parent=current.parent;uint64_t child_ticks=current.ticks;
        if(process_read(parent,&current)||current.ticks>child_ticks)return 0;
    }
    return found&&!process_read(first.pid,&again)&&again.ticks==first.ticks&&again.sid==first.sid&&
        !process_read(owner->group,&again)&&again.ticks==owner->group_ticks;
}
static int socket_path(const char*path,char*parent,size_t capacity){
    if(!path||path[0]!='/'||strlen(path)>=sizeof(((struct sockaddr_un*)0)->sun_path))return -1;
    const char*slash=strrchr(path,'/');if(!slash||slash==path||!slash[1])return -1;
    size_t n=(size_t)(slash-path);if(n>=capacity)return -1;memcpy(parent,path,n);parent[n]=0;
    int fd=open(parent,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);ntts_stat st;
    int bad=fd<0||N_FSTAT(fd,&st)||!S_ISDIR(st.st_mode)||st.st_uid!=0||(st.st_mode&0777)!=0700;
    if(fd>=0)close(fd);return bad?-1:0;
}
static int socket_open(const char*path,int server){
    char parent[108];if(socket_path(path,parent,sizeof(parent)))return -1;
    struct sockaddr_un address={0};address.sun_family=AF_UNIX;memcpy(address.sun_path,path,strlen(path)+1);
    ntts_stat existing;int exists=N_LSTAT(path,&existing)==0;
    if(exists&&(!S_ISSOCK(existing.st_mode)||existing.st_uid!=0||(existing.st_mode&0777)!=0600))return -1;
    if(!server&&!exists)return -1;
    int fd=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(fd<0)return -1;
    if(server){
        if(exists){
            int probe=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0);if(probe<0){close(fd);return -1;}
            int connected=connect(probe,(struct sockaddr*)&address,sizeof(address)),why=errno;close(probe);
            if(!connected||why!=ECONNREFUSED||unlink(path)){close(fd);return -1;}
        }
        mode_t before=umask(0077);int bad=bind(fd,(struct sockaddr*)&address,sizeof(address))||chmod(path,0600)||listen(fd,CLIENTS)||nonblock(fd);
        umask(before);if(bad){close(fd);return -1;}
    }else if(connect(fd,(struct sockaddr*)&address,sizeof(address))){close(fd);return -1;}
    if(!server){struct ucred peer;socklen_t bytes=sizeof(peer);if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&bytes)||peer.uid!=0){close(fd);return -1;}}
    return fd;
}
static void child_close_extra(int keep){
    DIR*directory=opendir("/proc/self/fd");if(directory){int scan=dirfd(directory);struct dirent*entry;
        while((entry=readdir(directory))){char*end;long fd=strtol(entry->d_name,&end,10);if(!*end&&fd>2&&fd!=keep&&fd!=scan)close((int)fd);}closedir(directory);
    }else for(int fd=3;fd<1024;fd++)if(fd!=keep)close(fd);
}
static void kill_child(pid_t pid){
    if(pid<2)return;(void)kill(-pid,SIGTERM);uint64_t deadline=millis()+400;
    while(millis()<deadline){if(waitpid(pid,NULL,WNOHANG)==pid)return;poll(NULL,0,10);}
    (void)kill(-pid,SIGKILL);while(waitpid(pid,NULL,0)<0&&errno==EINTR){}
}
struct options{int op;const char*socket,*worker,*snapshot_client,*sdk;unsigned mico;uint64_t generation;};
static int options_read(int argc,char**argv,struct options*out){
    memset(out,0,sizeof(*out));out->generation=NTTS_DEFAULT_GENERATION;
    if(argc<2)return -1;
    if(!strcmp(argv[1],"--serve"))out->op=0;
    else if(!strcmp(argv[1],"--warm"))out->op=NTTS_WARM;
    else if(!strcmp(argv[1],"--request"))out->op=NTTS_REQUEST;
    else if(!strcmp(argv[1],"--advance"))out->op=NTTS_ADVANCE;
    else if(!strcmp(argv[1],"--end"))out->op=NTTS_END;else return -1;
    unsigned seen=0;
    for(int i=2;i<argc;i+=2){if(i+1>=argc)return -1;unsigned bit=0;
        if(!strcmp(argv[i],"--socket")){bit=1;out->socket=argv[i+1];}
        else if(!strcmp(argv[i],"--worker")){bit=2;out->worker=argv[i+1];}
        else if(!strcmp(argv[i],"--snapshot-client")){bit=4;out->snapshot_client=argv[i+1];}
        else if(!strcmp(argv[i],"--sdk")){bit=8;out->sdk=argv[i+1];}
        else if(!strcmp(argv[i],"--mico-pid")){uint64_t value;bit=16;if(number(argv[i+1],&value)||value<2||value>INT32_MAX)return -1;out->mico=(unsigned)value;}
        else if(!strcmp(argv[i],"--generation")){bit=32;if(number(argv[i+1],&out->generation)||!out->generation)return -1;}
        else return -1;if(seen&bit)return -1;seen|=bit;
    }
    if(!out->socket)return -1;
    if(!out->op)return seen==31?0:-1;
    if(seen&30)return -1;
    if(out->op==NTTS_ADVANCE&&!(seen&32))return -1;
    if(out->op!=NTTS_ADVANCE&&out->op!=NTTS_REQUEST&&(seen&32))return -1;
    return 0;
}
struct client{int fd,kind;uint64_t id,generation,deadline;size_t text_bytes;unsigned char text[NTTS_MAX_TEXT];};
struct server{
    const struct options*options;int listener,worker_fd,input_fd;pid_t worker_pid;
    uint64_t mico_ticks,worker_deadline,generation,next_id;int worker_ready,owner_valid;
    unsigned char*snapshot;size_t snapshot_bytes,snapshot_sent;
    struct lx06_session_record owner;
    struct client clients[CLIENTS];
    struct{int used,client,cancelled,post_seen;uint64_t id,generation,deadline;}active;
};
static void client_close(struct server*s,unsigned index){
    if(s->clients[index].fd>=0)close(s->clients[index].fd);
    wipe(s->clients[index].text,sizeof(s->clients[index].text));memset(&s->clients[index],0,sizeof(s->clients[index]));s->clients[index].fd=-1;
}
static void client_status(struct server*s,unsigned index,unsigned code){
    struct client*c=&s->clients[index];if(c->fd>=0)(void)status_send(c->fd,c->id,c->generation,code);client_close(s,index);
}
static void active_cancel(struct server*s){
    if(!s->active.used||s->active.cancelled)return;s->active.cancelled=1;
    struct ntts_header h={NTTS_CANCEL,s->active.id,s->active.generation,0,0};
    if(s->worker_fd>=0)(void)packet_send(s->worker_fd,&h,NULL);
}
static void worker_stop(struct server*s){
    if(s->worker_fd>=0){struct ntts_header end={NTTS_END,0,0,0,0};(void)packet_send(s->worker_fd,&end,NULL);close(s->worker_fd);s->worker_fd=-1;}
    if(s->input_fd>=0){close(s->input_fd);s->input_fd=-1;}
    kill_child(s->worker_pid);s->worker_pid=0;s->worker_ready=0;s->snapshot_sent=0;
    memset(&s->active,0,sizeof(s->active));
}
static void worker_fail(struct server*s){
    for(unsigned i=0;i<CLIENTS;i++)if(s->clients[i].fd>=0)
        client_status(s,i,s->active.used&&s->active.client==(int)i?NTTS_AFTER_POST_FAILURE:NTTS_UNAVAILABLE);
    worker_stop(s);
}
static int capture_snapshot(struct server*s){
    struct lx06_session_record current;if(lx06_session_read(&current))return -1;
    int output[2];if(pipe2(output,O_CLOEXEC))return -1;pid_t parent=getpid(),child=fork();
    if(child<0){close(output[0]);close(output[1]);return -1;}
    if(!child){setpgid(0,0);if(prctl(PR_SET_PDEATHSIG,SIGTERM)||getppid()!=parent)_exit(126);
        dup2(output[1],1);int sink=open("/dev/null",O_RDWR);if(sink>=0){dup2(sink,0);dup2(sink,2);}
        child_close_extra(-1);char pid[32];snprintf(pid,sizeof(pid),"%u",s->options->mico);
        execl(s->options->snapshot_client,s->options->snapshot_client,"--expect-pid",pid,(char*)NULL);_exit(127);
    }
    setpgid(child,child);close(output[1]);nonblock(output[0]);size_t bytes=0;uint64_t deadline=millis()+8500;int eof=0,bad=0,status=0,done=0;
    while(!stopping&&millis()<deadline&&!bad&&(!eof||!done)){
        unsigned char block[4096];ssize_t n=read(output[0],block,sizeof(block));
        if(n>0){if((size_t)n>NTTS_MAX_SNAPSHOT-bytes||memchr(block,0,(size_t)n))bad=1;else{memcpy(s->snapshot+bytes,block,(size_t)n);bytes+=(size_t)n;}wipe(block,sizeof(block));}
        else if(!n)eof=1;else if(errno!=EINTR&&errno!=EAGAIN&&errno!=EWOULDBLOCK)bad=1;
        if(!done&&waitpid(child,&status,WNOHANG)==child)done=1;
        if(!eof||!done)poll(NULL,0,5);
    }
    close(output[0]);if(!done)kill_child(child);
    if(bad||!eof||!done||!WIFEXITED(status)||WEXITSTATUS(status)||!bytes){wipe(s->snapshot,NTTS_MAX_SNAPSHOT);return -1;}
    s->snapshot_bytes=bytes;return 0;
}
static int worker_start(struct server*s){
    if(s->worker_pid||!s->owner_valid||!s->snapshot_bytes)return -1;
    int channel[2],input[2];if(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,channel))return -1;
    if(pipe2(input,O_CLOEXEC)){close(channel[0]);close(channel[1]);return -1;}
    pid_t parent=getpid(),child=fork();
    if(child<0){close(channel[0]);close(channel[1]);close(input[0]);close(input[1]);return -1;}
    if(!child){setpgid(0,0);if(prctl(PR_SET_PDEATHSIG,SIGTERM)||getppid()!=parent)_exit(126);
        /* Duplicate away from 0..3 before remapping, avoiding descriptor
         * collisions when the inherited socket happens to occupy fd 3. */
        int control=fcntl(channel[1],F_DUPFD_CLOEXEC,10),config=fcntl(input[0],F_DUPFD_CLOEXEC,10);
        if(control<0||config<0||dup2(config,0)<0||dup2(control,3)<0||fcntl(3,F_SETFD,0))_exit(126);
        int sink=open("/dev/null",O_RDWR);if(sink>=0){dup2(sink,1);dup2(sink,2);}
        child_close_extra(3);execl(s->options->worker,s->options->worker,"--session-worker",s->options->sdk,"--control-fd","3",(char*)NULL);_exit(127);
    }
    setpgid(child,child);close(channel[1]);close(input[0]);nonblock(channel[0]);nonblock(input[1]);
    s->worker_pid=child;s->worker_fd=channel[0];s->input_fd=input[1];s->snapshot_sent=0;s->worker_deadline=millis()+6000;s->worker_ready=0;return 0;
}
static void generation_advance(struct server*s,uint64_t generation){
    if(generation<=s->generation)return;s->generation=generation;
    for(unsigned i=0;i<CLIENTS;i++)if(s->clients[i].fd>=0&&s->clients[i].kind==NTTS_REQUEST&&s->clients[i].generation<generation){
        if(s->active.used&&s->active.client==(int)i){active_cancel(s);s->active.client=-1;}
        client_status(s,i,NTTS_CANCELLED);
    }
    if(s->worker_fd>=0){struct ntts_header h={NTTS_ADVANCE,0,generation,0,0};(void)packet_send(s->worker_fd,&h,NULL);}
}
static void client_command(struct server*s,unsigned index){
    unsigned char packet[NTTS_MAX_PACKET];ssize_t n=packet_recv(s->clients[index].fd,packet);
    if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK||errno==EINTR))return;
    if(n<=0){if(s->active.used&&s->active.client==(int)index){active_cancel(s);s->active.client=-1;}client_close(s,index);return;}
    struct ntts_header h;struct client*c=&s->clients[index];
    if(c->kind||ntts_decode(packet,(size_t)n,&h)||h.code||h.request_id){
        client_status(s,index,NTTS_PROTOCOL);return;
    }
    if(!s->owner_valid||!peer_owned(c->fd,&s->owner)){client_status(s,index,NTTS_UNAVAILABLE);return;}
    c->id=++s->next_id;if(!c->id)c->id=++s->next_id;c->generation=h.generation;
    if(h.type==NTTS_ADVANCE&&h.generation&&!h.payload_len){generation_advance(s,h.generation);c->generation=s->generation;client_status(s,index,0);return;}
    if(h.type==NTTS_END&&!h.payload_len){
        for(unsigned i=0;i<CLIENTS;i++)if(i!=index&&s->clients[i].fd>=0)client_status(s,i,NTTS_CANCELLED);
        worker_stop(s);client_status(s,index,0);return;
    }
    if(h.type==NTTS_WARM&&!h.payload_len){c->kind=NTTS_WARM;c->generation=s->generation;}
    else if(h.type==NTTS_REQUEST&&h.generation&&ntts_text_valid(packet+NTTS_HEADER_BYTES,h.payload_len)){
        if(h.generation<s->generation){client_status(s,index,NTTS_CANCELLED);return;}
        if(h.generation>s->generation)generation_advance(s,h.generation);
        unsigned queued=0;for(unsigned i=0;i<CLIENTS;i++)if(s->clients[i].fd>=0&&s->clients[i].kind==NTTS_REQUEST&&
            (!s->active.used||s->active.client!=(int)i))queued++;
        if(queued>=QUEUED_LIMIT+(s->active.used?0U:1U)){client_status(s,index,NTTS_UNAVAILABLE);return;}
        c->kind=NTTS_REQUEST;c->text_bytes=h.payload_len;memcpy(c->text,packet+NTTS_HEADER_BYTES,h.payload_len);
    }else{client_status(s,index,NTTS_PROTOCOL);return;}
    c->deadline=millis()+14000;
    if(!s->worker_pid&&worker_start(s)){client_status(s,index,NTTS_UNAVAILABLE);return;}
}
static void worker_message(struct server*s){
    unsigned char packet[NTTS_MAX_PACKET];ssize_t n=packet_recv(s->worker_fd,packet);
    if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK||errno==EINTR))return;
    if(n<=0){worker_fail(s);return;}struct ntts_header h;
    if(ntts_decode(packet,(size_t)n,&h)){worker_fail(s);return;}
    if(h.type==NTTS_READY&&!h.request_id&&!h.payload_len&&!h.code){s->worker_ready=1;return;}
    if(!s->active.used||h.request_id!=s->active.id){
        /* A CANCEL can cross an already sent URL; the resulting old ACK is
         * harmless. It must never tear down the next request's hot Engine. */
        if(h.request_id&&h.request_id<=s->next_id&&
           (h.type==NTTS_URL||h.type==NTTS_STATUS||h.type==NTTS_POSTED))return;
        worker_fail(s);return;
    }
    if(h.generation!=s->active.generation){worker_fail(s);return;}
    if(h.type==NTTS_POSTED&&!h.payload_len&&!h.code){s->active.post_seen=1;return;}
    if(h.type!=NTTS_URL&&h.type!=NTTS_STATUS){worker_fail(s);return;}
    if((h.type==NTTS_URL&&(h.code||!ntts_url_valid(packet+NTTS_HEADER_BYTES,h.payload_len)))||
       (h.type==NTTS_STATUS&&h.payload_len)){worker_fail(s);return;}
    int client=s->active.client;
    if(client>=0&&s->clients[client].fd>=0&&!s->active.cancelled&&h.generation>=s->generation&&peer_owned(s->clients[client].fd,&s->owner)){
        if(h.type==NTTS_URL)(void)packet_send(s->clients[client].fd,&h,packet+NTTS_HEADER_BYTES);
        else (void)status_send(s->clients[client].fd,h.request_id,h.generation,
            h.code==NTTS_UNAVAILABLE?NTTS_AFTER_POST_FAILURE:h.code);
        client_close(s,(unsigned)client);
    }
    memset(&s->active,0,sizeof(s->active));wipe(packet,sizeof(packet));
}
static void dispatch(struct server*s){
    if(!s->worker_ready)return;
    for(unsigned i=0;i<CLIENTS;i++)if(s->clients[i].fd>=0&&s->clients[i].kind==NTTS_WARM){
        struct ntts_header ready={NTTS_READY,s->clients[i].id,s->generation,0,0};(void)packet_send(s->clients[i].fd,&ready,NULL);client_close(s,i);
    }
    if(s->active.used)return;
    int next=-1;for(unsigned i=0;i<CLIENTS;i++)if(s->clients[i].fd>=0&&s->clients[i].kind==NTTS_REQUEST&&
        (next<0||s->clients[i].id<s->clients[next].id))next=(int)i;
    if(next<0)return;struct client*c=&s->clients[next];struct ntts_header request={NTTS_REQUEST,c->id,c->generation,(uint32_t)c->text_bytes,0};
    if(packet_send(s->worker_fd,&request,c->text))return;
    s->active.used=1;s->active.client=next;s->active.id=c->id;s->active.generation=c->generation;s->active.cancelled=0;s->active.post_seen=0;
    s->active.deadline=millis()+9000;
    wipe(c->text,sizeof(c->text));c->text_bytes=0;
}
static int serve(const struct options*options){
    struct server s;memset(&s,0,sizeof(s));s.options=options;s.listener=s.worker_fd=s.input_fd=-1;s.generation=1;
    for(unsigned i=0;i<CLIENTS;i++)s.clients[i].fd=-1;
    struct process_identity mico;if(process_read(options->mico,&mico))return NTTS_UNAVAILABLE;s.mico_ticks=mico.ticks;
    s.snapshot=calloc(1,NTTS_MAX_SNAPSHOT);if(!s.snapshot)return NTTS_UNAVAILABLE;
    if(capture_snapshot(&s)){wipe(s.snapshot,NTTS_MAX_SNAPSHOT);free(s.snapshot);return NTTS_UNAVAILABLE;}
    s.listener=socket_open(options->socket,1);if(s.listener<0){wipe(s.snapshot,NTTS_MAX_SNAPSHOT);free(s.snapshot);return NTTS_UNAVAILABLE;}
    int exit_code=0;
    while(!stopping){
        if(process_read(options->mico,&mico)||mico.ticks!=s.mico_ticks){exit_code=NTTS_UNAVAILABLE;break;}
        struct lx06_session_record current;int valid=owner_read(&current);
        if((!valid&&s.owner_valid)||(valid&&s.owner_valid&&!owner_same(&current,&s.owner))){worker_fail(&s);s.owner_valid=0;}
        if(valid&&!s.owner_valid){s.owner=current;s.owner_valid=1;s.generation=1;}
        uint64_t now=millis();
        if(s.worker_pid&&!s.worker_ready&&now>=s.worker_deadline)worker_fail(&s);
        /* This deadline belongs to the wire flight, not its client fd. A
         * cancelled/disconnected request can never hold the slot forever. */
        if(s.active.used&&now>=s.active.deadline)worker_fail(&s);
        if(s.input_fd>=0){ssize_t n=write(s.input_fd,s.snapshot+s.snapshot_sent,s.snapshot_bytes-s.snapshot_sent);
            if(n>0)s.snapshot_sent+=(size_t)n;else if(n<0&&errno!=EINTR&&errno!=EAGAIN&&errno!=EWOULDBLOCK)worker_fail(&s);
            if(s.input_fd>=0&&s.snapshot_sent==s.snapshot_bytes){close(s.input_fd);s.input_fd=-1;}}
        for(unsigned i=0;i<CLIENTS;i++)if(s.clients[i].fd>=0&&now>=s.clients[i].deadline){
            if(s.active.used&&s.active.client==(int)i){active_cancel(&s);s.active.client=-1;client_status(&s,i,NTTS_AFTER_POST_FAILURE);}
            else client_status(&s,i,NTTS_UNAVAILABLE);
        }
        struct pollfd fds[CLIENTS+2];fds[0]=(struct pollfd){s.listener,POLLIN,0};fds[1]=(struct pollfd){s.worker_fd,POLLIN,0};
        for(unsigned i=0;i<CLIENTS;i++)fds[i+2]=(struct pollfd){s.clients[i].fd,POLLIN,0};
        int ready=poll(fds,CLIENTS+2,20);if(ready<0&&errno!=EINTR){exit_code=NTTS_AFTER_POST_FAILURE;break;}
        if(fds[0].revents&POLLIN){int fd=accept4(s.listener,NULL,NULL,SOCK_CLOEXEC|SOCK_NONBLOCK);if(fd>=0){
            int slot=-1;for(unsigned i=0;i<CLIENTS;i++)if(s.clients[i].fd<0){slot=(int)i;break;}
            if(slot<0){(void)status_send(fd,0,0,NTTS_UNAVAILABLE);close(fd);}
            else{s.clients[slot].fd=fd;s.clients[slot].deadline=millis()+3000;}}}
        /* Consume disconnect/cancel evidence before forwarding worker URL. */
        for(unsigned i=0;i<CLIENTS;i++)if(s.clients[i].fd>=0&&fds[i+2].revents)client_command(&s,i);
        if(s.worker_fd>=0&&fds[1].revents)worker_message(&s);
        if(s.worker_pid){int status;pid_t done=waitpid(s.worker_pid,&status,WNOHANG);if(done==s.worker_pid){s.worker_pid=0;worker_fail(&s);}}
        dispatch(&s);
    }
    worker_fail(&s);close(s.listener);(void)unlink(options->socket);wipe(s.snapshot,NTTS_MAX_SNAPSHOT);free(s.snapshot);return exit_code;
}
static int client_run(const struct options*options){
    unsigned char text[NTTS_MAX_TEXT+1];size_t bytes=0;
    if(options->op==NTTS_REQUEST){ntts_stat output;if(N_FSTAT(1,&output)||(!S_ISFIFO(output.st_mode)&&!S_ISSOCK(output.st_mode)))return NTTS_PROTOCOL;
        uint64_t deadline=millis()+5000;int eof=0;
        while(!eof&&millis()<deadline){struct pollfd source={0,POLLIN,0};if(poll(&source,1,50)<0&&errno!=EINTR)return NTTS_PROTOCOL;
            if(!source.revents)continue;ssize_t n=read(0,text+bytes,sizeof(text)-bytes);
            if(n<0){if(errno==EINTR)continue;return NTTS_PROTOCOL;}if(!n)eof=1;else bytes+=(size_t)n;
            if(bytes>NTTS_MAX_TEXT)return NTTS_PROTOCOL;
        }
        if(!eof||!ntts_text_valid(text,bytes))return NTTS_PROTOCOL;
    }
    int fd=socket_open(options->socket,0);if(fd<0)return NTTS_UNAVAILABLE;
    struct ntts_header request={(uint16_t)options->op,0,
        options->op==NTTS_REQUEST||options->op==NTTS_ADVANCE?options->generation:0,(uint32_t)bytes,0};
    if(packet_send(fd,&request,text)){close(fd);return NTTS_UNAVAILABLE;}wipe(text,sizeof(text));
    unsigned char packet[NTTS_MAX_PACKET];uint64_t deadline=millis()+15000;int result=NTTS_AFTER_POST_FAILURE;
    while(!stopping&&millis()<deadline){struct pollfd source={fd,POLLIN,0};int ready=poll(&source,1,50);if(ready<0&&errno==EINTR)continue;if(ready<0)break;if(!ready)continue;
        ssize_t n=packet_recv(fd,packet);struct ntts_header response;if(n<=0||ntts_decode(packet,(size_t)n,&response))break;
        if(response.type==NTTS_STATUS&&!response.payload_len){result=response.code==NTTS_UNAVAILABLE?75:response.code==0?0:3;break;}
        if(options->op==NTTS_WARM&&response.type==NTTS_READY&&!response.payload_len&&!response.code){result=0;break;}
        if(options->op==NTTS_REQUEST&&response.type==NTTS_URL&&response.request_id&&response.generation==options->generation&&!response.code&&
            ntts_url_valid(packet+NTTS_HEADER_BYTES,response.payload_len)){
            size_t offset=0;while(offset<(size_t)n){ssize_t written=write(1,packet+offset,(size_t)n-offset);if(written<0&&errno==EINTR)continue;if(written<=0)break;offset+=(size_t)written;}
            result=offset==(size_t)n?0:3;break;
        }
        break;
    }
    wipe(packet,sizeof(packet));close(fd);return result;
}
int main(int argc,char**argv){
    const struct rlimit no_core={0,0};if(setrlimit(RLIMIT_CORE,&no_core))return NTTS_PROTOCOL;
    signal(SIGPIPE,SIG_IGN);signal(SIGINT,stop_signal);signal(SIGTERM,stop_signal);
    if(geteuid()!=0)return NTTS_UNAVAILABLE;
    struct options options;if(options_read(argc,argv,&options))return NTTS_PROTOCOL;
    return options.op?client_run(&options):serve(&options);
}
