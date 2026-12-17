/* Test-only scheduling/fault seams. The original keeper, rmio, runner,
 * interpreter and uploaded script execute; no lifecycle reply is synthesized. */
#define _GNU_SOURCE
#include "recognition-model-io.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#ifndef FD_RUNTIME
#error "fresh fixture runtime required"
#endif
int rmio_runner_main(int,char **);
int __real_open(const char *,int,...);
pid_t __real_fork(void);
int __real_execv(const char *,char *const[]);
static struct rmio_context *context;
static int in_runner,fault_used;
static char mode[64],action[64];
static pid_t stopped_owner;
static void read_mode(void) {
    int f=__real_open(FD_RUNTIME "/mode",O_RDONLY);assert(f>=0);
    ssize_t n=read(f,mode,sizeof(mode)-1);assert(n>0);mode[n]=0;close(f);
}
static pid_t owner_pid(void) {
    char b[40]={0};int f=__real_open(FD_RUNTIME "/owner.pid",O_RDONLY);assert(f>=0);
    assert(read(f,b,sizeof(b)-1)>0);close(f);long n=strtol(b,NULL,10);assert(n>1);return (pid_t)n;
}
static void record_boundary(const char *stage) {
    struct stat held={0},named={0};int have=fstat(9,&held)==0;
    assert(stat(FD_RUNTIME "/apps/model.sh",&named)==0);
    FILE *f=fopen(FD_RUNTIME "/boundary.jsonl","a");assert(f);
    fprintf(f,"{\"stage\":\"%s\",\"mode\":\"%s\",\"fd9_present\":%s,\"held_inode\":%llu,\"named_inode\":%llu,\"fd9_cloexec\":%d}\n",stage,mode,have?"true":"false",(unsigned long long)held.st_ino,(unsigned long long)named.st_ino,have?!!(fcntl(9,F_GETFD)&FD_CLOEXEC):-1);
    assert(!fclose(f));
}
static void mutate(int rename_source) {
    if(rename_source)assert(!rename(FD_RUNTIME "/apps/next.sh",FD_RUNTIME "/apps/model.sh"));
    else {
        int from=__real_open(FD_RUNTIME "/apps/next.sh",O_RDONLY),to=__real_open(FD_RUNTIME "/apps/model.sh",O_WRONLY|O_TRUNC);assert(from>=0&&to>=0);
        char b[4096];ssize_t n;
        while((n=read(from,b,sizeof b))>0){ssize_t at=0;while(at<n){ssize_t w=write(to,b+at,(size_t)(n-at));assert(w>0);at+=w;}}
        assert(n==0&&!close(from)&&!close(to));
    }
}
/* The second source pread is the protocol scan after original schema read.
 * Only these explicit local cases inject an OS read failure/EOF; every other
 * call delegates unchanged to the actual source FD and real pread. */
