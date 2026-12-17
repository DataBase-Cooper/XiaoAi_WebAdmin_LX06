#define main unused_component_main
#include "schedule_compact_source_fixture.c"
#undef main
static void probe_old_lock(int available){char path[1024];snprintf(path,sizeof(path),"%s/settings/.lock.old",base);
    int fd=open(path,O_RDWR|O_NOFOLLOW);assert(fd>=0);int rc=flock(fd,LOCK_EX|LOCK_NB);assert(available?rc==0:rc==-1);close(fd);}
int main(int argc,char **argv){
    assert(argc==3);base=argv[1];script="script.sh";unsigned mode=(unsigned)atoi(argv[2]);tracking=1;
    work=calloc(1,sizeof(*work));assert(work);eo_compact_schedule_work_init(work);
    int parent=open(base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);int dirs[3],parents[]={parent,parent,parent};
    const char *entries[]={"scripts","settings","carriers"};for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    int opened=eo_compact_schedule_root_open(dirs,parents,entries,&root);
    for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);
    int unsafe_root=mode==11||mode==12||mode==18;assert(unsafe_root?opened==-1&&!root:opened==1&&root);
    struct eo_compact_schedule_source *source=NULL;int loaded=-1;
    if(root){
        loaded=eo_compact_schedule_load(work,root,script,1,nfc,NULL,emit_task,NULL,&source);
        int accepted=mode<=1||(mode>=13&&mode<=17);assert(accepted?loaded==1&&source:loaded==-1&&!source);
        if(source){
            struct eo_origin origin;assert(eo_compact_schedule_origin(source,&origin)==1&&eo_compact_schedule_current(work,source,&origin)==1);
            if(mode>=13){
                assert(eo_compact_schedule_hold(work,source,&origin)==1);
                char path[1024],moved[1040];unsigned which=mode==14?1:mode==15?2:0;
                snprintf(path,sizeof(path),"%s/%s/%s%s",base,entries[which],script,which?".json":"");
                if(mode<=15){assert(!chmod(path,which?0644:0775));}
                if(mode==16){snprintf(moved,sizeof(moved),"%s.old",path);assert(!rename(path,moved));int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0755);assert(fd>=0&&write(fd,"replacement",11)==11&&!close(fd));}
                if(mode==17){snprintf(path,sizeof(path),"%s/settings/.lock",base);snprintf(moved,sizeof(moved),"%s.old",path);assert(!rename(path,moved));
                    int fd=open(path,O_RDWR|O_CREAT|O_EXCL,0600);assert(fd>=0&&!close(fd));probe_old_lock(0);}
                assert(eo_compact_schedule_current(work,source,&origin)==0&&eo_compact_schedule_close(&source)==-1);
                int allowed=1;assert(eo_compact_schedule_release(source,&origin,proof,&allowed)==1);
            }
            assert(eo_compact_schedule_close(&source)==1&&!source);
        }
        assert(eo_compact_schedule_root_close(&root)==1&&!root);if(mode==17)probe_old_lock(1);
    }
    free(work);assert(!live&&!heap_live);tracking=0;
    printf("{\"mode\":%u,\"actual_euid\":%lu,\"root_opened\":%s,\"loaded\":%s,\"allocation_peak\":%zu,\"heap_upper_peak\":%zu,\"largest_allocation\":%zu}\n",mode,(unsigned long)geteuid(),opened==1?"true":"false",loaded==1?"true":"false",peak,heap_peak,largest);return 0;
}
