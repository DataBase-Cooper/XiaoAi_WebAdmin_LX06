/* edge-tts 7.4.2 client protocol, C port for ARM Linux.
 * Based on rany2/edge-tts (LGPL-3.0), see LICENSE and generate.py.
 * Only the public read-aloud service is used. No user cookie or account input. */
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <time.h>
#include "tables.h"
static uint32_t rr(uint32_t n,unsigned s){return (n>>s)|(n<<(32-s));}
static uint32_t s0(uint32_t x){return rr(x,7)^rr(x,18)^(x>>3);}
static uint32_t s1(uint32_t x){return rr(x,17)^rr(x,19)^(x>>10);}
static void rounds(uint32_t h[8], uint32_t *w,int first){
    const uint32_t *k=first?ed_SHA256_BLOCK_CONSTANTS:ed_SHA256_ROUND_CONSTANTS;
    const uint32_t *v=first?ed_SHA256_STATE:h;
    uint32_t a=v[0],b=v[1],c=v[2],d=v[3],e=v[4],f=v[5],g=v[6],x=v[7];
    for(int i=first?14:0;i<64;i++){
        if(i>=(first?31:16))w[i]=s1(w[i-2])+w[i-7]+s0(w[i-15])+w[i-16];
        uint32_t t=x+(rr(e,6)^rr(e,11)^rr(e,25))+(g^(e&(f^g)))+k[i]+w[i];
        uint32_t m=(rr(a,2)^rr(a,13)^rr(a,22))+((a&b)|(c&(a|b)));
        x=g;g=f;f=e;e=d+t;d=c;c=b;b=a;a=t+m;
    }
    h[0]+=a;h[1]+=b;h[2]+=c;h[3]+=d;h[4]+=e;h[5]+=f;h[6]+=g;h[7]+=x;
}
static void puthex(char *to,const void *raw,size_t len){
    const unsigned char *p=raw;
    for(size_t i=0;i<len;i++){to[i*2]="0123456789ABCDEF"[p[i]>>4];to[i*2+1]="0123456789ABCDEF"[p[i]&15];}
    to[len*2]=0;
}
static uint32_t be_word(const unsigned char *p){
    return (uint32_t)p[0]<<24|(uint32_t)p[1]<<16|(uint32_t)p[2]<<8|p[3];
}
static int edge_header(char out[82],time_t now){
    uint64_t tick=(uint64_t)now+11644473600ULL;
    unsigned char raw[64]={0};uint32_t w[64]={0},h[8];
    int n=snprintf((char*)raw+1,63,"%llu%s",(unsigned long long)((tick-tick%300)*10000000ULL),ed_client);
    if(n<7||n>61)return -1;
    memcpy(h,ed_SHA256_INITIAL,sizeof h);
    w[14]=be_word(raw);w[15]=be_word(raw+4);
    for(int i=16;i<30;i++){
        w[i]=ed_SHA256_SCHEDULE[i-16]+(s1(w[i-2])^(i==16?ed_SHA256_SIGMA1_ADJUSTMENT:0))+w[i-7]
            +(s0(w[i-15])^(i==29?ed_SHA256_SIGMA0_ADJUSTMENT:0));
    }
    w[30]=s1(w[28])+w[23]+s0(w[15])+w[14]+ed_SHA256_ADJUSTMENT-ed_SHA256_ROUND_CONSTANTS[14];
    rounds(h,w,1);
    unsigned char pad[64]={0};memcpy(pad,raw+8,n-7);pad[n-7]=128;
    pad[62]=(57+n)>>5;pad[63]=(57+n)*8;
    for(int i=0;i<16;i++)w[i]=be_word(pad+4*i);
    rounds(h,w,0);
    for(int i=0;i<8;i++)h[i]=__builtin_bswap32(h[i]); /* ARM little endian */
    uint32_t key[2]={h[0]|1,h[1]|1},factor[2]={key[0]*ed_CS64_FACTOR,key[1]*ed_CS64_FACTOR};
    uint32_t x[30],y[30],acc=0,last=0,state=0,sum=0;
    for(int i=0;i<14;i++){x[i]=ed_CS64_COEFFICIENTS[i*2]*factor[i%2];y[i]=ed_CS64_COEFFICIENTS[i*2+1];}
    int end=14+2*((n+8)/8);
    for(int i=14;i<end;i++){
        uint32_t word;memcpy(&word,raw+4*(i-14),4);
        x[i]=word*key[i%2];y[i]=rr(word,16)*(i%2?0xc31713dbU:0xef0569fbU);
    }
    x[14]+=ed_CS64_ADJUSTMENT0*factor[0];y[14]+=ed_CS64_ADJUSTMENT1;
    const uint32_t mul[]={0xcf98b111U,0x87085b9fU,0x12ceb96dU,0x257e1d83U,0xa27416f5U,0xd38396ffU,0x7c932b89U,0xbfa49f69U};
    for(int i=0;i<end;i++){
        uint32_t q=rr(x[i]+y[i],16)*(i%2?0x1881ce3cU:0x76f50f34U);
        last=rr(q,16)*(i%2?0x35bd1ec9U:0xc3efea97U)+q;
        acc+=last;state=state*key[i%2]+x[i];
        for(int j=0;j<4;j++)state=rr(state,16)*mul[(i%2)*4+j];
        sum+=state;
    }
    uint32_t result[2]={last^state,acc^sum};
    puthex(out,result,8);out[16]='-';puthex(out+17,h,sizeof h);
    return 0;
}
