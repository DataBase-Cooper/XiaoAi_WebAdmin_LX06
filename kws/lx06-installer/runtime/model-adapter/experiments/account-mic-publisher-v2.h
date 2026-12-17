/* Included only by generated experimental tap. One account session owns the
 * new account.a2 address, independently of every original .sock subscriber.
 * Initialization reads birth tick and creates the nonblocking fd once. The
 * callback adds no allocation, directory scan, file read, lock or blocking I/O.
 */
#ifndef LX06_ACCOUNT_MIC_PUBLISHER_V2_H
#define LX06_ACCOUNT_MIC_PUBLISHER_V2_H
#include "account-mic-frame-v2.h"
#include <fcntl.h>
#include <sys/syscall.h>

static int lxaf_sender=-1;
static struct sockaddr_un lxaf_destination;
static uint64_t lxaf_birth,lxaf_sequence,lxaf_backoff;
static uint32_t lxaf_pid;
static void __attribute__((constructor)) lxaf_publisher_init(void){
 char statbuf[1024];
 int fd=open("/proc/self/stat",O_RDONLY|O_CLOEXEC);
 if(fd<0)return;
 ssize_t n=read(fd,statbuf,sizeof(statbuf)-1);close(fd);
 if(n<=0)return;
 statbuf[n]=0;char*p=strrchr(statbuf,')');if(!p||p[1]!=' ')return;p+=2;
 for(unsigned field=3;field<22;field++){
  p=strchr(p,' ');if(!p)return;while(*p==' ')p++;
 }
 uint64_t birth=0;unsigned digits=0;char*end=p;
 while(*end>='0'&&*end<='9'){
  unsigned digit=(unsigned)(*end-'0');
  if(++digits>20||birth>(UINT64_MAX-digit)/10U)return;
  birth=birth*10U+digit;end++;
 }
 if(!birth||!digits||(*end!=' '&&*end!='\n'&&*end))return;
 lxaf_birth=birth;lxaf_pid=(uint32_t)getpid();
 memset(&lxaf_destination,0,sizeof(lxaf_destination));lxaf_destination.sun_family=AF_UNIX;
 int used=snprintf(lxaf_destination.sun_path,sizeof(lxaf_destination.sun_path),"%s/account.a2",TAPDIR);
 if(used<0||(size_t)used>=sizeof(lxaf_destination.sun_path))return;
 lxaf_sender=socket(AF_UNIX,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);
}
static void lxaf_publish(const void*pcm,size_t bytes){
 if(lxaf_sender<0||bytes!=320)return;
 struct {long sec,nsec;} tick;
 if(syscall(SYS_clock_gettime,1,&tick)||tick.sec<0||tick.nsec<0||tick.nsec>=1000000000L)return;
 uint64_t now=(uint64_t)tick.sec*1000+(uint64_t)tick.nsec/1000000;
 struct qev_stamp stamp={lxaf_birth,++lxaf_sequence,now,lxaf_pid,16000,160,QEV_LIVE};
 if(now<lxaf_backoff)return;
 unsigned char wire[LXAF_HEADER+320];
 size_t n=lxaf_encode(wire,sizeof(wire),&stamp,pcm,bytes);if(!n)return;
 if(sendto(lxaf_sender,wire,n,MSG_DONTWAIT|MSG_NOSIGNAL,(void*)&lxaf_destination,sizeof(lxaf_destination))<0&&
    (errno==ENOENT||errno==ECONNREFUSED))lxaf_backoff=now+100;
}
#endif
