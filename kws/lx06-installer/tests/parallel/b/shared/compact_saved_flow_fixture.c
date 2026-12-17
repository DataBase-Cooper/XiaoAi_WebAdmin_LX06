#define _GNU_SOURCE
#include "app-schedule-compact.h"
#include "schedule-hash.h"
#include "../../../../runtime/common/unicode-nfc.h"
#include "../../../../runtime/dialogue-core/bridge/object_flow.h"
#include <assert.h>
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>
static struct eo_schedule_run_ref selected;
static int emit(void *p,unsigned index,const struct eo_task *task,const struct eo_schedule_run_ref *ref){
    (void)p;assert(index==0&&task&&ref&&ref->kind==EO_SCHEDULE_FLOW);selected=*ref;return 1;
}
static void replace(int directory,const char *name,const char *bytes){
    int fd=openat(directory,name,O_WRONLY|O_TRUNC|O_NOFOLLOW);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(close(fd)==0);
}
typedef struct {
    int armed,mode,settings;union eo_compact_schedule_work *work;
    struct eo_compact_schedule_source *source;struct eo_origin origin;
} hook;
static int actual_nfc(void *p,const char *name){
    hook *h=p;
    if(h->armed){
        h->armed=0;
        if(h->mode==8)replace(h->settings,"actual.sh.json","{\"schema\":1,\"values\":{\"changed\":1}}");
        if(h->mode==9)assert(eo_compact_schedule_current(h->work,h->source,&h->origin)==0);
    }
    return lx06_unicode_nfc_name(NULL,name);
}
static int original_digest(const void *bytes,size_t length,char out[65]){
    struct eo_schedule_hash hash;unsigned char d[32];static const char hex[]="0123456789abcdef";
    assert(eo_schedule_hash_init(&hash)&&eo_schedule_hash_update(&hash,bytes,length)&&eo_schedule_hash_done(&hash,d));
    for(unsigned i=0;i<32;i++){out[2*i]=hex[d[i]>>4];out[2*i+1]=hex[d[i]&15];}out[64]=0;return 1;
}
int main(int argc,char **argv){
    assert(argc==3);int mode=atoi(argv[2]);int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts","settings","carrier"};int directories[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){directories[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(directories[i]>=0);}
    int flows=openat(parent,"flows",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(flows>=0);
    union eo_compact_schedule_work work;eo_compact_schedule_work_init(&work);
    struct eo_compact_schedule_root *root=NULL;struct eo_compact_schedule_source *source=NULL;
    hook h={.mode=mode,.settings=directories[1],.work=&work};
    assert(eo_compact_schedule_root_open(directories,parents,entries,&root)==1);
    assert(eo_compact_schedule_load(&work,root,"actual.sh",1,actual_nfc,&h,emit,NULL,&source)==1);
    struct eo_origin expected;assert(eo_compact_schedule_origin(source,&expected)==1);h.origin=expected;h.source=source;
    char name[129],inputs[8193];size_t length=0;
    assert(eo_compact_schedule_flow_select(&work,source,&selected,&expected,name,sizeof name,inputs,sizeof inputs,&length)==1);
    assert(!strcmp(name,"\xc3\xa9"));
    struct eo_owner *owner=eo_new();struct eo_saved_source saved={0};assert(owner);
    if(mode==1)expected.revision++;
    if(mode==2)replace(directories[1],"actual.sh.json","{\"schema\":1,\"values\":{\"changed\":1}}");
    if(mode==3){assert(renameat(flows,"actual.sh.json",flows,"original.json")==0);assert(symlinkat("original.json",flows,"actual.sh.json")==0);}
    if(mode==4){assert(renameat(directories[1],".lock",directories[1],".old-lock")==0);int fd=openat(directories[1],".lock",O_CREAT|O_EXCL|O_RDWR,0600);assert(fd>=0);close(fd);}
    if(mode==5)replace(flows,"actual.sh.json","{\"version\":1,\"flows\":[{\"name\":\"e\xcc\x81\",\"steps\":[{\"id\":\"s\",\"action\":\"demo.search\"}]}]}");
    if(mode==6)assert(fchmod(flows,0777)==0);
    if(mode==8||mode==9)h.armed=1;
    int rc=eo_compact_schedule_flow_load(&work,source,&expected,&saved,owner,flows,parent,"flows");
    if((mode>=1&&mode<=6)||mode==8){
        assert(rc==-1&&!saved.active&&!owner->view);eo_free(owner);
        assert(eo_compact_schedule_close(&source)==1&&eo_compact_schedule_root_close(&root)==1);
    }else{
        assert(rc==1&&saved.active&&saved.family==1&&saved.compact_script==1&&saved.lock>=0);
        assert(!strcmp(owner->origin.script,expected.script)&&!strcmp(owner->origin.settings,expected.settings)&&
            strcmp(owner->origin.flow,expected.flow)&&owner->origin.revision==expected.revision);
        assert(eo_saved_current(&saved,&owner->origin)==1);
        assert(eo_inputs_prepare(&saved,name,inputs,length)==1);
        br_object_flow *copied=calloc(1,sizeof(*copied));assert(copied);
        assert(br_object_flow_copy_prepared(copied,owner,&owner->origin,name)==1);
        assert(copied->inputs_verified&&copied->input_count==3&&copied->definition.count==1);
        assert(!strcmp(copied->definition.steps[0].action,"demo.search"));
        assert(!strcmp(copied->inputs[0].key,"QUERY")&&!strcmp(copied->inputs[0].value.literal,"\"typed\\u000aquery\""));
        char digest[65];original_digest(inputs,length,digest);assert(!strcmp(digest,copied->inputs_sha256));
        if(mode==7){
            struct eo_origin before=owner->origin;
            assert(eo_compact_schedule_flow_load(&work,source,&expected,&saved,owner,flows,parent,"flows")==-1);
            assert(eo_same(&owner->origin,&before)&&eo_saved_current(&saved,&before)==1);
        }
        if(mode==10){
            replace(flows,"actual.sh.json","{\"version\":1,\"flows\":[]}");
            assert(eo_saved_current(&saved,&owner->origin)==0&&eo_inputs_prepare(&saved,name,inputs,length)==-1);
            assert(br_object_flow_copy_prepared(copied,owner,&owner->origin,name)==-1);
        }
        int outsider=openat(directories[1],".lock",O_RDWR|O_NOFOLLOW);assert(outsider>=0&&flock(outsider,LOCK_EX|LOCK_NB)==-1);
        assert(eo_compact_schedule_close(&source)==1&&eo_compact_schedule_root_close(&root)==1);
        assert(flock(outsider,LOCK_EX|LOCK_NB)==-1); /* saved source owns same OFD */
        if(mode!=10)assert(eo_saved_current(&saved,&owner->origin)==1);
        assert(eo_saved_close(&saved)==0);eo_free(owner);free(copied);
        assert(flock(outsider,LOCK_EX|LOCK_NB)==0&&flock(outsider,LOCK_UN)==0);close(outsider);
        if(mode==0){
            int dirs[]={directories[0],directories[1],flows};const char *es[]={"scripts","settings","flows"};
            const char *names[]={"actual.sh","actual.sh.json","actual.sh.json"};struct eo_saved_source legacy={0};struct eo_owner *old=eo_new();assert(old);
            assert(eo_saved_load(&legacy,old,dirs,parents,es,names,2,original_digest,lx06_unicode_nfc_name,NULL)==-1);
            assert(!legacy.active);assert(fchmodat(directories[0],"actual.sh",0700,0)==0);
            assert(eo_saved_load(&legacy,old,dirs,parents,es,names,2,original_digest,lx06_unicode_nfc_name,NULL)==0);
            assert(legacy.compact_script==0&&eo_saved_close(&legacy)==0);eo_free(old);
        }
    }
    printf("{\"mode\":%d,\"load_rc\":%d,\"actual_compact_to_saved_flow\":%s,\"independent_lock_lifetime\":%s,\"runtime_authorized\":false}\n",
        mode,rc,rc==1?"true":"false",rc==1?"true":"false");
    close(flows);for(unsigned i=0;i<3;i++)close(directories[i]);close(parent);return 0;
}
