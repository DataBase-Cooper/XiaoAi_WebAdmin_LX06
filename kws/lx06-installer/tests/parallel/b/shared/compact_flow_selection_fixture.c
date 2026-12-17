#define _GNU_SOURCE
#include "app-schedule-compact.h"
#include "../../../../runtime/common/unicode-nfc.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
static struct eo_schedule_run_ref refs[32];
static unsigned emitted;
static int emit(void *p,unsigned index,const struct eo_task *task,const struct eo_schedule_run_ref *ref){
    (void)p;assert(index==emitted&&task&&ref&&index<32);refs[emitted++]=*ref;return 1;
}
static void erased(const char *name,const char *inputs,size_t size,size_t length){
    assert(!length);for(unsigned i=0;i<129;i++)assert(!name[i]);for(size_t i=0;i<size;i++)assert(!inputs[i]);
}
/* This parser-only consumer has no runner, acquire or transport. The hold
 * below is an explicit pre-dispatch hold, never a sent/UNKNOWN operation. */
static int never_dispatched(void *p,const struct eo_origin *origin){return p&&eo_same(p,origin)&&emitted==3;}
int main(int argc,char **argv){
    assert(argc==2);int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts","settings","carrier"};int dirs[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    struct eo_compact_schedule_root *root=NULL;struct eo_compact_schedule_source *source=NULL;
    union eo_compact_schedule_work work;eo_compact_schedule_work_init(&work);
    assert(eo_compact_schedule_root_open(dirs,parents,entries,&root)==1);
    assert(eo_compact_schedule_load(&work,root,"actual.sh",1,lx06_unicode_nfc_name,NULL,emit,NULL,&source)==1);
    assert(emitted==3&&refs[0].kind==EO_SCHEDULE_ACTION&&refs[1].kind==EO_SCHEDULE_FLOW&&refs[2].kind==EO_SCHEDULE_FLOW);
    struct eo_origin original;assert(eo_compact_schedule_origin(source,&original)==1);
    char name[129],inputs[8193];size_t length=0;unsigned kind=0;
    assert(eo_compact_schedule_run_render(&work,source,refs,&original,inputs,sizeof inputs,&length,&kind)==1);
    assert(kind==EO_SCHEDULE_ACTION&&!strcmp(inputs,"{\"action\":\"demo.status\",\"params\":{}}"));
    assert(eo_compact_schedule_flow_select(&work,source,refs+1,&original,name,sizeof name,inputs,sizeof inputs,&length)==1);
    assert(!strcmp(name,"\xc3\xa9")&&!strcmp(inputs,"{}")&&length==2);
    assert(eo_compact_schedule_flow_select(&work,source,refs+2,&original,name,sizeof name,inputs,sizeof inputs,&length)==1);
    assert(!strcmp(name,"\xea\xb0\x80"));
    printf("{\"name\":\"%s\",\"inputs\":%s,\"original_action_render\":true,\"default_inputs\":true,",name,inputs);
    for(unsigned i=0;i<5;i++){
        struct eo_schedule_run_ref forged=refs[2];struct eo_origin identity=original;
        if(i==0)forged.offset++;if(i==1)forged.length--;if(i==2)forged.ordinal=1;if(i==3)forged.kind=EO_SCHEDULE_ACTION;if(i==4)identity.revision++;
        memset(name,'x',sizeof name);memset(inputs,'x',sizeof inputs);length=999;
        assert(eo_compact_schedule_flow_select(&work,source,&forged,&identity,name,sizeof name,inputs,sizeof inputs,&length)==-1);
        erased(name,inputs,sizeof inputs,length);
    }
    memset(name,'x',sizeof name);memset(inputs,'x',3);length=999;
    assert(eo_compact_schedule_flow_select(&work,source,refs+2,&original,name,sizeof name,inputs,3,&length)==-1);
    erased(name,inputs,3,length);
    assert(eo_compact_schedule_hold(&work,source,&original)==1);
    assert(eo_compact_schedule_flow_select(&work,source,refs+2,&original,name,sizeof name,inputs,sizeof inputs,&length)==-1);
    erased(name,inputs,sizeof inputs,length);
    assert(eo_compact_schedule_release(source,&original,never_dispatched,&original)==1);
    assert(eo_compact_schedule_close(&source)==1&&eo_compact_schedule_root_close(&root)==1);
    puts("\"forged_refs_and_stale_identity_refused\":true,\"overflow_wipes\":true,\"held_source_refused\":true}");
    for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);return 0;
}
