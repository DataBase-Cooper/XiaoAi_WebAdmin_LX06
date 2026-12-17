/* Included by the ORIGINAL ctl owner, after its parser/store helpers.
 * Deliberately independent of recognition/model/A08 and save continuation.
 * Full-script cfg_parse_script is the existing upload parser composition. */
#include "selected-script-profile.h"
#include "app-extension-objects.h"
#include "declaration-reader.h"
#include "dispatch-draft.h"
#include <arpa/inet.h>
struct selected_script_profile {
    struct eo_saved_source *source;
    struct eo_origin origin;
    struct ctl_revision *revision;
    struct cfg effective;
    struct cfg_bridge_app app;
    struct wt1_dispatch delivery;
    char pending_app[33];
    char host[16],token[129],ca_path[2049],ca_fd_path[64],app_name[33];
    unsigned port;
    unsigned char pin[32];
    int ca,active,held,attached;
    unsigned references;
    uint64_t profile_incarnation,capture_incarnation,capture_run,capture_epoch;
#ifdef LX06_SELECTED_FLOW_PROFILE_FIXTURE
    const void *flow_consumer;
    uint64_t flow_run,flow_session_run,flow_epoch;
    int flow_released;
#endif
    SETTINGS_STAT ca_stat;
};
_Static_assert(sizeof(struct selected_script_profile)<=256u*1024u,"bounded config projection; script uses original 1MiB cap");
#include "selected-source-token.inc"
static void selected_wipe(void *data,size_t n) {
    volatile unsigned char *p=data;while(n--)*p++=0;
}
void selected_script_invalidate(struct eo_saved_source *s) {
    if(s&&s->selected){s->selected->active=0;s->selected->delivery.consumed=1;}
}
/* The original saved-source owner uses native struct stat, while dynamic
 * SETTINGS_LEGACY_ABI ARM uses stat64. Compare every original ctl identity
 * field explicitly; never cast the two layouts or write 104 bytes into 88. */
