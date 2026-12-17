/* Private CLI. Never expose signing or local credential generation over Web88. */
#pragma push_macro("CONF")
#undef CONF
#include <openssl/ec.h>
#include <openssl/ecdsa.h>
#include <openssl/pem.h>
#include <openssl/obj_mac.h>
#include <openssl/rand.h>
#include <openssl/sha.h>
#pragma pop_macro("CONF")
#define MARKET_KEY "/data/lx06/market-device-v2.pem"

static void market_hex(const unsigned char *b,size_t n){
  for(size_t i=0;i<n;i++)printf("%02x",(unsigned)b[i]);
}
/* The signer binds the signed identifiers to a fresh local Xiaomi check.
 * This is not a Xiaomi-issued attestation. The server still verifies enrollment. */
static int market_id_matches(const char *id,const char *prefix,const char *expected){
  char input[96],hex[65];
  unsigned char digest[32];
  if(!*id || strlen(id)>20 || *id=='0' || id[strspn(id,"0123456789")] || !strcmp(id,"4294967295"))return 0;
  int n=snprintf(input,sizeof input,"%s%s",prefix,id);
  if(n<=0 || (size_t)n>=sizeof input || !SHA256((unsigned char*)input,n,digest))return 0;
  for(int i=0;i<32;i++)snprintf(hex+2*i,3,"%02x",digest[i]);
  return !memcmp(expected,hex,64);
}
static int market_verify_login(const char *ids){
  if(ids[64]!='|')return 15;
  FILE *f=popen(
    "export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C\n"
    "exec 2>/dev/null\n"
    /* Only retry a missing response. An explicit rejection or a failed
     * command printing 'valid' must never authorize the request. */
    "for attempt in 1 2; do\n"
    "  status=$(timeout -t 5 matool_check_registration_status); rc=$?\n"
    "  if [ -n \"$status\" ]; then\n"
    "    [ \"$rc\" = 0 ] && [ \"$status\" = valid ] || exit 14\n"
    "    break\n"
    "  fi\n"
    "  [ \"$attempt\" = 1 ] || exit 32\n"
    "done\n"
    "read_ids() {\n"
    "    uid=$(timeout -t 2 matool_get_super_admin) && [ -n \"$uid\" ] &&\n"
    "    did=$(timeout -t 2 matool_get_miot_did) && [ -n \"$did\" ] &&\n"
    "    model=$(micocfg_model) && [ -n \"$model\" ] &&\n"
    "    configured=$(micocfg_is_config_done) && [ -n \"$configured\" ] &&\n"
    "    local_uid=$(micocfg_uid) && [ -n \"$local_uid\" ] &&\n"
    "    local_did=$(micocfg_miot_did) && [ -n \"$local_did\" ]\n"
    "}\n"
    "read_ids || read_ids || exit 34\n"
    "set -e\n"
    /* Market identity only, independent of OTA/USB hardware eligibility. */
    "case \"$model\" in LX06|L06A) ;; *) exit 15;; esac\n"
    "[ \"$configured\" = yes ]\n"
    "[ \"$local_uid\" = \"$uid\" ]\n"
    "[ \"$local_did\" = \"$did\" ]\n"
    "printf '%s %s' \"$uid\" \"$did\"", "r");
  if(!f)return 15;
  char buf[64];
  size_t n=fread(buf,1,sizeof buf,f);
  int failed=ferror(f),status=pclose(f);
  if(status!=-1 && WIFEXITED(status) && (WEXITSTATUS(status)==14 || WEXITSTATUS(status)==32 || WEXITSTATUS(status)==34))
    return WEXITSTATUS(status);
  if(status || failed || !n || n==sizeof buf || memchr(buf,0,n))return 15;
  buf[n]=0;
  char *did=strchr(buf,' ');
  if(!did)return 15;
  *did++=0;
  if(!market_id_matches(buf,"lx06-market-account-v1:",ids) ||
     !market_id_matches(did,"lx06-market-speaker-v2:",ids+65))return 15;
  return 0;
}
int webd_market_cli(const char *mode){
  if(geteuid()!=0)return 1;
  umask(077);
  if(!strcmp(mode,"--market-init")){
    unsigned char bytes[22];
    if(!RAND_bytes(bytes,sizeof bytes))return 1;
    /* 43 URL-safe characters, matching the existing bearer format. */
    market_hex(bytes,21);
    printf("%x\n",(unsigned)(bytes[21]&15));
    return 0;
  }
  if(!strcmp(mode,"--market-enroll")){
    execl("/bin/sh","sh","-c",ww_market_script,"lx06","enroll","{}",(char*)NULL);
    return 1;
  }
  if(!strcmp(mode,"--market-verify")){
    char ids[130];
    if(fread(ids,1,sizeof ids,stdin)!=129 || ferror(stdin))return 15;
    return market_verify_login(ids);
  }
  int enroll=!strcmp(mode,"--market-public");
  if(!enroll && strcmp(mode,"--market-sign"))return 1;
  int fd=open(MARKET_KEY,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
  EC_KEY *key=NULL;
  if(fd<0 && errno==ENOENT && enroll){
    key=EC_KEY_new_by_curve_name(NID_X9_62_prime256v1);
    if(!key || !EC_KEY_generate_key(key))return 1;
    fd=open(MARKET_KEY,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0)return 1;
    FILE *f=fdopen(fd,"w");
    if(!f || !PEM_write_ECPrivateKey(f,key,NULL,NULL,0,NULL,NULL) ||
       fflush(f) || fsync(fd) || fclose(f)){unlink(MARKET_KEY);return 1;}
  } else {
    LX06_STATBUF st;
    if(fd<0 || LX06_FSTAT(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid ||
       (st.st_mode&077) || st.st_nlink!=1 || st.st_size>1024)return 1;
    FILE *f=fdopen(fd,"r");
    if(!f)return 1;
    key=PEM_read_ECPrivateKey(f,NULL,NULL,NULL);
    fclose(f);
  }
  if(!key || !EC_KEY_check_key(key))return 1;
  if(enroll){
    unsigned char out[65],*pub=out;
    if(i2o_ECPublicKey(key,NULL)!=65 || i2o_ECPublicKey(key,&pub)!=65)return 1;
    market_hex(out,65);
  } else {
    unsigned char data[768],nonce[16],digest[32],signature[96];
    unsigned int len=0;
    size_t n=fread(data,1,650,stdin);
    /* LX06v2|keyid|account|speaker|... (all three digests are 64 hex digits). */
    if(n<=201 || n>=650 || ferror(stdin) || memcmp(data,"LX06v2|",7) ||
       data[71]!='|' || data[201]!='|' || memchr(data,0,n))return 1;
    int check=market_verify_login((const char*)data+72);
    if(check)return check;
    if(!RAND_bytes(nonce,sizeof nonce))return 1;
    long now=(long)time(NULL);
    int used=snprintf((char*)data+n,64,"|%ld|",now);
    if(used<=0 || used>32)return 1;
    n+=(size_t)used;
    for(unsigned i=0;i<16;i++)snprintf((char*)data+n+2*i,3,"%02x",nonce[i]);
    if(!SHA256(data,n+32,digest) || ECDSA_size(key)>96 ||
       !ECDSA_sign(0,digest,32,signature,&len,key))return 1;
    printf("%ld.",now);market_hex(nonce,16);putchar('.');market_hex(signature,len);
  }
  EC_KEY_free(key);
  putchar('\n');
  return 0;
}
