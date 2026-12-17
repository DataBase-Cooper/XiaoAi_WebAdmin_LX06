/* Research-only bridge from a hot native TTS broker to incremental PCM.
 * This is an opt-in experiment, not a replacement for model-audio or its cache.
 * Text stdin goes to the root-only broker client. Its one binary URL frame is
 * bounded and validated in RAM, then sent over a private pipe to the decoder.
 * Neither URL nor text is placed in argv, environment, logs or temporary files.
 *
 * Both synthesis modes emit streaming WAV. The caller owns aplay and the whole
 * audio operation process group. TERM cancels only our two children; it never
 * stops official playback, ASR, the broker or its hot SDK worker. Disconnecting
 * the request client also revokes that request's eventual URL at the broker.
 */
#define _GNU_SOURCE
#include "native-tts-ipc.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef NTTS_WRAPPER_REQUEST_MS
#define NTTS_WRAPPER_REQUEST_MS 30000
#endif
#ifndef NTTS_WRAPPER_DECODE_MS
#define NTTS_WRAPPER_DECODE_MS 22000
#endif
#ifdef __arm__
typedef struct stat64 WrapperStat;
extern int __fxstat64(int,int,struct stat64*);
#define WRAPPER_STAT(fd,st) __fxstat64(3,(fd),(st))
#else
typedef struct stat WrapperStat;
#define WRAPPER_STAT(fd,st) fstat((fd),(st))
#endif

static volatile sig_atomic_t cancelled;
static void stop_signal(int signal_number){(void)signal_number;cancelled=1;}
static int64_t now_ms(void){
    struct timespec t={0};
    if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}
static void wipe(void*memory,size_t count){
    volatile unsigned char*p=memory;while(count--)*p++=0;
}
static int fail(const char*label,int status){
    fprintf(stderr,"native-tts-audio: %s\n",label);return status;
}
static const char*absolute_env(const char*name){
    const char*p=getenv(name);
    return p&&p[0]=='/'&&strlen(p)<PATH_MAX?p:NULL;
}
static int get_generation(uint64_t*out,char decimal[24]){
    const char*p=getenv("MODEL_NATIVE_TTS_GENERATION");
    if(!p)p="1";
    if(!*p||strlen(p)>20)return 0;
    uint64_t n=0;
    for(const char*q=p;*q;q++){
        if(*q<'0'||*q>'9')return 0;
        unsigned digit=(unsigned)(*q-'0');
        if(n>(UINT64_MAX-digit)/10)return 0;
        n=n*10+digit;
    }
    if(!n)return 0;
    *out=n;snprintf(decimal,24,"%llu",(unsigned long long)n);return 1;
}
static int ready_descriptor(void){
    const char*p=getenv("MODEL_AUDIO_READY_FD");
    if(!p||!*p)return -1;
    char*end;errno=0;long fd=strtol(p,&end,10);WrapperStat st;
    if(errno||*end||fd<3||fd>1024||WRAPPER_STAT((int)fd,&st)||
       (!S_ISFIFO(st.st_mode)&&!S_ISSOCK(st.st_mode)))return -1;
    return (int)fd;
}
/* All inherited descriptors except the explicit PCM marker are unrelated to
 * either helper. In particular, never leak a session lock to a long-lived SDK
 * process. The broker server is a separate service, not a child of this CLI. */
static void child_fds(int keep){
    long maximum=sysconf(_SC_OPEN_MAX);
    if(maximum<0||maximum>65536)maximum=65536;
    for(int fd=3;fd<maximum;fd++)if(fd!=keep)close(fd);
}
static int child_setup(pid_t parent){
    signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);signal(SIGPIPE,SIG_DFL);
    return prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()!=parent?-1:0;
}
static int poll_input(int fd,int64_t deadline){
    while(!cancelled){
        int64_t left=deadline-now_ms();if(left<=0)return 0;
        struct pollfd p={fd,POLLIN,0};
        int r=poll(&p,1,left>50?50:(int)left);
        if(r<0){if(errno==EINTR)continue;return 0;}
        if(r&&p.revents&(POLLIN|POLLHUP))return 1;
        if(r&&p.revents&(POLLERR|POLLNVAL))return 0;
    }
    return 0;
}
static void terminate_child(pid_t*pid){
    if(*pid<=0)return;
    /* Do not reap the PID before its last possible signal; this avoids killing
     * a reused PID. The caller's outer group cancellation remains independent. */
    kill(*pid,SIGTERM);
    int64_t deadline=now_ms()+100;
    while(now_ms()<deadline){
        struct timespec brief={0,5000000};nanosleep(&brief,NULL);
    }
    kill(*pid,SIGKILL);
    while(waitpid(*pid,NULL,0)<0&&errno==EINTR){}
    *pid=0;
}
static int wait_child(pid_t*pid,int64_t deadline){
    while(!cancelled&&now_ms()<deadline){
        int status=0;pid_t r=waitpid(*pid,&status,WNOHANG);
        if(r==*pid){*pid=0;return WIFEXITED(status)?WEXITSTATUS(status):3;}
        if(r<0&&errno!=EINTR)return 3;
        struct timespec brief={0,5000000};nanosleep(&brief,NULL);
    }
    return cancelled?130:3;
}
static pid_t request_child(const char*broker,const char*socket_path,
                           const char*generation,int out){
    pid_t parent=getpid(),pid=fork();
    if(pid)return pid;
    if(child_setup(parent)||dup2(out,STDOUT_FILENO)<0)_exit(3);
    int quiet=open("/dev/null",O_WRONLY|O_CLOEXEC);
    if(quiet<0||dup2(quiet,STDERR_FILENO)<0)_exit(3);
    child_fds(-1);
    execl(broker,broker,"--request","--socket",socket_path,
          "--generation",generation,(char*)NULL);
    _exit(75); /* exec failed, so there cannot have been a post. */
}
static pid_t decode_child(const char*decoder,int input,int ready){
    pid_t parent=getpid(),pid=fork();
    if(pid)return pid;
    if(child_setup(parent)||dup2(input,STDIN_FILENO)<0)_exit(3);
    if(ready>=3){
        char value[24];snprintf(value,sizeof(value),"%d",ready);
        if(fcntl(ready,F_SETFD,0)<0||setenv("MODEL_AUDIO_READY_FD",value,1))_exit(3);
    }else unsetenv("MODEL_AUDIO_READY_FD");
    child_fds(ready);
    execl(decoder,decoder,(char*)NULL);_exit(3);
}

