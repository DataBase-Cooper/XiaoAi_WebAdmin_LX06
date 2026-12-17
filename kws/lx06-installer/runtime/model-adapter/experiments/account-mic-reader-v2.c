/* Experimental account-only framed reader. Preserves every complete producer
 * PCM packet and all producer identity/sequence/time. Old reader stays raw.
 * No preroll/gate support in this minimum candidate; reject those flags.
 */
#define _GNU_SOURCE
#include "account-mic-frame-v2.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/file.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/un.h>
#include <unistd.h>
#ifndef TAPDIR
#define TAPDIR "/tmp/lx06-mic"
#endif
static volatile sig_atomic_t stopped;
static void stop(int sig){(void)sig;stopped=1;}
static uint64_t now_ms(void){
 struct {long sec,nsec;} tick;
 if(syscall(SYS_clock_gettime,1,&tick)||tick.sec<0)return 0;
 return (uint64_t)tick.sec*1000+(uint64_t)tick.nsec/1000000;
}
static int write_all(int fd,const void*bytes,size_t n){
 const unsigned char*p=bytes;
 while(n&&!stopped){ssize_t done=write(fd,p,n);if(done<0&&errno==EINTR)continue;
  if(done<=0)return -1;
  p+=(size_t)done;n-=(size_t)done;}
 return stopped?-1:0;
}
int main(int argc,char**argv){
 if(argc==2&&!strcmp(argv[1],"--protocol")){puts("LXA2/2");return 0;}
 const char*name=NULL,*ready=NULL,*output=NULL;unsigned duration=0;
 for(int i=1;i<argc;i++){
  if(!strcmp(argv[i],"--name")&&i+1<argc)name=argv[++i];
  else if(!strcmp(argv[i],"--ready-file")&&i+1<argc)ready=argv[++i];
  else if(!strcmp(argv[i],"-o")&&i+1<argc)output=argv[++i];
  else if(!strcmp(argv[i],"--dur")&&i+1<argc){
   char*end=NULL;unsigned long n=strtoul(argv[++i],&end,10);
   if(!*argv[i]||*end||n>3600)return 2;
   duration=(unsigned)n;
  }else return 2;
 }
 if(!name||!*name||strlen(name)>32||strspn(name,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")!=strlen(name))return 2;
 (void)mkdir(TAPDIR,0755);
 char lock[108];int count=snprintf(lock,sizeof(lock),"%s/account.a2.lock",TAPDIR);
 if(count<0||(size_t)count>=sizeof(lock))return 2;
 int lockfd=open(lock,O_CREAT|O_RDWR|O_CLOEXEC|O_NOFOLLOW,0600);
 if(lockfd<0||flock(lockfd,LOCK_EX|LOCK_NB)){if(lockfd>=0)close(lockfd);return 1;}
 struct sockaddr_un address={.sun_family=AF_UNIX};
 count=snprintf(address.sun_path,sizeof(address.sun_path),"%s/account.a2",TAPDIR);
 if(count<0||(size_t)count>=sizeof(address.sun_path)){close(lockfd);return 2;}
 int probe=socket(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0);if(probe<0){close(lockfd);return 1;}
 int live=connect(probe,(void*)&address,sizeof(address))==0;
 int stale=errno==ENOENT||errno==ECONNREFUSED;close(probe);
 if(live||!stale){close(lockfd);return 1;}
 unlink(address.sun_path);
 int fd=socket(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0);
 if(fd<0||bind(fd,(void*)&address,sizeof(address))){if(fd>=0)close(fd);close(lockfd);return 1;}
 int buffer=32768;(void)setsockopt(fd,SOL_SOCKET,SO_RCVBUF,&buffer,sizeof(buffer));
 signal(SIGTERM,stop);signal(SIGINT,stop);signal(SIGPIPE,SIG_IGN);
 int out=output?open(output,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600):STDOUT_FILENO;
 unsigned accepted=0,rejected=0,deferred=0;uint64_t started=now_ms(),last=started;int rc=out<0?1:0;
 while(out>=0&&!stopped&&(!duration||now_ms()-started<(uint64_t)duration*1000)){
  struct pollfd p={fd,POLLIN,0};int status=poll(&p,1,100);
  if(status<0&&errno==EINTR)continue;
  if(status<0){rc=1;break;}
  if(!status){if(now_ms()-last>3000){rc=3;break;}continue;}
  unsigned char wire[LXAF_MAX_RECORD];ssize_t got=recv(fd,wire,sizeof(wire),MSG_TRUNC);
  struct lxaf_view view;
  if(got<0||got>(ssize_t)sizeof(wire)||lxaf_decode(wire,(size_t)got,&view)){rejected++;continue;}
  uint64_t now=now_ms();last=now;
  /* Preserve identity/sequence/time. Only explicitly label an already stale
   * live record deferred; consumer freshness checks are independently required. */
  if(view.stamp.origin==QEV_LIVE&&now>=view.stamp.available_mono_ms&&now-view.stamp.available_mono_ms>120){
   lxaf_put32(wire+20,QEV_DEFERRED);deferred++;
  }
  if(!accepted&&ready){int marker=open(ready,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);
   if(marker<0){rc=1;break;}close(marker);}
  if(write_all(out,wire,(size_t)got)){rc=stopped||errno==EPIPE?0:1;break;}
  accepted++;
 }
 if(output&&out>=0)close(out);
 close(fd);unlink(address.sun_path);close(lockfd);if(ready)unlink(ready);
 fprintf(stderr,"account-mic-v2: packets=%u rejected=%u deferred=%u\n",accepted,rejected,deferred);return rc;
}
