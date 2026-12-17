#define _GNU_SOURCE
#include "../../../../runtime/common/unicode-nfc.h"
#include "../../../../runtime/dialogue-core/bridge/object_schedule_compact.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

static const char composed[]="\xc3\xa9";
static const char decomposed[]="e\xcc\x81";
static void flow_document(char out[1024],const char *name){
    int n=snprintf(out,1024,"{\"version\":1,\"flows\":[{\"name\":\"%s\",\"steps\":[{\"id\":\"read\",\"action\":\"demo.search\",\"params\":{\"query\":\"original typed consumer\"}}]}]}",name);
    assert(n>0&&n<1024);
}
static int seeds(void *p,const char *name,uint64_t out[32]){(void)p;(void)name;for(unsigned i=0;i<32;i++)out[i]=i+1;return 1;}
static void write_carrier(int directory,const char *name){
    char document[1024];int n=snprintf(document,sizeof document,"{\"version\":1,\"items\":[{\"id\":\"one\",\"calendar\":{\"kind\":\"daily\"},\"time\":{\"kind\":\"fixed\",\"at\":\"10:00\"},\"run\":{\"flow\":\"%s\"}}]}",name);
    int fd=openat(directory,"actual.sh.json",O_WRONLY|O_TRUNC|O_NOFOLLOW);assert(fd>=0&&write(fd,document,(size_t)n)==n&&!close(fd));
}
int main(int argc,char **argv){
    assert(argc==2);struct eo_origin origin={0};memset(origin.script,'a',64);memset(origin.flow,'b',64);memset(origin.settings,'c',64);origin.revision=1;
    struct eo_owner *owner=eo_new();br_object_flow *flow=calloc(1,sizeof(*flow));assert(owner&&flow);
    char document[1024];flow_document(document,composed);
    assert(eo_load(owner,document,strlen(document),1,&origin,lx06_unicode_nfc_name,NULL)==0);
    assert(br_object_flow_copy(flow,owner,&origin,composed)==1&&flow->definition.count==1);
    assert(!strcmp(flow->definition.steps[0].action,"demo.search")&&flow->definition.steps[0].param_count==1);
    assert(!strcmp(flow->definition.steps[0].params[0].value.literal,"\"original typed consumer\""));
    const char *invalid[]={decomposed,"a/b","a:b","a\\\\b","\xc2\x80"};
    struct eo_origin replacement=origin;replacement.revision++;
    for(unsigned i=0;i<sizeof invalid/sizeof(*invalid);i++){
        flow_document(document,invalid[i]);assert(eo_load(owner,document,strlen(document),1,&replacement,lx06_unicode_nfc_name,NULL)==-1);
        assert(br_object_flow_copy(flow,owner,&origin,composed)==1&&flow->definition.count==1);
    }
    assert(br_object_flow_copy(flow,owner,&origin,decomposed)==-1);eo_free(owner);free(flow);
    int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *names[]={"scripts","settings","carrier"};int dirs[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,names[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    struct eo_compact_schedule_root *root=NULL;assert(eo_compact_schedule_root_open(dirs,parents,names,&root)==1);
    br_compact_schedule *set=calloc(1,sizeof(*set)),*replacement_set=calloc(1,sizeof(*set));assert(set&&replacement_set);
    union eo_compact_schedule_work work;eo_compact_schedule_work_init(&work);
    struct eo_compact_schedule_directory *scope=NULL,*replacement_scope=NULL;
    write_carrier(dirs[2],composed);
    assert(br_compact_schedule_load_directory(set,&work,root,1,seeds,NULL,lx06_unicode_nfc_name,NULL,&scope)==1);
    assert(set->count==1&&set->task_count==1&&set->runs[0].kind==EO_SCHEDULE_FLOW);
    struct eo_origin saved;assert(eo_compact_schedule_origin(set->scripts[0].source,&saved)==1);
    char output[8193];size_t length=0;unsigned kind=0;
    assert(eo_compact_schedule_run_render(&work,set->scripts[0].source,&set->runs[0],&saved,output,sizeof output,&length,&kind)==1);
    assert(kind==EO_SCHEDULE_FLOW&&!strcmp(output,"{\"flow\":\"\xc3\xa9\"}"));
    write_carrier(dirs[2],decomposed);
    assert(br_compact_schedule_load_directory(replacement_set,&work,root,2,seeds,NULL,lx06_unicode_nfc_name,NULL,&replacement_scope)==-1);
    assert(!replacement_scope&&!replacement_set->count&&!replacement_set->task_count);
    assert(eo_compact_schedule_run_render(&work,set->scripts[0].source,&set->runs[0],&saved,output,sizeof output,&length,&kind)==-1);
    assert(br_compact_schedule_close(set)==1&&br_compact_schedule_close(replacement_set)==1&&eo_compact_schedule_directory_close(&scope)==1&&eo_compact_schedule_root_close(&root)==1);
    free(set);free(replacement_set);for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);
    puts("{\"original_EO_to_FLOW_copy\":true,\"rejected_replacement_preserves_original\":true,\"actual_complete_directory_to_compact_A_render\":true,\"decomposed_name_discards_stage\":true,\"runtime_authorized\":false}");return 0;
}
