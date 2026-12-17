/* Host boundary fixtures, not an acoustic accuracy benchmark. No device I/O. */
#include "question-endpoint-vad.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned checks;
#define CHECK(x) do { checks++; if (!(x)) { \
 fprintf(stderr,"fixture failure line %u: %s\n",(unsigned)__LINE__,#x);exit(1); \
} } while (0)

/* Link wrappers test both allocation failures without changing real sources. */
void *__real_calloc(size_t,size_t);
void *__real_malloc(size_t);
static unsigned fail_calloc,fail_malloc,calloc_calls,malloc_calls;
void *__wrap_calloc(size_t n,size_t size) {
 calloc_calls++;
 if(fail_calloc){fail_calloc--;return NULL;}
 return __real_calloc(n,size);
}
void *__wrap_malloc(size_t n) {
 malloc_calls++;
 if(fail_malloc){fail_malloc--;return NULL;}
 return __real_malloc(n);
}

static struct qev_stamp stamp_at(uint64_t at) {
 struct qev_stamp s={900,1,at,123,16000,160,QEV_LIVE};return s;
}
#ifdef QEV_HOST_TEST
static struct qev_gate normal_gate(void) {
 struct qev_gate g={7,1000,1,1,1,0,0,0,0,0,0};return g;
}
#endif
static void allocation_fixtures(void) {
 unsigned mc=malloc_calls,cc=calloc_calls;
 CHECK(qev_new(0)==NULL);CHECK(qev_new(2)==NULL);CHECK(qev_new(3)==NULL);
 CHECK(malloc_calls==mc&&calloc_calls==cc);
 fail_calloc=1;CHECK(qev_new(1)==NULL);CHECK(!fail_calloc);
 fail_malloc=1;CHECK(qev_new(1)==NULL);CHECK(!fail_malloc);
 qev_free(NULL);qev_begin(NULL,1,1);qev_stats_read(NULL,NULL);
 struct qev_stats stats;qev_stats_read(NULL,&stats);CHECK(stats.turn==0);
 CHECK(!qev_ready(NULL,NULL,1000));
}
static void real_classifier_fixtures(void) {
 qev_endpoint *q=qev_new(1);CHECK(q!=NULL);qev_begin(q,7,1000);
 int16_t pcm[480],copy[480];
 for(unsigned i=0;i<480;i++)pcm[i]=(int16_t)((int)(i%97U)*37-1700);
 memcpy(copy,pcm,sizeof(pcm));
 struct qev_stamp s=stamp_at(2000);
 for(unsigned i=0;i<15;i++) {
  size_t n=i%3U==0?160U:i%3U==1?320U:480U;
  s.samples=(uint32_t)n;s.sequence++;s.available_mono_ms+=30;
  int decision=qev_feed(q,pcm,n,&s,s.available_mono_ms);
  CHECK(decision==0||decision==1);CHECK(!memcmp(pcm,copy,sizeof(pcm)));
 }
 struct qev_stats st;qev_stats_read(q,&st);CHECK(st.real_vad_calls==15);
 CHECK(qev_feed(q,pcm,160,NULL,2500)==-1);
 CHECK(!memcmp(pcm,copy,sizeof(pcm)));qev_stats_read(q,&st);
 CHECK(!st.metadata_valid&&st.frame_code==QEV_NO_METADATA);
 qev_free(q);
}

