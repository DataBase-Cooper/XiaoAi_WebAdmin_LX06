/* Root-only snapshot fetcher. Writes only to a new 0600 file in a 0700 root
 * directory; stdout contains a byte count, never configuration or identity.
 */
#define _GNU_SOURCE 1
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>
#ifdef __arm__
extern int __fxstat64(int,int,struct stat64*);
#define META struct stat64
#define READ_META(fd,st) __fxstat64(3,fd,st)
#else
#define META struct stat
#define READ_META(fd,st) fstat(fd,st)
#endif

int main(int argc,char**argv) {
 if(argc!=2||argv[1][0]!='/'||getuid()!=0)return 2;
 char*path=strdup(argv[1]);if(!path)return 3;
 char*last=strrchr(path,'/');if(!last||last==path||!last[1]){free(path);return 2;}
 *last=0;const char*name=last+1;
 if(!strcmp(name,".")||!strcmp(name,"..")){free(path);return 2;}
 int parent=open(path,O_RDONLY|O_CLOEXEC|O_DIRECTORY|O_NOFOLLOW);META meta;
 if(parent<0||READ_META(parent,&meta)||meta.st_uid!=0||(meta.st_mode&0777)!=0700){if(parent>=0)close(parent);free(path);return 3;}
 int peer=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(peer<0){close(parent);free(path);return 3;}
 struct sockaddr_un address={0};address.sun_family=AF_UNIX;strcpy(address.sun_path,"/tmp/lx06-native-sdk-snapshot.sock");
 int result=3,output=-1;char*wire=NULL;
 if(connect(peer,(struct sockaddr*)&address,sizeof(address))||send(peer,"S",1,MSG_NOSIGNAL)!=1)goto done;
 struct pollfd event={peer,POLLIN,0};
 if(poll(&event,1,5000)<=0||!(event.revents&POLLIN))goto done;
 wire=malloc(96*1024+1);if(!wire)goto done;
 ssize_t n=recv(peer,wire,96*1024+1,MSG_TRUNC);
 if(n<=0||n>96*1024)goto done;
 wire[n]=0;
 if(memchr(wire,0,(size_t)n)||!strstr(wire,"\"schema\":1")||!strstr(wire,"\"factory_type\":2"))goto done;
 output=openat(parent,name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
 if(output<0)goto done;
 size_t at=0;
 while(at<(size_t)n){ssize_t written=write(output,wire+at,(size_t)n-at);if(written<0&&errno==EINTR)continue;if(written<=0)goto done;at+=(size_t)written;}
 if(fchmod(output,0600))goto done;
 printf("{\"type\":\"snapshot_saved\",\"bytes\":%zu}\n",at);result=0;
done:
 if(output>=0){close(output);if(result)unlinkat(parent,name,0);}
 if(wire){memset(wire,0,96*1024+1);free(wire);}
 close(peer);close(parent);free(path);return result;
}
