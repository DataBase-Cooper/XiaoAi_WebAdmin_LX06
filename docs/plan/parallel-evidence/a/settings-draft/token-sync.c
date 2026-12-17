/* A22 host-only original schema/settings helper + original guarded writer.
 * Include original functions, never copy their parser/serializer/store. No
 * product route, transport, caps validator or settings-key whitelist added. */
#ifndef LX06_TOKEN_SYNC_FIXTURE
#error "token sync is an isolated candidate"
#endif
#define main token_original_helper_main
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wmisleading-indentation"
#include "script-settings.c"
#pragma GCC diagnostic pop
#undef main
#define LX06_CTL_JSON_ALREADY_INCLUDED
#include "ctl-store.c"

struct ts_session {
    int scripts,dir,source;char name[65],record[8193];struct stat identity;
    char keys[7][33]; /* declared field IDs from A's source projection */
};
#include "token-sync-profile.h"
typedef int (*ts_gate)(void *);
static int ts_busy;
static int ts_source_current(struct ts_session *s) {
    struct stat st,named;
    return !fstat(s->source,&st)&&!fstatat(s->scripts,s->name,&named,AT_SYMLINK_NOFOLLOW)&&
        S_ISREG(st.st_mode)&&st.st_uid==getuid()&&!(st.st_mode&0022)&&st.st_nlink==1&&
        st.st_ino==s->identity.st_ino&&st.st_dev==s->identity.st_dev&&
        st.st_size==s->identity.st_size&&st.st_mode==s->identity.st_mode&&
        st.st_mtim.tv_sec==s->identity.st_mtim.tv_sec&&st.st_mtim.tv_nsec==s->identity.st_mtim.tv_nsec&&
        st.st_ctim.tv_sec==s->identity.st_ctim.tv_sec&&st.st_ctim.tv_nsec==s->identity.st_ctim.tv_nsec&&
        st.st_ino==named.st_ino&&st.st_dev==named.st_dev;
}
static void ts_wipe(void) {
    memset(&schema,0,sizeof(schema));memset(values,0,sizeof(values));memset(present,0,sizeof(present));
    memset(output,0,sizeof(output));used=0;
}
void ts_close(struct ts_session *s) {
    if(s&&!ts_busy){close(s->source);close(s->scripts);close(s->dir);memset(s,0,sizeof(*s));free(s);}
}
struct ts_session *ts_open(int scripts,int dir,const char *name,const char *const *keys) {
    if(ts_busy||!name||!settings_name(name)||!keys)return NULL;
    for(int i=0;i<7;i++) {
        if(!keys[i]||strnlen(keys[i],33)>32||!ext_ident(keys[i]))return NULL;
        for(int j=0;j<i;j++)if(!strcmp(keys[i],keys[j]))return NULL;
    }
    struct stat st;
    if(fstat(scripts,&st)||!S_ISDIR(st.st_mode)||st.st_uid!=getuid()||(st.st_mode&0022))return NULL;
    struct ts_session *s=calloc(1,sizeof(*s));if(!s)return NULL;
    s->scripts=s->dir=s->source=-1;
    for(int i=0;i<7;i++)strcpy(s->keys[i],keys[i]);
    s->scripts=fcntl(scripts,F_DUPFD_CLOEXEC,3);s->dir=fcntl(dir,F_DUPFD_CLOEXEC,3);
    if(s->scripts<0||s->dir<0)goto bad;
    strcpy(s->name,name);s->source=openat(s->scripts,name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(s->source<0||fstat(s->source,&s->identity)||!ts_source_current(s)||cfg_store_read(s->dir,name,s->record)<0)goto bad;
    return s;
bad:ts_close(s);return NULL;
}
struct ts_edit_context {struct ts_session *session;const char *body;ts_gate gate;void *ctx;};
static int ts_profile_copy(const struct ts_session *,struct ts_profile *);
static int ts_guard(void *ctx) {
    struct ts_edit_context *c=ctx;
    return !ts_source_current(c->session)||!c->gate||c->gate(c->ctx)!=1;
}
static int ts_edit(const char *current,char next[8193],void *ctx) {
    struct ts_edit_context *c=ctx;struct ts_session *s=c->session;
    if(strcmp(current,s->record)||ts_guard(c))return -1;
    ts_wipe();if(ext_read(s->source,&schema)!=1||read_stored(s->dir,s->name)<0||defaults())return -1;
    /* Original helper tolerates removed fields; this transactional candidate
     * instead refuses any it cannot preserve, keeping the old full record. */
    xz_json_doc d;if(xz_json_parse(&d,current,strlen(current)))return -1;
    for(int k=d.tokens[0].first_child;k>=0;) {
        char key[33];if(decode_string(&d,k,key,sizeof(key))||ext_field_index(&schema,key)<0)return -1;
        k=d.tokens[d.tokens[k].next_sibling].next_sibling;
    }
    char action[33];if(xz_json_parse(&d,c->body,strlen(c->body))||
       !ext_keys(&d,0,"|action||values|")||!ext_text(&d,0,"action",action,sizeof(action),1)||strcmp(action,"save"))return -1;
    int vs=xz_json_object_get(&d,0,"values");
    char allowed[2049]="";for(int i=0;i<schema.nf;i++) {
        strcat(allowed,"|");strcat(allowed,schema.fields[i].name);strcat(allowed,"|");
    }
    if(!ext_keys(&d,vs,allowed))return -1;
    for(int i=0;i<schema.nf;i++)if(xz_json_object_get(&d,vs,schema.fields[i].name)>=0) {
        char value[2049];if(!ext_text(&d,vs,schema.fields[i].name,value,sizeof(value),0))return -1;
        if(!strcmp(schema.fields[i].type,"password")&&(!*value||!strcmp(value,"@@TOKEN@@")))continue;
        strcpy(values[i],value);present[i]=1;memset(value,0,sizeof(value));
    }
    struct ts_profile candidate={0};int valid=ts_profile_copy(s,&candidate);
    memset(&candidate,0,sizeof(candidate));if(valid)return -1;
    used=0;if(object(0))return -1;
    char complete[8193];int z=snprintf(complete,sizeof(complete),"{\"action\":\"save\",\"values\":%s}",output);
    if(z<0||(size_t)z>=sizeof(complete)||!ext_request(&schema,complete,action)) {
        memset(complete,0,sizeof(complete));return -1;
    }
    memset(complete,0,sizeof(complete));strcpy(next,output);return 0;
}
static int ts_profile_copy(const struct ts_session *s,struct ts_profile *p) {
    char *out[]={p->host,p->ca_file,p->token,p->spki,p->phone_allowlist,p->speaker_allowlist};
    const size_t cap[]={sizeof(p->host),sizeof(p->ca_file),sizeof(p->token),sizeof(p->spki),sizeof(p->phone_allowlist),sizeof(p->speaker_allowlist)};
    for(unsigned k=0;k<6;k++) {
        int i=ext_field_index(&schema,s->keys[k]);
        if(i<0||!present[i]||!values[i][0]||strlen(values[i])>=cap[k])return -1;
        strcpy(out[k],values[i]);
    }
    int token=ext_field_index(&schema,s->keys[2]);
    if(strcmp(schema.fields[token].type,"password")||strlen(p->token)<32||strlen(p->spki)!=64)return -1;
    for(const char *q=p->token;*q;q++)if(!isalnum((unsigned char)*q)&&*q!='_'&&*q!='-')return -1;
    for(const char *q=p->spki;*q;q++)if(!isxdigit((unsigned char)*q))return -1;
    int port=ext_field_index(&schema,s->keys[6]);if(port<0||!present[port])return -1;
    char *end;errno=0;unsigned long n=strtoul(values[port],&end,10);
    if(errno||*end||!n||n>65535)return -1;
    p->port=(unsigned)n;return 0;
}
/* 0 durable, 1 ambiguous directory fsync, -1 refused. Output exists only on
 * durable save + exact current readback + live gate; no caller retries here.
 * Caller uses one serial profile callback AFTER this function returns. */
int ts_save(struct ts_session *s,const char *body,ts_gate gate,void *ctx,struct ts_profile *profile,int *ready) {
    if(!s||ts_busy||!body||strnlen(body,8193)>8192||!profile||!ready||!gate)return -1;
    ts_busy=1;*ready=0;memset(profile,0,sizeof(*profile));
    int lock=openat(s->dir,".lock",O_WRONLY|O_CREAT|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600),rc=-1;
    struct ts_edit_context c={s,body,gate,ctx};
    if(lock>=0&&!ts_guard(&c)) {
        rc=cfg_store_guarded_locked(s->dir,lock,s->name,ts_edit,ts_guard,&c);
        if(!rc) {
            char actual[8193];
            if(cfg_store_read(s->dir,s->name,actual)>=0&&!strcmp(actual,output)&&!ts_guard(&c)&&!ts_profile_copy(s,profile)) *ready=1;
            memset(actual,0,sizeof(actual));
        }
    }
    if(lock>=0)close(lock);
    if(!*ready)memset(profile,0,sizeof(*profile));
    ts_wipe();ts_busy=0;return rc;
}
/* Public readback: only field presence, never raw settings or credential. */
int ts_available(struct ts_session *s) {
    if(!s||ts_busy||!ts_source_current(s))return -1;
    char actual[8193];int rc=cfg_store_read(s->dir,s->name,actual);
    memset(actual,0,sizeof(actual));return rc<0?-1:0;
}
