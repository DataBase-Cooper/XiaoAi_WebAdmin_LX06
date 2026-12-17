/* Silent ASR-only comparator for an independent TTS process.
 * Reuses the previously tested 16kHz/20ms stock-Opus codec and protocol helpers.
 * It never opens the URL probe socket, posts TTS, downloads or plays audio.
 * Run only inside one valid session-run lease shared with the TTS experiment.
 */
#define main native_url_comparator_not_called
#include "native-url-tts-probe-client.c"
#undef main

int main(int argc, char **argv) {
 setvbuf(stdout,NULL,_IOLBF,0);
 if(argc==2&&!strcmp(argv[1],"--selftest"))return codec_selftest();
 if(argc!=3||strcmp(argv[1],"--milliseconds"))return 2;
 char*end=NULL;errno=0;
 unsigned long duration=strtoul(argv[2],&end,10);
 if(errno||!end||*end||duration<1000||duration>12000)return 2;
 OpusEncoder*enc=encoder();if(!enc)return 3;
 int fd=local_socket("/tmp/lx06-control-asr-probe.sock");
 if(fd<0){opus_encoder_destroy(enc);return 3;}
 int ready=0,result=3;
 if(send(fd,"S",1,MSG_NOSIGNAL)!=1)goto finished;
 uint64_t deadline=now_ms()+3000;
 while(!ready&&now_ms()<deadline)if(receive_asr(fd,100,&ready)<0)goto finished;
 if(!ready||send_silence(fd,enc))goto finished;
 uint64_t start=now_ms(),next_frame=start+20;
 unsigned frames=1;
 printf("{\"type\":\"asr_start\",\"mono_ms\":%llu,\"cloud_vad\":false,\"silence_only\":true}\n",
        (unsigned long long)start);
 result=0;
 while(now_ms()-start<duration){
  uint64_t now=now_ms();
  if(now>=next_frame){
   if(send_silence(fd,enc)){result=3;break;}
   ++frames;next_frame=now+20;
  }
  if(receive_asr(fd,5,&ready)<0){result=3;break;}
 }
 printf("{\"type\":\"asr_hold_done\",\"mono_ms\":%llu,\"frames\":%u,\"ok\":%s}\n",
        (unsigned long long)now_ms(),frames,result==0?"true":"false");
finished:
 (void)send(fd,"C",1,MSG_NOSIGNAL);close(fd);
 opus_encoder_destroy(enc);
 printf("{\"type\":\"asr_end\",\"mono_ms\":%llu}\n",(unsigned long long)now_ms());
 return result;
}
