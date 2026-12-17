#define _GNU_SOURCE
#include "app-schedule-compact.h"
#include "schedule-hash.h"
#include "unicode-nfc.h"
#include "object_flow.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>

ssize_t __real_pread(int,void *,size_t,off_t);
static int armed,mode,which,fired,files[3];
static size_t largest,calls,bytes_seen[3],lengths[3];
static struct eo_schedule_run_ref selected;
ssize_t __wrap_pread(int fd,void *out,size_t size,off_t offset){
    int slot=-1;if(armed)for(int i=0;i<3;i++)if(fd==files[i])slot=i;
    if(slot>=0){
        calls++;if(size>largest)largest=size;
        if(slot==which&&!fired){
            if(mode==2){fired=1;errno=EINTR;return -1;}
            if(mode==3){fired=1;errno=EIO;return -1;}
            if(mode==4){fired=1;return 0;}
        }
        if(mode==1&&size>73)size=73;
    }
    ssize_t n=__real_pread(fd,out,size,offset);
    if(slot>=0&&n>0){
        bytes_seen[slot]+=(size_t)n;
        if(mode==5&&slot==which&&!fired&&(size_t)offset+(size_t)n==lengths[slot]){
            ((unsigned char *)out)[n-1]^=1;fired=1;
        }
    }
    return n;
}
static int emit(void *ctx,unsigned index,const struct eo_task *task,const struct eo_schedule_run_ref *ref){
    (void)ctx;assert(index==0&&task&&ref&&ref->kind==EO_SCHEDULE_FLOW);selected=*ref;return 1;
}
static int release_empty(void *ctx,const struct eo_view *view,const struct eo_origin *origin){
    (void)ctx;return view&&origin?1:0; /* no command or child was ever started */
}
int main(int argc,char **argv){
    assert(argc==5);mode=atoi(argv[2]);which=atoi(argv[3]);int expected=atoi(argv[4]);assert(which>=0&&which<3);
    int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts","settings","carrier"};int dirs[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    int flowdir=openat(parent,"flows",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(flowdir>=0);
    union eo_compact_schedule_work work;eo_compact_schedule_work_init(&work);
    struct eo_compact_schedule_root *root=NULL;struct eo_compact_schedule_source *source=NULL;
    assert(eo_compact_schedule_root_open(dirs,parents,entries,&root)==1);
    assert(eo_compact_schedule_load(&work,root,"actual.sh",1,lx06_unicode_nfc_name,NULL,emit,NULL,&source)==1);
    struct eo_origin origin;assert(eo_compact_schedule_origin(source,&origin)==1);
    char name[129],inputs[8193];size_t length=0;
    assert(eo_compact_schedule_flow_select(&work,source,&selected,&origin,name,sizeof name,inputs,sizeof inputs,&length)==1);
    struct eo_owner *owner=eo_new();struct eo_saved_source saved={0};assert(owner);
    assert(eo_compact_schedule_flow_load(&work,source,&origin,&saved,owner,flowdir,parent,"flows")==1);
    assert(eo_inputs_prepare(&saved,name,inputs,length)==1);
    br_object_flow *copy=calloc(1,sizeof(*copy));assert(copy&&br_object_flow_copy_prepared(copy,owner,&owner->origin,name)==1);
    assert(copy->input_count==1&&copy->definition.count==1&&!strcmp(copy->inputs[0].value.literal,"\"actual\""));
    assert(eo_hold(owner,&owner->origin)==0);
    for(int i=0;i<3;i++){files[i]=saved.file[i];struct stat st;assert(fstat(files[i],&st)==0);lengths[i]=(size_t)st.st_size;}
    armed=1;int current=eo_saved_current(&saved,&owner->origin);armed=0;
    assert(current==expected&&calls&&largest<=512);
    if(expected)for(int i=0;i<3;i++)assert(bytes_seen[i]==lengths[i]);
    if(mode>=2)assert(fired);
    assert(owner->in_flight&&saved.active&&eo_saved_close(&saved)==-1);
    int outsider=openat(dirs[1],".lock",O_RDWR|O_NOFOLLOW);assert(outsider>=0&&flock(outsider,LOCK_EX|LOCK_NB)==-1);
    assert(eo_compact_schedule_close(&source)==1&&eo_compact_schedule_root_close(&root)==1);
    assert(flock(outsider,LOCK_EX|LOCK_NB)==-1);
    /* All real source bytes are unchanged; injected failures are now disarmed.
     * Release only the explicit never-started hold, then close the original FD. */
    assert(eo_saved_current(&saved,&owner->origin)==1&&eo_release(owner,&owner->origin,release_empty,NULL)==0);
    assert(eo_saved_close(&saved)==0&&flock(outsider,LOCK_EX|LOCK_NB)==0&&close(outsider)==0);
    eo_free(owner);free(copy);assert(close(flowdir)==0);
    for(int i=0;i<3;i++)assert(close(dirs[i])==0);assert(close(parent)==0);
    printf("{\"current\":%d,\"max_pread\":%zu,\"calls\":%zu,\"script_bytes\":%zu,\"settings_bytes\":%zu,\"flow_bytes\":%zu,\"mode\":%d,\"hold_preserved\":true,\"actual_typed_consumer\":true,\"runtime_authorized\":false}\n",current,largest,calls,bytes_seen[0],bytes_seen[1],bytes_seen[2],mode);
}
