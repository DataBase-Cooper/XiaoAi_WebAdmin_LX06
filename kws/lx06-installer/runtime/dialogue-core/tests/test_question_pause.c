/* Use an isolated recognizer socket and a deterministic clock. */
#include "../asr/control_asr.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
static void send_event(int fd,const char *s) {
 assert(send(fd,s,strlen(s),0)==(ssize_t)strlen(s));
}
static void run(int listen_fd,const char *path,int stamped,unsigned pause,unsigned expected,int repeat,int control,int hint,int resume){
 lx06_control_asr *a=lx06_control_asr_open_profile(path,control?LX06_ASR_CONTROL:LX06_ASR_QUESTION);
 assert(a);
 lx06_control_asr_question_pause(a,pause);
 int fd=accept(listen_fd,NULL,NULL);assert(fd>=0);
 char text[1024],pkt[4096]; int end_count=0;
 int16_t pcm[320]={0};
 unsigned start=1000,partial=start+800,stop=partial+expected+(repeat?200:0);
 for(unsigned ms=start;ms<=stop;ms+=20){
  for(int i=0;i<320;i++)pcm[i]=(ms<start+400 || (resume && ms>=partial+200 && ms<partial+800))?((i%80<40)?9000:-9000):0;
  struct qev_stamp s={8,ms/20,ms,23,16000,320,QEV_LIVE};
  assert(!lx06_control_asr_feed_stamped(a,1,pcm,sizeof pcm,stamped?&s:NULL,ms));
  if(ms==start)send_event(fd,"{\"type\":\"ready\",\"epoch\":1,\"dialog\":\"test\"}");
  if(hint && ms==partial+20)lx06_control_asr_control_hint(a,1);
  if(ms==partial||(repeat&&ms==partial+200)||(resume && ms==partial+800))
   send_event(fd,"{\"header\":{\"dialog_id\":\"test\",\"namespace\":\"SpeechRecognizer\",\"name\":\"RecognizeResult\"},\"payload\":{\"is_final\":false,\"results\":[{\"text\":\"hello\"}]}}");
  assert(lx06_control_asr_poll(a,text,sizeof text,ms)==0 && !text[0]);
  while(recv(fd,pkt,sizeof pkt,MSG_DONTWAIT)>0){
   if(pkt[0]=='E'){assert(ms==stop);end_count++;}
  }
 }
 assert(end_count==1);
 send_event(fd,"{\"header\":{\"dialog_id\":\"test\",\"namespace\":\"SpeechRecognizer\",\"name\":\"RecognizeResult\"},\"payload\":{\"is_final\":true,\"results\":[{\"text\":\"hello world\"}]}}");
 assert(lx06_control_asr_poll(a,text,sizeof text,stop+60)==1 && !strcmp(text,"hello world"));
 assert(lx06_control_asr_poll(a,text,sizeof text,stop+80)==0);
 close(fd);lx06_control_asr_close(a);
}
int main(void){
 char tmp[]="/tmp/lx06-pause-XXXXXX";assert(mkdtemp(tmp));
 struct sockaddr_un addr={.sun_family=AF_UNIX};
 snprintf(addr.sun_path,sizeof addr.sun_path,"%s/asr",tmp);
 int fd=socket(AF_UNIX,SOCK_SEQPACKET,0);assert(fd>=0);
 assert(bind(fd,(struct sockaddr *)&addr,sizeof addr)==0 && !listen(fd,1));
 unsigned opts[]={400,600,800,1000,1500,1600,2000,3000,4000,5000,8000,0,399,8001};
 for(int stamped=0;stamped<2;stamped++){
  for(size_t i=0;i<sizeof(opts)/sizeof(opts[0]);i++){
   unsigned ms=opts[i];run(fd,addr.sun_path,stamped,ms,ms>=400&&ms<=8000?ms:1600,0,0,0,0);
  }
  run(fd,addr.sun_path,stamped,600,600,1,0,0,0);
  run(fd,addr.sun_path,stamped,400,1600,0,0,1,0);
  run(fd,addr.sun_path,stamped,8000,1600,0,0,1,0);
  run(fd,addr.sun_path,stamped,600,1400,0,0,0,1);
 }
 run(fd,addr.sun_path,0,400,1600,0,1,0,0);
 close(fd);unlink(addr.sun_path);rmdir(tmp);
 puts("PASS 37 endpoint cases including invalid settings, repeated partials and FINAL-only delivery");
}
