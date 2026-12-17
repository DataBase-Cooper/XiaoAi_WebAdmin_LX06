/* Synthetic host ELF fixtures only. No official SDK or account data. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#ifdef NAS_FAKE_MICO
#include <dlfcn.h>
#include <poll.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
static void put32(unsigned char*p,uint32_t n){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(n>>(8U*i));}
static void put64(unsigned char*p,uint64_t n){for(unsigned i=0;i<8;i++)p[i]=(unsigned char)(n>>(8U*i));}
static uint64_t ticks(void){char data[4096];int fd=open("/proc/self/stat",O_RDONLY|O_CLOEXEC);if(fd<0)return 0;ssize_t n=read(fd,data,sizeof(data)-1);close(fd);if(n<=0)return 0;data[n]=0;
 char*p=strrchr(data,')');if(!p)return 0;p+=2;for(unsigned i=3;i<22;i++){p=strchr(p,' ');if(!p)return 0;p++;}return strtoull(p,NULL,10);}
static void frame(int peer,unsigned kind,unsigned fault,uint64_t birth){unsigned char p[40]={0};memcpy(p,"NAS1",4);put32(p+4,kind);put32(p+8,(uint32_t)getpid());put64(p+16,birth);put64(p+24,1);
 size_t bytes=32;switch(fault){case 1:bytes=31;break;case 2:bytes=40;break;case 3:put32(p+8,(uint32_t)getpid()+1U);break;case 4:put64(p+16,birth+1U);break;case 5:put64(p+24,0);break;case 6:put32(p+4,9);break;case 7:put32(p+12,1);break;case 8:put64(p+24,2);break;}
 (void)send(peer,p,bytes,MSG_NOSIGNAL|MSG_DONTWAIT);}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 void*library=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!library)return 3;
 uint64_t birth=ticks();if(!birth)return 4;
 unsigned fault=(unsigned)strtoul(argv[3],NULL,10);
 if(fault==9){printf("{\"pid\":%u,\"birth\":%llu}\n",(unsigned)getpid(),(unsigned long long)birth);fflush(stdout);sleep(2);}
 char path[sizeof(((struct sockaddr_un*)0)->sun_path)];
 int n=snprintf(path,sizeof(path),"%s/export.%u.%llu.sock",argv[2],(unsigned)getpid(),(unsigned long long)birth);if(n<=0||(size_t)n>=sizeof(path))return 5;
 int listener=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(listener<0)return 6;
 struct sockaddr_un address={0};address.sun_family=AF_UNIX;memcpy(address.sun_path,path,(size_t)n+1U);
 mode_t old=umask(0077);int bound=bind(listener,(struct sockaddr*)&address,sizeof(address));umask(old);
 if(bound||listen(listener,2)||chmod(path,0600))return 7;
 if(fault!=9){printf("{\"pid\":%u,\"birth\":%llu}\n",(unsigned)getpid(),(unsigned long long)birth);fflush(stdout);}
 signal(SIGPIPE,SIG_IGN);int peer=-1;
 for(;;){struct pollfd fds[2]={{listener,POLLIN,0},{0,POLLIN,0}};int ready=poll(fds,2,100);if(ready<0&&errno==EINTR)continue;if(ready<0)break;
  if(fds[0].revents&POLLIN){int accepted=accept4(listener,NULL,NULL,SOCK_CLOEXEC);if(accepted>=0){char command[2];ssize_t used=recv(accepted,command,sizeof(command),MSG_TRUNC);
   if(used!=1||command[0]!='V'){close(accepted);continue;}if(peer>=0)close(peer);peer=accepted;frame(peer,1,fault,birth);}}
  if(fds[1].revents&(POLLIN|POLLHUP)){char command;ssize_t used=read(0,&command,1);if(used<=0||command=='X')break;
   if(command=='H'){if(peer>=0)close(peer);peer=-1;}
   else if(command>='1'&&command<='4'&&peer>=0)frame(peer,(unsigned)(command-'0'),0,birth);
   else if(command=='G'&&peer>=0)frame(peer,1,8,birth);
  }
 }
 if(peer>=0)close(peer);
 close(listener);unlink(path);dlclose(library);return 0;
}
#elif defined(NAS_FAKE_SDK)
const unsigned lx06_supervisor_synthetic_library=1;
#else
extern int nas_broker_options_contract(int,char**);
int main(int argc,char**argv){
 /* This calls options_read from a copied, unchanged actual broker source.
  * In particular --mico is rejected; the real contract is --mico-pid. */
 if(nas_broker_options_contract(argc,argv))return 24;
 const char*marker=NULL;for(int i=1;i+1<argc;i++)if(!strcmp(argv[i],"--socket"))marker=argv[i+1];if(!marker)return 2;
 int fd=open(marker,O_WRONLY|O_APPEND|O_CREAT|O_CLOEXEC,0600);if(fd<0)return 3;char text[32];int n=snprintf(text,sizeof(text),"%u\n",(unsigned)getpid());
 if(n<=0||(size_t)n>=sizeof(text)||write(fd,text,(size_t)n)!=n)return 4;
 close(fd);
 if(strstr(argv[0],"exit"))return 23;
 if(strstr(argv[0],"ignore"))signal(SIGTERM,SIG_IGN);
 for(;;)pause();
}
#endif
