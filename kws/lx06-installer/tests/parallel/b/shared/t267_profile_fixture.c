/* LX06_TEST_FIXTURE_ONLY: A22-shaped caller, actual TLS/profile/session. */
#include "../../../../runtime/dialogue-core/bridge/profile.h"
#include <stdlib.h>
#include <string.h>
typedef struct {br_profile *profile;br_discovery discovery;br_session session;
    unsigned closes,reaps,receipts,fences;int reap;unsigned char output[8240];} fixture;
static int receipt(void *v,uint64_t r,uint64_t e,const char *c,const char *t){
    fixture *f=v;(void)r;(void)e;(void)c;(void)t;f->receipts++;return 0;
}
static int reaped(void *v,uint64_t r,uint64_t e,const char *c,const char *t){
    fixture *f=v;(void)r;(void)e;(void)c;(void)t;f->reaps++;return f->reap;
}
static void closed(void *v,uint64_t r,uint64_t e){fixture *f=v;(void)r;(void)e;f->closes++;}
void *profile_fixture_new(void){
    fixture *f=calloc(1,sizeof(*f));if(!f)return NULL;
    f->profile=br_profile_new();if(!f->profile){free(f);return NULL;}return f;
}
void profile_fixture_free(fixture *f){if(f){br_profile_free(f->profile);free(f);}}
int profile_fixture_dial(fixture *f,const char *host,unsigned port,const char *ca,const char *token,
    const unsigned char *pin,uint64_t run,uint64_t epoch,const void *open,size_t n){
    br_profile_config c={.host=host,.port=port,.ca_file=ca,.token=token};
    memcpy(c.spki_sha256,pin,32);
    return br_profile_dial(f->profile,&c,&f->discovery,run,epoch,open,n);
}
int profile_fixture_pump(fixture *f,uint64_t run,uint64_t epoch){return br_profile_pump(f->profile,run,epoch,NULL,NULL);}
int profile_fixture_begin(fixture *f,uint64_t run,uint64_t epoch){
    uint64_t now=f->discovery.now_ms;
    int rc=br_session_begin(&f->session,&f->discovery,run,now,(br_session_io){f,receipt,reaped,closed});
    return rc==1?br_profile_session(f->profile,run,epoch,&f->session):rc;
}
int profile_fixture_send(fixture *f,uint64_t run,uint64_t epoch,uint64_t gen,const void *open,size_t n){
    return br_session_send(&f->session,run,epoch,gen,f->discovery.now_ms,open,n,
        f->output,sizeof f->output,br_profile_submit,f->profile);
}
int profile_fixture_release(fixture *f,uint64_t run,uint64_t epoch){
    f->reap=1;return br_session_release(&f->session,run,epoch,f->discovery.now_ms);
}
int profile_fixture_submit(fixture *f,uint64_t run,uint64_t epoch,const void *wire,size_t n){
    return br_profile_submit(f->profile,run,epoch,wire,n);
}
void profile_fixture_close(fixture *f,uint64_t run,uint64_t epoch){br_profile_close(f->profile,run,epoch);}
unsigned profile_fixture_get(fixture *f,unsigned key){
    switch(key){case 0:return f->discovery.phase;case 1:return f->discovery.caps.ready;
    case 2:return f->session.terminal;case 3:return f->session.owned;
    case 4:return f->session.operation.acked;case 5:return f->closes;
    case 6:return f->session.count;case 7:return f->discovery.epoch;}
    return 0;
}
const char *profile_fixture_error(fixture *f){return br_profile_error(f->profile);}
