/* A22 isolated adapter. Link the original B16 profile/discovery/caps/session
 * objects; no transport/parser/settings implementation here. One serial
 * owner, off realtime thread, no session attachment or business submission.
 * Header is supplied from B's fixed Git object, never its working tree. */
#ifndef LX06_TOKEN_SYNC_FIXTURE
#error "token sync is an isolated candidate"
#endif
#include "profile.h"
#include "token-sync-profile.h"
#include <stdlib.h>
#include <string.h>
typedef struct { br_profile *profile;br_discovery discovery; } ts_b16;
ts_b16 *ts_b16_new(void) {
    ts_b16 *s=calloc(1,sizeof(*s));if(!s)return NULL;
    s->profile=br_profile_new();if(!s->profile){free(s);return NULL;}return s;
}
void ts_b16_free(ts_b16 *s) {
    if(s){br_profile_free(s->profile);memset(s,0,sizeof(*s));free(s);}
}
static int ts_hex(unsigned char c) {
    if(c>='0'&&c<='9')return c-'0';
    if(c>='a'&&c<='f')return c-'a'+10;
    if(c>='A'&&c<='F')return c-'A'+10;
    return -1;
}
int ts_b16_dial(ts_b16 *s,const struct ts_profile *saved,const char *stable_ca,
                uint64_t run,uint64_t epoch,const void *open,size_t length) {
    if(!s||!saved||!stable_ca||strnlen(saved->spki,sizeof(saved->spki))!=64||
       !memchr(saved->host,0,sizeof(saved->host))||!memchr(saved->token,0,sizeof(saved->token)))
        return BR_PROFILE_INVALID;
    br_profile_config c={.host=saved->host,.port=saved->port,
        .ca_file=stable_ca,.token=saved->token};
    for(unsigned i=0;i<32;i++) {
        int a=ts_hex((unsigned char)saved->spki[2*i]);
        int b=ts_hex((unsigned char)saved->spki[2*i+1]);
        if(a<0||b<0)return BR_PROFILE_INVALID;
        c.spki_sha256[i]=(unsigned char)(16*a+b);
    }
    return br_profile_dial(s->profile,&c,&s->discovery,run,epoch,open,length);
}
int ts_b16_pump(ts_b16 *s,uint64_t run,uint64_t epoch) {
    if(!s)return BR_PROFILE_INVALID;
    int rc=br_profile_pump(s->profile,run,epoch,NULL,NULL);
    if(rc==BR_DISC_CAPS&&(!s->discovery.caps.ready||
        s->discovery.phase!=BR_DISC_READY||s->discovery.epoch!=epoch))return BR_DISC_INVALID;
    return rc;
}
const char *ts_b16_error(ts_b16 *s){return s?br_profile_error(s->profile):"unsupported";}
void ts_b16_close(ts_b16 *s,uint64_t run,uint64_t epoch) {
    if(s)br_profile_close(s->profile,run,epoch);
}
