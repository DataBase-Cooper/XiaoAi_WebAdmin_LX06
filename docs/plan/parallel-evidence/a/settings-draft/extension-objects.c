/* Only standalone fixture TUs include the new local object entry. Original
 * extension JSON/key helpers remain the sole parser; no production include. */
#define _GNU_SOURCE
#define XZ_JSON_MAX_TOKENS 8192
#define XZ_JSON_ENABLE_EVENTS
#ifdef LX06_PHONE_PROFILE_RUNTIME
/* Private 8192-token original parser ABI; do not replace the core's 1024-token
 * parser exports or let different doc layouts cross translation units. */
#define xz_json_parse dc_phone_source_json_parse
#define xz_json_destroy dc_phone_source_json_destroy
#define xz_json_object_get dc_phone_source_json_object_get
#define xz_json_get_string dc_phone_source_json_get_string
#define xz_json_get_int dc_phone_source_json_get_int
#define xz_json_decode_token dc_phone_source_json_decode_token
#define xz_json_hex4 dc_phone_source_json_hex4
#define xz_json_visit dc_phone_source_json_visit
#define xz_json_decode_visit dc_phone_source_json_decode_visit
#endif
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wmisleading-indentation"
#include "app-extension.h"
#pragma GCC diagnostic pop
#define LX06_EXTENSION_OBJECTS_PARSER
#include "app-extension-objects.h"
#include "ctl-config.h"
#ifdef LX06_PHONE_PROFILE_RUNTIME
/* Normal runtime uses the same original settings reader and retained owner.
 * The CLI entry is not exported by this translation unit. */
#define main dc_phone_settings_unregistered_main
#include LX06_PHONE_SETTINGS_IMPL_PATH
#undef main
#define LX06_CTL_JSON_ALREADY_INCLUDED
#include "ctl-store.c"
#include "ctl-helper.inc"
#include "ctl-owner.inc"
#endif
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
#include "schedule-hash.h"
static int ec_saved_digest(const void *,size_t,char [65]);
#endif

/* No calendar engine: structural validation only. B owns dates/due/timer. */
static int eo_minute(const char *s) {
    if(!s||strlen(s)!=5||s[2]!=':'||s[0]<'0'||s[0]>'2'||s[1]<'0'||s[1]>'9'||
       s[3]<'0'||s[3]>'5'||s[4]<'0'||s[4]>'9')return -1;
    int m=(s[0]-'0')*600+(s[1]-'0')*60+(s[3]-'0')*10+s[4]-'0';
    return m<1440?m:-1;
}
static int eo_date(const char *s) {
    if(!s||strlen(s)!=10||s[4]!='-'||s[7]!='-')return 0;
    for(int i=0;i<10;i++)if(i!=4&&i!=7&&(s[i]<'0'||s[i]>'9'))return 0;
    int y=atoi(s),m=atoi(s+5),d=atoi(s+8);
    const int md[]={31,28,31,30,31,30,31,31,30,31,30,31};
    return y>=2000&&y<=2199&&m>=1&&m<=12&&d>=1&&d<=md[m-1]+(m==2&&y%4==0&&(y%100!=0||y%400==0));
}
static int eo_days(const struct eo_view *v,int t,int max) {
    if(!eo_count(v,t,EO_ARRAY,1,max))return 0;
    uint32_t bits=0;
    for(int k=v->nodes[t].child;k>=0;k=v->nodes[k].next) {
        if(v->nodes[k].kind!=EO_INT||eo_number(v,k)<1||eo_number(v,k)>max)return 0;
        uint32_t b=UINT32_C(1)<<(eo_number(v,k)-1);if(bits&b)return 0;bits|=b;
    }
    return 1;
}
static int eo_schedule_valid(const struct eo_view *v,int root,eo_nfc nfc,void *ctx) {
    if(!eo_keys(v,root,"|version||items|")||!eo_int(v,root,"version",1,1,1))return 0;
    int items=eo_get(v,root,"items");if(!eo_count(v,items,EO_ARRAY,0,32))return 0;
    for(int s=v->nodes[items].child;s>=0;s=v->nodes[s].next) {
        if(!eo_keys(v,s,"|id||enabled||audible||timezone||calendar||time||grace_s||announce_ttl_s||run|"))return 0;
        const char *id=eo_str(v,eo_get(v,s,"id"));if(!eo_ident(id))return 0;
        for(int p=v->nodes[items].child;p!=s;p=v->nodes[p].next)if(eo_eq(v,eo_get(v,p,"id"),id))return 0;
        const char *bools[]={"enabled","audible"};for(int i=0;i<2;i++) {
            int t=eo_get(v,s,bools[i]);if(t>=0&&v->nodes[t].kind!=EO_BOOL)return 0;
        }
        int zone=eo_get(v,s,"timezone");if(zone>=0&&!eo_eq(v,zone,"Asia/Shanghai"))return 0;
        if(!eo_int(v,s,"grace_s",0,86400,0)||!eo_int(v,s,"announce_ttl_s",60,86400,0))return 0;
        int cal=eo_get(v,s,"calendar"),kind=eo_get(v,cal,"kind");
        if(eo_eq(v,kind,"daily")) {if(!eo_keys(v,cal,"|kind|"))return 0;}
        else if(eo_eq(v,kind,"every_n_days")) {
            if(!eo_keys(v,cal,"|kind||anchor_date||interval_days|")||
               !eo_int(v,cal,"interval_days",1,365,1)||!eo_date(eo_str(v,eo_get(v,cal,"anchor_date"))))return 0;
        } else if(eo_eq(v,kind,"weekly")||eo_eq(v,kind,"monthly")) {
            if(!eo_keys(v,cal,"|kind||days|")||!eo_days(v,eo_get(v,cal,"days"),eo_eq(v,kind,"weekly")?7:31))return 0;
        } else return 0;
        int time=eo_get(v,s,"time"),tk=eo_get(v,time,"kind");
        if(eo_eq(v,tk,"fixed")) {
            if(!eo_keys(v,time,"|kind||at|")||eo_minute(eo_str(v,eo_get(v,time,"at")))<0)return 0;
        } else if(eo_eq(v,tk,"random")) {
            int a=eo_minute(eo_str(v,eo_get(v,time,"start"))),b=eo_minute(eo_str(v,eo_get(v,time,"end")));
            if(!eo_keys(v,time,"|kind||start||end|")||a<0||b<a)return 0;
        } else return 0;
        int run=eo_get(v,s,"run"),ref=eo_get(v,run,"flow");
        if(ref>=0) {
            /* Source owner resolves this name against A13's same revision.
             * No implicit fallback action and no script/shell interpretation. */
            if(!eo_keys(v,run,"|flow||inputs|")||!eo_str(v,ref)||!*eo_str(v,ref)||
               !eo_map(v,eo_get(v,run,"inputs"),-1,NULL,0))return 0;
            const char *name=eo_str(v,ref);
            if(strpbrk(name,":/\\")||!nfc||nfc(ctx,name)!=1)return 0;
            for(const unsigned char *p=(const unsigned char*)name;*p;p++)
                if(*p<32||*p==127||(*p==0xc2&&p[1]>=0x80&&p[1]<=0x9f))return 0;
        } else if(!eo_keys(v,run,"|action||target||params|")||!eo_call(v,run,-1,NULL,0))return 0;
    }
    return 1;
}
/* mode 1 is the bridge_flows member's independent <=32KiB carrier. mode 2 is
 * device-wide schedule config <=64KiB. Neither is stuffed into CTL values.
 * Input bytes are copied/decoded before return. Failed replacement keeps old
 * object. An accepted replacement requires a strictly newer revision. */
