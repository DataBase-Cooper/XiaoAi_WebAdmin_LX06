/* LXA2 microphone publisher for builds with LX06_ACCOUNT_MIC_LXA2.
 *
 * Constructor-created descriptors and process identity may be invalid after
 * official startup. Prepare only at the first actual successful DNN output,
 * refresh after fork and retry failures at most once per 100 monotonic ms.
 * Steady state: raw getpid + monotonic clock + one fstat + nonblocking sendto.
 * First/recovery frame additionally does ONE <=1023-byte proc read and/or ONE
 * socket creation. This is bounded callback I/O, not a realtime guarantee.
 *
 * The cached numeric sender is NEVER closed here. A changed dev/inode, EBADF
 * or ENOTSOCK forgets it without touching an unrelated reused descriptor. This
 * covers close/reuse BETWEEN callbacks. Arbitrary concurrent external close/
 * reuse between fstat and sendto remains a kernel-FD TOCTOU boundary; no code
 * using a shared numeric descriptor can promise otherwise without cooperation.
 * Initial fingerprint failure retains one unverified fd and retries fstat;
 * it never creates an unbounded series of sockets or closes an unknown fd.
 * A reused socket before the initial fingerprint is the same TOCTOU boundary.
 * All state is fixed-size; contended/reentrant callbacks drop one frame.
 */
#ifndef LX06_ACCOUNT_MIC_PUBLISHER_LIFECYCLE_H
#define LX06_ACCOUNT_MIC_PUBLISHER_LIFECYCLE_H
#include "account-mic-frame-v2.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/un.h>
#include <unistd.h>

/* Match the stock ARM/glibc2.25 stat64 ABI; contemporary direct fstat imports
 * may require GLIBC_2.33/2.34. The candidate builder explicitly uses time32. */
#if defined(__arm__) && __SIZEOF_POINTER__ == 4
#if defined(__USE_TIME_BITS64)
#error Build the stock ARM candidate with -D_TIME_BITS=32 -D_FILE_OFFSET_BITS=32
#endif
#define LXAF_STAT struct stat64
extern int __fxstat64(int,int,struct stat64 *);
#define LXAF_FSTAT(fd,st) __fxstat64(3,(fd),(st))
#else
#define LXAF_STAT struct stat
#define LXAF_FSTAT(fd,st) fstat((fd),(st))
#endif

static int lxaf_sender=-1;
static struct sockaddr_un lxaf_destination;
static uint64_t lxaf_birth,lxaf_sequence,lxaf_backoff;
static uint32_t lxaf_pid,lxaf_gate;
static uint64_t lxaf_device,lxaf_inode;
static unsigned lxaf_fingerprinted;

static uint64_t lxaf_clock(void){
 struct {long sec,nsec;} tick;
 if(syscall(SYS_clock_gettime,1,&tick)||tick.sec<0||tick.nsec<0||tick.nsec>=1000000000L)return 0;
 return (uint64_t)tick.sec*1000+(uint64_t)tick.nsec/1000000;
}
static int lxaf_identity(uint32_t pid){
 char statbuf[1024];
 int fd=open("/proc/self/stat",O_RDONLY|O_CLOEXEC);
 if(fd<0)return -1;
 ssize_t n=read(fd,statbuf,sizeof(statbuf)-1);int saved=errno;close(fd);errno=saved;
 if(n<=0)return -1;
 statbuf[n]=0;
 uint64_t number=0;char *p=statbuf;unsigned digits=0;
 while(*p>='0'&&*p<='9'){
  unsigned digit=(unsigned)(*p-'0');
  if(++digits>10||number>(UINT32_MAX-digit)/10U)return -1;
  number=number*10U+digit;p++;
 }
 if(!digits||number!=pid||*p!=' '||p[1]!='(')return -1;
 p=strrchr(p,')');if(!p||p[1]!=' ')return -1;p+=2;
 for(unsigned field=3;field<22;field++){
  p=strchr(p,' ');if(!p)return -1;while(*p==' ')p++;
 }
 uint64_t birth=0;digits=0;char *end=p;
 while(*end>='0'&&*end<='9'){
  unsigned digit=(unsigned)(*end-'0');
  if(++digits>20||birth>(UINT64_MAX-digit)/10U)return -1;
  birth=birth*10U+digit;end++;
 }
 if(!birth||!digits||(*end!=' '&&*end!='\n'&&*end))return -1;
 lxaf_birth=birth;return 0;
}
/* Return 1 only while the cached open-file identity still matches. Never close
 * a numeric descriptor that another owner may now have reused. */
