/* Silent laboratory IPC client: never download/play a URL or print its value.
 * Uses only a local root-only socket. The existing speaker Engine performs the
 * explicitly requested experiment; no auth/account material is read here.
 */
#define _GNU_SOURCE 1
#include <errno.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>
#include <opus/opus.h>
#include "../../../runtime/doubao/src/json.h"

static uint64_t now_ms(void) {
 struct timespec ts={0};if(clock_gettime(CLOCK_MONOTONIC,&ts))return 0;
 return (uint64_t)ts.tv_sec*1000+(uint64_t)ts.tv_nsec/1000000;
}
static int local_socket(const char*path) {
 int fd=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(fd<0)return -1;
 struct sockaddr_un address={0};address.sun_family=AF_UNIX;
 if(strlen(path)>=sizeof(address.sun_path)){close(fd);return -1;}
 strcpy(address.sun_path,path);
 if(connect(fd,(struct sockaddr*)&address,sizeof(address))){close(fd);return -1;}
 return fd;
}
static int receive_asr(int fd,int timeout,int*ready) {
 struct pollfd item={fd,POLLIN,0};int available=poll(&item,1,timeout);
 if(available<0 && errno==EINTR)return 0;
 if(available<=0)return available;
 if(item.revents&(POLLERR|POLLHUP|POLLNVAL))return -1;
 char message[16385];ssize_t n=recv(fd,message,sizeof(message)-1,MSG_TRUNC);
 if(n<=0||n>16384)return -1;
 message[n]=0;
 xz_json_doc*doc=calloc(1,sizeof(*doc));if(!doc)return -1;
 if(xz_json_parse(doc,message,(size_t)n)){free(doc);return -1;}
 char type[32]={0};
 if(!xz_json_get_string(doc,doc->root,"type",type,sizeof(type))) {
  if(!strcmp(type,"ready"))*ready=1;
  int error=!strcmp(type,"error");free(doc);return error?-1:1;
 }
 int header=xz_json_object_get(doc,doc->root,"header");char ns[80]={0},name[80]={0};
 (void)xz_json_get_string(doc,header,"namespace",ns,sizeof(ns));
 (void)xz_json_get_string(doc,header,"name",name,sizeof(name));
 if(!strcmp(ns,"SpeechRecognizer")&&!strcmp(name,"RecognizeResult")) {
  int body=xz_json_object_get(doc,doc->root,"payload"),final=xz_json_object_get(doc,body,"is_final");
  if(final>=0 && doc->tokens[final].end-doc->tokens[final].start==4 &&
     !memcmp(message+doc->tokens[final].start,"true",4))
   printf("{\"type\":\"asr_final\",\"mono_ms\":%llu}\n",(unsigned long long)now_ms());
 }
 free(doc);return 1;
}
static OpusEncoder*encoder(void) {
 int error=0;OpusEncoder*enc=opus_encoder_create(16000,1,OPUS_APPLICATION_VOIP,&error);
 if(!enc||error){if(enc)opus_encoder_destroy(enc);return NULL;}
 if(opus_encoder_ctl(enc,OPUS_SET_BITRATE(16000)) ||
    opus_encoder_ctl(enc,OPUS_SET_COMPLEXITY(3))){opus_encoder_destroy(enc);return NULL;}
 return enc;
}
static int send_silence(int fd,OpusEncoder*enc) {
 opus_int16 pcm[320]={0};unsigned char frame[4097];
 int n=opus_encode(enc,pcm,320,frame+3,(opus_int32)sizeof(frame)-3);
 if(n<=0||n>4094)return -1;
 frame[0]='A';frame[1]=(unsigned char)(n>>8);frame[2]=(unsigned char)n;
 return send(fd,frame,(size_t)n+3,MSG_DONTWAIT|MSG_NOSIGNAL)==n+3?0:-1;
}
static int codec_selftest(void) {
 OpusEncoder*enc=encoder();if(!enc)return 3;
 int error=0;OpusDecoder*dec=opus_decoder_create(16000,1,&error);
 if(!dec||error){if(dec)opus_decoder_destroy(dec);opus_encoder_destroy(enc);return 3;}
 unsigned peak=0;int frames=0;
 for(int i=0;i<8;i++) {
  opus_int16 silence[320]={0},decoded[320];unsigned char packet[4094];
  int n=opus_encode(enc,silence,320,packet,sizeof(packet));
  if(n<=0||opus_decode(dec,packet,n,decoded,320,0)!=320)break;
  for(unsigned k=0;k<320;k++){unsigned level=(unsigned)(decoded[k]<0?-(int)decoded[k]:decoded[k]);if(level>peak)peak=level;}
  frames++;
 }
 opus_decoder_destroy(dec);opus_encoder_destroy(enc);
 printf("{\"mode\":\"offline_codec_selftest\",\"sample_rate\":16000,\"frame_ms\":20,\"frames\":%d,\"decoded_peak\":%u,\"network_calls\":false}\n",frames,peak);
 return frames==8&&peak<=32?0:3;
}
int main(int argc,char**argv) {
 setvbuf(stdout,NULL,_IOLBF,0);
 if(argc==2&&!strcmp(argv[1],"--selftest"))return codec_selftest();
 int hold=argc==3&&!strcmp(argv[1],"--question-hold");
 const char*text=hold?argv[2]:argc==2?argv[1]:NULL;
 if(!text || !*text || strlen(text)>512){fputs("usage: native-url-tts-probe-client [--question-hold] <short test sentence>\n",stderr);return 2;}
 int asr=-1;OpusEncoder*enc=NULL;int ready=0;
 if(hold) {
  enc=encoder();if(!enc)return 3;
  asr=local_socket("/tmp/lx06-control-asr-probe.sock");if(asr<0){opus_encoder_destroy(enc);return 3;}
  if(send(asr,"S",1,MSG_NOSIGNAL)!=1)goto asr_failed;
  uint64_t deadline=now_ms()+3000;
  while(!ready&&now_ms()<deadline)if(receive_asr(asr,100,&ready)<0)goto asr_failed;
  if(!ready||send_silence(asr,enc))goto asr_failed;
  printf("{\"type\":\"asr_start\",\"mono_ms\":%llu,\"cloud_vad\":false}\n",(unsigned long long)now_ms());
 }
 int fd=local_socket("/tmp/lx06-native-url-tts-lab.sock");
 if(fd<0)goto asr_failed;
 char request[513];request[0]='T';size_t size=strlen(text);memcpy(request+1,text,size);
 if(send(fd,request,size+1,MSG_NOSIGNAL)!=(ssize_t)(size+1)){close(fd);goto asr_failed;}
 uint64_t start=now_ms();int result=4;
 uint64_t next_frame=start+20;
 while(now_ms()-start<15000) {
  if(hold) {
   uint64_t now=now_ms();
   if(now>=next_frame){if(send_silence(asr,enc)){result=3;break;}next_frame=now+20;}
   int drained;while((drained=receive_asr(asr,0,&ready))>0){}
   if(drained<0){result=3;break;}
  }
  struct pollfd item={fd,POLLIN,0};int available=poll(&item,1,hold?5:250);
  if(available<0 && errno==EINTR)continue;
  if(available<0 || (item.revents&(POLLERR|POLLHUP|POLLNVAL)))break;
  if(!available)continue;
  char message[8193];ssize_t n=recv(fd,message,sizeof(message)-1,MSG_TRUNC);
  if(n<=0 || n>8192)break;
  message[n]=0;
  xz_json_doc*doc=calloc(1,sizeof(*doc));if(!doc){result=3;break;}
  if(xz_json_parse(doc,message,(size_t)n)){free(doc);result=3;break;}
  char type[32]={0};if(xz_json_get_string(doc,doc->root,"type",type,sizeof(type))){free(doc);result=3;break;}
  if(!strcmp(type,"url")) {
   char url[4097]={0};
   if(xz_json_get_string(doc,doc->root,"url",url,sizeof(url)))result=3;
   else {printf("{\"type\":\"url\",\"received_mono_ms\":%llu,\"elapsed_ms\":%llu,\"url_bytes\":%zu,\"played\":false}\n",
     (unsigned long long)now_ms(),(unsigned long long)(now_ms()-start),strlen(url));result=0;}
   free(doc);break;
  }
  if(!strcmp(type,"trace") || !strcmp(type,"hello") || !strcmp(type,"posted") ||
     !strcmp(type,"timeout") || !strcmp(type,"error")) {
   // These are bounded metadata messages from the laboratory candidate.
   fwrite(message,1,(size_t)n,stdout);fputc('\n',stdout);fflush(stdout);
  }
  int terminal=!strcmp(type,"timeout") || !strcmp(type,"error");free(doc);
  if(terminal)break;
 }
 close(fd);
 if(asr>=0){(void)send(asr,"C",1,MSG_NOSIGNAL);close(asr);printf("{\"type\":\"asr_end\",\"mono_ms\":%llu}\n",(unsigned long long)now_ms());}
 if(enc)opus_encoder_destroy(enc);
 return result;
asr_failed:
 if(asr>=0){(void)send(asr,"C",1,MSG_NOSIGNAL);close(asr);}
 if(enc)opus_encoder_destroy(enc);
 return 3;
}
