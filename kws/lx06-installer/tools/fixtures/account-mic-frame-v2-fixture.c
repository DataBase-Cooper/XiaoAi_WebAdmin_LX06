/* Strict wire/parser boundary fixtures, synthetic PCM only. */
#include "account-mic-frame-v2.h"
#include <stdio.h>
#include <stdlib.h>
static unsigned checks;
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"frame fixture line %u\n",(unsigned)__LINE__);exit(1);}}while(0)
struct sink {unsigned calls,fail_at;uint64_t expected_seq;};
static int receive(const struct lxaf_view*v,void*arg){
 struct sink*s=arg;CHECK(v->stamp.sequence==s->expected_seq++);
 CHECK(v->stamp.producer_pid==123&&v->stamp.producer_birth_ticks==900);
 CHECK(v->stamp.rate==16000&&v->bytes==(size_t)v->stamp.samples*2);
 for(size_t i=0;i<v->bytes;i++)CHECK(v->pcm[i]==(unsigned char)(i*17U+3U));
 s->calls++;return s->fail_at&&s->calls==s->fail_at?-1:0;
}
static size_t packet(unsigned char*wire,uint64_t seq,uint32_t samples){
 unsigned char pcm[LXAF_MAX_PCM];for(size_t i=0;i<sizeof(pcm);i++)pcm[i]=(unsigned char)(i*17U+3U);
 struct qev_stamp stamp={900,seq,1000+seq*10,123,16000,samples,QEV_LIVE};
 size_t n=lxaf_encode(wire,LXAF_MAX_RECORD,&stamp,pcm,(size_t)samples*2);CHECK(n==LXAF_HEADER+(size_t)samples*2);return n;
}
int main(void){
 unsigned char wire[LXAF_MAX_RECORD],original[LXAF_MAX_RECORD];size_t n=packet(wire,1,160);
 memcpy(original,wire,n);struct lxaf_view view;
 CHECK(!lxaf_decode(wire,n,&view));CHECK(view.stamp.sequence==1&&view.stamp.available_mono_ms==1010);
 CHECK(lxaf_decode(wire,n-1,&view)<0);CHECK(lxaf_decode(wire,n+1,&view)<0);
 for(size_t chunk=1;chunk<=n;chunk++){
  struct lxaf_stream parser={0};struct sink sink={0,0,1};size_t at=0;
  while(at<n){size_t take=n-at;if(take>chunk)take=chunk;CHECK(!lxaf_stream_feed(&parser,wire+at,take,receive,&sink));at+=take;}
  CHECK(sink.calls==1&&!lxaf_stream_end(&parser));CHECK(!memcmp(wire,original,n));
 }
 for(size_t cut=1;cut<n;cut++){
  struct lxaf_stream parser={0};struct sink sink={0,0,1};
  CHECK(!lxaf_stream_feed(&parser,wire,cut,receive,&sink));CHECK(lxaf_stream_end(&parser)<0);CHECK(!sink.calls);
 }
 const size_t offsets[]={0,4,6,8,12,16,28};
 for(unsigned i=0;i<sizeof(offsets)/sizeof(offsets[0]);i++){
  memcpy(wire,original,n);
  if(offsets[i]>=24&&offsets[i]!=28)memset(wire+offsets[i],0,offsets[i]>=32?8:4);
  else wire[offsets[i]]^=0x7f;
  CHECK(lxaf_decode(wire,n,&view)<0);
  struct lxaf_stream parser={0};struct sink sink={0,0,1};
  CHECK(lxaf_stream_feed(&parser,wire,n,receive,&sink)<0);CHECK(!sink.calls);
  CHECK(lxaf_stream_feed(&parser,original,n,receive,&sink)<0);
 }
 /* Metadata cannot authorize dropping a structurally complete PCM record. */
 const size_t metadata_offsets[]={20,24,32,48};
 for(unsigned i=0;i<sizeof(metadata_offsets)/sizeof(metadata_offsets[0]);i++){
  memcpy(wire,original,n);memset(wire+metadata_offsets[i],0,metadata_offsets[i]>=32?8:4);
  CHECK(!lxaf_decode(wire,n,&view));CHECK(!memcmp(view.pcm,original+LXAF_HEADER,320));
 }
 unsigned char batch[LXAF_MAX_RECORD*3];size_t total=0;
 total+=packet(batch+total,1,160);total+=packet(batch+total,2,320);total+=packet(batch+total,3,480);
 struct lxaf_stream parser={0};struct sink sink={0,0,1};
 CHECK(!lxaf_stream_feed(&parser,batch,total,receive,&sink));CHECK(sink.calls==3);
 CHECK(!lxaf_stream_end(&parser));
 memset(&parser,0,sizeof(parser));sink=(struct sink){0,2,1};
 CHECK(lxaf_stream_feed(&parser,batch,total,receive,&sink)<0);CHECK(sink.calls==2&&parser.failed);
 struct qev_stamp invalid={900,1,1000,123,16000,160,QEV_LIVE};unsigned char pcm[320]={0};
 CHECK(!lxaf_encode(wire,100,&invalid,pcm,sizeof(pcm)));
 CHECK(!lxaf_encode(wire,sizeof(wire),&invalid,pcm,319));
 invalid.samples=UINT32_MAX;CHECK(!lxaf_encode(wire,sizeof(wire),&invalid,pcm,320));
 invalid.samples=160;invalid.origin=99;CHECK(!lxaf_encode(wire,sizeof(wire),&invalid,pcm,320));
 CHECK(lxaf_stream_end(NULL)<0);CHECK(lxaf_decode(NULL,0,&view)<0);
 printf("{\"passed\":true,\"assertions\":%u,\"synthetic_pcm_only\":true}\n",checks);return 0;
}
