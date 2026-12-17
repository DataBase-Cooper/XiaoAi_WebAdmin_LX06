/* Synthetic ELF worker/client fixtures only; never load SDK or use network. */
#define _GNU_SOURCE
#include "native-tts-ipc.h"
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>

#ifdef NAS_SYNTHETIC_SNAPSHOT
int main(int argc,char**argv){
 if(argc!=7||strcmp(argv[1],"--expect-pid")||strcmp(argv[3],"--expect-birth")||strcmp(argv[5],"--export-dir")||argv[6][0]!='/')return 2;
 return puts("{\"synthetic\":true}")<0?3:0;
}
#elif defined(NAS_SYNTHETIC_STATUS_ABUSE)
#include "native-broker-supervision-wire.h"
static uint64_t process_birth(pid_t pid){
 char text[4096],path[64];snprintf(path,sizeof(path),"/proc/%ld/stat",(long)pid);
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
 ssize_t n=read(fd,text,sizeof(text)-1);close(fd);if(n<=0)return 0;text[n]=0;
 char*p=strrchr(text,')');if(!p)return 0;p+=2;
 for(unsigned i=3;i<22;i++){p=strchr(p,' ');if(!p)return 0;p++;}return strtoull(p,NULL,10);
}
int main(int argc,char**argv){
 int channel=-1;uint32_t mico=0;uint64_t birth=0,factory=0;const char*worker=NULL;
 for(int i=1;i+1<argc;i++){
  if(!strcmp(argv[i],"--supervisor-status-fd"))channel=atoi(argv[i+1]);
  if(!strcmp(argv[i],"--mico-pid"))mico=(uint32_t)strtoul(argv[i+1],NULL,10);
  if(!strcmp(argv[i],"--mico-birth"))birth=strtoull(argv[i+1],NULL,10);
  if(!strcmp(argv[i],"--factory-generation"))factory=strtoull(argv[i+1],NULL,10);
  if(!strcmp(argv[i],"--worker"))worker=argv[i+1];
 }
 if(channel<3)return 2;
 struct nbs_supervision_state state={NBS_READY,mico,(uint32_t)getpid(),birth,factory,process_birth(getpid()),1,mico,birth};
 unsigned char wire[NBS_SUPERVISION_BYTES];if(nbs_encode(wire,sizeof(wire),&state))return 3;
 const char*mode=strrchr(argv[0],'/');mode=mode?mode+1:argv[0];
 if(strstr(mode,"duplicate-status")){
  if(!worker)return 5;pid_t parent=getpid(),child=fork();if(child<0)return 5;
  if(!child){if(prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()!=parent)_exit(126);execl(worker,worker,"--hold",(char*)NULL);_exit(127);}
  char path[64],target[4096];snprintf(path,sizeof(path),"/proc/%ld/exe",(long)child);int ready=0;
  for(unsigned i=0;i<100;i++){
   ssize_t length=readlink(path,target,sizeof(target)-1);if(length>0){target[length]=0;if(!strcmp(target,worker)){ready=1;break;}}
   usleep(10000);
  }
  if(!ready)return 5;state.worker_pid=(uint32_t)child;state.worker_birth=process_birth(child);
  if(nbs_encode(wire,sizeof(wire),&state))return 5;
  for(unsigned i=0;i<2;i++)if(send(channel,wire,sizeof(wire),MSG_NOSIGNAL)!=(ssize_t)sizeof(wire))return 4;
 }else if(strstr(mode,"eof"))close(channel);
 else if(strstr(mode,"rights")){
  int file=open("/dev/null",O_RDONLY|O_CLOEXEC);if(file<0)return 4;
  union{struct cmsghdr align;unsigned char bytes[CMSG_SPACE(sizeof(int))];}control;
  memset(&control,0,sizeof(control));struct iovec part={wire,sizeof(wire)};struct msghdr message={0};
  message.msg_iov=&part;message.msg_iovlen=1;message.msg_control=control.bytes;message.msg_controllen=sizeof(control.bytes);
  struct cmsghdr*c=CMSG_FIRSTHDR(&message);c->cmsg_level=SOL_SOCKET;c->cmsg_type=SCM_RIGHTS;c->cmsg_len=CMSG_LEN(sizeof(file));
  memcpy(CMSG_DATA(c),&file,sizeof(file));if(sendmsg(channel,&message,MSG_NOSIGNAL)!=(ssize_t)sizeof(wire))return 4;close(file);
 }else if(strstr(mode,"credential")){
  pid_t child=fork();if(child<0)return 5;
  if(!child){(void)send(channel,wire,sizeof(wire),MSG_NOSIGNAL);_exit(0);}
  while(waitpid(child,NULL,0)<0&&errno==EINTR){}
 }else{
  size_t count=strstr(mode,"length")?sizeof(wire)-1:sizeof(wire);
  if(strstr(mode,"factory"))nbs_put64(wire+24,factory+1);
  if(strstr(mode,"generation"))nbs_put64(wire+40,0);
  if(send(channel,wire,count,MSG_NOSIGNAL)!=(ssize_t)count)return 4;
 }
 for(;;)pause();
}
#else
static int send_frame(int fd,unsigned kind,uint64_t id,uint64_t generation,const char*body){
 unsigned char packet[NTTS_MAX_PACKET];size_t bytes=body?strlen(body):0;
 struct ntts_header h={(uint16_t)kind,id,generation,(uint32_t)bytes,0};ntts_encode(packet,&h);
 if(bytes)memcpy(packet+NTTS_HEADER_BYTES,body,bytes);
 size_t total=NTTS_HEADER_BYTES+bytes;return send(fd,packet,total,MSG_NOSIGNAL)==(ssize_t)total?0:-1;
}
int main(int argc,char**argv){
 if(argc==2&&!strcmp(argv[1],"--hold")){for(;;)pause();}
 if(argc!=5||strcmp(argv[1],"--session-worker")||strcmp(argv[3],"--control-fd")||strcmp(argv[4],"3"))return 2;
 char snapshot[128];size_t used=0;
 for(;;){ssize_t n=read(0,snapshot+used,sizeof(snapshot)-1-used);if(n<0&&errno==EINTR)continue;if(n<0)return 3;if(!n)break;used+=(size_t)n;if(used>=sizeof(snapshot)-1)return 3;}
 snapshot[used]=0;if(strcmp(snapshot,"{\"synthetic\":true}\n"))return 4;
 if(send_frame(3,NTTS_READY,0,0,NULL))return 5;
 for(;;){
  unsigned char packet[NTTS_MAX_PACKET];ssize_t n=recv(3,packet,sizeof(packet),MSG_TRUNC);
  if(n<0&&errno==EINTR)continue;if(n<=0)return 0;
  struct ntts_header h;if(n>(ssize_t)sizeof(packet)||ntts_decode(packet,(size_t)n,&h))return 6;
  if(h.type==NTTS_END)return 0;
  if(h.type==NTTS_REQUEST){
   const unsigned char*text=packet+NTTS_HEADER_BYTES;
   if(h.payload_len==5&&!memcmp(text,"crash",5))return 23;
   if(h.payload_len==15&&!memcmp(text,"duplicate-ready",15)){if(send_frame(3,NTTS_READY,0,0,NULL))return 5;continue;}
   if(h.payload_len==9&&!memcmp(text,"malformed",9)){if(send(3,"bad",3,MSG_NOSIGNAL)!=3)return 5;continue;}
   if(send_frame(3,NTTS_POSTED,h.request_id,h.generation,NULL)||
      send_frame(3,NTTS_URL,h.request_id,h.generation,"https://invalid.example/synthetic.mp3"))return 5;
  }else if(h.type==NTTS_CANCEL){if(send_frame(3,NTTS_STATUS,h.request_id,h.generation,NULL))return 5;}
 }
}
#endif
