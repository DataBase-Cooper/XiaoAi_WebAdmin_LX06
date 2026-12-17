/* Real local AF_UNIX/fork/FD fixtures. No SDK, device, accounts or cloud. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
static unsigned opens,reads,sockets,stats,closes,fail_fstat;
static int protected_fd=-1;static unsigned protected_closes;
int __real_open(const char *,int,...);
ssize_t __real_read(int,void *,size_t);
int __real_socket(int,int,int),__real_fstat(int,struct stat *),__real_close(int);
int __wrap_open(const char *p,int flags,...){
 if(!strcmp(p,"/proc/self/stat")){
  opens++;if(getenv("LXAF_FAIL_OPEN")&&opens==1){errno=EACCES;return -1;}
 }
 return __real_open(p,flags);
}
ssize_t __wrap_read(int fd,void *p,size_t n){reads++;return __real_read(fd,p,n);}
int __wrap_socket(int d,int t,int p){
 sockets++;if(getenv("LXAF_FAIL_SOCKET")&&sockets==1){errno=EMFILE;return -1;}
 return __real_socket(d,t,p);
}
int __wrap_fstat(int fd,struct stat *st){
 stats++;if(fail_fstat){fail_fstat--;errno=EINTR;return -1;}return __real_fstat(fd,st);
}
int __wrap_close(int fd){closes++;if(fd==protected_fd)protected_closes++;return __real_close(fd);}
#ifdef CANDIDATE
#include "account-mic-publisher-lifecycle.h"
#else
#include "account-mic-publisher-v2.h"
#endif
static unsigned checks;static unsigned char pcm[320];
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"fixture setup failure line %u\n",(unsigned)__LINE__);exit(2);}}while(0)
static uint64_t ms(void){struct timespec t;CHECK(!clock_gettime(CLOCK_MONOTONIC,&t));return(uint64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static int receiver(void){
 int fd=__real_socket(AF_UNIX,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);CHECK(fd>=0);
 struct sockaddr_un a={.sun_family=AF_UNIX};CHECK(sizeof(TAPDIR "/account.a2")<=sizeof(a.sun_path));
 strcpy(a.sun_path,TAPDIR "/account.a2");CHECK(!bind(fd,(void*)&a,sizeof(a)));return fd;
}
static int received(int fd,uint32_t pid,int first){
 unsigned char wire[1024];struct pollfd p={fd,POLLIN,0};int rc=poll(&p,1,20);
 if(rc!=1)return 0;
 ssize_t n=recv(fd,wire,sizeof(wire),0);struct lxaf_view v;
 return n==376&&!lxaf_decode(wire,(size_t)n,&v)&&v.stamp.producer_pid==pid&&
  v.stamp.producer_birth_ticks>0&&v.stamp.available_mono_ms>0&&
  (!first||v.stamp.sequence==1)&&v.bytes==sizeof(pcm)&&!memcmp(v.pcm,pcm,sizeof(pcm));
}
static void publish(void){errno=EDOM;lxaf_publish(pcm,sizeof(pcm));}
static void retry_delay(void){CHECK(!usleep(120000));}
static int replace_sender(int socket_kind){
 int old=lxaf_sender;CHECK(old>=0);CHECK(!__real_close(old));
 int fd=socket_kind?__real_socket(AF_INET,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0):
  __real_open("/dev/null",O_RDONLY|O_CLOEXEC);
 CHECK(fd>=0);if(fd!=old){CHECK(dup2(fd,old)==old);CHECK(!__real_close(fd));}
 protected_fd=old;return old;
}
int main(int argc,char **argv){
 CHECK(argc==2);const char *which=argv[1];CHECK(!mkdir(TAPDIR,0700));
 for(unsigned i=0;i<sizeof(pcm);i++)pcm[i]=(unsigned char)(i*13U+7U);
 int rx=receiver(),ok=0;uint32_t pid=(uint32_t)getpid();uint64_t duration=0;
 if(!strcmp(which,"baseline")){publish();ok=received(rx,pid,1);}
 else if(!strcmp(which,"invalid-length")){
  lxaf_publish(pcm,319);lxaf_publish(NULL,320);ok=!received(rx,pid,0);
 }
 else if(!strcmp(which,"fork-before-first")||!strcmp(which,"fork-after-first")||
         !strcmp(which,"fork-inherited-busy")){
  if(!strcmp(which,"fork-after-first")){publish();CHECK(received(rx,pid,1));}
#ifdef CANDIDATE
  if(!strcmp(which,"fork-inherited-busy"))lxaf_gate=pid;
#endif
  pid_t child=fork();CHECK(child>=0);
  if(!child){publish();_exit(received(rx,(uint32_t)getpid(),1)?0:1);}
  int status;CHECK(waitpid(child,&status,0)==child);ok=WIFEXITED(status)&&WEXITSTATUS(status)==0;
#ifdef CANDIDATE
  lxaf_gate=0;
#endif
 }
 else if(!strcmp(which,"close-between-callbacks")||!strcmp(which,"reuse-regular")||!strcmp(which,"reuse-socket")){
  publish();CHECK(received(rx,pid,1));
  struct stat before,after;int held=-1;
  if(!strcmp(which,"close-between-callbacks")){CHECK(!__real_close(lxaf_sender));}
  else{held=replace_sender(!strcmp(which,"reuse-socket"));CHECK(!__real_fstat(held,&before));}
  publish();ok=received(rx,pid,0);
  if(held>=0){ok=ok&&!__real_fstat(held,&after)&&before.st_dev==after.st_dev&&before.st_ino==after.st_ino&&!protected_closes;}
 }
 else if(!strcmp(which,"initial-socket-failure")||!strcmp(which,"initial-open-failure")){
  publish();CHECK(!received(rx,pid,0));retry_delay();publish();ok=received(rx,pid,0);
 }
 else if(!strcmp(which,"fstat-transient")){
  publish();CHECK(received(rx,pid,1));unsigned before=sockets;fail_fstat=1;
  publish();
#ifdef CANDIDATE
  CHECK(!received(rx,pid,0));retry_delay();publish();
#endif
  ok=received(rx,pid,0)&&sockets==before;
 }
 else if(!strcmp(which,"initial-fstat-transient")){
  unsigned before=sockets;fail_fstat=1;publish();
#ifdef CANDIDATE
  CHECK(!received(rx,pid,0));retry_delay();publish();
  ok=received(rx,pid,1)&&sockets==before+1;
#else
  (void)before;
  ok=received(rx,pid,1);
#endif
 }
 else if(!strcmp(which,"destination-disappear-reappear")){
  publish();CHECK(received(rx,pid,1));CHECK(!__real_close(rx));CHECK(!unlink(TAPDIR "/account.a2"));
  publish();rx=receiver();retry_delay();publish();ok=received(rx,pid,0);
 }
 else if(!strcmp(which,"destination-absent-backoff")){
  CHECK(!__real_close(rx));CHECK(!unlink(TAPDIR "/account.a2"));publish();rx=receiver();
  publish();CHECK(!received(rx,pid,0));retry_delay();publish();ok=received(rx,pid,0);
 }
 else if(!strcmp(which,"steady-state-bounded")){
  publish();CHECK(received(rx,pid,1));unsigned o=opens,r=reads,s=sockets,f=stats;
  uint64_t start=ms();for(unsigned i=0;i<100;i++){publish();CHECK(received(rx,pid,0));}duration=ms()-start;
  ok=opens==o&&reads==r&&sockets==s&&duration<1000;
#ifdef CANDIDATE
  ok=ok&&stats==f+100&&errno==EDOM;
#else
  (void)f;
#endif
 }
 else if(!strcmp(which,"backpressure-independent")){
  int pair[2];CHECK(!socketpair(AF_UNIX,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0,pair));
  uint64_t start=ms();
  for(unsigned i=0;i<1000;i++){
   publish();CHECK(send(pair[0],pcm,sizeof(pcm),MSG_DONTWAIT)==320);
   unsigned char out[320];CHECK(recv(pair[1],out,sizeof(out),0)==320&&!memcmp(out,pcm,320));
  }
  duration=ms()-start;ok=duration<1000;__real_close(pair[0]);__real_close(pair[1]);
 }
 else CHECK(0);
 __real_close(rx);unlink(TAPDIR "/account.a2");CHECK(!rmdir(TAPDIR));
 printf("{\"scenario\":\"%s\",\"satisfied\":%s,\"assertions\":%u,\"duration_ms\":%llu,\"open_calls\":%u,\"read_calls\":%u,\"socket_calls\":%u,\"fstat_calls\":%u,\"protected_sender_closes\":%u}\n",
  which,ok?"true":"false",checks,(unsigned long long)duration,opens,reads,sockets,stats,protected_closes);
 return 0;
}
