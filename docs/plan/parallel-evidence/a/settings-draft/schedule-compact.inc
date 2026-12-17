/* Compact mode2 implementation shares this TU's original A tokenizer,
 * decoder and EO leaf rules. No B JSON parser and no legacy ABI replacement. */
#include "app-schedule-compact.h"
#include "schedule-hash.h"
typedef struct {
    uint64_t device,inode,size;
    int64_t modified,changed;
    uint32_t modified_ns,changed_ns,mode;
} ec_stamp;
struct eo_compact_schedule_root {
    int directory[3],parent[3],lock;
    unsigned refs,loans,busy;uid_t uid;
    char entry[3][256];ec_stamp lock_stamp;
};
struct eo_compact_schedule_source {
    struct eo_compact_schedule_root *root;
    ec_stamp captured[3];unsigned char digest[3][32];
    uint64_t revision;eo_nfc nfc;void *nfc_context;
    int file[3];unsigned count,held,busy,active;
    char name[65];
};
_Static_assert(sizeof(struct eo_compact_schedule_source)<=512,"compact source budget");
_Static_assert(sizeof(struct eo_compact_schedule_root)<=1152,"compact anchors budget");
enum ec_role { EC_ROOT=1,EC_ITEMS,EC_TASK,EC_CALENDAR,EC_TIME,EC_RUN,EC_MAP,EC_ROWS,EC_ROW,EC_DAYS };
typedef struct {int index;uint16_t seen;uint8_t role,field,count,written;} ec_frame;
typedef struct {
    uint32_t magic,busy;
    int fd,failed,depth;size_t length,cache_start,cache_size;
    unsigned char cache[4096];
    char keys[2][32][33],ids[32][33];
    ec_frame frames[8];struct eo_task task;struct eo_schedule_run_ref run;
    unsigned tasks;eo_nfc nfc;void *nfc_context;
    eo_compact_schedule_task_emit emit;void *emit_context;
    xz_json_events events;
    const struct eo_schedule_run_ref *selected;
    char *output;size_t capacity,used;unsigned rendering,rendered,render_kind;
    char *flow_name;unsigned flow_selecting,flow_has_inputs;
} ec_work;
_Static_assert(sizeof(ec_work)<=EO_COMPACT_SCHEDULE_WORK_BYTES,"complete A workspace budget");
#define EC_MAGIC UINT32_C(0x45435331)
static ec_work *ec_enter(union eo_compact_schedule_work *work){
    if(!work)return NULL;ec_work *w=(ec_work *)work->bytes;
    if(w->magic!=EC_MAGIC||w->busy)return NULL;
    memset(w,0,sizeof(*w));w->magic=EC_MAGIC;w->busy=1;w->depth=-1;return w;
}
static void ec_leave(ec_work *w){if(w){memset(w,0,sizeof(*w));w->magic=EC_MAGIC;}}
void eo_compact_schedule_work_init(union eo_compact_schedule_work *work){
    if(work){memset(work,0,sizeof(*work));((ec_work *)work->bytes)->magic=EC_MAGIC;}
}
static int ec_byte(void *context,size_t offset){
    ec_work *w=context;if(w->failed||offset>=w->length){w->failed=1;return -1;}
    if(offset<w->cache_start||offset>=w->cache_start+w->cache_size){
        size_t want=w->length-offset;if(want>sizeof(w->cache))want=sizeof(w->cache);
        ssize_t n;do{n=pread(w->fd,w->cache,want,(off_t)offset);}while(n<0&&errno==EINTR);
        if(n<=0){w->failed=1;return -1;}w->cache_start=offset;w->cache_size=(size_t)n;
    }
    return w->cache[offset-w->cache_start];
}
static int ec_out(ec_work *w,const char *bytes,size_t length){
    if(!w->rendering)return 1;
    if(length>=w->capacity-w->used){w->failed=1;return 0;}
    memcpy(w->output+w->used,bytes,length);w->used+=length;w->output[w->used]=0;return 1;
}
typedef struct {char *out;size_t capacity,used;unsigned code,min,need,characters;int flow;ec_work *render;} ec_string;
static int ec_string_bytes(void *context,const char *bytes,size_t length){
    ec_string *s=context;
    for(size_t i=0;i<length;i++){
        unsigned c=(unsigned char)bytes[i],cp=0;int complete=0;
        if(!s->need){
            if(c<128){cp=c;complete=1;}
            else if(c>=0xc2&&c<=0xdf){s->code=c&31;s->need=1;s->min=128;}
            else if(c>=0xe0&&c<=0xef){s->code=c&15;s->need=2;s->min=2048;}
            else if(c>=0xf0&&c<=0xf4){s->code=c&7;s->need=3;s->min=65536;}
            else return -1;
        }else{
            if((c&192)!=128)return -1;s->code=(s->code<<6)|(c&63);
            if(!--s->need){cp=s->code;complete=1;if(cp<s->min||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return -1;}
        }
        if(complete){if(!cp)return -1;s->characters++;
            if(s->flow&&(s->characters>32||cp<32||cp==127||(cp>=128&&cp<=159)))return -1;}
        if(s->out){if(s->used+1>=s->capacity)return -1;s->out[s->used]=(char)c;}
        s->used++;
        if(s->render){char escaped[6];size_t n=1;escaped[0]=(char)c;
            if(c<32){static const char hex[]="0123456789abcdef";memcpy(escaped,"\\u00",4);escaped[4]=hex[c>>4];escaped[5]=hex[c&15];n=6;}
            else if(c=='"'||c=='\\'){escaped[0]='\\';escaped[1]=(char)c;n=2;}
            if(!ec_out(s->render,escaped,n))return -1;
        }
    }
    return 0;
}
static int ec_string_read(ec_work *w,size_t start,size_t end,char *out,size_t capacity,int flow,ec_work *render){
    ec_string s={.out=out,.capacity=capacity,.flow=flow,.render=render};size_t length=0;
    if(render&&!ec_out(w,"\"",1))return 0;
    if(xz_json_decode_visit(&w->events,start,end,1,ec_string_bytes,&s,&length)||s.need)return 0;
    if(out)out[s.used]=0;
    if(flow&&(!s.characters||!w->nfc||w->nfc(w->nfc_context,out)!=1))return 0;
    return !render||ec_out(w,"\"",1);
}
static int ec_primitive(ec_work *w,size_t start,size_t end,int *kind,int64_t *number){
    char text[24];size_t n=end-start;if(!n||n>=sizeof(text))return 0;
    for(size_t i=0;i<n;i++){int c=ec_byte(w,start+i);if(c<0)return 0;text[i]=(char)c;}text[n]=0;
    if(!strcmp(text,"true")||!strcmp(text,"false")){*kind=EO_BOOL;*number=!strcmp(text,"true");return 1;}
    if(!strcmp(text,"null")){*kind=EO_NULL;*number=0;return 1;}
    const char *p=text;if(*p=='-')p++;if(!*p||(*p=='0'&&p[1]))return 0;
    for(;*p;p++)if(*p<'0'||*p>'9')return 0;
    errno=0;char *last;*number=strtoll(text,&last,10);if(errno||*last)return 0;*kind=EO_INT;return 1;
}
static unsigned ec_key(unsigned role,const char *name){
    const char *table=role==EC_ROOT?"version|items|":role==EC_TASK?"id|enabled|audible|timezone|calendar|time|grace_s|announce_ttl_s|run|":
        role==EC_CALENDAR?"kind|anchor_date|interval_days|days|":role==EC_TIME?"kind|at|start|end|":
        role==EC_RUN?"flow|inputs|action|target|params|":NULL;
    if(!table)return 0;unsigned index=1;
    for(const char *p=table;*p;index++){const char *end=strchr(p,'|');if(!end)return 0;
        if(strlen(name)==(size_t)(end-p)&&!memcmp(name,p,(size_t)(end-p)))return index;p=end+1;}
    return 0;
}
static int ec_object(unsigned role){return role!=EC_ITEMS&&role!=EC_ROWS&&role!=EC_DAYS;}
static int ec_leaf(ec_work *w,ec_frame *f,int kind,const char *text,int64_t number){
    unsigned field=f->field;struct eo_task *t=&w->task;
    if(f->role==EC_MAP||f->role==EC_ROW)return kind==EO_STRING||kind==EO_INT||kind==EO_BOOL||kind==EO_NULL;
    if(f->role==EC_DAYS){if(kind!=EO_INT||number<1||number>31)return 0;uint32_t bit=UINT32_C(1)<<(number-1);if(t->days&bit)return 0;t->days|=bit;return 1;}
    if(f->role==EC_ROOT)return field==1&&kind==EO_INT&&number==1;
    if(f->role==EC_TASK){
        if(field==1){if(kind!=EO_STRING||!eo_ident(text))return 0;strcpy(t->id,text);return 1;}
        if(field==2||field==3){if(kind!=EO_BOOL)return 0;if(field==2)t->enabled=(unsigned)number;else t->audible=(unsigned)number;return 1;}
        if(field==4)return kind==EO_STRING&&!strcmp(text,"Asia/Shanghai");
        if(field==7||field==8){if(kind!=EO_INT||number<(field==7?0:60)||number>86400)return 0;
            if(field==7)t->grace_s=(unsigned)number;else t->announce_ttl_s=(unsigned)number;return 1;}
        return 0;
    }
    if(f->role==EC_CALENDAR){
        if(field==1){if(kind!=EO_STRING)return 0;t->calendar=!strcmp(text,"daily")?1:!strcmp(text,"every_n_days")?2:!strcmp(text,"weekly")?3:!strcmp(text,"monthly")?4:0;return t->calendar!=0;}
        if(field==2){if(kind!=EO_STRING||!eo_date(text))return 0;t->year=(unsigned)atoi(text);t->month=(unsigned)atoi(text+5);t->day=(unsigned)atoi(text+8);return 1;}
        if(field==3){if(kind!=EO_INT||number<1||number>365)return 0;t->interval_days=(unsigned)number;return 1;}return 0;
    }
    if(f->role==EC_TIME){
        if(kind!=EO_STRING)return 0;
        if(field==1){if(strcmp(text,"fixed")&&strcmp(text,"random"))return 0;t->random=!strcmp(text,"random");return 1;}
        int minute=eo_minute(text);if(minute<0)return 0;if(field==2||field==3)t->first_minute=(unsigned)minute;else if(field==4)t->last_minute=(unsigned)minute;else return 0;return 1;
    }
    if(f->role==EC_RUN){
        if(kind!=EO_STRING||!*text)return 0;
        if(field==1)return !strpbrk(text,":/\\");
        if(field==3)return strlen(text)<=128&&!strpbrk(text," \t\r\n/:");
        if(field==4)return strlen(text)<=128;return 0;
    }
    return 0;
}
static int ec_token(void *context,int index,xz_json_type type,size_t start,size_t end,int parent){
    ec_work *w=context;if(w->failed)return -1;ec_frame *f=w->depth>=0?&w->frames[w->depth]:NULL;
    if((f?f->index:-1)!=parent)return -1;
    if(f&&ec_object(f->role)&&!f->field){
        char key[129];if(type!=XZ_JSON_STRING||!ec_string_read(w,start,end,key,sizeof(key),0,NULL)||
            !*key||strlen(key)!=end-start||strchr(key,'|'))return -1;
        unsigned field;
        if(f->role==EC_MAP||f->role==EC_ROW){
            if(!eo_ident(key)||f->count>=32)return -1;unsigned slot=f->role==EC_ROW;
            for(unsigned i=0;i<f->count;i++)if(!strcmp(w->keys[slot][i],key))return -1;
            strcpy(w->keys[slot][f->count],key);field=1;
        }else{
            field=ec_key(f->role,key);if(!field||(f->seen&(1U<<field)))return -1;f->seen|=(uint16_t)(1U<<field);
        }
        if(w->rendering){if(f->written++&&!ec_out(w,",",1))return -1;
            if(!ec_string_read(w,start,end,NULL,0,0,w)||!ec_out(w,":",1))return -1;}
        f->count++;f->field=(uint8_t)field;return 0;
    }
    if(f&&!ec_object(f->role)){
        unsigned max=f->role==EC_DAYS?31:32;if(f->count>=max)return -1;
        if(w->rendering&&f->written++&&!ec_out(w,",",1))return -1;f->count++;
    }
    if(type==XZ_JSON_OBJECT||type==XZ_JSON_ARRAY){
        unsigned role=0;
        if(!f)role=type==XZ_JSON_OBJECT?EC_ROOT:0;
        else if(f->role==EC_ROOT&&f->field==2&&type==XZ_JSON_ARRAY)role=EC_ITEMS;
        else if(f->role==EC_ITEMS&&type==XZ_JSON_OBJECT)role=EC_TASK;
        else if(f->role==EC_TASK&&type==XZ_JSON_OBJECT)role=f->field==5?EC_CALENDAR:f->field==6?EC_TIME:f->field==9?EC_RUN:0;
        else if(f->role==EC_CALENDAR&&f->field==4&&type==XZ_JSON_ARRAY)role=EC_DAYS;
        else if(f->role==EC_RUN&&(f->field==2||f->field==5)&&type==XZ_JSON_OBJECT)role=EC_MAP;
        else if(f->role==EC_MAP&&type==XZ_JSON_ARRAY)role=EC_ROWS;
        else if(f->role==EC_ROWS&&type==XZ_JSON_OBJECT)role=EC_ROW;
        if(!role||w->depth+1>=(int)(sizeof(w->frames)/sizeof(*w->frames)))return -1;
        if(role==EC_TASK){memset(&w->task,0,sizeof(w->task));w->task.grace_s=3600;w->task.announce_ttl_s=86400;w->task.run_node=-1;memset(&w->run,0,sizeof(w->run));}
        if(role==EC_RUN){w->run.offset=(uint32_t)start;w->run.ordinal=(uint16_t)w->tasks;
            if(w->selected&&w->selected->ordinal==w->tasks){if(start!=w->selected->offset)return -1;
                if(w->flow_name)w->flow_selecting=1;else w->rendering=1;}}
        if(role==EC_MAP&&w->flow_selecting&&f&&f->role==EC_RUN&&f->field==2){
            w->rendering=1;w->flow_has_inputs=1;
        }
        if(w->rendering&&!ec_out(w,type==XZ_JSON_OBJECT?"{":"[",1))return -1;
        if(f)f->field=0;w->frames[++w->depth]=(ec_frame){.index=index,.role=(uint8_t)role};return 0;
    }
    if(!f)return -1;int kind;int64_t number=0;char text[129]={0};
    if(type==XZ_JSON_STRING){
        int scalar=f->role==EC_MAP||f->role==EC_ROW,flow=f->role==EC_RUN&&f->field==1;
        if(!ec_string_read(w,start,end,scalar?NULL:text,scalar?0:sizeof(text),flow,NULL))return -1;kind=EO_STRING;
    }else if(type==XZ_JSON_PRIMITIVE){if(!ec_primitive(w,start,end,&kind,&number))return -1;}
    else return -1;
    if(!ec_leaf(w,f,kind,text,number))return -1;
    if(w->flow_selecting&&f->role==EC_RUN&&f->field==1)strcpy(w->flow_name,text);
    if(w->rendering){
        if(kind==EO_STRING){if(!ec_string_read(w,start,end,NULL,0,0,w))return -1;}
        else {char value[32];const char *s=kind==EO_BOOL?(number?"true":"false"):kind==EO_NULL?"null":value;
            if(kind==EO_INT)snprintf(value,sizeof(value),"%lld",(long long)number);if(!ec_out(w,s,strlen(s)))return -1;}
    }
    f->field=0;return 0;
}
static int ec_end(void *context,int index,size_t end){
    ec_work *w=context;if(w->failed||w->depth<0)return -1;ec_frame *f=&w->frames[w->depth];
    if(f->index!=index||f->field)return -1;unsigned seen=f->seen;struct eo_task *t=&w->task;
    if(f->role==EC_ROOT&&seen!=6)return -1;
    if(f->role==EC_TASK){
        unsigned required=(1U<<1)|(1U<<5)|(1U<<6)|(1U<<9);if((seen&required)!=required||w->tasks>=32)return -1;
        for(unsigned i=0;i<w->tasks;i++)if(!strcmp(w->ids[i],t->id))return -1;strcpy(w->ids[w->tasks],t->id);
        if(w->emit&&w->emit(w->emit_context,w->tasks,t,&w->run)!=1)return -1;w->tasks++;
    }
    if(f->role==EC_CALENDAR){
        unsigned required=t->calendar==1?2:t->calendar==2?14:t->calendar>=3?18:0;
        if(!required||seen!=required||(t->calendar>=3&&!t->days)||(t->calendar==3&&(t->days&~UINT32_C(127))))return -1;
    }
    if(f->role==EC_TIME){if(seen!=(t->random?26u:6u))return -1;
        if(t->random){if(t->last_minute<t->first_minute)return -1;}else t->last_minute=t->first_minute;
    }
    if(f->role==EC_RUN){
        if(seen&2){if(seen&~6u)return -1;w->run.kind=EO_SCHEDULE_FLOW;}
        else {if(!(seen&8)||(seen&~56u))return -1;w->run.kind=EO_SCHEDULE_ACTION;}
        w->run.length=(uint32_t)(end-w->run.offset);
        if(w->flow_selecting){
            if(memcmp(w->selected,&w->run,sizeof(w->run))||w->run.kind!=EO_SCHEDULE_FLOW||!*w->flow_name)return -1;
            w->render_kind=EO_SCHEDULE_FLOW;w->rendered=1;
        }else if(w->rendering){
            if(memcmp(w->selected,&w->run,sizeof(w->run)))return -1;
            if(w->run.kind==EO_SCHEDULE_ACTION&&!(seen&32)&&!ec_out(w,",\"params\":{}",12))return -1;
            w->render_kind=w->run.kind;w->rendered=1;
        }
    }
    if(f->role==EC_ROW&&!f->count)return -1;
    if(w->rendering&&!ec_out(w,ec_object(f->role)?"}":"]",1))return -1;
    if(f->role==EC_MAP&&w->flow_selecting&&w->depth>0&&w->frames[w->depth-1].role==EC_RUN)w->rendering=0;
    if(f->role==EC_RUN){w->rendering=0;w->flow_selecting=0;}w->depth--;return 0;
}
static int ec_parse(ec_work *w,int fd,size_t length,eo_nfc nfc,void *nfc_context,
    eo_compact_schedule_task_emit emit,void *emit_context,const struct eo_schedule_run_ref *selected,
    char *output,size_t capacity){
    w->fd=fd;w->length=length;w->cache_size=0;w->depth=-1;w->nfc=nfc;w->nfc_context=nfc_context;
    w->emit=emit;w->emit_context=emit_context;w->selected=selected;w->output=output;w->capacity=capacity;
    w->events=(xz_json_events){w,ec_byte,ec_token,ec_end};
    return !xz_json_visit(&w->events,length)&&!w->failed&&w->depth==-1&&(!selected||w->rendered);
}
static int ec_stamp_stat(const struct stat *st,ec_stamp *out,uid_t uid,unsigned forbidden,int nonempty){
    if(!S_ISREG(st->st_mode)||st->st_uid!=uid||st->st_nlink!=1||(st->st_mode&forbidden)||
       st->st_size<0||(nonempty&&!st->st_size)||st->st_mtim.tv_nsec<0||st->st_mtim.tv_nsec>=1000000000||
       st->st_ctim.tv_nsec<0||st->st_ctim.tv_nsec>=1000000000)return 0;
    memset(out,0,sizeof(*out));out->device=(uint64_t)st->st_dev;out->inode=(uint64_t)st->st_ino;
    out->size=(uint64_t)st->st_size;out->modified=(int64_t)st->st_mtim.tv_sec;out->changed=(int64_t)st->st_ctim.tv_sec;
    out->modified_ns=(uint32_t)st->st_mtim.tv_nsec;out->changed_ns=(uint32_t)st->st_ctim.tv_nsec;out->mode=(uint32_t)st->st_mode;return 1;
}
static int ec_stamp_fd(int fd,ec_stamp *out,uid_t uid,unsigned forbidden,int nonempty){
    struct stat st;return !fstat(fd,&st)&&ec_stamp_stat(&st,out,uid,forbidden,nonempty);
}
static int ec_root_current(const struct eo_compact_schedule_root *root){
    if(!root||root->uid!=geteuid()||root->lock<0)return 0;
    for(unsigned i=0;i<3;i++)if(!saved_anchor(root->directory[i],root->parent[i],root->entry[i]))return 0;
    ec_stamp retained,named;struct stat st;
    return ec_stamp_fd(root->lock,&retained,root->uid,0077,0)&&
        !memcmp(&retained,&root->lock_stamp,sizeof(retained))&&
        !fstatat(root->directory[1],".lock",&st,AT_SYMLINK_NOFOLLOW)&&
        ec_stamp_stat(&st,&named,root->uid,0077,0)&&!memcmp(&retained,&named,sizeof(named));
}
static void ec_root_dispose(struct eo_compact_schedule_root *root){
    if(!root)return;for(unsigned i=0;i<3;i++){if(root->directory[i]>=0)close(root->directory[i]);if(root->parent[i]>=0)close(root->parent[i]);}
    if(root->lock>=0)close(root->lock);memset(root,0,sizeof(*root));free(root);
}
int eo_compact_schedule_root_open(const int directories[3],const int parents[3],
    const char *const entries[3],struct eo_compact_schedule_root **out){
    if(!directories||!parents||!entries||!out||*out)return -1;
    struct eo_compact_schedule_root *root=calloc(1,sizeof(*root));if(!root)return -1;
    root->lock=-1;root->uid=geteuid();for(unsigned i=0;i<3;i++)root->directory[i]=root->parent[i]=-1;
    for(unsigned i=0;i<3;i++){
        if(!saved_anchor(directories[i],parents[i],entries[i]))goto failed;
        root->directory[i]=fcntl(directories[i],F_DUPFD_CLOEXEC,3);root->parent[i]=fcntl(parents[i],F_DUPFD_CLOEXEC,3);
        if(root->directory[i]<0||root->parent[i]<0)goto failed;strcpy(root->entry[i],entries[i]);
    }
    root->lock=openat(root->directory[1],".lock",O_RDWR|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(root->lock<0||!ec_stamp_fd(root->lock,&root->lock_stamp,root->uid,0077,0)||
       flock(root->lock,LOCK_EX|LOCK_NB)||!ec_root_current(root))goto failed;
    *out=root;return 1;
failed:ec_root_dispose(root);return -1;
}
int eo_compact_schedule_root_close(struct eo_compact_schedule_root **root){
    if(!root||!*root||(*root)->refs||(*root)->loans||(*root)->busy)return -1;
    ec_root_dispose(*root);*root=NULL;return 1;
}
int eo_compact_schedule_root_retain(struct eo_compact_schedule_root *root){
    if(!root||root->busy||root->loans==UINT_MAX||!ec_root_current(root))return -1;root->loans++;return 1;
}
int eo_compact_schedule_root_unretain(struct eo_compact_schedule_root *root){
    if(!root||root->busy||!root->loans)return -1;root->loans--;return 1;
}
int eo_compact_schedule_root_current(const struct eo_compact_schedule_root *root){return root&&!root->busy&&ec_root_current(root);}
int eo_compact_schedule_root_directory(const struct eo_compact_schedule_root *root,unsigned index){
    return root&&!root->busy&&index<3&&ec_root_current(root)?root->directory[index]:-1;
}
size_t eo_compact_schedule_root_bytes(const struct eo_compact_schedule_root *root){return root?sizeof(*root):0;}
size_t eo_compact_schedule_source_bytes(const struct eo_compact_schedule_source *source){return source&&source->active?sizeof(*source):0;}
const char *eo_compact_schedule_name(const struct eo_compact_schedule_source *source){return source&&source->active?source->name:NULL;}
size_t eo_compact_schedule_count(const struct eo_compact_schedule_source *source){return source&&source->active?source->count:0;}
static void ec_hex(char out[65],const unsigned char bytes[32]){
    static const char hex[]="0123456789abcdef";
    for(unsigned i=0;i<32;i++){out[2*i]=hex[bytes[i]>>4];out[2*i+1]=hex[bytes[i]&15];}out[64]=0;
}
int eo_compact_schedule_origin(const struct eo_compact_schedule_source *source,struct eo_origin *out){
    if(!source||!source->active||!out)return -1;memset(out,0,sizeof(*out));out->revision=source->revision;
    ec_hex(out->script,source->digest[0]);ec_hex(out->settings,source->digest[1]);ec_hex(out->flow,source->digest[2]);return 1;
}
static int ec_expected(const struct eo_compact_schedule_source *source,const struct eo_origin *expected){
    struct eo_origin actual;if(!eo_origin_valid(expected)||eo_compact_schedule_origin(source,&actual)!=1)return 0;
    return eo_same(&actual,expected);
}
static int ec_name(const char *name){
    if(!name||!*name||name[0]=='.'||strstr(name,".."))return 0;size_t n=0;
    for(;name[n];n++){unsigned c=(unsigned char)name[n];if(n>=64||!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||
        (c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return 0;}return 1;
}
static int ec_named(const struct eo_compact_schedule_source *source,unsigned index,ec_stamp *out){
    char name[80];if(index)snprintf(name,sizeof(name),"%s.json",source->name);else strcpy(name,source->name);
    struct stat st;return !fstatat(source->root->directory[index],name,&st,AT_SYMLINK_NOFOLLOW)&&
        ec_stamp_stat(&st,out,index?source->root->uid:0,index?0077:0022,1);
}
static int ec_hash(ec_work *work,const struct eo_compact_schedule_source *source,unsigned index,unsigned char result[32]){
    ec_stamp before,after,named;const ec_stamp *expected=&source->captured[index];
    static const size_t limits[]={1024u*1024u,8192u,65536u};uid_t uid=index?source->root->uid:0;unsigned mode=index?0077:0022;
    if(!ec_stamp_fd(source->file[index],&before,uid,mode,1)||before.size>limits[index]||memcmp(&before,expected,sizeof(before))||
       !ec_named(source,index,&named)||memcmp(&before,&named,sizeof(before)))return 0;
    /* The existing vendor SHA consumes this exact retained FD through the
     * existing cache. Its bounded stack context has no provider/heap cost. */
    int ok=eo_schedule_hash_fd(source->file[index],(size_t)before.size,work->cache,sizeof(work->cache),result);
    memset(work->cache,0,sizeof(work->cache));work->cache_size=0;
    return ok&&ec_stamp_fd(source->file[index],&after,uid,mode,1)&&!memcmp(&before,&after,sizeof(before))&&
        ec_named(source,index,&named)&&!memcmp(&before,&named,sizeof(before));
}
static int ec_current(ec_work *work,const struct eo_compact_schedule_source *source){
    if(!source||!source->active||!ec_root_current(source->root))return 0;
    unsigned char digest[32];int ok=1;
    for(unsigned i=0;i<3&&ok;i++)ok=ec_hash(work,source,i,digest)&&!memcmp(digest,source->digest[i],sizeof(digest));
    memset(digest,0,sizeof(digest));return ok&&ec_root_current(source->root);
}
static int ec_saved_digest(const void *bytes,size_t length,char out[65]){
    struct eo_schedule_hash hash;unsigned char digest[32];
    int ok=eo_schedule_hash_init(&hash)&&eo_schedule_hash_update(&hash,bytes,length)&&eo_schedule_hash_done(&hash,digest);
    if(ok)ec_hex(out,digest);else memset(out,0,65);
    memset(&hash,0,sizeof(hash));memset(digest,0,sizeof(digest));return ok?1:-1;
}
int eo_compact_schedule_flow_load(union eo_compact_schedule_work *workspace,
    struct eo_compact_schedule_source *source,const struct eo_origin *expected,
    struct eo_saved_source *saved,struct eo_owner *owner,int flow_directory,int flow_parent,const char *flow_entry){
    if(!source||!source->active||source->busy||source->held||!source->root||source->root->busy||
       !saved||saved->active||!owner||owner->view||owner->busy||owner->in_flight||owner->prepared||
       owner->schedule_source||!ec_expected(source,expected))return -1;
    ec_work *work=ec_enter(workspace);if(!work)return -1;
    struct eo_compact_schedule_root *root=source->root;source->busy=root->busy=owner->busy=1;int rc=-1;
    struct eo_owner candidate={.last=owner->last};struct eo_saved_source staged={0};
    if(!ec_current(work,source)||!saved_anchor(flow_directory,flow_parent,flow_entry))goto done;
    int directories[]={root->directory[0],root->directory[1],flow_directory};
    int parents[]={root->parent[0],root->parent[1],flow_parent};
    const char *entries[]={root->entry[0],root->entry[1],flow_entry};
    char carrier[80];snprintf(carrier,sizeof carrier,"%s.json",source->name);
    const char *names[]={source->name,carrier,carrier};
    if(saved_load_family(&staged,&candidate,directories,parents,entries,names,source->revision,
       ec_saved_digest,source->nfc,source->nfc_context,1,NULL,root->lock))goto done;
    candidate.busy=1;
    if(strcmp(candidate.origin.script,expected->script)||strcmp(candidate.origin.settings,expected->settings)||
       candidate.origin.revision!=expected->revision||!ec_current(work,source))goto done;
    /* Both original saved_current and outer ec_current have succeeded. No
     * candidate owner/view/active source was publicly installed before this.
     * This is the existing serialized-owner point-in-time commit, not an FS
     * transaction that prevents future writes. */
    candidate.busy=0;owner->busy=0;eo_clear(owner);*owner=candidate;
    memset(&candidate,0,sizeof candidate);*saved=staged;saved->owner=owner;
    memset(&staged,0,sizeof staged);rc=1;
done:
    candidate.busy=0;
    if(staged.active)(void)eo_saved_close(&staged);
    (void)eo_revoke(&candidate);eo_zero(&candidate,sizeof candidate);eo_zero(&staged,sizeof staged);
    owner->busy=0;source->busy=root->busy=0;ec_leave(work);return rc;
}

static void ec_source_dispose(struct eo_compact_schedule_source *source){
    if(!source)return;struct eo_compact_schedule_root *root=source->root;
    for(unsigned i=0;i<3;i++)if(source->file[i]>=0)close(source->file[i]);
    if(root&&root->refs)root->refs--;memset(source,0,sizeof(*source));free(source);
}
int eo_compact_schedule_load(union eo_compact_schedule_work *workspace,struct eo_compact_schedule_root *root,
    const char *script,uint64_t revision,eo_nfc nfc,void *nfc_context,eo_compact_schedule_task_emit emit,
    void *emit_context,struct eo_compact_schedule_source **out){
    if(!root||root->busy||root->refs==UINT_MAX||!ec_root_current(root)||!ec_name(script)||!revision||!emit||!out||*out)return -1;
    ec_work *work=ec_enter(workspace);if(!work)return -1;root->busy=1;
    struct eo_compact_schedule_source *source=calloc(1,sizeof(*source));int rc=-1;if(!source)goto done;
    source->root=root;root->refs++;for(unsigned i=0;i<3;i++)source->file[i]=-1;
    source->revision=revision;source->nfc=nfc;source->nfc_context=nfc_context;strcpy(source->name,script);
    for(unsigned i=0;i<3;i++){
        char name[80];if(i)snprintf(name,sizeof(name),"%s.json",script);else strcpy(name,script);
        source->file[i]=openat(root->directory[i],name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        if(source->file[i]<0||!ec_stamp_fd(source->file[i],&source->captured[i],i?root->uid:0,i?0077:0022,1)||
           !ec_hash(work,source,i,source->digest[i]))goto done;
    }
    source->active=1;
    if(!ec_parse(work,source->file[2],(size_t)source->captured[2].size,nfc,nfc_context,emit,emit_context,NULL,NULL,0)||
       !ec_current(work,source))goto done;
    source->count=work->tasks;*out=source;source=NULL;rc=1;
done:ec_source_dispose(source);root->busy=0;ec_leave(work);return rc;
}
int eo_compact_schedule_current(union eo_compact_schedule_work *workspace,struct eo_compact_schedule_source *source,
    const struct eo_origin *expected){
    if(!source||source->busy||source->root->busy||!ec_expected(source,expected))return 0;
    ec_work *work=ec_enter(workspace);if(!work)return 0;source->busy=source->root->busy=1;
    int ok=ec_current(work,source);source->busy=source->root->busy=0;ec_leave(work);return ok;
}
int eo_compact_schedule_hold(union eo_compact_schedule_work *workspace,struct eo_compact_schedule_source *source,
    const struct eo_origin *expected){
    if(!source||source->held||source->busy||source->root->busy||!ec_expected(source,expected))return -1;
    ec_work *work=ec_enter(workspace);if(!work)return -1;source->busy=source->root->busy=1;
    int ok=ec_current(work,source);if(ok)source->held=1;source->busy=source->root->busy=0;ec_leave(work);return ok?1:-1;
}
int eo_compact_schedule_release(struct eo_compact_schedule_source *source,const struct eo_origin *expected,
    eo_compact_schedule_retire_proof proof,void *context){
    if(!source||!source->held||source->busy||source->root->busy||!ec_expected(source,expected)||!proof)return -1;
    source->busy=source->root->busy=1;struct eo_origin origin;eo_compact_schedule_origin(source,&origin);
    int ok=proof(context,&origin)==1;if(ok)source->held=0;memset(&origin,0,sizeof(origin));
    source->busy=source->root->busy=0;return ok?1:-1;
}
int eo_compact_schedule_close(struct eo_compact_schedule_source **source){
    if(!source||!*source||(*source)->held||(*source)->busy||(*source)->root->busy)return -1;
    ec_source_dispose(*source);*source=NULL;return 1;
}
int eo_compact_schedule_run_render(union eo_compact_schedule_work *workspace,struct eo_compact_schedule_source *source,
    const struct eo_schedule_run_ref *ref,const struct eo_origin *expected,char *output,size_t capacity,size_t *length,unsigned *kind){
    if(length)*length=0;if(kind)*kind=0;
    if(!output||!capacity||capacity>8193)return -1;memset(output,0,capacity);
    if(!source||source->held||source->busy||source->root->busy||!ref||!length||!kind||ref->reserved||
       ref->ordinal>=source->count||!ref->length||ref->offset>=source->captured[2].size||
       ref->length>source->captured[2].size-ref->offset||!ec_expected(source,expected))return -1;
    ec_work *work=ec_enter(workspace);if(!work)return -1;source->busy=source->root->busy=1;
    int ok=ec_current(work,source)&&ec_parse(work,source->file[2],(size_t)source->captured[2].size,
        source->nfc,source->nfc_context,NULL,NULL,ref,output,capacity)&&work->tasks==source->count&&ec_current(work,source);
    if(ok){*length=work->used;*kind=work->render_kind;}else memset(output,0,capacity);
    source->busy=source->root->busy=0;ec_leave(work);return ok?1:-1;
}
int eo_compact_schedule_flow_select(union eo_compact_schedule_work *workspace,struct eo_compact_schedule_source *source,
    const struct eo_schedule_run_ref *ref,const struct eo_origin *expected,char *name,size_t name_capacity,
    char *inputs,size_t capacity,size_t *length){
    if(length)*length=0;
    if(!name||name_capacity<129||!inputs||capacity<3||capacity>8193)return -1;
    memset(name,0,name_capacity);memset(inputs,0,capacity);
    if(!source||source->held||source->busy||source->root->busy||!ref||!length||ref->reserved||ref->kind!=EO_SCHEDULE_FLOW||
       ref->ordinal>=source->count||!ref->length||ref->offset>=source->captured[2].size||
       ref->length>source->captured[2].size-ref->offset||!ec_expected(source,expected))return -1;
    ec_work *work=ec_enter(workspace);if(!work)return -1;source->busy=source->root->busy=1;work->flow_name=name;
    int ok=ec_current(work,source)&&ec_parse(work,source->file[2],(size_t)source->captured[2].size,
        source->nfc,source->nfc_context,NULL,NULL,ref,inputs,capacity)&&work->tasks==source->count&&
        work->render_kind==EO_SCHEDULE_FLOW&&*name&&ec_current(work,source);
    if(ok){
        if(!work->flow_has_inputs){memcpy(inputs,"{}",3);work->used=2;}
        *length=work->used;
    }else{memset(name,0,name_capacity);memset(inputs,0,capacity);}
    source->busy=source->root->busy=0;ec_leave(work);return ok?1:-1;
}
