/* Include the generated ASR so fixtures can inspect numeric queue state.
 * Fake local SDK peer, real encoder, real qev state machine, test VAD decisions.
 * This does not recognize a real utterance or load the official SDK. */
#define _GNU_SOURCE
#include "control_asr.c"
#include <fvad.h>
#include <sys/stat.h>
static unsigned checks,vad_calls,force_voice;
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"ASR frame fixture line %u\n",(unsigned)__LINE__);exit(1);}}while(0)
int __wrap_fvad_process(Fvad*vad,const int16_t*pcm,size_t samples){
 CHECK(vad&&pcm&&samples==160);vad_calls++;return force_voice?1:0;
}
struct record {size_t n;unsigned char bytes[4096];};
struct rig {lx06_control_asr*a;int listener,peer;unsigned used,ends,cancels;struct record audio[220];char directory[64],path[108];};
static struct rig*rig_new(int profile){
 struct rig*r=calloc(1,sizeof(*r));CHECK(r!=NULL);strcpy(r->directory,"/tmp/qa-v2-XXXXXX");CHECK(mkdtemp(r->directory)!=NULL);
 snprintf(r->path,sizeof(r->path),"%s/sdk",r->directory);
 r->listener=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);CHECK(r->listener>=0);
 struct sockaddr_un address={.sun_family=AF_UNIX};strcpy(address.sun_path,r->path);
 CHECK(!bind(r->listener,(void*)&address,sizeof(address))&&!listen(r->listener,1));
 r->a=lx06_control_asr_open_profile(r->path,(enum lx06_asr_profile)profile);CHECK(r->a!=NULL);
 r->peer=accept4(r->listener,NULL,NULL,SOCK_NONBLOCK|SOCK_CLOEXEC);CHECK(r->peer>=0);return r;
}
static void rig_close(struct rig*r){lx06_control_asr_close(r->a);close(r->peer);close(r->listener);unlink(r->path);CHECK(!rmdir(r->directory));free(r);}
static void drain(struct rig*r){
 unsigned char packet[4096];ssize_t n;
 while((n=recv(r->peer,packet,sizeof(packet),MSG_DONTWAIT))>0){
  if(packet[0]=='S'||packet[0]=='V'){
   CHECK(n==5);uint32_t epoch=(uint32_t)packet[1]|((uint32_t)packet[2]<<8)|((uint32_t)packet[3]<<16)|((uint32_t)packet[4]<<24);
   char ready[256];int len=snprintf(ready,sizeof(ready),"{\"type\":\"ready\",\"dialog\":\"synthetic\",\"epoch\":%u}",epoch);
   CHECK(send(r->peer,ready,(size_t)len,0)==len);
  }else if(packet[0]=='A'){
   CHECK(n>=3&&((size_t)packet[1]*256+packet[2])==(size_t)n-3);CHECK(r->used<220);
   r->audio[r->used].n=(size_t)n;memcpy(r->audio[r->used++].bytes,packet,(size_t)n);
  }else if(packet[0]=='E'){CHECK(n==1);r->ends++;}
  else if(packet[0]=='C'){CHECK(n==1);r->cancels++;}
  else CHECK(packet[0]=='P'&&n==1);
 }
 CHECK(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK));
}
static void poll_rig(struct rig*r,uint64_t now){char text[2048];CHECK(lx06_control_asr_poll(r->a,text,sizeof(text),now)==0);drain(r);}
static void partial(struct rig*r,uint64_t now){
 const char event[]="{\"header\":{\"dialog_id\":\"synthetic\",\"namespace\":\"SpeechRecognizer\",\"name\":\"RecognizeResult\"},\"payload\":{\"is_final\":false,\"results\":[{\"text\":\"synthetic complete question\"}]}}";
 CHECK(send(r->peer,event,sizeof(event)-1,0)==(ssize_t)(sizeof(event)-1));poll_rig(r,now);
 CHECK(r->a->last_partial==now&&!r->a->final_seen);
}
static void feed_rig(struct rig*r,unsigned index,int stamped,int deferred){
 int16_t pcm[160];for(unsigned i=0;i<160;i++)pcm[i]=(int16_t)(100+(index*17U+i*11U)%300U);
 int16_t copy[160];memcpy(copy,pcm,sizeof(pcm));uint64_t now=1000+(uint64_t)index*10;
 struct qev_stamp metadata={900,(uint64_t)index+1,now,123,16000,160,deferred?QEV_DEFERRED:QEV_LIVE};
 if(stamped==2)metadata.producer_birth_ticks=0;
 if(stamped==3)metadata.available_mono_ms=0;
 if(stamped==4)metadata.origin=0;
 force_voice=index<30;
 CHECK(!lx06_control_asr_feed_stamped(r->a,1,pcm,sizeof(pcm),stamped?&metadata:NULL,now));
 CHECK(!memcmp(copy,pcm,sizeof(pcm)));drain(r);poll_rig(r,now);
}
static void equal_audio(const struct rig*a,const struct rig*b){
 CHECK(a->used==b->used);for(unsigned i=0;i<a->used;i++)CHECK(a->audio[i].n==b->audio[i].n&&!memcmp(a->audio[i].bytes,b->audio[i].bytes,a->audio[i].n));
}
int main(void){
 struct rig*framed=rig_new(1),*raw=rig_new(1);CHECK(framed->a->question_vad&&raw->a->question_vad);
 for(unsigned i=0;i<=171;i++){
  if(i==171)lx06_control_asr_mic_pending(framed->a,1);
  feed_rig(framed,i,1,0);feed_rig(raw,i,0,0);
  if(i==10){partial(framed,1100);partial(raw,1100);}
  if(i<171)CHECK(!framed->ends);
 }
 CHECK(!framed->ends);lx06_control_asr_mic_pending(framed->a,0);poll_rig(framed,2711);
 CHECK(framed->ends==1&&raw->ends==0);CHECK(!framed->a->final_seen);
 CHECK(framed->a->stable_ms==1600);equal_audio(framed,raw);CHECK(framed->used==86);
 struct qev_stats evidence;qev_stats_read(raw->a->question_vad,&evidence);CHECK(!evidence.metadata_valid);
 rig_close(framed);rig_close(raw);
 /* Complete envelopes with missing provenance still upload identical audio,
  * never invoke the classifier, and retain the original raw endpoint. */
 for(int missing=2;missing<=4;missing++){
  framed=rig_new(1);raw=rig_new(1);unsigned count=vad_calls;
  for(unsigned i=0;i<40;i++){feed_rig(framed,i,missing,0);feed_rig(raw,i,0,0);}
  equal_audio(framed,raw);CHECK(vad_calls==count);
  qev_stats_read(framed->a->question_vad,&evidence);CHECK(!evidence.metadata_valid);
  rig_close(framed);rig_close(raw);
 }
 /* Deferred bytes followed by current PCM retain exactly the raw order; they
  * invalidate the new endpoint rather than acquiring the fresh reader time. */
 framed=rig_new(1);raw=rig_new(1);
 for(unsigned i=0;i<40;i++){
  if(i==8){framed->a->ended=1;raw->a->ended=1;}
  if(i==11){framed->a->ended=0;raw->a->ended=0;}
  feed_rig(framed,i,1,0);feed_rig(raw,i,0,0);
  if(i>=8&&i<=11){qev_stats_read(framed->a->question_vad,&evidence);CHECK(!evidence.metadata_valid);}
 }
 equal_audio(framed,raw);CHECK(framed->used==20);rig_close(framed);rig_close(raw);
 unsigned before=vad_calls;struct rig*control=rig_new(0);CHECK(!control->a->question_vad);
 for(unsigned i=0;i<40;i++)feed_rig(control,i,1,0);
 CHECK(vad_calls==before&&control->used==20);rig_close(control);
 printf("{\"passed\":true,\"assertions\":%u,\"vad_calls\":%u,\"real_opus\":true,\"sdk_loaded\":false,\"cloud_requests\":0}\n",checks,vad_calls);return 0;
}
