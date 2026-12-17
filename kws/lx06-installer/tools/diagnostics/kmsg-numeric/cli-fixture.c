/* The actual CLI is linked with syscall substitutes. /dev/kmsg is never read. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
int kn_cli_main(int,char**);
static unsigned kind,reads,opens,closes,bad;
int __wrap_open(const char *path,int flags,...){
 opens++;
 if(strcmp(path,"/dev/kmsg")||(flags&O_ACCMODE)!=O_RDONLY||
    !(flags&O_NONBLOCK)||!(flags&O_CLOEXEC)||!(flags&O_NOFOLLOW)){bad++;errno=EPERM;return -1;}
 if(kind==1){errno=EACCES;return -1;}return 37;
}
ssize_t __wrap_read(int fd,void *p,size_t n){
 if(fd!=37){bad++;errno=EBADF;return -1;}
 if(kind==2&&!reads++){errno=EPIPE;return -1;}
 if(reads++){errno=EAGAIN;return -1;}
 const char text[]="6,12,120,-;synthetic normal\n";
 if(n<sizeof(text)-1){bad++;errno=EINVAL;return -1;}
 memcpy(p,text,sizeof(text)-1);return sizeof(text)-1;
}
int __wrap_close(int fd){closes++;if(fd!=37)bad++;return 0;}
int __wrap_clock_gettime(clockid_t id,struct timespec *p){
 static uint64_t us;
 if(id!=CLOCK_MONOTONIC){bad++;errno=EINVAL;return -1;}
 us+=10;p->tv_sec=(time_t)(us/1000000);p->tv_nsec=(long)(us%1000000)*1000;return 0;
}
int main(int argc,char **argv){
 if(argc<3)return 9;
 kind=(unsigned)strtoul(argv[1],0,10);
 int status=kn_cli_main(argc-1,argv+1);
 if(bad||opens>1||closes!=(unsigned)(kind!=1&&opens>0))return 9;
 return status;
}
