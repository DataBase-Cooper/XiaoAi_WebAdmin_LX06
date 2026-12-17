/* Real AF_UNIX/fork lifecycle with the original ARM/glibc2.25 runtime under
 * QEMU. Synthetic PCM only; this is not actual audio or device acceptance. */
#define _GNU_SOURCE
#include "account-mic-publisher-lifecycle.h"
#include <poll.h>
#include <stdlib.h>
#include <sys/wait.h>
/* QEMU synthesizes /proc/self/stat with birth=0. Use the real kernel record of
 * that SAME running process only in this fixture; product source is unchanged. */
int __real_open(const char *,int,...);
int __wrap_open(const char *path,int flags,...){
 if(!strcmp(path,"/proc/self/stat")){
  char actual[64];snprintf(actual,sizeof(actual),"/kernelproc/%ld/stat",syscall(SYS_getpid));
  return __real_open(actual,flags);
 }
 return __real_open(path,flags);
}
static unsigned checks;static unsigned char pcm[320];
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"ARM fixture failed line %u\n",(unsigned)__LINE__);exit(2);}}while(0)
static int receiver(void){
 int fd=socket(AF_UNIX,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);CHECK(fd>=0);
 struct sockaddr_un a={.sun_family=AF_UNIX};strcpy(a.sun_path,TAPDIR "/account.a2");
 CHECK(!bind(fd,(void*)&a,sizeof(a)));return fd;
}
static int received(int rx,uint32_t pid,int first){
 struct pollfd p={rx,POLLIN,0};if(poll(&p,1,100)!=1){
  fprintf(stderr,"synthetic ARM state sender=%d pid=%u cached=%u birth=%llu clock=%llu backoff=%llu\n",
   lxaf_sender,pid,lxaf_pid,(unsigned long long)lxaf_birth,(unsigned long long)lxaf_clock(),(unsigned long long)lxaf_backoff);
  char b[1024];int f=open("/proc/self/stat",O_RDONLY);int e=errno;ssize_t z=f<0?-1:read(f,b,1023);if(f>=0)close(f);
  unsigned lead=0;for(ssize_t i=0;i<z&&b[i]>='0'&&b[i]<='9';i++)lead=lead*10+(unsigned)(b[i]-'0');
  fprintf(stderr,"synthetic ARM proc fd=%d open_errno=%d bytes=%d leading_pid=%u\n",f,e,(int)z,lead);
  return 0;
 }
 unsigned char wire[1024];ssize_t n=recv(rx,wire,sizeof(wire),0);struct lxaf_view v;
 int decoded=n==376&&!lxaf_decode(wire,(size_t)n,&v);
 if(!decoded||v.stamp.producer_pid!=pid)fprintf(stderr,"synthetic ARM decode size=%d decoded=%d actual_pid=%u expected_pid=%u\n",(int)n,decoded,decoded?v.stamp.producer_pid:0,pid);
 return decoded&&v.stamp.producer_pid==pid&&
  v.stamp.producer_birth_ticks&&(!first||v.stamp.sequence==1)&&
  !memcmp(v.pcm,pcm,320);
}
static void publish(void){errno=EDOM;lxaf_publish(pcm,sizeof(pcm));CHECK(errno==EDOM);}
int main(int argc,char **argv){
 CHECK(argc==2);CHECK(!mkdir(TAPDIR,0700));int rx=receiver();const char *which=argv[1];
 uint32_t pid=(uint32_t)getpid();for(unsigned i=0;i<320;i++)pcm[i]=(unsigned char)(i*13U+7U);
 if(!strcmp(which,"fork-before-first")||!strcmp(which,"fork-after-first")||!strcmp(which,"fork-inherited-busy")){
  if(!strcmp(which,"fork-after-first")){publish();CHECK(received(rx,pid,1));}
  if(!strcmp(which,"fork-inherited-busy"))lxaf_gate=pid;
  pid_t child=fork();CHECK(child>=0);
  if(!child){publish();_exit(received(rx,(uint32_t)getpid(),1)?0:1);}
  int status;CHECK(waitpid(child,&status,0)==child);CHECK(WIFEXITED(status)&&!WEXITSTATUS(status));
  lxaf_gate=0;
 }else{
  publish();CHECK(received(rx,pid,1));
  if(!strcmp(which,"baseline")){}
  else if(!strcmp(which,"close-between-callbacks")){
   CHECK(!close(lxaf_sender));publish();CHECK(received(rx,pid,0));
  }else if(!strcmp(which,"reuse-regular")||!strcmp(which,"reuse-socket")){
   int old=lxaf_sender;CHECK(!close(old));
   int fd=!strcmp(which,"reuse-socket")?socket(AF_INET,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0):open("/dev/null",O_RDONLY);
   CHECK(fd>=0);if(fd!=old){CHECK(dup2(fd,old)==old);CHECK(!close(fd));}
   LXAF_STAT a,b;CHECK(!LXAF_FSTAT(old,&a));publish();CHECK(received(rx,pid,0));
   CHECK(!LXAF_FSTAT(old,&b)&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino);
  }else if(!strcmp(which,"destination-disappear-reappear")){
   CHECK(!close(rx));CHECK(!unlink(TAPDIR "/account.a2"));publish();rx=receiver();
   CHECK(!usleep(120000));publish();CHECK(received(rx,pid,0));
  }else CHECK(0);
 }
 CHECK(!close(rx));CHECK(!unlink(TAPDIR "/account.a2"));CHECK(!rmdir(TAPDIR));
 printf("{\"passed\":true,\"assertions\":%u}\n",checks);return 0;
}
