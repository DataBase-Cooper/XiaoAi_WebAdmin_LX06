/* Research launcher for stock images without nohup/setsid applets.
 * --out PATH --err PATH -- /absolute/program [arguments...]
 * Double fork + setsid, explicit stdio, no inherited descriptors or core dump.
 * Parent reports a PID only after successful exec (CLOEXEC pipe EOF). Failures
 * are fixed metadata/errno, never an argv dump. A PID is not service readiness;
 * the controller must verify executable, birth tick and actual ready endpoint.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

struct message{uint32_t kind,pid,error;};
static int64_t millis(void){struct timespec t={0};clock_gettime(CLOCK_MONOTONIC,&t);return(int64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static void notify(int fd,unsigned kind,unsigned pid,int error){
    struct message m={kind,pid,(unsigned)error};ssize_t n;
    do{n=write(fd,&m,sizeof(m));}while(n<0&&errno==EINTR);
}
static int failure(int error){fprintf(stderr,"{\"type\":\"native_detach_failure\",\"errno\":%u}\n",(unsigned)error);return 3;}
static void descriptors(int keep){
    long limit=sysconf(_SC_OPEN_MAX);if(limit<0||limit>65536)limit=65536;
    for(int fd=3;fd<limit;fd++)if(fd!=keep)close(fd);
}
int main(int argc,char**argv){
    if(argc<7||strcmp(argv[1],"--out")||strcmp(argv[3],"--err")||strcmp(argv[5],"--")||
       argv[2][0]!='/'||argv[4][0]!='/'||argv[6][0]!='/')return 2;
    const struct rlimit no_core={0,0};if(setrlimit(RLIMIT_CORE,&no_core))return failure(errno);
    signal(SIGCHLD,SIG_DFL);
    umask(077);
    int channel[2];if(pipe2(channel,O_CLOEXEC))return failure(errno);
    pid_t first=fork();
    if(first<0){int error=errno;close(channel[0]);close(channel[1]);return failure(error);}
    if(!first){
        close(channel[0]);
        signal(SIGHUP,SIG_DFL);signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);
        signal(SIGCHLD,SIG_DFL);signal(SIGPIPE,SIG_IGN);
        if(setsid()<0){notify(channel[1],2,0,errno);_exit(3);}
        pid_t daemon=fork();
        if(daemon<0){notify(channel[1],2,0,errno);_exit(3);}
        if(daemon){notify(channel[1],1,(unsigned)daemon,0);_exit(0);}
        int control=fcntl(channel[1],F_DUPFD_CLOEXEC,10);
        if(control<0){notify(channel[1],2,0,errno);_exit(3);}
        int input=open("/dev/null",O_RDONLY|O_CLOEXEC);
        int output=open(argv[2],O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);
        int error=open(argv[4],O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);
        if(input<0||output<0||error<0||dup2(input,0)<0||dup2(output,1)<0||dup2(error,2)<0||chdir("/")){
            notify(control,2,0,errno);_exit(3);
        }
        descriptors(control);execv(argv[6],argv+6);
        notify(control,2,0,errno);_exit(3);
    }
    close(channel[1]);unsigned daemon_pid=0;int error=0,eof=0;
    unsigned char bytes[sizeof(struct message)*3];size_t have=0;
    int64_t deadline=millis()+3000;
    while(millis()<deadline&&!eof&&have<sizeof(bytes)){
        struct pollfd p={channel[0],POLLIN,0};
        int ready=poll(&p,1,50);if(ready<0){if(errno==EINTR)continue;error=errno;break;}
        if(!ready)continue;
        ssize_t n=read(channel[0],bytes+have,sizeof(bytes)-have);
        if(n<0){if(errno==EINTR)continue;error=errno;break;}
        if(!n)eof=1;else have+=(size_t)n;
    }
    close(channel[0]);
    if(have%sizeof(struct message)||!eof)error=EPROTO;
    for(size_t pos=0;pos+sizeof(struct message)<=have;pos+=sizeof(struct message)){
        struct message m;memcpy(&m,bytes+pos,sizeof(m));
        if(m.kind==1&&m.pid>1&&!daemon_pid)daemon_pid=m.pid;
        else if(m.kind==2)error=m.error?m.error:EIO;
        else error=EPROTO;
    }
    if(error||!daemon_pid){
        /* Do not reap the first PID before its last possible group signal. */
        kill(-first,SIGKILL);kill(first,SIGKILL);
        while(waitpid(first,NULL,0)<0&&errno==EINTR){}
        return failure(error?error:EPROTO);
    }
    int status=0;while(waitpid(first,&status,0)<0&&errno==EINTR){}
    if(!WIFEXITED(status)||WEXITSTATUS(status))return failure(ECHILD);
    printf("{\"pid\":%u}\n",daemon_pid);return 0;
}