/* Sole original schema/publication path shared by raw and verified FD
 * decoding. The caller has set busy and captured an immutable origin. */
static int eo_accept_view(struct eo_owner *o,struct eo_view *v,int mode,
    const struct eo_origin *fixed,eo_nfc nfc,void *ctx){
    int rc=-1;
    if(v&&
       (mode==1?eo_flow_valid(v,0,nfc,ctx):eo_schedule_valid(v,0,nfc,ctx))) {
        v->flows=mode==1?eo_get(v,0,"flows"):-1;
        v->schedules=mode==2?eo_get(v,0,"items"):-1;
        o->busy=0;eo_clear(o);o->view=v;o->origin=*fixed;o->last=fixed->revision;v=NULL;rc=0;
    }
    o->busy=0;eo_view_dispose(v);return rc;
}
int eo_load(struct eo_owner *o,const char *raw,size_t length,int mode,
            const struct eo_origin *origin,eo_nfc nfc,void *ctx) {
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(o&&(o->schedule_source||o->entry_source))return -1;
#endif
    if(!o||o->busy||o->in_flight||!raw||!eo_origin_valid(origin)||
       origin->revision<=o->last||
       (mode!=1&&mode!=2)||!length||length>(mode==1?32768u:65536u)||
       !cfg_utf8_valid(raw,length)||memchr(raw,0,length))return -1;
    struct eo_origin fixed=*origin;o->busy=1;
    return eo_accept_view(o,eo_decode(raw,length),mode,&fixed,nfc,ctx);
}
/* Exported small fixture ABI for B's native consumer and Python adapter. */
struct eo_owner *eo_new(void){return calloc(1,sizeof(struct eo_owner));}
void eo_free(struct eo_owner *o){
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(o&&(o->schedule_source||o->entry_source))return;
#endif
    if(o&&!o->busy&&!o->in_flight){eo_clear(o);free(o);}
}
int eo_revoke(struct eo_owner *o){
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(o&&(o->schedule_source||o->entry_source))return -1;
#endif
    if(!o||o->busy||o->in_flight)return -1;
    eo_clear(o);return 0;
}
int eo_consume(struct eo_owner *o,const struct eo_origin *expected,eo_consumer fn,void *ctx){return eo_borrow(o,expected,fn,ctx);}
size_t eo_view_bytes(void){return eo_view_allocation_size(EO_NODES,EO_STRING_BYTES,8u+EO_NODES*8u);}
unsigned eo_view_abi(void){return EO_LOCAL_ABI;}
size_t eo_view_storage_bytes(const struct eo_view *v){return v?v->storage_bytes:0;}
int eo_task_at(const struct eo_view *v,unsigned index,struct eo_task *out) {
    if(!v||v->schedules<0||!out||index>=32)return -1;
    int s=v->nodes[v->schedules].child;
    for(unsigned i=0;i<index&&s>=0;i++)s=v->nodes[s].next;
    if(s<0)return -1;
    struct eo_task t={0};strcpy(t.id,eo_str(v,eo_get(v,s,"id")));
    int n=eo_get(v,s,"enabled");t.enabled=n>=0?(unsigned)eo_number(v,n):0;
    n=eo_get(v,s,"audible");t.audible=n>=0?(unsigned)eo_number(v,n):0;
    n=eo_get(v,s,"grace_s");t.grace_s=n>=0?(unsigned)eo_number(v,n):3600;
    n=eo_get(v,s,"announce_ttl_s");t.announce_ttl_s=n>=0?(unsigned)eo_number(v,n):86400;
    int cal=eo_get(v,s,"calendar"),kind=eo_get(v,cal,"kind");
    t.calendar=eo_eq(v,kind,"daily")?1:eo_eq(v,kind,"every_n_days")?2:eo_eq(v,kind,"weekly")?3:4;
    if(t.calendar==2) {
        const char *d=eo_str(v,eo_get(v,cal,"anchor_date"));
        t.year=(unsigned)atoi(d);t.month=(unsigned)atoi(d+5);t.day=(unsigned)atoi(d+8);
        t.interval_days=(unsigned)eo_number(v,eo_get(v,cal,"interval_days"));
    } else if(t.calendar>=3) {
        for(int k=v->nodes[eo_get(v,cal,"days")].child;k>=0;k=v->nodes[k].next)
            t.days|=UINT32_C(1)<<(eo_number(v,k)-1);
    }
    int time=eo_get(v,s,"time");t.random=(unsigned)eo_eq(v,eo_get(v,time,"kind"),"random");
    t.first_minute=(unsigned)eo_minute(eo_str(v,eo_get(v,time,t.random?"start":"at")));
    t.last_minute=t.random?(unsigned)eo_minute(eo_str(v,eo_get(v,time,"end"))):t.first_minute;
    t.run_node=eo_get(v,s,"run");*out=t;return 0;
}
int eo_schedule_consume(struct eo_owner *o,const struct eo_origin *expected,
                        const struct eo_clock *clock,eo_consumer fn,void *ctx) {
    if(!clock||clock->trusted!=1||clock->idle!=1||clock->wall_ms<946656000000LL||
       clock->wall_ms>=7258089600000LL||!clock->mono_ms||!o||!o->view||
       o->view->schedules<0||o->in_flight)return -1;
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(o->schedule_source&&eo_saved_current(o->schedule_source,expected)!=1)return -1;
#endif
    return eo_borrow(o,expected,fn,ctx);
}
int eo_hold(struct eo_owner *o,const struct eo_origin *expected) {
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(o&&o->entry_source)return -1;
#endif
    if(!o||o->busy||o->in_flight||!o->view||!eo_origin_valid(expected)||!eo_same(expected,&o->origin))return -1;
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(o->schedule_source&&eo_saved_current(o->schedule_source,expected)!=1)return -1;
#endif
    o->in_flight=1;return 0;
}
/* B retains original identity/receipt/output through UNKNOWN. Only its real
 * closure callback may release. This API does not manufacture that proof. */
