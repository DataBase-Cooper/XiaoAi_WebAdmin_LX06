#define _GNU_SOURCE
#include "app-schedule-compact.h"
#include <assert.h>
#include <fcntl.h>
#include <malloc.h>
#include <sys/file.h>
#include <unistd.h>
void *__real_malloc(size_t);void *__real_calloc(size_t,size_t);void *__real_realloc(void *,size_t);void __real_free(void *);
static struct {void *p;size_t n,heap;} allocations[256];
static int tracking;static size_t live,peak,heap_live,heap_peak,largest;
static void account(void *p,size_t n){if(!p||!tracking)return;unsigned i=0;while(i<256&&allocations[i].p)i++;assert(i<256);
    size_t heap=malloc_usable_size(p)+2*sizeof(size_t);allocations[i].p=p;allocations[i].n=n;allocations[i].heap=heap;
    live+=n;heap_live+=heap;if(live>peak)peak=live;if(heap_live>heap_peak)heap_peak=heap_live;if(n>largest)largest=n;}
static void unaccount(void *p){for(unsigned i=0;i<256;i++)if(p&&allocations[i].p==p){live-=allocations[i].n;heap_live-=allocations[i].heap;memset(&allocations[i],0,sizeof(allocations[i]));break;}}
void *__wrap_malloc(size_t n){void *p=__real_malloc(n);account(p,n);return p;}
void *__wrap_calloc(size_t a,size_t b){void *p=__real_calloc(a,b);account(p,a*b);return p;}
void __wrap_free(void *p){unaccount(p);__real_free(p);}
void *__wrap_realloc(void *p,size_t n){void *next=__real_realloc(p,n);if(next||!n){unaccount(p);account(next,n);}return next;}
static struct eo_task original[32],actual[32];static struct eo_schedule_run_ref refs[32];
static unsigned original_count,actual_count;static int test_mode,modified;
static const char *base,*script;
static struct eo_compact_schedule_root *root;
static union eo_compact_schedule_work *work;
static int nfc(void *ctx,const char *s){(void)ctx;size_t n=0;for(;*s;s++)if(((unsigned char)*s&192)!=128)n++;return n>=1&&n<=32;}
static int original_tasks(void *context,const struct eo_view *view,const struct eo_origin *origin){
    (void)context;(void)origin;for(unsigned i=0;i<32;i++){struct eo_task task;if(eo_task_at(view,i,&task))break;task.run_node=-1;original[original_count++]=task;}return 1;
}
static void change(unsigned slot){char path[1024];snprintf(path,sizeof(path),"%s/%s/%s%s",base,slot==0?"scripts":slot==1?"settings":"carriers",script,slot?".json":"");
    int fd=open(path,O_WRONLY|O_APPEND|O_NOFOLLOW);assert(fd>=0&&write(fd," ",1)==1&&!close(fd));modified=1;}
static int emit_task(void *context,unsigned index,const struct eo_task *task,const struct eo_schedule_run_ref *ref){
    (void)context;assert(index<32&&task->run_node==-1&&ref->ordinal==index&&!ref->reserved);actual[index]=*task;refs[index]=*ref;actual_count=index+1;
    if(test_mode==3){struct eo_compact_schedule_root *copy=root;assert(eo_compact_schedule_root_close(&copy)==-1&&copy==root);
        struct eo_compact_schedule_source *other=NULL;assert(eo_compact_schedule_load(work,root,script,9,nfc,NULL,emit_task,NULL,&other)==-1&&!other);}
    if(test_mode==4&&!modified)change(1);
    return test_mode==5?0:1;
}
static int proof(void *ctx,const struct eo_origin *origin){assert(eo_origin_valid(origin));return *(int *)ctx;}
static void lock_probe(int available){char path[1024];snprintf(path,sizeof(path),"%s/settings/.lock",base);int fd=open(path,O_RDWR|O_NOFOLLOW);assert(fd>=0);
    int rc=flock(fd,LOCK_EX|LOCK_NB);assert(available?rc==0:rc==-1);close(fd);}
