/* Independent supervisor/broker capability protocol. Explicit LE, no secrets.
 * READY requires an actual worker NTTS_READY plus authorized session WARM.
 * WITHDRAW carries that same complete old tuple before worker teardown.
 */
#ifndef LX06_NATIVE_BROKER_SUPERVISION_WIRE_H
#define LX06_NATIVE_BROKER_SUPERVISION_WIRE_H
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#define NBS_SUPERVISION_BYTES 64U
enum nbs_supervision_kind {NBS_READY=1,NBS_WITHDRAW=2,NBS_FAILURE=3};
struct nbs_supervision_state {
 uint32_t kind,mico_pid,broker_pid;
 uint64_t mico_birth,factory_generation,broker_birth,capability_generation;
 uint32_t worker_pid;
 uint64_t worker_birth;
};
static inline uint32_t nbs_u32(const unsigned char*p){return(uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static inline uint64_t nbs_u64(const unsigned char*p){return(uint64_t)nbs_u32(p)|((uint64_t)nbs_u32(p+4)<<32);}
static inline void nbs_put32(unsigned char*p,uint32_t n){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(n>>(i*8));}
static inline void nbs_put64(unsigned char*p,uint64_t n){for(unsigned i=0;i<8;i++)p[i]=(unsigned char)(n>>(i*8));}
static inline int nbs_valid(const struct nbs_supervision_state*s){
 return s&&(s->kind==NBS_READY||s->kind==NBS_WITHDRAW||s->kind==NBS_FAILURE)&&
  s->mico_pid>1&&s->mico_pid<=INT32_MAX&&s->broker_pid>1&&s->broker_pid<=INT32_MAX&&s->worker_pid>1&&s->worker_pid<=INT32_MAX&&
  s->mico_birth&&s->factory_generation&&s->broker_birth&&s->capability_generation&&s->worker_birth;
}
static inline int nbs_encode(unsigned char*wire,size_t n,const struct nbs_supervision_state*s){
 if(!wire||n!=NBS_SUPERVISION_BYTES||!nbs_valid(s))return -1;
 memcpy(wire,"NBS1",4);nbs_put32(wire+4,s->kind);nbs_put32(wire+8,s->mico_pid);nbs_put32(wire+12,s->broker_pid);
 nbs_put64(wire+16,s->mico_birth);nbs_put64(wire+24,s->factory_generation);nbs_put64(wire+32,s->broker_birth);
 nbs_put64(wire+40,s->capability_generation);nbs_put32(wire+48,s->worker_pid);nbs_put32(wire+52,0);nbs_put64(wire+56,s->worker_birth);return 0;
}
static inline int nbs_decode(const unsigned char*wire,size_t n,struct nbs_supervision_state*out){
 if(!wire||!out||n!=NBS_SUPERVISION_BYTES||memcmp(wire,"NBS1",4)||nbs_u32(wire+52))return -1;
 struct nbs_supervision_state s={nbs_u32(wire+4),nbs_u32(wire+8),nbs_u32(wire+12),nbs_u64(wire+16),nbs_u64(wire+24),nbs_u64(wire+32),nbs_u64(wire+40),nbs_u32(wire+48),nbs_u64(wire+56)};
 if(!nbs_valid(&s))return -1;
 *out=s;return 0;
}
#endif