static int lxaf_sender_valid(void){
 if(lxaf_sender<0)return 0;
 LXAF_STAT st;
 if(LXAF_FSTAT(lxaf_sender,&st)){
  if(errno==EBADF){lxaf_sender=-1;lxaf_fingerprinted=0;}
  return 0;
 }
 if(!S_ISSOCK(st.st_mode)||(lxaf_fingerprinted&&
    (st.st_dev!=lxaf_device||st.st_ino!=lxaf_inode))){
  lxaf_sender=-1;lxaf_fingerprinted=0;return 0;
 }
 if(!lxaf_fingerprinted){
  lxaf_device=st.st_dev;lxaf_inode=st.st_ino;lxaf_fingerprinted=1;
 }
 return 1;
}
static void lxaf_publish(const void *pcm,size_t bytes){
 int saved_errno=errno;
 if(!pcm||bytes!=320)return;
 long actual=syscall(SYS_getpid);
 if(actual<=0||(uint64_t)actual>UINT32_MAX){errno=saved_errno;return;}
 uint32_t pid=(uint32_t)actual,previous=__sync_val_compare_and_swap(&lxaf_gate,0,pid);
 if(previous){
  /* An inherited busy gate belongs to a different process and has no live
   * owner in this child's address space. No spin/wait on the audio worker. */
  if(previous==pid||!__sync_bool_compare_and_swap(&lxaf_gate,previous,pid))goto done;
 }
 uint64_t now=lxaf_clock();if(!now)goto release;
 if(lxaf_pid!=pid){
  lxaf_pid=pid;lxaf_birth=lxaf_sequence=lxaf_backoff=0;
 }
 if(now<lxaf_backoff)goto release;
 if(!lxaf_birth&&lxaf_identity(pid)){lxaf_backoff=now+100;goto release;}
 if(!lxaf_destination.sun_family){
  memset(&lxaf_destination,0,sizeof(lxaf_destination));lxaf_destination.sun_family=AF_UNIX;
  int used=snprintf(lxaf_destination.sun_path,sizeof(lxaf_destination.sun_path),"%s/account.a2",TAPDIR);
  if(used<0||(size_t)used>=sizeof(lxaf_destination.sun_path)){
   lxaf_destination.sun_family=0;lxaf_backoff=now+100;goto release;
  }
 }
 if(!lxaf_sender_valid()){
  /* Non-EBADF fstat failure retains one unverified fd, with no new socket. */
  if(lxaf_sender>=0){lxaf_backoff=now+100;goto release;}
  lxaf_sender=socket(AF_UNIX,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);
  lxaf_fingerprinted=0;
  if(lxaf_sender<0||!lxaf_sender_valid()){lxaf_backoff=now+100;goto release;}
 }
 unsigned char wire[LXAF_HEADER+320];
 struct qev_stamp stamp={lxaf_birth,++lxaf_sequence,now,pid,16000,160,QEV_LIVE};
 size_t n=lxaf_encode(wire,sizeof(wire),&stamp,pcm,bytes);
 if(n&&sendto(lxaf_sender,wire,n,MSG_DONTWAIT|MSG_NOSIGNAL,
              (void*)&lxaf_destination,sizeof(lxaf_destination))<0){
  int error=errno;
  if(error==EBADF||error==ENOTSOCK){lxaf_sender=-1;lxaf_fingerprinted=0;}
  /* Queue-full is a per-frame drop, without delaying healthy consumers. */
  if(error!=EAGAIN&&error!=EWOULDBLOCK)lxaf_backoff=now+100;
 }
release:
 __sync_lock_release(&lxaf_gate);
done:
 errno=saved_errno;
}
#endif
