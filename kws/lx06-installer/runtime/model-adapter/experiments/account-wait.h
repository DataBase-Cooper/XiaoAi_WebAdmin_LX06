/* Provider-neutral early CLI only. No audio/account/session-owner mutation.
 * Waits create no children or threads and never signal an observed process. */
#ifndef LX06_ACCOUNT_WAIT_H
#define LX06_ACCOUNT_WAIT_H
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/inotify.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef __arm__
typedef struct stat64 aw_stat;
extern int __fxstat64(int,int,struct stat64*);
#define AW_FSTAT(fd,st) __fxstat64(3,(fd),(st))
#else
typedef struct stat aw_stat;
#define AW_FSTAT(fd,st) fstat((fd),(st))
#endif
struct aw_identity {unsigned pid,parent;uint64_t birth;int zombie;};
static volatile sig_atomic_t aw_stopped;
static void aw_stop(int signal_number){(void)signal_number;aw_stopped=1;}
static int aw_number(const char*text,uint64_t*out){
 if(!text||!*text||strlen(text)>20)return -1;
 uint64_t n=0;for(const char*p=text;*p;p++){
  if(*p<'0'||*p>'9'||n>(UINT64_MAX-(unsigned)(*p-'0'))/10U)return -1;
  n=n*10U+(unsigned)(*p-'0');
 }*out=n;return 0;
}
static int aw_identity_read(unsigned pid,struct aw_identity*out){
 char path[64],bytes[2048];snprintf(path,sizeof(path),"/proc/%u/stat",pid);
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return errno==ENOENT||errno==ESRCH?0:-1;
 ssize_t n;do{n=read(fd,bytes,sizeof(bytes)-1);}while(n<0&&errno==EINTR&&!aw_stopped);
 close(fd);if(n<=0||(size_t)n>=sizeof(bytes)-1)return -1;
 bytes[n]=0;char*p=strrchr(bytes,')');if(!p||p[1]!=' ')return -1;p+=2;
 memset(out,0,sizeof(*out));out->pid=pid;out->zombie=*p=='Z'||*p=='X';
 for(unsigned field=3;field<=22;field++){
  char*end=strchr(p,' ');if(field!=22&&!end)return -1;
  if(field==4||field==22){char saved=end?*end:0;if(end)*end=0;
   uint64_t v;int bad=aw_number(p,&v);if(end)*end=saved;
   if(bad||(field==4&&v>UINT32_MAX))return -1;
   if(field==4)out->parent=(unsigned)v;else out->birth=v;
  }if(end)p=end+1;
 }return out->birth?1:-1;
}
/* 1 still the exact child, 0 exited/reused/reparented/zombie, -1 I/O error. */
static int aw_child_live(const struct aw_identity*expected,unsigned parent){
 struct aw_identity current;int status=aw_identity_read(expected->pid,&current);
 if(status<=0)return status;
 return !current.zombie&&current.parent==parent&&current.birth==expected->birth;
}
static int aw_child_arg(const char*pid,const char*birth,struct aw_identity*out){
 uint64_t p,b;if(aw_number(pid,&p)||p<2||p>INT_MAX||aw_number(birth,&b)||!b)return -1;
 memset(out,0,sizeof(*out));out->pid=(unsigned)p;out->birth=b;return 0;
}
static int aw_event_present(const char*path){
 int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);
 if(fd<0)return errno==ENOENT?0:-1;
 aw_stat st;int rc=AW_FSTAT(fd,&st);int error=errno;close(fd);errno=error;
 if(rc||!S_ISREG(st.st_mode)||st.st_size<0||st.st_size>4096)return -1;
 return st.st_size>0;
}
static int aw_cli(int argc,char**argv){
 if(argc==2&&!strcmp(argv[1],"--wait-protocol")){puts("LX06WAIT/1");return 0;}
 int event=argc>1&&!strcmp(argv[1],"--wait-event");
 int children=argc>1&&!strcmp(argv[1],"--wait-children");
 if((event&&argc!=3&&argc!=5)||(children&&argc!=6)||(!event&&!children))return 64;
 struct aw_identity watched[2];unsigned count=0;
 if(children){
  if(aw_child_arg(argv[2],argv[3],watched)||aw_child_arg(argv[4],argv[5],watched+1))return 64;
  count=2;
 }else if(argc==5){if(aw_child_arg(argv[3],argv[4],watched))return 64;count=1;}
 unsigned parent=(unsigned)getppid();if(parent<2)return 70;
 struct sigaction action={0};action.sa_handler=aw_stop;sigemptyset(&action.sa_mask);
 if(sigaction(SIGTERM,&action,NULL)||sigaction(SIGINT,&action,NULL)||
    prctl(PR_SET_PDEATHSIG,SIGTERM)||getppid()!=(pid_t)parent)return 70;
 int notify=-1,watch=-1;char directory[PATH_MAX];
 if(event){
  const char*path=argv[2],*slash=strrchr(path,'/');
  if(path[0]!='/'||!slash||!slash[1]||strlen(path)>=sizeof(directory))return 64;
  size_t length=(size_t)(slash-path);if(!length)length=1;
  memcpy(directory,path,length);directory[length]=0;
  notify=inotify_init1(IN_NONBLOCK|IN_CLOEXEC);
  if(notify>=0){watch=inotify_add_watch(notify,directory,IN_CLOSE_WRITE|IN_MOVED_TO|IN_CREATE|IN_ATTRIB|IN_DELETE_SELF|IN_MOVE_SELF);
   if(watch<0){close(notify);notify=-1;}}
 }
 int result=70;
 while(!aw_stopped){
  /* Watch first, then check: covers an existing event and a create/rename
   * racing with setup. Shell alone still reads the word and validates stamp. */
  if(event){int ready=aw_event_present(argv[2]);if(ready<0)break;if(ready){result=0;break;}}
  int live=1;for(unsigned i=0;i<count;i++){
   int state=aw_child_live(watched+i,parent);if(state<0){live=-1;break;}if(!state){live=0;break;}
  }
  if(live<0)break;
  if(!live){result=event?10:0;break;}
  struct pollfd fd={notify,POLLIN,0};
  int timeout=event&&notify>=0&&!count?-1:children?200:100;
  int ready=poll(notify>=0?&fd:NULL,notify>=0?1U:0U,timeout);
  if(ready<0){if(errno==EINTR)continue;break;}
  if(ready&&fd.revents&(POLLERR|POLLHUP|POLLNVAL))break;
  if(ready&&fd.revents&POLLIN){
   unsigned char bytes[4096];ssize_t n=read(notify,bytes,sizeof(bytes));
   if(n<0&&errno!=EINTR&&errno!=EAGAIN)break;
   if(n==0)break;
   /* Names are unnecessary, but a removed/moved watch must switch to the
    * same-process fallback so recreating its directory cannot strand us. */
   if(n>0){size_t offset=0;int invalid=0,lost=0;
    while(offset<(size_t)n){
     struct inotify_event item;
     if((size_t)n-offset<sizeof(item)){invalid=1;break;}
     memcpy(&item,bytes+offset,sizeof(item));
     if(item.len>(size_t)n-offset-sizeof(item)){invalid=1;break;}
     if(item.mask&(IN_DELETE_SELF|IN_MOVE_SELF|IN_IGNORED|IN_UNMOUNT))lost=1;
     offset+=sizeof(item)+item.len;
    }
    if(invalid)break;
    if(lost){close(notify);notify=-1;}
   }
  }
 }
 if(notify>=0)close(notify);
 return aw_stopped?130:result;
}
#endif
