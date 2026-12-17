/* Independent experiment wire contract. C/C++ compatible, explicit LE32/64.
 * A CANDIDATE is NOT snapshot-captured, atomic, authenticated SDK or READY.
 * S is a one-shot RAM snapshot request; V subscribes only to these metadata.
 */
#ifndef LX06_NATIVE_CONFIG_LIFECYCLE_WIRE_H
#define LX06_NATIVE_CONFIG_LIFECYCLE_WIRE_H
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#define NAS_LIFECYCLE_BYTES 32U
enum nas_lifecycle_kind {
 NAS_LC_CANDIDATE=1,NAS_LC_CONFIG_INVALID=2,NAS_LC_FACTORY_INVALID=3,NAS_LC_EXPLICIT_INVALID=4
};
struct nas_lifecycle_state {uint32_t kind,mico_pid;uint64_t birth_ticks,factory_generation;};
static inline uint32_t nas_lc_u32(const unsigned char*p){return(uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static inline uint64_t nas_lc_u64(const unsigned char*p){return(uint64_t)nas_lc_u32(p)|((uint64_t)nas_lc_u32(p+4)<<32);}
static inline void nas_lc_put32(unsigned char*p,uint32_t n){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(n>>(i*8));}
static inline void nas_lc_put64(unsigned char*p,uint64_t n){for(unsigned i=0;i<8;i++)p[i]=(unsigned char)(n>>(i*8));}
static inline int nas_lc_valid(const struct nas_lifecycle_state*s){return s&&s->kind>=1&&s->kind<=4&&s->mico_pid>1&&s->birth_ticks&&s->factory_generation;}
static inline int nas_lc_encode(unsigned char*out,size_t n,const struct nas_lifecycle_state*s){
 if(!out||n!=NAS_LIFECYCLE_BYTES||!nas_lc_valid(s))return -1;
 memcpy(out,"NAS1",4);nas_lc_put32(out+4,s->kind);nas_lc_put32(out+8,s->mico_pid);nas_lc_put32(out+12,0);
 nas_lc_put64(out+16,s->birth_ticks);nas_lc_put64(out+24,s->factory_generation);return 0;
}
static inline int nas_lc_decode(const unsigned char*wire,size_t n,struct nas_lifecycle_state*out){
 if(!wire||!out||n!=NAS_LIFECYCLE_BYTES||memcmp(wire,"NAS1",4)||nas_lc_u32(wire+12))return -1;
 struct nas_lifecycle_state s={nas_lc_u32(wire+4),nas_lc_u32(wire+8),nas_lc_u64(wire+16),nas_lc_u64(wire+24)};
 if(!nas_lc_valid(&s))return -1;
 *out=s;return 0;
}
#endif
