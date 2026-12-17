/* Private local IPC v1. Never print URL frames or snapshot bytes to logs.
 * All integers are explicitly little-endian; never cast wire bytes to a C
 * struct. Public socket and worker socketpair both use SOCK_SEQPACKET.
 * --request stdout is exactly one URL header + URL payload, then EOF.
 */
#ifndef LX06_NATIVE_TTS_IPC_H
#define LX06_NATIVE_TTS_IPC_H
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define NTTS_MAGIC 0x31544e4cU /* wire bytes L N T 1 */
#define NTTS_VERSION 1U
#define NTTS_HEADER_BYTES 32U
#define NTTS_MAX_PAYLOAD 4096U
#define NTTS_MAX_TEXT 512U
#define NTTS_MAX_PACKET (NTTS_HEADER_BYTES+NTTS_MAX_PAYLOAD)
#define NTTS_MAX_SNAPSHOT (96U*1024U)
#define NTTS_DEFAULT_GENERATION 1ULL

enum ntts_type {
    NTTS_WARM=1,NTTS_REQUEST=2,NTTS_ADVANCE=3,NTTS_END=4,
    NTTS_READY=16,NTTS_URL=17,NTTS_STATUS=18,NTTS_POSTED=19,NTTS_CANCEL=20
};
enum ntts_code {
    NTTS_OK=0,NTTS_PROTOCOL=2,NTTS_AFTER_POST_FAILURE=3,
    NTTS_CANCELLED=4,NTTS_UNAVAILABLE=75
};
struct ntts_header {
    uint16_t type;
    uint64_t request_id,generation;
    uint32_t payload_len,code;
};
static inline uint16_t ntts_u16(const unsigned char*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static inline uint32_t ntts_u32(const unsigned char*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static inline uint64_t ntts_u64(const unsigned char*p){return (uint64_t)ntts_u32(p)|((uint64_t)ntts_u32(p+4)<<32);}
static inline void ntts_put16(unsigned char*p,uint16_t n){p[0]=(unsigned char)n;p[1]=(unsigned char)(n>>8);}
static inline void ntts_put32(unsigned char*p,uint32_t n){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(n>>(i*8));}
static inline void ntts_put64(unsigned char*p,uint64_t n){for(unsigned i=0;i<8;i++)p[i]=(unsigned char)(n>>(i*8));}
static inline void ntts_encode(unsigned char*out,const struct ntts_header*h){
    ntts_put32(out,NTTS_MAGIC);ntts_put16(out+4,NTTS_VERSION);ntts_put16(out+6,h->type);
    ntts_put64(out+8,h->request_id);ntts_put64(out+16,h->generation);
    ntts_put32(out+24,h->payload_len);ntts_put32(out+28,h->code);
}
static inline int ntts_decode(const unsigned char*packet,size_t bytes,struct ntts_header*h){
    if(bytes<NTTS_HEADER_BYTES||ntts_u32(packet)!=NTTS_MAGIC||ntts_u16(packet+4)!=NTTS_VERSION)return -1;
    h->type=ntts_u16(packet+6);h->request_id=ntts_u64(packet+8);h->generation=ntts_u64(packet+16);
    h->payload_len=ntts_u32(packet+24);h->code=ntts_u32(packet+28);
    return h->payload_len<=NTTS_MAX_PAYLOAD&&bytes==NTTS_HEADER_BYTES+h->payload_len?0:-1;
}
static inline int ntts_text_valid(const unsigned char*text,size_t bytes){
    if(!bytes||bytes>NTTS_MAX_TEXT)return 0;
    for(size_t i=0;i<bytes;) {
        unsigned c=text[i++];
        if(c<0x80){if(!c||(c<0x20&&c!='\n'&&c!='\t')||c==0x7f)return 0;continue;}
        unsigned need=0,min=0,cp=0;
        if(c>=0xc2&&c<=0xdf){need=1;min=0x80;cp=c&31;}
        else if(c>=0xe0&&c<=0xef){need=2;min=0x800;cp=c&15;}
        else if(c>=0xf0&&c<=0xf4){need=3;min=0x10000;cp=c&7;}else return 0;
        if(bytes-i<need)return 0;
        for(unsigned n=0;n<need;n++){unsigned d=text[i++];if((d&0xc0)!=0x80)return 0;cp=(cp<<6)|(d&63);}
        if(cp<min||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return 0;
    }
    return 1;
}
static inline int ntts_url_valid(const unsigned char*url,size_t bytes){
    const size_t prefix=bytes>=8&&!memcmp(url,"https://",8)?8:bytes>=7&&!memcmp(url,"http://",7)?7:0;
    if(!prefix||bytes<=prefix||bytes>NTTS_MAX_PAYLOAD||url[prefix]=='/'||url[prefix]=='?'||url[prefix]=='#')return 0;
    for(size_t i=0;i<bytes;i++)if(url[i]<=0x20||url[i]==0x7f)return 0;
    return 1;
}
#endif
