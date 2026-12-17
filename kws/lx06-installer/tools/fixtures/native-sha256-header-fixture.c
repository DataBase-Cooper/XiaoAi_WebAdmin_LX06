/* Offline public-header/stock-libcrypto ABI check; synthetic standard vectors. */
#define OPENSSL_SUPPRESS_DEPRECATED
#include <openssl/sha.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
_Static_assert(sizeof(unsigned int)==4,"SHA_LONG width");
_Static_assert(sizeof(SHA256_CTX)==112,"public SHA256_CTX stock ABI size");
_Static_assert(_Alignof(SHA256_CTX)==4,"public SHA256_CTX stock ABI alignment");
_Static_assert(offsetof(SHA256_CTX,h)==0,"SHA256 h offset");
_Static_assert(offsetof(SHA256_CTX,Nl)==32,"SHA256 Nl offset");
_Static_assert(offsetof(SHA256_CTX,Nh)==36,"SHA256 Nh offset");
_Static_assert(offsetof(SHA256_CTX,data)==40,"SHA256 data offset");
_Static_assert(offsetof(SHA256_CTX,num)==104,"SHA256 num offset");
_Static_assert(offsetof(SHA256_CTX,md_len)==108,"SHA256 md_len offset");
static int result(SHA256_CTX*ctx,const char*expected){
 unsigned char digest[SHA256_DIGEST_LENGTH];char hex[65];
 if(SHA256_Final(digest,ctx)!=1)return 0;
 for(unsigned i=0;i<SHA256_DIGEST_LENGTH;i++)snprintf(hex+2*i,3,"%02x",digest[i]);
 return !strcmp(hex,expected);
}
int main(void){
 SHA256_CTX ctx;
 if(SHA256_Init(&ctx)!=1||!result(&ctx,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"))return 1;
 if(SHA256_Init(&ctx)!=1||SHA256_Update(&ctx,"a",1)!=1||SHA256_Update(&ctx,"bc",2)!=1||
    !result(&ctx,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"))return 2;
 char block[1000];memset(block,'a',sizeof(block));
 if(SHA256_Init(&ctx)!=1)return 3;
 for(unsigned i=0;i<1000;i++)if(SHA256_Update(&ctx,block,sizeof(block))!=1)return 4;
 if(!result(&ctx,"cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"))return 5;
 printf("{\"passed\":true,\"vectors\":3,\"sha256_ctx_bytes\":%zu,\"sha256_ctx_align\":%zu,\"real_sdk_used\":false}\n",sizeof(ctx),_Alignof(SHA256_CTX));
 return 0;
}
