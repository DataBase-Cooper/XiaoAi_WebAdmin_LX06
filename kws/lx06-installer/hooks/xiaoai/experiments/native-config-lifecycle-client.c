/* Independent root-only one-shot S pipe client. Snapshot is credential-bearing:
 * stdout MUST go directly to the isolated worker, never disk/terminal/export.
 * No Engine, auth, shell, network service or credential-file read here.
 */
#define _GNU_SOURCE 1
#include "native-config-lifecycle-wire.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/un.h>
#include <unistd.h>
#ifndef LX06_LIFECYCLE_DIRECTORY
#define LX06_LIFECYCLE_DIRECTORY "/tmp/run/lx06-native-audio"
#endif
#ifndef LX06_LIFECYCLE_MICO_EXE
#define LX06_LIFECYCLE_MICO_EXE "/usr/bin/mico_aivs_lab"
#endif
#define SNAPSHOT_MAX (96U*1024U)
#ifdef __arm__
typedef struct stat64 Meta;
extern int __lxstat64(int,const char*,struct stat64*);
extern int __fxstat64(int,int,struct stat64*);
#define LMETA(path,out) __lxstat64(3,path,out)
#define FMETA(fd,out) __fxstat64(3,fd,out)
#else
typedef struct stat Meta;
#define LMETA(path,out) lstat(path,out)
#define FMETA(fd,out) fstat(fd,out)
#endif
static int fail(const char*fixed,int status){fprintf(stderr,"lifecycle-client: %s\n",fixed);return status;}
static int decimal(const char*p,uint64_t*out,const char**tail){
 uint64_t value=0;unsigned used=0;if(!p)return -1;
 while(*p>='0'&&*p<='9'){
  unsigned digit=(unsigned)(*p-'0');if(++used>20||value>(UINT64_MAX-digit)/10U)return -1;
  value=value*10U+digit;p++;
 }
 if(!used)return -1;
 if(tail)*tail=p;else if(*p)return -1;
 *out=value;return 0;
}
static int birth_matches(uint32_t pid,uint64_t expected){
 char path[80],wire[4096];snprintf(path,sizeof(path),"/proc/%u/stat",pid);
 int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(fd<0)return 0;
 ssize_t n=read(fd,wire,sizeof(wire)-1);close(fd);if(n<=0)return 0;wire[n]=0;
 const char*end=NULL;uint64_t actual_pid=0;
 if(decimal(wire,&actual_pid,&end)||actual_pid!=pid||*end!=' ')return 0;
 char*p=strrchr(wire,')');if(!p||p[1]!=' '||p[2]=='Z')return 0;p+=2;
 for(unsigned field=3;field<22;field++){p=strchr(p,' ');if(!p)return 0;while(*p==' ')p++;}
 uint64_t ticks=0;return !decimal(p,&ticks,&end)&&ticks==expected&&(*end==' '||*end=='\n'||!*end);
}
static int executable_matches(uint32_t pid){
 int trusted=open(LX06_LIFECYCLE_MICO_EXE,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(trusted<0)return 0;
 Meta expected,actual;
 if(FMETA(trusted,&expected)||!S_ISREG(expected.st_mode)||expected.st_uid||
    expected.st_nlink!=1||(expected.st_mode&022)){close(trusted);return 0;}
 char path[80],target[4096];snprintf(path,sizeof(path),"/proc/%u/exe",pid);
 ssize_t n=readlink(path,target,sizeof(target)-1);
 if(n<=0||(size_t)n>=sizeof(target)-1){close(trusted);return 0;}target[n]=0;
 if(strcmp(target,LX06_LIFECYCLE_MICO_EXE)){close(trusted);return 0;}
 int current=open(path,O_RDONLY|O_CLOEXEC);if(current<0){close(trusted);return 0;}
 int good=!FMETA(current,&actual)&&actual.st_dev==expected.st_dev&&actual.st_ino==expected.st_ino&&actual.st_size==expected.st_size;
 close(current);close(trusted);return good;
}
static void wipe(void*buffer,size_t n){volatile unsigned char*p=buffer;while(n--)*p++=0;}
int main(int argc,char**argv){
 uint64_t expected_pid=0,expected_birth=0;const char*directory=LX06_LIFECYCLE_DIRECTORY;unsigned seen=0;
 for(int i=1;i<argc;i+=2){
  if(i+1>=argc)return fail("invalid arguments",2);
  if(!strcmp(argv[i],"--expect-pid")&&!(seen&1)){if(decimal(argv[i+1],&expected_pid,NULL))return fail("invalid pid",2);seen|=1;}
  else if(!strcmp(argv[i],"--expect-birth")&&!(seen&2)){if(decimal(argv[i+1],&expected_birth,NULL))return fail("invalid birth",2);seen|=2;}
  else if(!strcmp(argv[i],"--export-dir")&&!(seen&4)){directory=argv[i+1];seen|=4;}
  else return fail("invalid arguments",2);
 }
 if((seen&3)!=3||expected_pid<=1||expected_pid>INT_MAX||!expected_birth||!directory||directory[0]!='/')return fail("invalid identity",2);
 if(geteuid()!=0)return fail("root required",3);
 struct rlimit core={0,0};if(setrlimit(RLIMIT_CORE,&core))return fail("core guard failed",3);
 signal(SIGPIPE,SIG_IGN);alarm(8);
 Meta parent,before,after;
 if(LMETA(directory,&parent)||!S_ISDIR(parent.st_mode)||parent.st_uid||(parent.st_mode&0777)!=0700)return fail("unsafe directory",3);
 int dirfd=open(directory,O_RDONLY|O_CLOEXEC|O_DIRECTORY|O_NOFOLLOW);
 if(dirfd<0||FMETA(dirfd,&after)||after.st_dev!=parent.st_dev||after.st_ino!=parent.st_ino){if(dirfd>=0)close(dirfd);return fail("directory changed",3);}
 char path[108];int used=snprintf(path,sizeof(path),"%s/export.%u.%llu.sock",directory,(uint32_t)expected_pid,(unsigned long long)expected_birth);
 if(used<0||(size_t)used>=sizeof(path)||LMETA(path,&before)||!S_ISSOCK(before.st_mode)||before.st_uid||
    (before.st_mode&0777)!=0600||before.st_nlink!=1){close(dirfd);return fail("unsafe socket",3);}
 if(!birth_matches((uint32_t)expected_pid,expected_birth)||!executable_matches((uint32_t)expected_pid)){close(dirfd);return fail("server identity changed",3);}
 int fd=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(fd<0){close(dirfd);return fail("socket failed",4);}
 struct sockaddr_un address={.sun_family=AF_UNIX};strcpy(address.sun_path,path);
 if(connect(fd,(void*)&address,sizeof(address))){close(fd);close(dirfd);return fail("connect failed",4);}
 struct ucred peer={0};socklen_t length=sizeof(peer);
 if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&length)||length!=sizeof(peer)||peer.uid||peer.pid!=(pid_t)expected_pid||
    LMETA(path,&after)||after.st_dev!=before.st_dev||after.st_ino!=before.st_ino||
    !birth_matches((uint32_t)expected_pid,expected_birth)||!executable_matches((uint32_t)expected_pid)){
  close(fd);close(dirfd);return fail("unexpected server",3);
 }
 close(dirfd);
 if(send(fd,"S",1,MSG_NOSIGNAL)!=1){close(fd);return fail("request failed",4);}
 struct pollfd p={fd,POLLIN,0};int status;
 do{status=poll(&p,1,4000);}while(status<0&&errno==EINTR);
 if(status!=1||!(p.revents&POLLIN)){close(fd);return fail("response unavailable",4);}
 unsigned char*wire=malloc(SNAPSHOT_MAX+1U);if(!wire){close(fd);return fail("allocation failed",4);}
 struct iovec iov={.iov_base=wire,.iov_len=SNAPSHOT_MAX+1U};struct msghdr message={.msg_iov=&iov,.msg_iovlen=1};
 ssize_t n=recvmsg(fd,&message,MSG_TRUNC);close(fd);
 if(n<2||(size_t)n>SNAPSHOT_MAX||(message.msg_flags&MSG_TRUNC)||wire[0]!='{'||memchr(wire,0,(size_t)n)||
    !birth_matches((uint32_t)expected_pid,expected_birth)||!executable_matches((uint32_t)expected_pid)){
  wipe(wire,SNAPSHOT_MAX+1U);free(wire);return fail("invalid response or identity",4);
 }
 size_t at=0;
 while(at<(size_t)n){ssize_t done=write(STDOUT_FILENO,wire+at,(size_t)n-at);if(done<0&&errno==EINTR)continue;
  if(done<=0){wipe(wire,SNAPSHOT_MAX+1U);free(wire);return fail("downstream unavailable",4);}at+=(size_t)done;}
 wipe(wire,SNAPSHOT_MAX+1U);free(wire);return 0;
}
