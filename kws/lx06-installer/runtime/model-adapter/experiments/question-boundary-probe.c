/* Isolated fixed-PCM ASR probe. No microphone, model, TTS or player access.
 * Build embeds the length/CRC of one reviewed synthetic control clip; root
 * additionally checks the manifest's SHA256 before supplying stdin. Device
 * execution requires its own live session-run route and process group.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <ctype.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "../../common/control_asr.h"
#include "../../doubao/src/text_match.h"
#include "../../../hooks/xiaoai/session-owner.h"

#ifndef PROBE_CLIP_BYTES
#error "Build must bind the reviewed synthetic PCM clip"
#endif
#ifndef PROBE_CLIP_CRC32
#error "Build must bind the reviewed synthetic PCM clip checksum"
#endif
#ifndef PROBE_VARIANT
#error "Build must identify the baseline/candidate numeric variant"
#endif
#ifndef PROBE_PHRASE
#error "Build must identify the reviewed control/long synthetic phrase"
#endif
#ifndef PROBE_DURATION_MS
#define PROBE_DURATION_MS 12000U
#endif

static volatile sig_atomic_t stop_signal;
static uint64_t first_start,inject_at,frame_count,max_gap,last_frame;
static unsigned current_epoch;
static int observed_full,observed_prefix;
static void stop(int value) {stop_signal=value;}
static uint64_t now_ms(void) {
 struct timespec at={0};if(clock_gettime(CLOCK_MONOTONIC,&at))return 0;
 return (uint64_t)at.tv_sec*1000+(uint64_t)at.tv_nsec/1000000;
}
static void emit(const char *event,uint64_t now,unsigned code,int known,uint64_t reply) {
 printf("{\"type\":\"question_boundary_probe\",\"event\":\"%s\",\"at_ms\":%llu,\"epoch\":%u,"
        "\"frames\":%llu,\"pcm_bytes\":%llu,\"known_control\":%d,\"reply\":%llu,\"code\":%u,"
        "\"max_gap_ms\":%llu,\"inject_mono_ms\":%llu,\"variant\":%u,"
        "\"known_full\":%d,\"known_prefix\":%d,\"phrase\":%u}\n",event,
        (unsigned long long)now,current_epoch,(unsigned long long)frame_count,
        (unsigned long long)(frame_count*640),!!known,(unsigned long long)reply,code,
        (unsigned long long)max_gap,(unsigned long long)inject_at,(unsigned)PROBE_VARIANT,
        observed_full,observed_prefix,(unsigned)PROBE_PHRASE);
 observed_full=observed_prefix=0;
}
/* Diagnostic identity only. This never influences ASR, control matching or
 * session state. Normalize known numeric spellings, not arbitrary guesses. */
static void observe_phrase(const char *text) {
 const char *wanted=PROBE_PHRASE==1?"等一下":"请详细介绍中国四大发明至少讲五百字";
 const char *punct[]={"，","。","！","？","、","；","：","“","”","‘","’",NULL};
 char clean[4096];size_t used=0;
 while(*text){
  unsigned char byte=(unsigned char)*text;
  if(byte<128 && (isspace(byte)||ispunct(byte))){text++;continue;}
  size_t ignored=0;
  for(unsigned i=0;punct[i];i++)if(!strncmp(text,punct[i],strlen(punct[i]))){ignored=strlen(punct[i]);break;}
  if(ignored){text+=ignored;continue;}
  const char *source=text;size_t bytes=1,advance=1;
  if(!strncmp(text,"500",3)){source="五百";bytes=strlen(source);advance=3;}
  else if(!strncmp(text,"5百",4)){source="五百";bytes=strlen(source);advance=4;}
  else if(*text=='4'){source="四";bytes=strlen(source);}
  else if(byte>=0xc0){bytes=(byte<0xe0?2:byte<0xf0?3:4);advance=bytes;
   for(size_t i=1;i<bytes;i++)if(!text[i]||((unsigned char)text[i]&0xc0)!=0x80){bytes=advance=1;break;}}
  if(bytes>=sizeof(clean)-used){observed_full=observed_prefix=0;return;}
  memcpy(clean+used,source,bytes);used+=bytes;text+=advance;
 }
 clean[used]=0;
 observed_full=used && !strcmp(clean,wanted);
 observed_prefix=used && used<=strlen(wanted) && !memcmp(clean,wanted,used);
}
/* Called only by the independently generated ASR observation copy. These
 * callbacks expose local counters/outcomes, never dialog IDs or ASR text. */
