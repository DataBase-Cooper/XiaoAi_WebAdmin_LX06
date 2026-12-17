/* Account-only experimental wire format. Explicit little endian, no packed
 * C structs. available_mono_ms is post-DNN availability, NOT ADC capture.
 * Old LXA1/raw consumers are selected separately and remain unchanged.
 */
#ifndef LX06_ACCOUNT_MIC_FRAME_V2_H
#define LX06_ACCOUNT_MIC_FRAME_V2_H
#include "question-endpoint-vad.h"
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define LXAF_MAGIC UINT32_C(0x3241584c)
#define LXAF_HEADER 56U
#define LXAF_MAX_PCM 960U
#define LXAF_MAX_RECORD (LXAF_HEADER+LXAF_MAX_PCM)
struct lxaf_view {struct qev_stamp stamp;const unsigned char *pcm;size_t bytes;};
struct lxaf_stream {unsigned char wire[LXAF_MAX_RECORD];size_t used,expected;unsigned failed;};
typedef int (*lxaf_receiver)(const struct lxaf_view *,void *);
static inline uint16_t lxaf_u16(const unsigned char*p){return (uint16_t)((unsigned)p[0]|((unsigned)p[1]<<8));}
static inline uint32_t lxaf_u32(const unsigned char*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static inline uint64_t lxaf_u64(const unsigned char*p){return (uint64_t)lxaf_u32(p)|((uint64_t)lxaf_u32(p+4)<<32);}
static inline void lxaf_put16(unsigned char*p,uint16_t v){p[0]=(unsigned char)v;p[1]=(unsigned char)(v>>8);}
static inline void lxaf_put32(unsigned char*p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(v>>(8*i));}
static inline void lxaf_put64(unsigned char*p,uint64_t v){for(unsigned i=0;i<8;i++)p[i]=(unsigned char)(v>>(8*i));}
static inline int lxaf_header(const unsigned char*p,size_t n,struct lxaf_view*v){
 if(!p||!v||n<LXAF_HEADER||lxaf_u32(p)!=LXAF_MAGIC||lxaf_u16(p+4)!=2||
    lxaf_u16(p+6)!=LXAF_HEADER||lxaf_u32(p+28))return -1;
 uint32_t samples=lxaf_u32(p+16),origin=lxaf_u32(p+20);
 if(lxaf_u32(p+12)!=16000||(samples!=160&&samples!=320&&samples!=480)||
    lxaf_u32(p+8)!=LXAF_HEADER+samples*2)return -1;
 /* Metadata validity belongs to qev, separately from PCM framing. Missing
  * identity/time or an unknown origin must retain every framed PCM byte and
  * the original endpoint; it must not silently delete the user's speech. */
 v->stamp.producer_birth_ticks=lxaf_u64(p+32);v->stamp.sequence=lxaf_u64(p+40);
 v->stamp.available_mono_ms=lxaf_u64(p+48);v->stamp.producer_pid=lxaf_u32(p+24);
 v->stamp.rate=16000;v->stamp.samples=samples;v->stamp.origin=origin;
 v->pcm=p+LXAF_HEADER;v->bytes=(size_t)samples*2;return 0;
}
static inline int lxaf_decode(const unsigned char*p,size_t n,struct lxaf_view*v){
 if(lxaf_header(p,n,v)||n!=LXAF_HEADER+v->bytes)return -1;
 return 0;
}
static inline size_t lxaf_encode(unsigned char*out,size_t cap,const struct qev_stamp*s,const void*pcm,size_t bytes){
 if(!out||!s||!pcm||s->rate!=16000||(s->samples!=160&&s->samples!=320&&s->samples!=480)||
    bytes!=(size_t)s->samples*2||cap<LXAF_HEADER+bytes||!s->producer_pid||
    !s->producer_birth_ticks||!s->available_mono_ms||
    (s->origin!=QEV_LIVE&&s->origin!=QEV_DEFERRED&&s->origin!=QEV_REPLAY))return 0;
 lxaf_put32(out,LXAF_MAGIC);lxaf_put16(out+4,2);lxaf_put16(out+6,LXAF_HEADER);
 lxaf_put32(out+8,(uint32_t)(LXAF_HEADER+bytes));lxaf_put32(out+12,s->rate);
 lxaf_put32(out+16,s->samples);lxaf_put32(out+20,s->origin);lxaf_put32(out+24,s->producer_pid);
 lxaf_put32(out+28,0);lxaf_put64(out+32,s->producer_birth_ticks);lxaf_put64(out+40,s->sequence);
 lxaf_put64(out+48,s->available_mono_ms);memcpy(out+LXAF_HEADER,pcm,bytes);return LXAF_HEADER+bytes;
}
/* Strict bounded stream parser. Truncation/malformed framing is terminal for
 * this explicitly selected format. Never scan arbitrary PCM for a magic value. */
static inline int lxaf_stream_feed(struct lxaf_stream*s,const void*data,size_t n,lxaf_receiver receiver,void*user){
 if(!s||s->failed||(!data&&n)||!receiver)return -1;
 const unsigned char*p=data;
 while(n){
  size_t wanted=s->expected?s->expected:LXAF_HEADER;
  if(wanted>s->used){
   size_t take=wanted-s->used;if(take>n)take=n;
   memcpy(s->wire+s->used,p,take);s->used+=take;p+=take;n-=take;
  }
  if(!s->expected&&s->used==LXAF_HEADER){
   struct lxaf_view view;
   if(lxaf_header(s->wire,s->used,&view)){s->failed=1;return -1;}
   s->expected=LXAF_HEADER+view.bytes;
  }
  if(s->expected&&s->used==s->expected){
   struct lxaf_view view;
   if(lxaf_decode(s->wire,s->used,&view)||receiver(&view,user)){s->failed=1;return -1;}
   s->used=s->expected=0;
  }
 }
 return 0;
}
static inline int lxaf_stream_end(const struct lxaf_stream*s){return !s||s->failed||s->used?-1:0;}
#endif
