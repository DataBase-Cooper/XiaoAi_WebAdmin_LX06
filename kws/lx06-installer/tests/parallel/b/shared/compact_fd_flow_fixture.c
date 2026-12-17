#define _GNU_SOURCE
#include "app-schedule-compact.h"
#include "schedule-hash.h"
#include "ctl-config.h"
#include "unicode-nfc.h"
#include "object_flow.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
ssize_t __real_pread(int,void *,size_t,off_t);
void *__real_calloc(size_t,size_t);void __real_free(void *);
static int mode,flowdir,settingsdir,started,candidate_seen,fired,probe_seen;
static off_t fill_last_offset=-1;static unsigned fill_fault,backward_fault;
static dev_t flowdev;static ino_t flowino;static size_t reads,read_bytes;
static struct eo_owner *public_owner;static struct eo_saved_source *public_saved;
static void *watched;static size_t watched_size;static unsigned wipes;
static void mutate_flow(void){int fd=openat(flowdir,"actual.sh.json",O_WRONLY|O_NOFOLLOW);assert(fd>=0);assert(pwrite(fd,"\t",1,0)==1&&close(fd)==0);}
static int target(int fd){struct stat st;return !fstat(fd,&st)&&st.st_dev==flowdev&&st.st_ino==flowino;}
ssize_t __wrap_pread(int fd,void *bytes,size_t size,off_t offset){
    int yes=target(fd);if(yes){reads++;if(!fired&&reads==9){
        if(mode==1){fired=1;mutate_flow();}
        if(mode==2){fired=1;errno=EIO;return -1;}
        if(mode==3){fired=1;return 0;}
        if(mode==8){fired=1;assert(renameat(flowdir,"replacement.json",flowdir,"actual.sh.json")==0);}
        if(mode==9){fired=1;assert(renameat(settingsdir,"replacement.lock",settingsdir,".lock")==0);}
    }}
    if(yes&&candidate_seen){
        int backward=fill_last_offset>=4096&&offset<fill_last_offset;
        if(!fired&&((mode>=13&&mode<=15)||(mode>=16&&mode<=17&&backward))){
            assert(started);fired=1;fill_fault=1;backward_fault=(unsigned)backward;
            if(mode>=16)assert(offset==0&&fill_last_offset==4096);
            if(mode==13||mode==16){errno=EIO;return -1;}
            if(mode==14)return 0;
        }
        fill_last_offset=offset;
    }
    if(yes&&mode==4&&!fired&&size>1){fired=1;size/=2;}
    ssize_t n=__real_pread(fd,bytes,size,offset);
    if(yes&&n>0){read_bytes+=(size_t)n;
        if(!fired&&((mode==5&&reads==1)||(mode==6&&reads==9))){((unsigned char *)bytes)[0]='\t';fired=1;}
        if(fill_fault&&(mode==15||mode==17)){((unsigned char *)bytes)[0]='\t';}
    }return n;
}
void *__wrap_calloc(size_t count,size_t size){
    void *p=__real_calloc(count,size);
    if(p&&started&&!candidate_seen&&reads>8&&count==1&&size>sizeof(struct eo_owner)){
        candidate_seen=1;fill_last_offset=-1;watched=p;watched_size=size;
        if(mode==7){fired=1;mutate_flow();}
    }return p;
}
void __wrap_free(void *p){
    if(p&&p==watched){for(size_t i=0;i<watched_size;i++)assert(!((unsigned char *)p)[i]);watched=NULL;wipes++;}
    __real_free(p);
}
static int unused(void *p,const struct eo_view *v,const struct eo_origin *o){(void)p;(void)v;(void)o;assert(!"unpublished owner must refuse borrow");return 1;}
static int original_nfc(void *p,const char *name){
    (void)p;
    if(started){assert(public_owner->busy&&public_owner->view==NULL&&!public_saved->active);probe_seen=1;
        struct eo_origin origin={0};assert(eo_consume(public_owner,&origin,unused,NULL)==-1);
        if(mode==10&&candidate_seen&&!fired){
            fired=1;int fd=openat(settingsdir,"actual.sh.json",O_WRONLY|O_TRUNC|O_NOFOLLOW);assert(fd>=0);
            const char changed[]="{\"schema\":1,\"values\":{\"changed\":1}}";
            assert(write(fd,changed,sizeof changed-1)==sizeof changed-1&&close(fd)==0);
        }
    }return lx06_unicode_nfc_name(NULL,name);
}
static int digest(const void *bytes,size_t length,char out[65]){
    struct eo_schedule_hash hash;unsigned char d[32];static const char hex[]="0123456789abcdef";
    assert(eo_schedule_hash_init(&hash)&&eo_schedule_hash_update(&hash,bytes,length)&&eo_schedule_hash_done(&hash,d));
    for(unsigned i=0;i<32;i++){out[2*i]=hex[d[i]>>4];out[2*i+1]=hex[d[i]&15];}out[64]=0;return 1;
}
static int fingerprint(void *context,const struct eo_view *v,const struct eo_origin *origin){
    (void)origin;struct eo_schedule_hash hash;unsigned char d[32];char *out=context;static const char hex[]="0123456789abcdef";assert(eo_schedule_hash_init(&hash));
    for(unsigned i=0;i<v->count;i++){
        unsigned kind=v->nodes[i].kind;int child=v->nodes[i].child,next=v->nodes[i].next;
        assert(eo_schedule_hash_update(&hash,&kind,sizeof kind)&&eo_schedule_hash_update(&hash,&child,sizeof child)&&eo_schedule_hash_update(&hash,&next,sizeof next));
        if(kind==EO_STRING){const char *s=eo_str(v,(int)i);size_t n=strlen(s);assert(eo_schedule_hash_update(&hash,&n,sizeof n)&&eo_schedule_hash_update(&hash,s,n));}
        if(kind==EO_INT||kind==EO_BOOL){int64_t value=eo_number(v,(int)i);assert(eo_schedule_hash_update(&hash,&value,sizeof value));}
    }
    assert(eo_schedule_hash_done(&hash,d));for(unsigned i=0;i<32;i++){out[2*i]=hex[d[i]>>4];out[2*i+1]=hex[d[i]&15];}out[64]=0;return 1;
}
static struct eo_schedule_run_ref selected;
static int emit(void *p,unsigned i,const struct eo_task *task,const struct eo_schedule_run_ref *ref){(void)p;assert(i==0&&task&&ref&&ref->kind==EO_SCHEDULE_FLOW);selected=*ref;return 1;}
int main(int argc,char **argv){
    assert(argc==4);mode=atoi(argv[2]);int expected=atoi(argv[3]);int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts","settings","carrier"};int dirs[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}settingsdir=dirs[1];flowdir=openat(parent,"flows",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(flowdir>=0);
    int fd=openat(flowdir,"actual.sh.json",O_RDONLY|O_NOFOLLOW);assert(fd>=0);struct stat stat;assert(fstat(fd,&stat)==0&&stat.st_size==32768);flowdev=stat.st_dev;flowino=stat.st_ino;
    char *raw=calloc(32769,1);assert(raw&&read(fd,raw,32769)==32768&&close(fd)==0);
    struct eo_owner *raw_owner=eo_new();assert(raw_owner);struct eo_origin raw_origin={.revision=1};digest("script",6,raw_origin.script);digest("settings",8,raw_origin.settings);digest(raw,32768,raw_origin.flow);
    int original_utf8=cfg_utf8_valid(raw,32768),raw_rc=eo_load(raw_owner,raw,32768,1,&raw_origin,original_nfc,NULL);char raw_hash[65]={0};if(!raw_rc)assert(eo_consume(raw_owner,&raw_origin,fingerprint,raw_hash)==1);
    union eo_compact_schedule_work work;eo_compact_schedule_work_init(&work);struct eo_compact_schedule_root *root=NULL;struct eo_compact_schedule_source *source=NULL;
    assert(eo_compact_schedule_root_open(dirs,parents,entries,&root)==1);
    assert(eo_compact_schedule_load(&work,root,"actual.sh",7,original_nfc,NULL,emit,NULL,&source)==1);
    struct eo_origin expected_origin;assert(eo_compact_schedule_origin(source,&expected_origin)==1);char name[129],inputs[8193];size_t length=0;
    assert(eo_compact_schedule_flow_select(&work,source,&selected,&expected_origin,name,sizeof name,inputs,sizeof inputs,&length)==1);
    struct eo_owner *owner=eo_new();struct eo_saved_source saved={0};assert(owner);public_owner=owner;public_saved=&saved;if(mode==12)owner->last=7;uint64_t original_last=owner->last;
    started=1;int rc=eo_compact_schedule_flow_load(&work,source,&expected_origin,&saved,owner,flowdir,parent,"flows");started=0;
    assert(owner->busy==0&&((rc==1)==expected));
    if(expected){
        assert(raw_rc==0&&saved.active&&owner->view&&owner->origin.revision==7);char hash[65];assert(eo_consume(owner,&owner->origin,fingerprint,hash)==1&&!strcmp(hash,raw_hash));
        assert(eo_saved_current(&saved,&owner->origin)==1&&eo_inputs_prepare(&saved,name,inputs,length)==1);
        br_object_flow *copy=calloc(1,sizeof(*copy));assert(copy&&br_object_flow_copy_prepared(copy,owner,&owner->origin,name)==1&&copy->inputs_verified&&copy->input_count==1&&copy->definition.count==1);free(copy);
        assert(eo_saved_close(&saved)==0);
    }else assert(!saved.active&&!owner->view&&owner->last==original_last);
    if(mode>=1&&mode<=10)assert(fired);if(mode>=13&&mode<=17)assert(fired&&candidate_seen&&fill_fault);if(mode>=16)assert(backward_fault);if(expected)assert(probe_seen);
    eo_free(owner);assert(!watched);eo_free(raw_owner);free(raw);assert(eo_compact_schedule_close(&source)==1&&eo_compact_schedule_root_close(&root)==1);
    assert(close(flowdir)==0);for(unsigned i=0;i<3;i++)assert(close(dirs[i])==0);assert(close(parent)==0);
    printf("{\"mode\":%d,\"expected\":%d,\"load_rc\":%d,\"raw_rc\":%d,\"original_utf8\":%d,\"flow_read_calls\":%zu,\"flow_read_bytes\":%zu,\"candidate_wipes\":%u,\"candidate_seen\":%u,\"fill_fault\":%u,\"backward_fault\":%u,\"private_publish_probe\":%s,\"actual_B_typed\":%s,\"runtime_authorized\":false}\n",mode,expected,rc,raw_rc,original_utf8,reads,read_bytes,wipes,(unsigned)candidate_seen,fill_fault,backward_fault,probe_seen?"true":"false",expected?"true":"false");return 0;
}