void question_probe_asr_event(unsigned event,uint64_t now,unsigned epoch,int empty) {
 current_epoch=epoch;
 if(event==1){if(!first_start)first_start=now;emit("asr_start",now,0,0,0);}
 else if(event==2)emit("asr_ready",now,0,0,0);
 else if(event==3)emit("asr_final",now,empty?1U:0U,0,0);
 else if(event==4)emit("local_e",now,0,0,0);
}
static uint32_t crc32_pcm(const unsigned char *data,size_t n) {
 uint32_t crc=~0U;
 for(size_t i=0;i<n;i++){
  crc^=data[i];for(unsigned bit=0;bit<8;bit++)crc=(crc>>1)^(0xedb88320U&(0U-(crc&1U)));
 }
 return ~crc;
}
static unsigned char *known_input(void) {
 if(PROBE_CLIP_BYTES<640 || PROBE_CLIP_BYTES>160000 || PROBE_CLIP_BYTES%640)return NULL;
 unsigned char *data=malloc((size_t)PROBE_CLIP_BYTES+1);if(!data)return NULL;
 int flags=fcntl(0,F_GETFL);if(flags<0||fcntl(0,F_SETFL,flags|O_NONBLOCK)){free(data);return NULL;}
 size_t used=0;int eof=0;uint64_t deadline=now_ms()+3000;
 while(!stop_signal&&now_ms()<deadline){
  ssize_t count=read(0,data+used,(size_t)PROBE_CLIP_BYTES+1-used);
  if(count>0){used+=(size_t)count;if(used>PROBE_CLIP_BYTES)break;continue;}
  if(!count){eof=1;break;}
  if(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR)break;
  struct pollfd p={0,POLLIN,0};(void)poll(&p,1,20);
 }
 if(!eof||used!=PROBE_CLIP_BYTES||crc32_pcm(data,used)!=(uint32_t)PROBE_CLIP_CRC32){free(data);return NULL;}
 return data;
}
static int owner(const char *route,struct lx06_session_record *saved) {
 struct lx06_session_record current;char name[LX06_SESSION_NAME_SIZE]={0};
 if(!lx06_session_identity(&current,name)||strcmp(route,name)||current.group!=(uint32_t)getpgrp())return 0;
 if(saved->magic && memcmp(saved,&current,sizeof(current)))return 0;
 if(!saved->magic)*saved=current;
 return 1;
}
static int number(const char *value,unsigned *result) {
 if(!*value)return 0;
 unsigned n=0;
 for(const char*p=value;*p;p++){if(*p<'0'||*p>'9'||n>100000)return 0;n=n*10+(unsigned)(*p-'0');}
 if(n>10000||n%20)return 0;*result=n;return 1;
}
int main(int argc,char **argv) {
 const char *socket_path=NULL,*route=NULL;unsigned delay=0;int run=0,validate=0,delay_seen=0;
 for(int i=1;i<argc;i++) {
  if(!strcmp(argv[i],"--run")&&!run)run=1;
  else if(!strcmp(argv[i],"--validate-input")&&!validate)validate=1;
  else if(!strcmp(argv[i],"--socket")&&!socket_path&&i+1<argc)socket_path=argv[++i];
  else if(!strcmp(argv[i],"--route")&&!route&&i+1<argc)route=argv[++i];
  else if(!strcmp(argv[i],"--delay-ms")&&!delay_seen&&i+1<argc){delay_seen=1;if(!number(argv[++i],&delay))return 2;}
  else return 2;
 }
 if(validate){if(run||socket_path||route||delay_seen)return 2;}
 else if(!run||!socket_path||!route||!delay_seen||strncmp(socket_path,"/tmp/",5)||
         !lx06_session_name_valid(route)||strncmp(route,"rollover-probe-",15)||
         delay+PROBE_CLIP_BYTES/32+1000>PROBE_DURATION_MS)return 2;
 signal(SIGTERM,stop);signal(SIGINT,stop);signal(SIGPIPE,SIG_IGN);setvbuf(stdout,NULL,_IOLBF,0);
 unsigned char *clip=known_input();
 if(!clip){emit("error",now_ms(),3,0,0);return 3;}
 if(validate){emit("validated",now_ms(),0,0,0);free(clip);return 0;}
 struct lx06_session_record saved={0};
 if(!owner(route,&saved)){emit("error",now_ms(),4,0,0);free(clip);return 4;}
 /* No ambient diagnostic setting can enable text output in this client. */
 unsetenv("LX06_CONTROL_ASR_TRACE");
 lx06_control_asr *asr=lx06_control_asr_open_profile(socket_path,LX06_ASR_QUESTION);
 if(!asr){emit("error",now_ms(),5,0,0);free(clip);return 5;}
 uint64_t started=now_ms(),next=started,checked=started;size_t position=0;
 unsigned status=0;char text[2048],previous[2048]={0};
 while(!stop_signal){
  uint64_t now=now_ms();
  if(now-started>=PROBE_DURATION_MS)break;
  if(now-checked>=100){if(!owner(route,&saved)){status=4;break;}checked=now;}
  lx06_control_asr_reply(asr,7);
  if(now>=next){
   unsigned char pcm[640]={0};
   if(first_start && now-first_start>=delay && position<PROBE_CLIP_BYTES){
    if(!inject_at){inject_at=now;emit("inject",now,0,0,7);}
    memcpy(pcm,clip+position,sizeof(pcm));position+=sizeof(pcm);
   }
   if(last_frame&&now-last_frame>max_gap)max_gap=now-last_frame;last_frame=now;
   if(lx06_control_asr_feed(asr,1,pcm,sizeof(pcm),now)){status=6;break;}
   frame_count++;next+=20;if(next<now-100)next=now;
  }
  int result=lx06_control_asr_poll(asr,text,sizeof(text),now);
  if(result<0){status=7;break;}
  uint64_t tag=0;const char *partial=lx06_control_asr_partial(asr,&tag);
  if(strcmp(previous,partial)){
   snprintf(previous,sizeof(previous),"%s",partial);
   if(*partial){observe_phrase(partial);emit("partial",now,0,xz_text_matches_list(partial,"等一下"),tag);}
  }
  if(result){observe_phrase(text);emit("final_result",now,0,xz_text_matches_list(text,"等一下"),lx06_control_asr_result_reply(asr));}
  (void)poll(NULL,0,2);
 }
 if(stop_signal)status=128U+(unsigned)stop_signal;
 if(!status && position!=PROBE_CLIP_BYTES)status=8;
 emit(status?"error":"end",now_ms(),status,0,7);
 lx06_control_asr_close(asr);free(clip);return status?1:0;
}