int eo_release(struct eo_owner *o,const struct eo_origin *expected,eo_consumer proof,void *ctx) {
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(o&&o->entry_source)return -1;
#endif
    if(!o||!o->in_flight)return -1;
    if(eo_borrow(o,expected,proof,ctx)!=1)return -1;
    o->in_flight=0;return 0;
}
#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
struct eo_prepared_inputs {
    struct eo_view *values;
    struct eo_origin origin;
    struct eo_saved_source *source;
    char name[129],digest[65];
};
_Static_assert(sizeof(struct eo_prepared_inputs)<=256u*1024u,"bounded input snapshot");
int eo_inputs_discard(struct eo_owner *o) {
    if(!o||o->busy||o->in_flight)return -1;
    if(o->prepared){eo_view_dispose(o->prepared->values);eo_zero(o->prepared,sizeof(*o->prepared));free(o->prepared);o->prepared=NULL;}
    return 0;
}
static int input_flow(const struct eo_view *v,const char *name) {
    if(!v||v->flows<0||!name)return -1;
    for(int f=v->nodes[v->flows].child;f>=0;f=v->nodes[f].next)
        if(eo_eq(v,eo_get(v,f,"name"),name))return f;
    return -1;
}
static int input_matches(const struct eo_view *d,int schema,const struct eo_view *v,int n) {
    int type=eo_get(d,schema,"type"),kind=v->nodes[n].kind;
    if(eo_eq(d,type,"array")) {
        if(kind!=EO_ARRAY)return 0;
        int props=eo_get(d,eo_get(d,schema,"items"),"properties"),count=0;
        int lo=eo_get(d,schema,"minItems"),hi=eo_get(d,schema,"maxItems");
        for(int row=v->nodes[n].child;row>=0;row=v->nodes[row].next) {
            if(v->nodes[row].kind!=EO_OBJECT||++count>eo_number(d,hi))return 0;
            for(int k=v->nodes[row].child;k>=0;){int val=v->nodes[k].next;
                int decl=eo_get(d,props,eo_str(v,k));
                if(decl<0||!input_matches(d,decl,v,val))return 0;k=v->nodes[val].next;}
            for(int k=d->nodes[props].child;k>=0;){int decl=d->nodes[k].next;
                int opt=eo_get(d,decl,"optional");
                if((opt<0||!eo_number(d,opt))&&eo_get(v,row,eo_str(d,k))<0)return 0;
                k=d->nodes[decl].next;}
        }
        return count>=eo_number(d,lo);
    }
    if((eo_eq(d,type,"string")&&kind!=EO_STRING)||
       (eo_eq(d,type,"int")&&kind!=EO_INT)||(eo_eq(d,type,"bool")&&kind!=EO_BOOL))return 0;
    if(kind!=EO_STRING&&kind!=EO_INT&&kind!=EO_BOOL)return 0;
    int64_t size=eo_number(v,n);
    if(kind==EO_STRING){
        size=0;const unsigned char *p=(const unsigned char *)eo_str(v,n);
        /* Caps measures Unicode characters, not encoded byte count. */
        for(;*p;p++)if((*p&0xc0)!=0x80)size++;
        if(!size)return 0;
    }
    int lo=eo_get(d,schema,"min"),hi=eo_get(d,schema,"max");
    if((lo>=0&&size<eo_number(d,lo))||(hi>=0&&size>eo_number(d,hi)))return 0;
    int en=eo_get(d,schema,eo_eq(d,type,"enum")?"values":"enum");if(en<0)return 1;
    for(int t=d->nodes[en].child;t>=0;t=d->nodes[t].next)
        if(d->nodes[t].kind==kind&&(kind==EO_STRING?!strcmp(eo_str(d,t),eo_str(v,n)):
           eo_number(d,t)==eo_number(v,n)))return 1;
    return 0;
}
static int input_refs_missing(const struct eo_view *d,int n,const struct eo_view *v,int declarations,unsigned *missing) {
    if(n<0)return 1;
    if(d->nodes[n].kind==EO_OBJECT){
        const char *ref=eo_str(d,eo_get(d,n,"$ref"));
        if(ref&&!strncmp(ref,"input.",6)&&eo_get(v,0,ref+6)<0){
            unsigned i=0;int found=0;
            for(int k=declarations<0?-1:d->nodes[declarations].child;k>=0;i++){
                int declaration=d->nodes[k].next;
                if(eo_eq(d,k,ref+6)){*missing|=1U<<i;found=1;break;}k=d->nodes[declaration].next;
            }if(!found)return 0;
        }
    }
    if(d->nodes[n].kind==EO_OBJECT||d->nodes[n].kind==EO_ARRAY)
        for(int c=d->nodes[n].child;c>=0;c=d->nodes[c].next)
            if(!input_refs_missing(d,c,v,declarations,missing))return 0;
    return 1;
}
static int input_prepare(struct eo_saved_source *s,const char *name,const char *raw,size_t n,unsigned *missing_out) {
    if(missing_out)*missing_out=0;
    if(!s||s->family!=1||!s->owner||s->owner->entry_source||s->owner->busy||s->owner->in_flight)return -1;
    struct eo_owner *o=s->owner;(void)eo_inputs_discard(o);
    if(!name||strlen(name)>128||!raw||!n||n>EO_INPUT_BYTES||memchr(raw,0,n)||
       !cfg_utf8_valid(raw,n)||eo_saved_current(s,&o->origin)!=1)return -1;
    int f=input_flow(o->view,name);if(f<0)return -1;
    struct eo_prepared_inputs *p=calloc(1,sizeof(*p));if(!p)return -1;
    int ok=0;unsigned missing=0;o->busy=1;p->values=eo_decode(raw,n);
    if(!p->values||!eo_count(p->values,0,EO_OBJECT,0,16))goto done;
    int declarations=eo_get(o->view,f,"inputs");
    for(int k=p->values->nodes[0].child;k>=0;){
        int value=p->values->nodes[k].next;
        int declaration=eo_get(o->view,declarations,eo_str(p->values,k));
        if(!eo_ident(eo_str(p->values,k))||declaration<0||!input_matches(o->view,declaration,p->values,value))goto done;
        k=p->values->nodes[value].next;
    }
    unsigned i=0;
    if(declarations>=0)for(int k=o->view->nodes[declarations].child;k>=0;i++){
        int declaration=o->view->nodes[k].next,required=eo_get(o->view,declaration,"required");
        if((required<0||eo_number(o->view,required))&&eo_get(p->values,0,eo_str(o->view,k))<0)missing|=1U<<i;
        k=o->view->nodes[declaration].next;
    }
    if(!input_refs_missing(o->view,eo_get(o->view,f,"steps"),p->values,declarations,&missing)||
       !input_refs_missing(o->view,eo_get(o->view,f,"output"),p->values,declarations,&missing))goto done;
    if(missing){
        if(missing_out&&eo_saved_current(s,&o->origin)==1){*missing_out=missing;ok=2;}
        goto done;
    }
    if(s->digest(raw,n,p->digest)!=1||eo_saved_current(s,&o->origin)!=1)goto done;
    p->origin=o->origin;p->source=s;strcpy(p->name,name);o->prepared=p;p=NULL;ok=1;
done:
    o->busy=0;if(p){eo_view_dispose(p->values);eo_zero(p,sizeof(*p));free(p);}return ok?ok:-1;
}
int eo_inputs_prepare(struct eo_saved_source *s,const char *name,const char *raw,size_t n){
    return input_prepare(s,name,raw,n,NULL);
}
int eo_inputs_prepare_missing(struct eo_saved_source *s,const char *name,const char *raw,size_t n,unsigned *missing){
    if(!missing)return -1;return input_prepare(s,name,raw,n,missing);
}
int eo_inputs_consume(struct eo_owner *o,const struct eo_origin *origin,const char *name,eo_input_consumer fn,void *ctx) {
    if(!o||o->busy||!o->view||!o->prepared||!name||!fn||!eo_origin_valid(origin)||
       !eo_same(origin,&o->origin)||!eo_same(origin,&o->prepared->origin)||strcmp(name,o->prepared->name)||
       eo_saved_current(o->prepared->source,origin)!=1)return -1;
    o->busy=1;int rc=fn(ctx,o->view,origin,o->prepared->values,o->prepared->digest);o->busy=0;return rc;
}
/* Bounded projection for the existing modal. This serializes A's original
 * typed declarations only; values and saved source bytes are never exposed. */
