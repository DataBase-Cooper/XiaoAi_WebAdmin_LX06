/* The running kernel can be an earlier official build, or a repack of
 * the released kernel. Never replace it with the OTA's kernel on board 1. */
#include "../unified/zlibinc/zlib.h"
#include <openssl/sha.h>

static uint32_t b1_u32(const unsigned char *b) {
  return (uint32_t)b[0] | (uint32_t)b[1]<<8 | (uint32_t)b[2]<<16 | (uint32_t)b[3]<<24;
}

static int b1_gzip(const unsigned char *data, unsigned len, const char *banner,
                   unsigned char digest[32], int64_t deadline) {
  z_stream z={0};
  unsigned char out[16384+512];
  size_t keep=0,match=banner?strlen(banner):0;
  int seen=0,ok=0;
  ota_sha sum;
  ota_sha_init(&sum);
  z.next_in=(Bytef *)data;
  z.avail_in=len;
  if (inflateInit2(&z,15+16)!=Z_OK) return 0;
  while (lk_now_ms()<deadline) {
    z.next_out=out+keep;z.avail_out=16384;
    int rc=inflate(&z,Z_NO_FLUSH);
    size_t got=16384-z.avail_out;
    if ((rc!=Z_OK && rc!=Z_STREAM_END) || z.total_out>32U*1024*1024) break;
    if (z.total_out==got && (banner ? (got<64 || memcmp(out+56,"ARMd",4))
                                    : (got<6 || memcmp(out,"07070",5)))) break;
    ota_sha_update(&sum,out+keep,got);
    if (match && memmem(out,keep+got,banner,match)) seen=1;
    if (rc==Z_STREAM_END) {
      /* Some vendor boot images include zero fill in kernel_size. The
       * gzip trailer (including CRC) was validated by inflate above. */
      ok=(!banner || seen) && z.avail_in<2048;
      for (unsigned i=0;ok && i<z.avail_in;i++) if (z.next_in[i]) ok=0;
      break;
    }
    if (!got) break;
    size_t tail=keep+got<match?keep+got:match;
    memmove(out,out+keep+got-tail,tail);
    keep=tail;
  }
  inflateEnd(&z);
  ota_sha_final(&sum,digest);
  return ok;
}

static int b1_matching_tree(const unsigned char *dt,unsigned n,int board) {
  if (n<12 || memcmp(dt,"AML_",4) || b1_u32(dt+4)!=2) return 0;
  unsigned count=b1_u32(dt+8);
  if (!count || count>32 || 12+count*56>n) return 0;
  int found=0;
  for (unsigned i=0;i<count;++i) {
    const unsigned char *entry=dt+12+i*56;
    unsigned off=b1_u32(entry+48),len=b1_u32(entry+52);
    if (off<12+count*56 || off>n || len<112 || len>n-off) return 0;
    const unsigned char *tree=dt+off;
    if (memcmp(tree,"\xd0\x0d\xfe\xed",4)) return 0;
    uint32_t size=__builtin_bswap32(b1_u32(tree+4));
    if (size<112 || size>len) return 0;
    if (!memcmp(entry,"oaix  im",8) && !memcmp(entry+16,"60xl",4) &&
        !memcmp(entry+32,board==9?" 20v":" 10v",4) && memmem(tree,size,board==9?"xiaomi_lx06_v02":"xiaomi_lx06_v01",16)) found++;
  }
  return found==1;
}

static int b1_running_image(const unsigned char *b,int64_t deadline,int board) {
  /* Legacy Android boot v0 with an AML multi-DTB second stage. */
  if (memcmp(b,"ANDROID!",8) || b1_u32(b+36)!=2048 || b1_u32(b+40) || b1_u32(b+44) ||
      b1_u32(b+12)!=0x1080000 || b1_u32(b+20)!=0x1000000 ||
      b1_u32(b+28)!=0xf00000 || b1_u32(b+32)!=256) return 0;
  for (unsigned i=48;i<2048;i++)
    if ((i<576 || i>=596) && b[i]) return 0;
  unsigned offset=2048,sz[3];
  const unsigned char *part[3];
  SHA_CTX id;
  unsigned char android_id[SHA_DIGEST_LENGTH],kernel[32],ramdisk[32],dt[32];
  SHA1_Init(&id);
  for (unsigned i=0;i<3;i++) {
    sz[i]=b1_u32(b+8+i*8);
    if (!sz[i] || sz[i]>OTA_BOOT_SLOT_MIN_BYTES-offset) return 0;
    part[i]=b+offset;
    SHA1_Update(&id,part[i],sz[i]);
    SHA1_Update(&id,b+8+i*8,4);
    offset+=(sz[i]+2047U)&~2047U;
  }
  SHA1_Final(android_id,&id);
  /* Android's ID checks content consistency, not publisher authenticity. */
  if (!b1_matching_tree(part[2],sz[2],board)) return 0;
  FILE *f=fopen("/proc/version","r");
  char banner[512];
  if (!f) return 0;
  int valid=fgets(banner,sizeof(banner),f) && strchr(banner,'\n') &&
            !strncmp(banner,"Linux version 4.9.61 ",21) && fgetc(f)==EOF && !ferror(f);
  fclose(f);
  if (!valid || !b1_gzip(part[0],sz[0],banner,kernel,deadline) ||
      !b1_gzip(part[1],sz[1],NULL,ramdisk,deadline)) return 0;
  if (!memcmp(android_id,b+576,sizeof(android_id))) return 1;
  /* A known repack retains the old Android ID. Pin all component digests. */
  ota_sha sum;
  ota_sha_init(&sum);ota_sha_update(&sum,part[2],sz[2]);ota_sha_final(&sum,dt);
  return ota_sha_matches(kernel,"9241b2d7dfb0a064d50defad0c13bcca978efb9e42a44654de68c3ac138e045d") &&
         ota_sha_matches(ramdisk,"2447daaf89b9996275b4093712e5d96b627a0e2bf413448fa559fd84cce24655") &&
         ota_sha_matches(dt,"ef6e5b9de4a1ad01d03c1ea43c93fec66da9d12fc264ded496154a995864c0a0");
}