int main(int argc,char**argv){
    if(argc!=2||(strcmp(argv[1],"--synthesize")&&strcmp(argv[1],"--stream-synthesize")))
        return fail("usage: --synthesize or --stream-synthesize",2);
    struct rlimit core={0,0};if(setrlimit(RLIMIT_CORE,&core))return fail("core policy failed",3);
    struct sigaction action={0};action.sa_handler=stop_signal;sigemptyset(&action.sa_mask);
    sigaction(SIGTERM,&action,NULL);sigaction(SIGINT,&action,NULL);signal(SIGPIPE,SIG_IGN);
    const char*broker=absolute_env("LX06_NATIVE_TTS_BROKER");
    const char*decoder=absolute_env("LX06_NATIVE_TTS_DECODER");
    const char*socket_path=absolute_env("LX06_NATIVE_TTS_SOCKET");
    if(!broker||!decoder||!socket_path)return fail("experiment unavailable before dispatch",75);
    uint64_t generation;char decimal[24];
    if(!get_generation(&generation,decimal))return fail("invalid generation before dispatch",75);
    int ready=ready_descriptor(),pipefd[2];
    if(pipe2(pipefd,O_CLOEXEC))return fail("pipe failed before dispatch",75);
    pid_t request=request_child(broker,socket_path,decimal,pipefd[1]),decoder_pid=0;
    close(pipefd[1]);
    if(request<0){close(pipefd[0]);return fail("fork failed before dispatch",75);}
    int result=3;unsigned char wire[NTTS_MAX_PACKET+1];size_t used=0;int eof=0;
    int64_t deadline=now_ms()+NTTS_WRAPPER_REQUEST_MS;
    while(!cancelled&&used<sizeof(wire)&&poll_input(pipefd[0],deadline)){
        ssize_t n=read(pipefd[0],wire+used,sizeof(wire)-used);
        if(n<0){if(errno==EINTR)continue;break;}
        if(!n){eof=1;break;}used+=(size_t)n;
    }
    close(pipefd[0]);
    int status=eof?wait_child(&request,deadline):3;
    if(cancelled){result=130;goto done;}
    if(status||!eof){
        /* Only an empty, normal exit75 is known not to have posted. A partial
         * frame, disconnect or uncertain child state must never trigger replay. */
        result=eof&&!used&&status==75?75:3;goto done;
    }
    struct ntts_header header;
    if(ntts_decode(wire,used,&header)||header.type!=NTTS_URL||header.code||
       !header.request_id||header.generation!=generation||
       !ntts_url_valid(wire+NTTS_HEADER_BYTES,header.payload_len))goto done;
    if(pipe2(pipefd,O_CLOEXEC))goto done;
    decoder_pid=decode_child(decoder,pipefd[0],ready);close(pipefd[0]);
    if(decoder_pid<0){decoder_pid=0;close(pipefd[1]);goto done;}
    /* PIPE_BUF is at least 4096 on this target. This bounded URL fits in an
     * empty private pipe, so it cannot wait behind PCM or external traffic. */
    ssize_t written;
    do{written=write(pipefd[1],wire+NTTS_HEADER_BYTES,header.payload_len);}while(written<0&&errno==EINTR&&!cancelled);
    close(pipefd[1]);wipe(wire,sizeof(wire));
    if(written!=(ssize_t)header.payload_len)goto done;
    if(ready>=3){close(ready);ready=-1;}
    result=wait_child(&decoder_pid,now_ms()+NTTS_WRAPPER_DECODE_MS);
    if(result&&result!=130)result=3;
done:
    wipe(wire,sizeof(wire));terminate_child(&request);terminate_child(&decoder_pid);
    if(ready>=3)close(ready);
    if(cancelled)result=130;
    if(result)fail(result==75?"unavailable before dispatch":result==130?"cancelled":"request or decoder failed",result);
    return result;
}