#ifdef QEV_HOST_TEST
static int step(qev_endpoint*q,struct qev_stamp*s,unsigned dt,int decision) {
 s->sequence++;s->available_mono_ms+=dt;
 return qev_feed_decision_for_test(q,s->samples,s,s->available_mono_ms,decision);
}
static qev_endpoint *tail(unsigned frames,struct qev_stamp *last) {
 qev_endpoint*q=qev_new(1);CHECK(q!=NULL);qev_begin(q,7,1000);
 *last=stamp_at(2290);
 CHECK(qev_feed_decision_for_test(q,160,last,2290,1)==1);
 for(unsigned i=0;i<frames;i++)CHECK(step(q,last,10,0)==0);
 return q;
}
static void stable_tail_fixtures(void) {
 struct qev_stamp s;struct qev_gate g=normal_gate();
 qev_endpoint*q=tail(30,&s);
 CHECK(!qev_ready(q,&g,2599));CHECK(qev_ready(q,&g,2600));
 CHECK(qev_ready(q,&g,2710));CHECK(!qev_ready(q,&g,2711));
 struct qev_stats st;qev_stats_read(q,&st);
 CHECK(st.nonvoice_samples==4800&&st.nonvoice_span_ms==300&&st.voice_seen);
 g.last_partial_mono_ms=999;CHECK(!qev_ready(q,&g,2600));
 g.last_partial_mono_ms=2601;CHECK(!qev_ready(q,&g,2600));
 g.last_partial_mono_ms=0;CHECK(!qev_ready(q,&g,2600));qev_free(q);
 q=tail(28,&s);g=normal_gate();CHECK(!qev_ready(q,&g,2600));
 CHECK(step(q,&s,10,0)==0);CHECK(!qev_ready(q,&g,2600));
 CHECK(step(q,&s,10,0)==0);CHECK(qev_ready(q,&g,2600));qev_free(q);
 /* Thirty 10-ms packets delivered in 30 ms cannot invent 300 ms of quiet. */
 q=tail(0,&s);
 for(unsigned i=0;i<30;i++)CHECK(step(q,&s,1,0)==0);
 CHECK(!qev_ready(q,&g,2600));
 qev_stats_read(q,&st);CHECK(st.nonvoice_samples==4800&&st.nonvoice_span_ms==39);
 qev_free(q);
 /* No known speech => weak/suppressed voice uses the original endpoint. */
 q=qev_new(1);CHECK(q!=NULL);qev_begin(q,7,1000);s=stamp_at(2000);
 for(unsigned i=0;i<60;i++)CHECK(step(q,&s,10,0)==0);
 CHECK(!qev_ready(q,&g,2600));qev_free(q);
}
static void gate_fixtures(void) {
 struct qev_stamp s;struct qev_gate g; qev_endpoint*q=tail(30,&s);
 for(unsigned i=0;i<10;i++) {
  g=normal_gate();
  switch(i){case 0:g.active=0;break;case 1:g.protect=0;break;
   case 2:g.partial_nonempty=0;break;case 3:g.ended=1;break;
   case 4:g.held=1;break;case 5:g.replaying=1;break;
   case 6:g.pending_bytes=1;break;case 7:g.outbox_bytes=1;break;
   case 8:g.partial_pcm_bytes=2;break;case 9:g.partial_pcm_bytes=638;break;}
  CHECK(!qev_ready(q,&g,2600));
 }
 g=normal_gate();g.turn=8;CHECK(!qev_ready(q,&g,2600));
 g=normal_gate();CHECK(qev_ready(q,&g,2600));
 qev_begin(q,8,2600);g.turn=8;g.last_partial_mono_ms=2600;
 CHECK(!qev_ready(q,&g,4200));
 g.turn=7;CHECK(!qev_ready(q,&g,4200));qev_free(q);
}
static void rejected_metadata_fixtures(void) {
 const unsigned expected[]={QEV_NO_METADATA,QEV_NOT_LIVE,QEV_NOT_LIVE,
  QEV_BAD_FORMAT,QEV_BAD_FORMAT,QEV_BAD_FORMAT,QEV_BAD_FORMAT,QEV_BAD_FORMAT,
  QEV_BAD_FORMAT,QEV_BAD_FORMAT,QEV_BAD_TIME,QEV_BAD_TIME,QEV_BAD_TIME,QEV_STALE};
 struct qev_gate g=normal_gate();
 for(unsigned i=0;i<sizeof(expected)/sizeof(expected[0]);i++) {
  struct qev_stamp s;qev_endpoint*q=tail(30,&s);
  s.sequence++;s.available_mono_ms=2600;uint64_t now=2600;size_t n=160;
  const struct qev_stamp *input=&s;
  switch(i){case 0:input=NULL;break;case 1:s.origin=QEV_DEFERRED;break;
   case 2:s.origin=QEV_REPLAY;break;case 3:s.rate=8000;break;
   case 4:s.samples=320;break;case 5:n=159;s.samples=159;break;
   case 6:n=481;s.samples=481;break;case 7:n=0;s.samples=0;break;
   case 8:s.producer_pid=0;break;case 9:s.producer_birth_ticks=0;break;
   case 10:s.available_mono_ms=2601;break;
   case 11:s.available_mono_ms=999;break;
   case 12:s.available_mono_ms=0;break;
   case 13:s.available_mono_ms=2600;now=2721;break;}
  CHECK(qev_feed_decision_for_test(q,n,input,now,0)==-1);
  struct qev_stats st;qev_stats_read(q,&st);
  CHECK(!st.metadata_valid&&!st.voice_seen&&st.frame_code==expected[i]);
  CHECK(!qev_ready(q,&g,now));
  /* Fresh silence after any invalid frame cannot reuse old voiced evidence. */
  s=stamp_at(2800);
  for(unsigned j=0;j<30;j++)CHECK(step(q,&s,10,0)==0);
  CHECK(!qev_ready(q,&g,s.available_mono_ms));qev_free(q);
 }
 /* Consumer time rollback is distinct from producer packet continuity. */
 qev_endpoint*q=qev_new(1);CHECK(q!=NULL);qev_begin(q,7,1000);
 struct qev_stamp s=stamp_at(2000);
 CHECK(qev_feed_decision_for_test(q,160,&s,2050,1)==1);
 s.sequence++;s.available_mono_ms=2010;
 CHECK(qev_feed_decision_for_test(q,160,&s,2049,0)==-1);
 struct qev_stats st;qev_stats_read(q,&st);CHECK(st.frame_code==QEV_BAD_TIME);
 qev_free(q);
}
static void continuity_fixtures(void) {
 struct qev_gate g=normal_gate();
 for(unsigned i=0;i<8;i++) {
  struct qev_stamp s;qev_endpoint*q=tail(30,&s);
  s.sequence++;s.available_mono_ms=2600;
  switch(i){case 0:s.producer_pid++;break;case 1:s.producer_birth_ticks++;break;
   case 2:s.sequence--;break;case 3:s.sequence++;break;
   case 4:s.sequence=0;break;case 5:s.available_mono_ms=2590;break;
   case 6:s.available_mono_ms=2580;break;case 7:s.available_mono_ms=2700;break;}
  uint64_t now=s.available_mono_ms>2590?s.available_mono_ms:2590;
  CHECK(qev_feed_decision_for_test(q,160,&s,now,0)==0);
  struct qev_stats st;qev_stats_read(q,&st);
  CHECK(!st.voice_seen&&st.frame_code==QEV_DISCONTINUITY);
  CHECK(!qev_ready(q,&g,now));
  CHECK(step(q,&s,10,1)==1);
  for(unsigned j=0;j<30;j++)CHECK(step(q,&s,10,0)==0);
  CHECK(qev_ready(q,&g,s.available_mono_ms));qev_free(q);
 }
 qev_endpoint*q=qev_new(1);CHECK(q!=NULL);qev_begin(q,7,1000);
 struct qev_stamp s=stamp_at(2290);s.sequence=UINT64_MAX;
 CHECK(qev_feed_decision_for_test(q,160,&s,2290,1)==1);
 s.sequence=0;s.available_mono_ms+=10;
 CHECK(qev_feed_decision_for_test(q,160,&s,2300,0)==0);
 struct qev_stats st;qev_stats_read(q,&st);
 CHECK(!st.voice_seen&&st.frame_code==QEV_DISCONTINUITY);qev_free(q);
 /* Same publication time cannot be repeated as newly available audio. */
 q=tail(0,&s);
 for(unsigned i=0;i<100;i++) {
  s.sequence++;CHECK(qev_feed_decision_for_test(q,160,&s,2290,0)==0);
 }
 CHECK(!qev_ready(q,&g,2600));qev_free(q);
}
static void classifier_error_fixtures(void) {
 struct qev_stamp s;qev_endpoint*q=tail(30,&s);s.sequence++;s.available_mono_ms+=10;
 CHECK(qev_feed_decision_for_test(q,160,&s,2600,-1)==-1);
 struct qev_stats st;qev_stats_read(q,&st);
 CHECK(!st.voice_seen&&!st.metadata_valid&&st.frame_code==QEV_CLASSIFIER_ERROR);
 CHECK(qev_feed_decision_for_test(q,160,&s,2600,2)==-1);
 int16_t pcm[160]={0};qev_begin(q,7,1000);
 CHECK(qev_feed(q,NULL,160,&s,2600)==-1);
 qev_stats_read(q,&st);CHECK(st.frame_code==QEV_BAD_FORMAT);
 CHECK(qev_feed(NULL,pcm,160,&s,2600)==-1);qev_free(q);
}
#endif

int main(void) {
 allocation_fixtures();real_classifier_fixtures();
#ifdef QEV_HOST_TEST
 stable_tail_fixtures();gate_fixtures();rejected_metadata_fixtures();
 continuity_fixtures();classifier_error_fixtures();
#endif
 printf("{\"passed\":true,\"assertions\":%u,\"acoustic_accuracy_measured\":false}\n",checks);
 return 0;
}