ssize_t __real_pread(int,void *,size_t,off_t);
ssize_t __wrap_pread(int fd,void *bytes,size_t capacity,off_t offset) {
    static unsigned source_reads;
    if(!in_runner&&(!strcmp(mode,"contract_read_error")||!strcmp(mode,"contract_read_eof"))) {
        char proc[64],path[1024];snprintf(proc,sizeof proc,"/proc/self/fd/%d",fd);
        ssize_t n=readlink(proc,path,sizeof(path)-1);
        if(n>0){path[n]=0;if(!strcmp(path,FD_RUNTIME "/apps/model.sh")&&++source_reads==2) {
            FILE *log=fopen(FD_RUNTIME "/read-failure.json","w");assert(log);
            fprintf(log,"{\"fd\":%d,\"source_read\":%u,\"offset\":%lld,\"mode\":\"%s\"}\n",fd,source_reads,(long long)offset,mode);assert(!fclose(log));
            if(!strcmp(mode,"contract_read_eof"))return 0;
            errno=EIO;return -1;
        }}
    }
    return __real_pread(fd,bytes,capacity,offset);
}
int __wrap_open(const char *path,int flags,...) {
    mode_t permissions=0;if(flags&O_CREAT){va_list ap;va_start(ap,flags);permissions=(mode_t)va_arg(ap,int);va_end(ap);}
    if(in_runner&&!fault_used&&!strcmp(action,"understand")&&!strcmp(path,FD_RUNTIME "/apps/model.sh")&&
       (!strcmp(mode,"before_parse_rename")||!strcmp(mode,"before_parse_write"))){
        fault_used=1;mutate(!strcmp(mode,"before_parse_rename"));record_boundary("before-source-open");
    }
    return flags&O_CREAT?__real_open(path,flags,permissions):__real_open(path,flags);
}
pid_t __wrap_fork(void) {
    if(in_runner&&!fault_used&&!strcmp(action,"understand")&&
       (!strcmp(mode,"after_parse_rename")||!strcmp(mode,"after_parse_write"))){
        fault_used=1;record_boundary("after-parse-before-mutation");mutate(!strcmp(mode,"after_parse_rename"));record_boundary("after-parse-after-mutation");
    }
    return __real_fork();
}
static int execute(const char *file,char *const argv[]) {
    if(in_runner&&!strcmp(action,"understand")&&!strcmp(file,"/bin/sh")){
        record_boundary("interpreter-boundary");
        if(!fault_used&&(!strcmp(mode,"exec_rename")||!strcmp(mode,"exec_write"))){
            fault_used=1;stopped_owner=owner_pid();assert(!kill(stopped_owner,SIGSTOP));
            mutate(!strcmp(mode,"exec_rename"));record_boundary("postcheck-mutation");
            /* The real script logs its first executed bytes and resumes this
             * exact owned fixture PID. Its original rmio current check then
             * rejects the changed source. Monotonic deadlines keep running. */
        }
    }
    int rc=__real_execv(file,argv);if(stopped_owner)kill(stopped_owner,SIGCONT);return rc;
}
int __wrap_execl(const char *file,const char *arg0,...) {
    char *argv[16];size_t n=0;argv[n++]=(char *)arg0;va_list ap;va_start(ap,arg0);
    for(;;){char *v=va_arg(ap,char *);assert(n<16);argv[n++]=v;if(!v)break;}va_end(ap);
    return execute(file,argv);
}
int __wrap_execv(const char *file,char *const argv[]){return execute(file,argv);}
static int source_current(void *unused,uint64_t epoch,uint64_t revision) {
    (void)unused;char state[32]={0};int f=__real_open(FD_RUNTIME "/control",O_RDONLY);
    if(f>=0){ssize_t n=read(f,state,sizeof(state)-1);close(f);if(n>0){if(!strcmp(state,"revoke"))return -1;if(!strcmp(state,"cancel"))rmio_cancel(context,"request-123");}}
    return epoch!=4||revision!=9;
}
static pid_t control_writer(void) {
    if(strcmp(mode,"cancel")&&strcmp(mode,"revoke"))return -1;
    pid_t p=__real_fork();assert(p>=0);if(p)return p;
    for(int i=0;i<500;i++){
        FILE *f=fopen(FD_RUNTIME "/script.jsonl","r");char line[2048];int seen=0;
        if(f){while(fgets(line,sizeof line,f))if(strstr(line,"understand"))seen=1;fclose(f);}
        if(seen){int out=__real_open(FD_RUNTIME "/control",O_WRONLY|O_TRUNC);assert(out>=0);assert(write(out,mode,strlen(mode))==(ssize_t)strlen(mode));close(out);_exit(0);}
        usleep(10000);
    }_exit(31);
}
int main(int argc,char **argv) {
    read_mode();
    if(argc>=2&&!strcmp(argv[1],"--extension-run")){
        assert(argc==5||argc==6);strncpy(action,argv[4],sizeof(action)-1);
        if(!strcmp(mode,"occupied_fd9")&&!strcmp(action,"understand")){
            int fd=__real_open(FD_RUNTIME "/sentinel",O_RDWR);assert(fd>=0);assert(dup2(fd,9)==9);if(fd!=9)close(fd);
            struct stat before,after;assert(!fstat(9,&before));in_runner=1;int rc=rmio_runner_main(argc,argv);assert(!fstat(9,&after));
            FILE *f=fopen(FD_RUNTIME "/occupied-result.json","w");assert(f);fprintf(f,"{\"preserved\":%s,\"return_code\":%d}\n",before.st_ino==after.st_ino?"true":"false",rc);assert(!fclose(f));return rc;
        }
        in_runner=1;return rmio_runner_main(argc,argv);
    }
    if(argc!=2||strcmp(argv[1],"consume"))return 2;
    FILE *pidfile=fopen(FD_RUNTIME "/owner.pid","w");assert(pidfile);fprintf(pidfile,"%ld\n",(long)getpid());assert(!fclose(pidfile));
    context=rmio_create(source_current,NULL,4,9);assert(context);
    struct rmio_target t={.id="local",.capabilities=3};strcpy(t.script,"model.sh");
    int observed=rmio_observe(context,&t,rmio_now(context)+7000),available=rmio_available(context,&t),invoked=-9;
    char out[8193]={0};size_t size=0;uint64_t begin=rmio_now(context);pid_t writer=-1;
    if(!observed){
        if(!strcmp(mode,"source_edit_before_invoke"))mutate(0);
        if(!strcmp(mode,"settings_edit_before_invoke")){
            int f=__real_open(FD_RUNTIME "/data/script-settings/model.sh.json",O_WRONLY|O_TRUNC);assert(f>=0);assert(write(f,"{\"setting\":\"changed\"}",21)==21);close(f);
        }
        writer=control_writer();unsigned budget=!strcmp(mode,"deadline")?500:3500;
        const char *query="{\"version\":1,\"request_id\":\"request-123\",\"task\":\"understand\",\"text\":\"开灯\"}";
        invoked=rmio_invoke(context,&t,query,"system prompt",budget,begin+budget,out,&size);
    }
    if(writer>0){int status;assert(waitpid(writer,&status,0)==writer&&WIFEXITED(status)&&WEXITSTATUS(status)==0);}
    struct rmio_diagnostics d;rmio_diagnostics(context,&d);
    printf("{\"observe\":%d,\"available\":%d,\"invoke\":%d,\"size\":%zu,\"elapsed_ms\":%llu,\"starts\":%u,\"stops\":%u,\"reaped\":%u,\"unknown\":%u,\"successors\":%u}\n",observed,available,invoked,size,(unsigned long long)(rmio_now(context)-begin),d.starts,d.stops,d.reaped,d.unknown,d.successors);
    if(size)puts(out);rmio_destroy(context);return 0;
}