int main(int argc,char **argv){
    assert(argc==4);base=argv[1];script=argv[2];test_mode=atoi(argv[3]);
    char path[1024];snprintf(path,sizeof(path),"%s/carriers/%s.json",base,script);int fd=open(path,O_RDONLY|O_NOFOLLOW);assert(fd>=0);
    off_t bytes=lseek(fd,0,SEEK_END);assert(bytes>0&&bytes<=65537);char *raw=malloc((size_t)bytes);assert(raw&&pread(fd,raw,(size_t)bytes,0)==bytes&&!close(fd));
    struct eo_origin prior={.revision=1};memset(prior.script,'0',64);memset(prior.settings,'1',64);memset(prior.flow,'2',64);
    struct eo_owner *legacy=eo_new();assert(legacy);int old=eo_load(legacy,raw,(size_t)bytes,2,&prior,nfc,NULL);
    if(!old)assert(eo_consume(legacy,&prior,original_tasks,NULL)==1);eo_free(legacy);free(raw);
    tracking=1;work=calloc(1,sizeof(*work));assert(work);eo_compact_schedule_work_init(work);
    int parent=open(base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);int dirs[3],parents[]={parent,parent,parent};const char *entries[]={"scripts","settings","carriers"};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    assert(eo_compact_schedule_root_open(dirs,parents,entries,&root)==1);for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);
    assert(eo_compact_schedule_root_retain(root)==1);lock_probe(0);
    struct eo_compact_schedule_source *source=NULL;
    int loaded=eo_compact_schedule_load(work,root,script,1,nfc,NULL,emit_task,NULL,&source);
    if(test_mode==4||test_mode==5)assert(loaded==-1&&!source);
    else assert((old==0)==(loaded==1));
    size_t source_bytes=source?eo_compact_schedule_source_bytes(source):0,root_bytes=eo_compact_schedule_root_bytes(root);unsigned rendered_kind=0;size_t rendered_length=0;
    char output[8193]={0};int rendered=-1;
    if(source){
        assert(original_count==actual_count&&eo_compact_schedule_count(source)==actual_count&&!strcmp(eo_compact_schedule_name(source),script));
        for(unsigned i=0;i<actual_count;i++)assert(!memcmp(&original[i],&actual[i],sizeof(original[i])));
        struct eo_origin origin;assert(eo_compact_schedule_origin(source,&origin)==1&&eo_compact_schedule_current(work,source,&origin)==1);
        if(actual_count){
            struct eo_schedule_run_ref wrong=refs[0];wrong.offset++;
            assert(eo_compact_schedule_run_render(work,source,&wrong,&origin,output,sizeof(output),&rendered_length,&rendered_kind)==-1&&!rendered_length&&!rendered_kind);
            for(size_t i=0;i<sizeof(output);i++)assert(!output[i]);wrong=refs[0];wrong.kind=wrong.kind==1?2:1;
            assert(eo_compact_schedule_run_render(work,source,&wrong,&origin,output,sizeof(output),&rendered_length,&rendered_kind)==-1);
            rendered=eo_compact_schedule_run_render(work,source,&refs[0],&origin,output,sizeof(output),&rendered_length,&rendered_kind);
            if(rendered==1)assert(rendered_length==strlen(output)&&output[0]=='{'&&output[rendered_length-1]=='}'&&rendered_kind==refs[0].kind);
        }
        assert(eo_compact_schedule_hold(work,source,&origin)==1);
        struct eo_compact_schedule_source *copy=source;assert(eo_compact_schedule_close(&copy)==-1&&copy==source);
        struct eo_compact_schedule_root *copyroot=root;assert(eo_compact_schedule_root_close(&copyroot)==-1&&copyroot==root);
        if(test_mode==1){change(0);assert(eo_compact_schedule_current(work,source,&origin)==0);}
        int allowed=0;assert(eo_compact_schedule_release(source,&origin,proof,&allowed)==-1);allowed=1;
        assert(eo_compact_schedule_release(source,&origin,proof,&allowed)==1);
        assert(eo_compact_schedule_close(&source)==1&&!source);lock_probe(0);
    }
    assert(eo_compact_schedule_root_unretain(root)==1&&eo_compact_schedule_root_close(&root)==1&&!root);lock_probe(1);
    free(work);assert(!live&&!heap_live);tracking=0;
    printf("{\"legacy_valid\":%s,\"loaded\":%s,\"typed_count\":%u,\"source_bytes\":%zu,\"root_bytes\":%zu,\"work_bytes\":%zu,\"allocated_peak\":%zu,\"heap_upper_peak\":%zu,\"largest_allocation\":%zu,\"rendered\":%d,\"kind\":%u,\"run\":%s}\n",old==0?"true":"false",loaded==1?"true":"false",actual_count,source_bytes,root_bytes,sizeof(*work),peak,heap_peak,largest,rendered,rendered_kind,rendered==1?output:"null");return 0;
}
