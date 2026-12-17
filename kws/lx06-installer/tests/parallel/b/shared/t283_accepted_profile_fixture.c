/* Native witness: original source owner + main/worker constructor + B16.
 * Only external resource IO is a synthetic pipe; no source authority stub. */
#define _GNU_SOURCE
#define XZ_JSON_MAX_TOKENS 8192
/* EO requires the event parser before the helper first includes json.c. */
#define XZ_JSON_ENABLE_EVENTS
#define LX06_EXTENSION_OBJECTS_PARSER
#define main t15_unused_settings_main
#include "../../../../runtime/model-adapter/script-settings.c"
#undef main
#define LX06_CTL_JSON_ALREADY_INCLUDED
#include "ctl-store.c"
#include "ctl-helper.inc"
#include "ctl-owner.inc"
#include "extension-objects.c"
#include "../../../../runtime/dialogue-core/bridge/profile_owner.h"
#include <openssl/sha.h>
#include <signal.h>
#include <sys/socket.h>
static unsigned connect_calls;
int __real_connect(int,const struct sockaddr *,socklen_t);
int __wrap_connect(int fd,const struct sockaddr *address,socklen_t size){
    connect_calls++;return __real_connect(fd,address,size);
}
typedef struct {
    struct eo_owner *objects;
    struct eo_saved_source source;
    br_profile_owner *owner;
    int resource,closes,invalidate_on_reap;
    unsigned connects_before;
} t15_fixture;
static int digest(const void *p,size_t n,char out[65]) {
    unsigned char b[32];if(!SHA256(p,n,b))return 0;
    for(unsigned i=0;i<32;i++)snprintf(out+2*i,3,"%02x",b[i]);return 1;
}
static int nfc(void *c,const char *s){(void)c;return !strcmp(s,"sample");}
static int receipt(void *ctx,uint64_t r,uint64_t e,const char *c,const char *t){
    (void)ctx;(void)r;(void)e;(void)c;(void)t;return 0;
}
static int reaped(void *ctx,uint64_t r,uint64_t e,const char *c,const char *t){
    t15_fixture *f=ctx;(void)r;(void)e;(void)c;(void)t;
    if(f->invalidate_on_reap)selected_script_invalidate(&f->source);
    return f->resource<0;
}
static void closed(void *ctx,uint64_t r,uint64_t e){t15_fixture *f=ctx;(void)r;(void)e;f->closes++;}
void *t15_new(const char *root,const char *script,const char *record){
    signal(SIGPIPE,SIG_IGN);
    t15_fixture *f=calloc(1,sizeof(*f));if(!f)return NULL;f->resource=-1;f->connects_before=connect_calls;
    f->objects=eo_new();f->owner=br_profile_owner_new((br_session_io){f,receipt,reaped,closed});
    int parent=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC),d[3]={-1,-1,-1};
    const char *entries[]={"scripts","settings","flows"},*names[]={script,record,"bridge_flows.json"};
    for(unsigned i=0;i<3;i++)d[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    int parents[]={parent,parent,parent};
    int ok=f->objects&&f->owner&&eo_saved_load(&f->source,f->objects,d,parents,entries,names,1,digest,nfc,NULL)==0;
    for(unsigned i=0;i<3;i++)if(d[i]>=0)close(d[i]);if(parent>=0)close(parent);
    if(!ok){br_profile_owner_free(f->owner);eo_free(f->objects);free(f);return NULL;}return f;
}
int t15_start(t15_fixture *f,const char *request,const void *open,size_t n,uint64_t run,uint64_t epoch){
    dc_mode_request q;if(dc_mode_parse_request(DC_MODE_PHONE,request,strlen(request),&q))return -1;
    return dc_main_selected_start(f->owner,&f->source,&q,run,epoch,open,n);
}
int t15_match(t15_fixture *f,const char *source,const char *text,const char *app,uint64_t run,uint64_t epoch){
    return selected_script_match(&f->source,source,text,app,run,epoch);
}
int t15_boot(t15_fixture *f,uint64_t run,uint64_t epoch){return dc_main_selected_start(f->owner,NULL,NULL,run,epoch,NULL,0);}
int t15_pump(t15_fixture *f,uint64_t run,uint64_t epoch){return br_profile_owner_pump(f->owner,run,epoch);}
int t15_send(t15_fixture *f,uint64_t run,uint64_t epoch,const void *open,size_t n){
    if(f->resource<0){int p[2];if(pipe(p))return -1;f->resource=p[0];close(p[1]);}
    return br_profile_owner_send(f->owner,run,epoch,5,open,n);
}
int t15_release(t15_fixture *f,uint64_t run,uint64_t epoch,int reap){
    if(reap&&f->resource>=0){close(f->resource);f->resource=-1;}
    f->invalidate_on_reap=reap==2;
    return br_profile_owner_release(f->owner,run,epoch);
}
void t15_close(t15_fixture *f,uint64_t run,uint64_t epoch){br_profile_owner_close(f->owner,run,epoch);}
void t15_invalidate(t15_fixture *f){selected_script_invalidate(&f->source);}
int t15_source_close(t15_fixture *f){return eo_saved_close(&f->source);}
int t15_get(t15_fixture *f,int key){
    const br_session *s=br_profile_owner_session(f->owner);const br_discovery *d=br_profile_owner_discovery(f->owner);
    switch(key){case 0:return d->phase;case 1:return s->live;case 2:return s->owned;case 3:return s->terminal;
        case 4:return f->objects->in_flight;case 5:return f->closes;case 6:return s->count;case 7:return s->operation.acked;
        case 8:return f->source.active;case 9:return f->source.selected!=NULL;}
    if(key==10)return (int)(connect_calls-f->connects_before);
    return -1;
}
int t15_control(t15_fixture *f,uint64_t run,uint64_t epoch,int key,char *out,size_t cap){
    struct cfg_bridge_app app;if(br_profile_owner_controls(f->owner,run,epoch,&app))return -1;
    const char *v=key==0?app.control.bargein:key==1?app.control.exit:key==2?app.control.hangup:app.mute;
    if(key<4){if(!v||strlen(v)>=cap)return -1;strcpy(out,v);return 0;}
    return key==4?(int)app.control.start_ms:key==5?(int)app.control.max_ms:
        key==6?app.control.end_on_timeout:key==7?app.control.enabled:(int)app.audio_open;
}
int t15_free(t15_fixture *f){
    if(!f)return 0;if(br_profile_owner_free(f->owner))return -1;
    selected_script_discard(&f->source);
    if(f->resource>=0)close(f->resource);
    if(f->source.active&&eo_saved_close(&f->source))return -1;
    eo_free(f->objects);free(f);return 0;
}
/* The unchanged save-only entry still refuses a plain loaded revision. */
int t15_save_only_refuses(void){struct ctl_revision r={0};struct ts_profile p;return ctl_owner_profile_borrow(-1,&r,&p);}

int t15_transport_closed(t15_fixture *f,uint64_t run,uint64_t epoch){
    return br_profile_owner_transport_closed(f->owner,run,epoch);
}