static int selected_source_stat_equal(const SETTINGS_STAT *a,const struct stat *b){
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&
        a->st_mode==b->st_mode&&a->st_uid==b->st_uid&&a->st_nlink==b->st_nlink&&
        a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
        a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
int selected_script_current(void *context) {
    struct selected_script_profile *p=context;
    if(!p||!p->active||!selected_source_local(p->source)||p->source->selected!=p)return 0;
    struct eo_saved_source *s=p->source;SETTINGS_STAT st,named;
    if(eo_saved_current(s,&p->origin)!=1||!s->owner->in_flight||
       cfg_store_lock_valid(s->directory[1],s->lock)||
       SETTINGS_FSTAT(p->ca,&st)||!ctl_same_stat(&st,&p->ca_stat)||
       SETTINGS_FSTATAT(AT_FDCWD,p->ca_path,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&named,&p->ca_stat)) {
        p->active=0;return 0;
    }
    return 1;
}
static int selected_release_hold(void *ctx,const struct eo_view *view,const struct eo_origin *origin) {
    struct selected_script_profile *p=ctx;
    return p&&p->held&&!p->active&&p->source&&p->source->selected==p&&
        view==p->source->owner->view&&eo_same(origin,&p->origin);
}
void selected_script_release(struct selected_script_profile *p) {
    if(!p)return;
#ifdef LX06_SELECTED_FLOW_PROFILE_FIXTURE
    /* The original hold is now B's. A close cannot release or free its loan. */
    if(p->flow_consumer&&!p->flow_released)return;
#endif
    if(p->references>1){p->references--;return;}
    p->active=0;
    if(p->held&&(p->source->family==3?eo_saved_entry_release(p->source,&p->origin,selected_release_hold,p):
        eo_release(p->source->owner,&p->origin,selected_release_hold,p)))return;
    if(p->source&&p->source->selected==p)p->source->selected=NULL;
    int ca_clean=p->ca>=0&&close(p->ca)==0;
    selected_source_profile_closed(p,ca_clean);
    ctl_owner_release(p->revision);selected_wipe(p,sizeof(*p));free(p);
}
static int selected_hex(unsigned char c) {
    return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:c>='A'&&c<='F'?c-'A'+10:-1;
}
static struct selected_script_profile *selected_script_project(struct eo_saved_source *s,
        const char *script,const char *source,const char *wake,const char *app) {
    if(!selected_source_local(s)||!s->active||!s->owner||s->selected||s->owner->in_flight||
       !script||!source||!wake||!*wake||strlen(wake)>96||!app||strlen(app)>32||
       strcmp(script,s->name[0])||!settings_name(script)||
       (strcmp(source,"local_wake")&&strcmp(source,"official_asr")))return NULL;
    char record_name[80];snprintf(record_name,sizeof record_name,"%s.json",script);
    if(strcmp(record_name,s->name[1])||eo_saved_current(s,&s->owner->origin)!=1||
       cfg_store_lock_valid(s->directory[1],s->lock))return NULL;
    struct selected_script_profile *p=calloc(1,sizeof(*p));
    if(p)p->ca=-1;
    struct cfg *defaults=calloc(1,sizeof(*defaults));struct ctl_map *map=calloc(1,sizeof(*map));
    struct ext_schema *decl=calloc(1,sizeof(*decl));xz_json_doc *d=calloc(1,sizeof(*d));
    char record[CFG_BYTES+1]={0},value[2049]={0};int fd=-1,valid=0;
    if(!p||!defaults||!map||!decl||!d)goto done;
    p->ca=-1;p->source=s;p->origin=s->owner->origin;strcpy(p->app_name,app);
    p->profile_incarnation=selected_source_next();if(!p->profile_incarnation)goto done;
    p->revision=ctl_capture(s->directory[0],script);
    size_t extent=0;struct cfg_metadata metadata;
    /* Compare real capture identity to the already retained source. Its
     * hashes/stat checks run again before exposing ANY connection bytes. */
    if(!p->revision||!selected_source_stat_equal(&p->revision->stat,&s->captured[0])||
       cfg_parse_script(p->revision->bytes,p->revision->size,defaults,&extent)||
       cfg_store_read(s->directory[1],script,record)!=1||
       ctl_stored_map(record,map)||ctl_effective(defaults,map,&p->effective)||
       cfg_metadata_view(&p->effective,&metadata)||!metadata.bridge_enabled||
       !metadata.protocol_declared||
       (!strcmp(source,"local_wake")&&!metadata.local_wakeup)||
       (!strcmp(source,"official_asr")&&(!metadata.official_wakeup||!metadata.official_channel))||
       cfg_bridge_app_view(&p->effective,app,CFG_SESSION_SILENT,&p->app))goto done;
    /* ext_read is the existing bounded schema reader. Refuse schemas outside
     * that reader's budget; never parse a second extension grammar. */
    fd=ctl_revision_open(s->directory[0],script,p->revision);
    if(fd<0||ext_read(fd,decl)!=1||ext_field_index(decl,CTL_RECORD_KEY)>=0||
       ext_settings_decode(decl,record)||xz_json_parse(d,record,strlen(record)))goto done;
    const char *keys[]={"host","port","ca_file","token","spki"};
    for(unsigned i=0;i<5;i++) {
        int f=ext_field_index(decl,keys[i]);
        if(f<0||!ext_text(d,0,keys[i],value,sizeof value,1)||!*value||!ext_value(decl,f,value))goto done;
        if(i==0){struct in_addr ip;if(strlen(value)>=sizeof p->host||inet_pton(AF_INET,value,&ip)!=1)goto done;
            uint32_t a=ntohl(ip.s_addr);if((a>>24)!=10&&(a>>24)!=127&&(a>>20)!=0xac1&&(a>>16)!=0xc0a8)goto done;
            strcpy(p->host,value);
        }else if(i==1){unsigned port=0;for(const char *q=value;*q;q++){
            if(*q<'0'||*q>'9'||port>6553)goto done;port=port*10+(unsigned)(*q-'0');if(port>65535)goto done;}
            if(!port)goto done;p->port=port;
        }else if(i==2){if(value[0]!='/')goto done;strcpy(p->ca_path,value);
        }else if(i==3){size_t n=strlen(value);if(n<32||n>128||strcmp(decl->fields[f].type,"password"))goto done;
            for(const unsigned char *q=(const unsigned char *)value;*q;q++)
                if(!((*q>='a'&&*q<='z')||(*q>='A'&&*q<='Z')||(*q>='0'&&*q<='9')||*q=='_'||*q=='-'))goto done;
            strcpy(p->token,value);
        }else {if(strlen(value)!=64)goto done;for(unsigned j=0;j<32;j++){
            int a=selected_hex(value[j*2]),b=selected_hex(value[j*2+1]);if(a<0||b<0)goto done;p->pin[j]=(unsigned char)(a*16+b);}}
    }
    p->ca=open(p->ca_path,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(p->ca<0||SETTINGS_FSTAT(p->ca,&p->ca_stat)||!S_ISREG(p->ca_stat.st_mode)||
       p->ca_stat.st_uid!=getuid()||p->ca_stat.st_nlink!=1||(p->ca_stat.st_mode&0022)||
       p->ca_stat.st_size<=0||p->ca_stat.st_size>65536||eo_saved_current(s,&p->origin)!=1||
       cfg_store_lock_valid(s->directory[1],s->lock)||
       (s->family==3?eo_saved_entry_hold(s,&p->origin):eo_hold(s->owner,&p->origin)))goto done;
    p->held=1;p->active=1;p->references=1;p->delivery.consumed=1;s->selected=p;
    snprintf(p->ca_fd_path,sizeof p->ca_fd_path,"/proc/self/fd/%d",p->ca);
    valid=selected_script_current(p);
done:
    if(fd>=0)close(fd);
    selected_wipe(record,sizeof record);selected_wipe(value,sizeof value);
    if(defaults){selected_wipe(defaults,sizeof(*defaults));free(defaults);}
    if(map){selected_wipe(map,sizeof(*map));free(map);}
    if(decl){selected_wipe(decl,sizeof(*decl));free(decl);}
    if(d){selected_wipe(d,sizeof(*d));free(d);}
    if(!valid){selected_script_release(p);return NULL;}return p;
}
void selected_script_discard(struct eo_saved_source *s) {
    if(!s||!s->selected)return;
    struct selected_script_profile *p=s->selected;p->delivery.consumed=1;
    if(!p->attached)selected_script_release(p);
}
int selected_script_match(struct eo_saved_source *s,const char *source,
        const char *text,const char *app,uint64_t owner,uint64_t epoch) {
    if(!s||!s->active||!s->owner||!owner||!epoch||
       owner<=s->selection_owner||epoch<=s->selection_epoch)return -1;
    /* Retire the old pending event before attempting another match. This does
     * not invalidate an incumbent's retained config/transport loan. */
    s->selection_owner=owner;s->selection_epoch=epoch;
    selected_script_discard(s);
    if(!source||!text||!*text||strlen(text)>96||!app||strlen(app)>32||
       (strcmp(source,"local_wake")&&strcmp(source,"official_asr")))return -1;
    struct selected_script_profile *p=s->selected;
#ifdef LX06_SELECTED_FLOW_PROFILE_FIXTURE
    if(p&&p->flow_consumer)return -1;
#endif
    /* Original local task arbitration: no local task switching while held. */
    if(p&&p->attached&&!strcmp(source,"local_wake"))return -1;
    if(!p)p=selected_script_project(s,s->name[0],source,text,app);
    if(!p)return -1;
    struct cfg_metadata metadata;struct cfg_bridge_app view;
    struct decl_table *table=calloc(1,sizeof(*table));
    struct lx06_match_candidate *candidates=calloc(CFG_CANDIDATES,sizeof(*candidates));
    int ok=0;enum decl_scope scope=!strcmp(source,"official_asr")?DECL_OFFICIAL:DECL_LOCAL;
    if(!table||!candidates||selected_script_current(p)!=1||
       cfg_metadata_view(&p->effective,&metadata)||
       (scope==DECL_OFFICIAL?(!metadata.official_wakeup||!metadata.official_channel):!metadata.local_wakeup)||
       cfg_bridge_app_view(&p->effective,app,CFG_SESSION_SILENT,&view)||
       decl_compile_entry_channels(&p->effective,table)||!table->count[scope]||
       table->count[scope]>WT1_DISPATCH_CANDIDATES)goto done;
    for(size_t i=0;i<table->count[scope];i++)
        if(decl_candidate(table,scope,i,s->name[0],&candidates[i]))goto done;
    /* Same compiler and matcher as the original router/listen owner. No
     * caller-provided hit, raw candidate list or save-only profile_ready. */
    if(wt1_dispatch_match(&p->delivery,text,candidates,(int)table->count[scope],
           scope==DECL_OFFICIAL?"official":"local",owner,epoch)||
       (p->delivery.match.kind!=LX06_MATCH_EXACT&&p->delivery.match.kind!=LX06_MATCH_TEMPLATE)||
       selected_script_current(p)!=1)goto done;
    strcpy(p->pending_app,app);ok=1;
done:
    free(table);free(candidates);
    if(!ok)selected_script_discard(s);
    return ok?1:-1;
}
struct selected_capture {
    struct selected_script_profile *profile;
    const char *script,*source,*wake,*app;
};
static int selected_capture_dispatch(void *context,const struct wt1_dispatch *d) {
    struct selected_capture *c=context;struct selected_script_profile *p=c->profile;
    struct cfg_bridge_app view;
    if(d!=&p->delivery||!d->consumed||d->legacy||selected_script_current(p)!=1||
       strcmp(d->script,c->script)||strcmp(d->source,c->source)||strcmp(d->text,c->wake)||
       strcmp(p->pending_app,c->app)||cfg_bridge_app_view(&p->effective,c->app,CFG_SESSION_SILENT,&view))return -1;
    uint64_t incarnation=selected_source_next();if(!incarnation)return -1;
    if(p->attached)p->references++;
    p->capture_incarnation=incarnation;p->capture_run=d->owner;p->capture_epoch=d->epoch;
    p->attached=1;p->app=view;strcpy(p->app_name,c->app);return 1;
}
struct selected_script_profile *selected_script_capture(struct eo_saved_source *s,
        const char *script,const char *source,const char *wake,const char *app,uint64_t owner,uint64_t epoch) {
    if(!s||!s->selected||!script||!source||!wake||!app)return NULL;
    struct selected_script_profile *p=s->selected;
#ifdef LX06_SELECTED_FLOW_PROFILE_FIXTURE
    if(p->flow_consumer)return NULL;
#endif
    const char *ws=!strcmp(source,"local_wake")?"local":!strcmp(source,"official_asr")?"official":NULL;
    if(!ws)return NULL;
    struct selected_capture c={p,script,ws,wake,app};
    /* Revoke the ORIGINAL one-shot dispatch before any receiver close/dial.
     * A mismatch cannot be retried as another request for the same event. */
    if(wt1_dispatch_take(&p->delivery,owner,epoch,selected_capture_dispatch,&c)!=1){
        if(p->delivery.owner==owner&&p->delivery.epoch==epoch)selected_script_discard(s);
        return NULL;
    }
    return p;
}
int selected_script_connection(struct selected_script_profile *p,struct selected_script_connection *out) {
    if(!out||selected_script_current(p)!=1)return -1;
    struct selected_script_connection c={p->host,p->ca_fd_path,p->token,p->port,{0}};
    memcpy(c.spki,p->pin,32);*out=c;return 0;
}
int selected_script_controls(struct selected_script_profile *p,struct cfg_bridge_app *out) {
    if(!out||selected_script_current(p)!=1)return -1;*out=p->app;return 0;
}

#ifdef LX06_SELECTED_FLOW_PROFILE_FIXTURE
int selected_script_flow_held(struct selected_script_profile *p,struct eo_owner *owner,
    const struct eo_origin *origin,uint64_t session_run,uint64_t epoch,uint64_t flow_run,const void *consumer) {
    return p&&consumer&&p->flow_consumer==consumer&&!p->flow_released&&!p->held&&
        p->source&&p->source->family==1&&p->source->selected==p&&p->source->owner==owner&&owner->in_flight&&
        eo_same(origin,&p->origin)&&eo_same(origin,&owner->origin)&&
        p->flow_run==flow_run&&p->flow_session_run==session_run&&p->flow_epoch==epoch;
}
int selected_script_flow_handoff(struct selected_script_profile *p,struct eo_owner *owner,
    const struct eo_origin *origin,uint64_t session_run,uint64_t epoch,uint64_t flow_run,const void *consumer) {
    if(!p||!consumer||!session_run||!epoch||!flow_run||p->flow_consumer||!p->held||
       !p->attached||p->references!=1||!p->source||p->source->family!=1||p->source->owner!=owner||
       p->delivery.owner!=session_run||p->delivery.epoch!=epoch||!p->delivery.consumed||
       !eo_same(origin,&p->origin)||!eo_same(origin,&owner->origin)||!owner->prepared||
       selected_script_current(p)!=1)return -1;
    /* No unlocked interval and no write to eo_owner.in_flight. Only the
     * original selected owner transfers its release responsibility. */
    p->flow_consumer=consumer;p->flow_run=flow_run;p->flow_session_run=session_run;
    p->flow_epoch=epoch;p->held=0;return 1;
}
int selected_script_flow_release(struct selected_script_profile *p,const void *consumer,
    const struct eo_origin *origin,int (*proof)(void *,const struct eo_view *,const struct eo_origin *),void *ctx) {
    if(!p||!p->source||!proof||!selected_script_flow_held(p,p->source->owner,origin,
       p->flow_session_run,p->flow_epoch,p->flow_run,consumer))return -1;
    if(eo_release(p->source->owner,origin,proof,ctx))return -1;
    p->flow_released=1;p->active=0;return 0;
}
#endif
