/* Streaming adapter only, not a copied cryptographic implementation.
 * Link unchanged hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c.
 * Upstream attribution and public-domain license remain at that vendor path.
 * The retained source owner validates identity, permissions and size before
 * and after this call. No pathname reopen, provider, allocation or new cache. */
#define _GNU_SOURCE
#include "schedule-hash.h"
#include <errno.h>
#include <limits.h>
#include <unistd.h>
#include "tomcrypt.h"

_Static_assert(sizeof(hash_state)<=256,"bounded vendor hash context");
_Static_assert(sizeof(size_t)<=sizeof(unsigned long),"vendor hash length covers size_t");
int eo_schedule_hash_init(struct eo_schedule_hash *context) {
    if(!context)return 0;
    hash_state state;
    memset(&state,0,sizeof(state));memset(context,0,sizeof(*context));
    int ok=sha256_init(&state)==CRYPT_OK;
    if(ok)memcpy(context->state,&state,sizeof(state));
    memset(&state,0,sizeof(state));return ok;
}
int eo_schedule_hash_update(struct eo_schedule_hash *context,const void *data,size_t length) {
    if(!context||!data)return 0;
    hash_state state;memcpy(&state,context->state,sizeof(state));
    int ok=sha256_process(&state,data,(unsigned long)length)==CRYPT_OK;
    if(ok)memcpy(context->state,&state,sizeof(state));
    else memset(context,0,sizeof(*context));
    memset(&state,0,sizeof(state));return ok;
}
int eo_schedule_hash_done(struct eo_schedule_hash *context,unsigned char result[32]) {
    if(!context||!result)return 0;
    hash_state state;memcpy(&state,context->state,sizeof(state));
    int ok=sha256_done(&state,result)==CRYPT_OK;
    memset(&state,0,sizeof(state));memset(context,0,sizeof(*context));return ok;
}
int eo_schedule_hash_fd(int fd,size_t length,unsigned char *buffer,size_t capacity,
                        unsigned char result[32]) {
    if(fd<0||!buffer||!capacity||!result||length>INT_MAX)return 0;
    hash_state state;
    int ok=sha256_init(&state)==CRYPT_OK;
    for(size_t offset=0;ok&&offset<length;) {
        size_t want=length-offset;
        if(want>capacity)want=capacity;
        ssize_t n;
        do {n=pread(fd,buffer,want,(off_t)offset);} while(n<0&&errno==EINTR);
        if(n<=0){ok=0;break;}
        ok=sha256_process(&state,buffer,(unsigned long)n)==CRYPT_OK;
        offset+=(size_t)n;
    }
    if(ok)ok=sha256_done(&state,result)==CRYPT_OK;
    memset(&state,0,sizeof(state));
    return ok;
}