typedef struct {char *out;size_t used,cap;int ok;} eo_writer;
static void input_write(eo_writer *w,const char *p,size_t n){
    if(!w->ok||n>=w->cap-w->used){w->ok=0;return;}memcpy(w->out+w->used,p,n);w->used+=n;w->out[w->used]=0;
}
static void input_json(eo_writer *w,const struct eo_view *v,int n){
    if(n<0){input_write(w,"{}",2);return;}
    int kind=v->nodes[n].kind;
    if(kind==EO_STRING){
        input_write(w,"\"",1);
        for(const unsigned char *p=(const unsigned char *)eo_str(v,n);*p;p++){
            if(*p<32){char b[7];snprintf(b,sizeof b,"\\u%04x",*p);input_write(w,b,6);}
            else {if(*p=='"'||*p=='\\')input_write(w,"\\",1);input_write(w,(const char *)p,1);}
        }input_write(w,"\"",1);
    }else if(kind==EO_INT){char b[32];int z=snprintf(b,sizeof b,"%lld",(long long)eo_number(v,n));input_write(w,b,(size_t)z);
    }else if(kind==EO_BOOL){const char *b=eo_number(v,n)?"true":"false";input_write(w,b,strlen(b));
    }else if(kind==EO_OBJECT||kind==EO_ARRAY){
        input_write(w,kind==EO_OBJECT?"{":"[",1);unsigned i=0;
        for(int c=v->nodes[n].child;c>=0;c=v->nodes[c].next,i++){
            if(i)input_write(w,kind==EO_OBJECT&&(i&1)?":":",",1);input_json(w,v,c);
        }input_write(w,kind==EO_OBJECT?"}":"]",1);
    }else w->ok=0;
}
int eo_inputs_describe(struct eo_saved_source *s,char *out,size_t cap){
    if(!s||s->family!=1||!s->owner||s->owner->entry_source||s->owner->busy||!out||cap<3||eo_saved_current(s,&s->owner->origin)!=1)return -1;
    const struct eo_view *v=s->owner->view;if(v->flows<0)return -1;
    eo_writer w={out,0,cap,1};s->owner->busy=1;input_write(&w,"[",1);
    unsigned i=0;for(int f=v->nodes[v->flows].child;f>=0;f=v->nodes[f].next,i++){
        if(i)input_write(&w,",",1);input_write(&w,"{\"name\":",8);input_json(&w,v,eo_get(v,f,"name"));
        input_write(&w,",\"inputs\":",10);input_json(&w,v,eo_get(v,f,"inputs"));input_write(&w,"}",1);
    }input_write(&w,"]",1);s->owner->busy=0;
    if(!w.ok||eo_saved_current(s,&s->owner->origin)!=1){memset(out,0,cap);return -1;}return 1;
}
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>
static int saved_file(int fd,struct stat *st,int schedule_script) {
    /* Mode2 script bytes follow webd app_regular: deployed root-owned
     * scripts may be 0755/0555, but never group/other writable or aliased.
     * Settings/carrier and the original flow family stay owner-private. */
    return !fstat(fd,st)&&S_ISREG(st->st_mode)&&
        st->st_uid==(schedule_script?0:geteuid())&&st->st_nlink==1&&
        !(st->st_mode&(schedule_script?0022:0077))&&st->st_size>0;
}
static int saved_dir(int fd) {
    struct stat st;return !fstat(fd,&st)&&S_ISDIR(st.st_mode)&&
        st.st_uid==geteuid()&&!(st.st_mode&0022);
}
static int saved_anchor(int directory,int parent,const char *entry) {
    struct stat st,named,above;
    if(!entry||!*entry||strlen(entry)>255||strchr(entry,'/')||!strcmp(entry,".")||!strcmp(entry,"..")||
       fstat(parent,&above)||!S_ISDIR(above.st_mode)||
       !((above.st_uid==geteuid()&&!(above.st_mode&0022))||
         ((above.st_uid==0||above.st_uid==geteuid())&&(above.st_mode&S_ISVTX)))||
       !saved_dir(directory)||fstat(directory,&st)||fstatat(parent,entry,&named,AT_SYMLINK_NOFOLLOW))return 0;
    return S_ISDIR(named.st_mode)&&st.st_dev==named.st_dev&&st.st_ino==named.st_ino&&
        st.st_uid==named.st_uid&&st.st_mode==named.st_mode&&st.st_nlink==named.st_nlink;
}
static int saved_same(const struct stat *a,const struct stat *b) {
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&
        a->st_uid==b->st_uid&&a->st_mode==b->st_mode&&a->st_nlink==b->st_nlink&&
        a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
        a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static char *saved_read(int fd,size_t limit,size_t *length,struct stat *st,int schedule_script) {
    if(!saved_file(fd,st,schedule_script)||(uint64_t)st->st_size>limit)return NULL;
    size_t n=(size_t)st->st_size;char *b=calloc(n+1,1);if(!b)return NULL;
    size_t off=0;while(off<n){ssize_t z=pread(fd,b+off,n-off,(off_t)off);if(z<=0){free(b);return NULL;}off+=(size_t)z;}
    struct stat after;
    if(!saved_file(fd,&after,schedule_script)||!saved_same(st,&after)){memset(b,0,n);free(b);return NULL;}
    *length=n;return b;
}
/* Compact FLOW has one internal SHA-256 provider. Hash the complete retained
 * FD with bounded workspace; the generic saved-source digest ABI is unchanged.
 * Both descriptor and named entry must still identify the same private file.
 * A small streaming chunk keeps retained-source rechecks off a 4KiB stack
 * buffer. This does not change full-file hashing, limits or FD block pins. */
static int saved_compact_hash(int fd,int directory,const char *name,size_t limit,
    struct stat *before,int script,char out[65]) {
    struct stat after,named;unsigned char cache[512],digest[32];
    if(!saved_file(fd,before,script)||(uint64_t)before->st_size>limit||
       fstatat(directory,name,&named,AT_SYMLINK_NOFOLLOW)||!saved_same(before,&named))return 0;
    int ok=eo_schedule_hash_fd(fd,(size_t)before->st_size,cache,sizeof(cache),digest)&&
        saved_file(fd,&after,script)&&saved_same(before,&after)&&
        !fstatat(directory,name,&named,AT_SYMLINK_NOFOLLOW)&&saved_same(before,&named);
    if(ok){static const char hex[]="0123456789abcdef";
        for(unsigned i=0;i<32;i++){out[2*i]=hex[digest[i]>>4];out[2*i+1]=hex[digest[i]&15];}out[64]=0;
    }else memset(out,0,65);
    memset(cache,0,sizeof(cache));memset(digest,0,sizeof(digest));return ok;
}
/* Compact-only held-FD input. The initial ordered block sequence owns both
 * the original full SHA and each block SHA. A later cache reload verifies the
 * complete block before any parser byte is exposed. This is not a filesystem
 * atomic snapshot; original named/FD/stat/lock checks remain mandatory. */
#define EO_FD_BLOCK 4096u
#define EO_FD_BLOCKS (EO_CAP/EO_FD_BLOCK)
typedef struct {
    struct eo_saved_source *source;size_t length,cached;
    unsigned blocks,cache_valid,failed,phase;
    unsigned char pins[EO_FD_BLOCKS][32],cache[EO_FD_BLOCK+3];
} eo_compact_fd_input;
static int compact_fd_fail(eo_compact_fd_input *r){r->failed=1;r->cache_valid=0;return 0;}
static int compact_fd_current(eo_compact_fd_input *r){
    struct eo_saved_source *s=r->source;struct stat opened,named;
    if(r->failed||!s||s->lock<0||fstat(s->lock,&opened)||
       !saved_same(&opened,&s->lock_stat)||
       fstatat(s->directory[1],".lock",&named,AT_SYMLINK_NOFOLLOW)||
       !saved_same(&opened,&named))return compact_fd_fail(r);
    for(unsigned i=0;i<3;i++){
        if(!saved_anchor(s->directory[i],s->parent[i],s->entry[i])||
           !saved_file(s->file[i],&opened,i==0)||!saved_same(&opened,&s->captured[i])||
           fstatat(s->directory[i],s->name[i],&named,AT_SYMLINK_NOFOLLOW)||
           !saved_same(&opened,&named))return compact_fd_fail(r);
    }
    return 1;
}
static int compact_fd_hash(const unsigned char *bytes,size_t length,unsigned char out[32]){
    struct eo_schedule_hash h;int ok=eo_schedule_hash_init(&h)&&
        eo_schedule_hash_update(&h,bytes,length)&&eo_schedule_hash_done(&h,out);
    eo_zero(&h,sizeof h);if(!ok)memset(out,0,32);return ok;
}
static size_t compact_fd_block_size(const eo_compact_fd_input *r,unsigned block){
    size_t offset=(size_t)block*EO_FD_BLOCK;
    if(block>=r->blocks||offset>=r->length)return 0;
    size_t n=r->length-offset;return n>EO_FD_BLOCK?EO_FD_BLOCK:n;
}
static int compact_fd_read(eo_compact_fd_input *r,unsigned block){
    r->cache_valid=0;size_t size=compact_fd_block_size(r,block),used=0;
    if(!size||!compact_fd_current(r))return compact_fd_fail(r);
    while(used<size){
        ssize_t n=pread(r->source->file[2],r->cache+3+used,size-used,
            (off_t)((size_t)block*EO_FD_BLOCK+used));
        if(n<=0)return compact_fd_fail(r);used+=(size_t)n;
    }
    return compact_fd_current(r);
}
static int compact_fd_capture(eo_compact_fd_input *r,struct eo_saved_source *s,char out[65]){
    memset(r,0,sizeof(*r));memset(out,0,65);r->source=s;
    if(!s||!s->compact_script||s->family!=1||
       !saved_file(s->file[2],&s->captured[2],0)||
       (uint64_t)s->captured[2].st_size>EO_CAP)return compact_fd_fail(r);
    r->length=(size_t)s->captured[2].st_size;
    r->blocks=(unsigned)((r->length+EO_FD_BLOCK-1)/EO_FD_BLOCK);
    struct eo_schedule_hash full;unsigned char digest[32],carry[3];size_t carried=0;
    int ok=r->blocks&&r->blocks<=EO_FD_BLOCKS&&eo_schedule_hash_init(&full);
    for(unsigned block=0;ok&&block<r->blocks;block++){
        size_t n=compact_fd_block_size(r,block);
        ok=compact_fd_read(r,block)&&compact_fd_hash(r->cache+3,n,r->pins[block])&&
            eo_schedule_hash_update(&full,r->cache+3,n);
        if(!ok)break;
        /* Only prefix framing is new. The ORIGINAL validator decides every
         * Unicode sequence/control/NUL rule. Hashes use fresh bytes only. */
        memcpy(r->cache+3-carried,carry,carried);size_t joined=n+carried;
        const char *text=(const char *)r->cache+3-carried;size_t cut=0;
        if(block+1==r->blocks){ok=cfg_utf8_valid(text,joined);carried=0;}
        else {
            for(cut=0;cut<=3&&cut<=joined;cut++)if(cfg_utf8_valid(text,joined-cut))break;
            ok=cut<=3&&cut<=joined;
            if(ok){carried=cut;memcpy(carry,text+joined-cut,cut);}
        }
    }
    ok=ok&&!carried&&compact_fd_current(r)&&eo_schedule_hash_done(&full,digest);
    if(ok){static const char hex[]="0123456789abcdef";
        for(unsigned i=0;i<32;i++){out[2*i]=hex[digest[i]>>4];out[2*i+1]=hex[digest[i]&15];}out[64]=0;
    }else compact_fd_fail(r);
    eo_zero(&full,sizeof full);eo_zero(digest,sizeof digest);eo_zero(carry,sizeof carry);
    r->cache_valid=0;return ok;
}
static int compact_fd_byte(void *context,size_t offset){
    eo_compact_fd_input *r=context;
    if(r->failed||offset>=r->length){compact_fd_fail(r);return -1;}
    unsigned block=(unsigned)(offset/EO_FD_BLOCK);
    if(!r->cache_valid||r->cached!=block){
        unsigned char digest[32];size_t size=compact_fd_block_size(r,block);
        int ok=compact_fd_read(r,block)&&compact_fd_hash(r->cache+3,size,digest)&&
            !memcmp(digest,r->pins[block],sizeof digest)&&compact_fd_current(r);
        eo_zero(digest,sizeof digest);
        if(!ok){compact_fd_fail(r);return -1;}
        r->cached=block;r->cache_valid=1;
    }
    return r->cache[3+offset%EO_FD_BLOCK];
}
static int compact_fd_boundary(void *context,unsigned phase){
    eo_compact_fd_input *r=context;
    /* Fatal reads/pins survive every boundary. Only the verified cache is
     * reset, never the error latch or originally captured block sequence. */
    if(r->failed||phase!=r->phase||phase>3||!compact_fd_current(r))return compact_fd_fail(r);
    if(!(phase&1u))r->cache_valid=0;
    r->phase++;return 1;
}
static int saved_compact_flow_decode(struct eo_saved_source *s,struct eo_owner *o,
    struct eo_origin *origin,eo_nfc nfc,void *context){
    eo_compact_fd_input reader;int rc=-1;
    if(!compact_fd_capture(&reader,s,origin->flow))goto done;
    /* Same original eo_load owner/revision/mode limits. The exact original
     * UTF8 check was applied to the same captured fresh block bytes above. */
    if(!o||o->busy||o->in_flight||o->schedule_source||!eo_origin_valid(origin)||
       origin->revision<=o->last||!reader.length||reader.length>EO_CAP)goto done;
    struct eo_origin fixed=*origin;o->busy=1;
    eo_parse_input input={.context=&reader,.byte=compact_fd_byte,
        .boundary=compact_fd_boundary,.length=reader.length};
    struct eo_view *view=eo_decode_input(&input);
    if(reader.failed||reader.phase!=4||!compact_fd_current(&reader)){
        eo_view_dispose(view);view=NULL;
    }
    rc=eo_accept_view(o,view,1,&fixed,nfc,context);
done:
    eo_zero(&reader,sizeof reader);return rc;
}

static void saved_dispose(struct eo_saved_source *s) {
#if defined(LX06_SELECTED_SCRIPT_PROFILE_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    int clean=1;
    for(unsigned i=0;i<3;i++){if(s->file[i]>=0&&close(s->file[i]))clean=0;if(s->directory[i]>=0&&close(s->directory[i]))clean=0;if(s->parent[i]>=0&&close(s->parent[i]))clean=0;}
    if(s->lock>=0&&close(s->lock))clean=0;
    selected_source_disposed(s,clean);
#else
    for(unsigned i=0;i<3;i++){if(s->file[i]>=0)close(s->file[i]);if(s->directory[i]>=0)close(s->directory[i]);if(s->parent[i]>=0)close(s->parent[i]);}
    if(s->lock>=0)close(s->lock);
#endif
    memset(s,0,sizeof(*s));s->lock=-1;
    for(unsigned i=0;i<3;i++)s->file[i]=s->directory[i]=s->parent[i]=-1;
}
int eo_saved_current(void *context,const struct eo_origin *origin) {
    struct eo_saved_source *s=context;
    if(!s||!s->active||!s->owner||!origin||!eo_same(origin,&s->owner->origin))return 0;
#if defined(LX06_SELECTED_SCRIPT_PROFILE_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(!selected_source_local(s))return 0;
#endif
    if(s->family==3){
        if(s->compact_script||s->owner->view||s->owner->prepared||s->owner->schedule_source||
           s->owner->entry_source!=s||!eo_entry_origin_valid(origin)||
           s->directory[2]!=-1||s->parent[2]!=-1||s->file[2]!=-1||s->name[2][0]||s->entry[2][0])return 0;
    }else if((s->family!=1&&s->family!=2)||s->owner->entry_source||
       s->compact_script<0||s->compact_script>1||
       (s->compact_script&&(s->family!=1||s->digest!=ec_saved_digest))||!s->owner->view||
       (s->family==1?s->owner->view->flows<0:s->owner->view->schedules<0))return 0;
    struct stat lock,opened;
    if(fstat(s->lock,&lock)||fstatat(s->directory[1],".lock",&opened,AT_SYMLINK_NOFOLLOW)||
       !saved_same(&lock,&s->lock_stat)||!saved_same(&opened,&lock))return 0;
    const char *expected[]={origin->script,origin->settings,origin->flow};
    const size_t limits[]={1024u*1024u,8192u,s->family==2?65536u:32768u};
    for(unsigned i=0;i<(s->family==3?2u:3u);i++) {
        size_t n=0;struct stat st,named;char digest[65];
        if(!saved_anchor(s->directory[i],s->parent[i],s->entry[i])||fstatat(s->directory[i],s->name[i],&named,AT_SYMLINK_NOFOLLOW)||
           !saved_same(&named,&s->captured[i]))return 0;
        int ok;
        if(s->compact_script){
            ok=saved_compact_hash(s->file[i],s->directory[i],s->name[i],limits[i],&st,i==0,digest)&&
               saved_same(&st,&s->captured[i])&&!strcmp(digest,expected[i]);
        }else{
            char *bytes=saved_read(s->file[i],limits[i],&n,&st,(s->family==2||s->family==3)&&i==0);if(!bytes)return 0;
            ok=saved_same(&st,&s->captured[i])&&s->digest(bytes,n,digest)==1&&!strcmp(digest,expected[i]);
            memset(bytes,0,n);free(bytes);
        }
        if(!ok)return 0;
    }
    return 1;
}
/* Entry hold/release retain the SAME local source and original command
 * closure responsibility. They can never expose an EO view or FLOW token. */
int eo_saved_entry_hold(struct eo_saved_source *s,const struct eo_origin *origin){
    if(!s||s->family!=3||!s->owner||s->owner->busy||s->owner->in_flight||
       s->owner->entry_source!=s||s->owner->view||!eo_entry_origin_valid(origin)||
       eo_saved_current(s,origin)!=1)return -1;
    s->owner->in_flight=1;return 0;
}
int eo_saved_entry_release(struct eo_saved_source *s,const struct eo_origin *origin,eo_consumer proof,void *ctx){
    if(!s||s->family!=3||!s->active||!s->owner||s->owner->entry_source!=s||
       s->owner->view||s->owner->busy||!s->owner->in_flight||!proof||
       !eo_entry_origin_valid(origin)||!eo_same(origin,&s->owner->origin))return -1;
#if defined(LX06_SELECTED_SCRIPT_PROFILE_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(!selected_source_local(s))return -1;
#endif
    s->owner->busy=1;int accepted=proof(ctx,NULL,&s->owner->origin);s->owner->busy=0;
    if(accepted!=1)return -1;
    s->owner->in_flight=0;return 0;
}
static int saved_lock_copy(struct eo_saved_source *s,const struct eo_saved_source *donor) {
    if(!donor||donor==s||!donor->active||donor->family!=2||!donor->owner||
       donor->owner->busy||donor->owner->schedule_source!=donor||
       eo_saved_current((void *)donor,&donor->owner->origin)!=1)return -1;
    struct stat from,to,named,retained;
    if(fstat(donor->directory[1],&from)||fstat(s->directory[1],&to)||
       from.st_dev!=to.st_dev||from.st_ino!=to.st_ino||
       from.st_uid!=to.st_uid||from.st_mode!=to.st_mode||from.st_nlink!=to.st_nlink)return -1;
    int fd=fcntl(donor->lock,F_DUPFD_CLOEXEC,3);if(fd<0)return -1;
    if(fstat(fd,&retained)||!saved_same(&retained,&donor->lock_stat)||
       fstatat(s->directory[1],".lock",&named,AT_SYMLINK_NOFOLLOW)||!saved_same(&named,&retained)){
        close(fd);return -1;
    }
    s->lock=fd;s->lock_stat=retained;return 0;
}
static int saved_load_family(struct eo_saved_source *s,struct eo_owner *owner,const int directories[],
    const int parents[],const char *const entries[],const char *const names[],uint64_t revision,eo_digest digest,eo_nfc nfc,void *context,int family,
    const struct eo_saved_source *lock_source,int compact_lock) {
    if(!s||s->active||!owner||owner->busy||owner->in_flight||!directories||!parents||!entries||!names||!digest||!revision)return -1;
    if((family!=1&&family!=2&&family!=3)||(lock_source&&family!=2)||owner->schedule_source||owner->entry_source||
       (family==3&&(owner->view||owner->prepared||revision<=owner->last))||
       (compact_lock>=0&&(family!=1||lock_source||digest!=ec_saved_digest)))return -1;
    memset(s,0,sizeof(*s));s->lock=-1;for(unsigned i=0;i<3;i++)s->directory[i]=s->file[i]=s->parent[i]=-1;
#if defined(LX06_SELECTED_SCRIPT_PROFILE_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(!selected_source_birth(s))return -1;
#endif
    s->family=family;
    s->compact_script=compact_lock>=0;
    /* A schedule replacement is published only after retained-source reread.
     * A failed replacement keeps the previous unbound object untouched. */
    struct eo_owner next={0};next.last=owner->last;
    struct eo_owner *destination=family!=1?&next:owner;
    if(family!=1)owner->busy=1;
    struct eo_origin origin={.revision=revision};char *hashes[]={origin.script,origin.settings,origin.flow};
    const size_t limits[]={1024u*1024u,8192u,family==2?65536u:32768u};char *carrier=NULL;size_t cn=0;int fd_decoded=0;
    for(unsigned i=0;i<(family==3?2u:3u);i++) {
        if(!names[i]||!*names[i]||strlen(names[i])>=sizeof(s->name[i])||strchr(names[i],'/')||!strcmp(names[i],".")||!strcmp(names[i],"..")||
           !saved_anchor(directories[i],parents[i],entries[i]))goto failed;
        s->directory[i]=fcntl(directories[i],F_DUPFD_CLOEXEC,3);if(s->directory[i]<0)goto failed;
        s->parent[i]=fcntl(parents[i],F_DUPFD_CLOEXEC,3);if(s->parent[i]<0)goto failed;
        strcpy(s->name[i],names[i]);strcpy(s->entry[i],entries[i]);
    }
    if(compact_lock>=0){
        /* Internal caller is the verified compact source below; there is no
         * public borrowed-FD entry. Dup retains its exact exclusive lock. */
        struct stat named;
        s->lock=fcntl(compact_lock,F_DUPFD_CLOEXEC,3);
        if(s->lock<0||fstat(s->lock,&s->lock_stat)||!S_ISREG(s->lock_stat.st_mode)||
           s->lock_stat.st_uid!=geteuid()||s->lock_stat.st_nlink!=1||(s->lock_stat.st_mode&0077)||
           fstatat(s->directory[1],".lock",&named,AT_SYMLINK_NOFOLLOW)||!saved_same(&named,&s->lock_stat))goto failed;
    }else if(lock_source){if(saved_lock_copy(s,lock_source))goto failed;}
    else {
        s->lock=openat(s->directory[1],".lock",O_RDWR|O_NOFOLLOW|O_CLOEXEC);
        if(s->lock<0||fstat(s->lock,&s->lock_stat)||!S_ISREG(s->lock_stat.st_mode)||
           s->lock_stat.st_uid!=geteuid()||s->lock_stat.st_nlink!=1||(s->lock_stat.st_mode&0077)||
           flock(s->lock,LOCK_EX|LOCK_NB))goto failed;
    }
    for(unsigned i=0;i<(family==3?2u:3u);i++) {
        s->file[i]=openat(s->directory[i],names[i],O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        if(s->compact_script&&i<2){
            if(!saved_compact_hash(s->file[i],s->directory[i],s->name[i],limits[i],&s->captured[i],i==0,hashes[i]))goto failed;
            continue;
        }
        if(s->compact_script&&i==2){
            if(saved_compact_flow_decode(s,destination,&origin,nfc,context))goto failed;
            fd_decoded=1;continue;
        }
        size_t n=0;char *b=saved_read(s->file[i],limits[i],&n,&s->captured[i],(family==2||family==3||s->compact_script)&&i==0);if(!b)goto failed;
        int ok=digest(b,n,hashes[i]);
        if(i==2){carrier=b;cn=n;}else{memset(b,0,n);free(b);}
        if(ok!=1)goto failed;
    }
    if(family==3){
        if(!eo_entry_origin_valid(&origin)||carrier||cn||fd_decoded)goto failed;
        destination->origin=origin;destination->last=revision;destination->entry_source=s;
    }else if(!fd_decoded&&eo_load(destination,carrier,cn,family,&origin,nfc,context))goto failed;
    if(carrier){memset(carrier,0,cn);free(carrier);carrier=NULL;}
    s->owner=destination;s->digest=digest;s->active=1;
    if(eo_saved_current(s,&origin)!=1)goto failed;
    if(family!=1){owner->busy=0;eo_clear(owner);*owner=next;memset(&next,0,sizeof(next));s->owner=owner;if(family==2)owner->schedule_source=s;}
    return 0;
failed:
    if(family!=1)owner->busy=0;
    next.entry_source=NULL;eo_clear(&next);
    if(carrier){memset(carrier,0,cn);free(carrier);}saved_dispose(s);return -1;
}
int eo_saved_entry_load(struct eo_saved_source *s,struct eo_owner *owner,const int directories[2],
    const int parents[2],const char *const entries[2],const char *const names[2],uint64_t revision,eo_digest digest){
    return saved_load_family(s,owner,directories,parents,entries,names,revision,digest,NULL,NULL,3,NULL,-1);
}
int eo_saved_load(struct eo_saved_source *s,struct eo_owner *owner,const int directories[3],
    const int parents[3],const char *const entries[3],const char *const names[3],uint64_t revision,eo_digest digest,eo_nfc nfc,void *context) {
    return saved_load_family(s,owner,directories,parents,entries,names,revision,digest,nfc,context,1,NULL,-1);
}
int eo_saved_schedule_load(struct eo_saved_source *s,struct eo_owner *owner,const int directories[3],
    const int parents[3],const char *const entries[3],const char *const names[3],uint64_t revision,eo_digest digest,eo_nfc nfc,void *context) {
    return saved_load_family(s,owner,directories,parents,entries,names,revision,digest,nfc,context,2,NULL,-1);
}
int eo_saved_schedule_load_locked(struct eo_saved_source *s,struct eo_owner *owner,const int directories[3],
    const int parents[3],const char *const entries[3],const char *const names[3],uint64_t revision,eo_digest digest,eo_nfc nfc,void *context,
    const struct eo_saved_source *lock_source) {
    if(!lock_source)return -1;
    return saved_load_family(s,owner,directories,parents,entries,names,revision,digest,nfc,context,2,lock_source,-1);
}
int eo_saved_close(struct eo_saved_source *s) {
    if(!s||!s->active||s->owner->in_flight||s->owner->busy)return -1;
#if defined(LX06_SELECTED_SCRIPT_PROFILE_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
    if(!selected_source_local(s))return -1;
#endif
    if(s->family!=1&&s->family!=2&&s->family!=3)return -1;
    if(s->family==3){
        if(s->owner->entry_source!=s||s->owner->view)return -1;
        s->owner->entry_source=NULL;(void)eo_revoke(s->owner);
    }
    if(s->family==2){
        if(s->owner->schedule_source!=s)return -1;
        s->owner->schedule_source=NULL;
        (void)eo_revoke(s->owner);
    }
    (void)eo_inputs_discard(s->owner);
    saved_dispose(s);return 0;
}
#endif

#if defined(LX06_INTERACTIVE_FLOW_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
#include "schedule-compact.inc"
#endif
