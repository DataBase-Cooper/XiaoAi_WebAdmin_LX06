/* The reused component harness supplies allocation observation only. Its
 * large legacy reference parser is never called by this actual lifetime run. */
#define main unused_component_main
#include "schedule_compact_source_fixture.c"
#undef main
int main(int argc,char **argv){
    assert(argc==2);base=argv[1];tracking=1;
    work=calloc(1,sizeof(*work));assert(work);eo_compact_schedule_work_init(work);
    int parent=open(base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    int dirs[3],parents[]={parent,parent,parent};const char *entries[]={"scripts","settings","carriers"};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    assert(eo_compact_schedule_root_open(dirs,parents,entries,&root)==1);
    for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);
    assert(eo_compact_schedule_root_retain(root)==1);
    struct eo_compact_schedule_source *sources[64]={0};struct eo_schedule_run_ref run[64];
    for(unsigned i=0;i<64;i++){
        char name[65];snprintf(name,sizeof(name),"script_%02u.sh",i%32);script=name;actual_count=0;
        assert(eo_compact_schedule_load(work,root,name,1+i/32,nfc,NULL,emit_task,NULL,&sources[i])==1&&actual_count==1);
        assert(eo_compact_schedule_source_bytes(sources[i])<=512&&eo_compact_schedule_count(sources[i])==1);
        run[i]=refs[0];lock_probe(0);
    }
    size_t retained=live,retained_heap=heap_live;char rendered[8193];size_t length;unsigned kind;
    for(unsigned i=0;i<64;i++){
        struct eo_origin origin;assert(eo_compact_schedule_origin(sources[i],&origin)==1&&eo_compact_schedule_current(work,sources[i],&origin)==1);
        assert(eo_compact_schedule_run_render(work,sources[i],&run[i],&origin,rendered,sizeof(rendered),&length,&kind)==1&&kind==EO_SCHEDULE_ACTION);
        assert(strstr(rendered,"\"params\":{}"));
    }
    struct eo_origin identity,wrong;assert(eo_compact_schedule_origin(sources[0],&identity)==1&&eo_compact_schedule_origin(sources[1],&wrong)==1);
    assert(eo_compact_schedule_current(work,sources[0],&wrong)==0);
    assert(eo_compact_schedule_hold(work,sources[0],&identity)==1);
    assert(eo_compact_schedule_close(&sources[0])==-1&&eo_compact_schedule_root_close(&root)==-1);
    script="script_00.sh";change(2);
    assert(eo_compact_schedule_current(work,sources[0],&identity)==0);
    struct eo_origin next;assert(eo_compact_schedule_origin(sources[32],&next)==1&&eo_compact_schedule_current(work,sources[32],&next)==0);
    int allowed=0;assert(eo_compact_schedule_release(sources[0],&identity,proof,&allowed)==-1);allowed=1;
    assert(eo_compact_schedule_release(sources[0],&identity,proof,&allowed)==1);
    for(unsigned i=0;i<64;i++){assert(eo_compact_schedule_close(&sources[i])==1&&!sources[i]);lock_probe(0);}
    assert(eo_compact_schedule_root_close(&root)==-1&&eo_compact_schedule_root_unretain(root)==1&&eo_compact_schedule_root_close(&root)==1);lock_probe(1);
    free(work);assert(!live&&!heap_live);tracking=0;
    printf("{\"scripts\":32,\"generations\":2,\"actual_sources\":64,\"retained_bytes\":%zu,\"retained_heap_upper\":%zu,\"allocated_peak\":%zu,\"heap_upper_peak\":%zu,\"largest_allocation\":%zu,\"all_selected_runs_rendered\":true,\"old_hold_preserved_after_source_edit\":true,\"root_scope_loan_preserved_lock\":true}\n",retained,retained_heap,peak,heap_peak,largest);return 0;
}
