/* Execute the same loaded owner without declaring or choosing a PHONE App. */
#ifdef REC_ENTRY_OWNER_RUNNER
#include <dirent.h>
static int re_fds(void) {
    DIR *dir=opendir("/proc/self/fd");assert(dir);int n=0;
    while(readdir(dir)) n++;
    assert(!closedir(dir));return n;
}
static int re_apply(int dir,int parent,const char *entry,struct ctl_revision *r,
        const char *patch,int preview,char *a,char *b) {
    return rec_owner_apply_loaded(dir,parent,entry,"entry.sh",r,"fixture_rec",NULL,patch,strlen(patch),
        NULL,0,0,preview,rr_resolve,rr_ready,NULL,ro_audit,NULL,NULL,NULL,a,b);
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096];assert(strlen(argv[1])+10<sizeof(path));
    snprintf(path,sizeof(path),"%s/entry.sh",argv[1]);
    int file=open(path,O_WRONLY|O_CREAT|O_TRUNC,0600);assert(file>=0);
    static const char header[]="# 小爱通道唤醒词: 暂停,播放{query}\n"
        "# LX06-LOCAL-CHANNEL: 暂停|播放{query}\n";
    static const char apps[]="# LX06-PHONE-APPS: first,second\n"
        "# LX06-FIRST-CTL: 暂停 => pause\n"
        "# LX06-SECOND-CTL: 播放{query} => play value={query}\n";
    assert(write(file,header,sizeof(header)-1)==(ssize_t)sizeof(header)-1);assert(!close(file));
    char *entry=strrchr(argv[1],'/');assert(entry&&entry[1]);entry++;
    snprintf(path,sizeof(path),"%.*s",(int)(entry-argv[1]-1),argv[1]);
    int parent=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),dir=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(parent>=0&&dir>=0);int store=cfg_store_open(0);assert(store>=0);
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);int fds=re_fds();
    for(int loop=0;loop<40;loop++) {
        unlinkat(store,"entry.sh.json",0);rr_config(1,0,0);wo_fault(0);ro_fault(0);
        file=openat(dir,"entry.sh",O_WRONLY|O_TRUNC|O_CLOEXEC);assert(file>=0);
        assert(write(file,header,sizeof(header)-1)==(ssize_t)sizeof(header)-1);
        if(loop%2) assert(write(file,apps,sizeof(apps)-1)==(ssize_t)sizeof(apps)-1);
        assert(write(file,"exit 2\n",7)==7);assert(!close(file));
        struct ctl_revision *r=NULL;assert(!ctl_owner_load_at(dir,parent,entry,"entry.sh",&r,a));
        assert(loop%2?strstr(a,"\"app\":\"second\"")!=NULL:strstr(a,"\"apps\":[]")!=NULL);
        assert(!re_apply(dir,parent,entry,r,"{\"local.mode\":\"off\"}",1,a,b));
        assert(faccessat(store,"entry.sh.json",F_OK,0)==-1&&errno==ENOENT);
        ro_fault(0);assert(!re_apply(dir,parent,entry,r,"{\"local.prompt_override\":\"Archive\"}",1,a,b));
        int own_allocations=ro_memory(0);assert(own_allocations>=5);
        for(int at=1;at<=own_allocations;at++) {
            ro_fault(at);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            int rc=re_apply(dir,parent,entry,r,"{\"local.prompt_override\":\"Archive\"}",1,a,b);
            assert(rc==-1||rc==-3);assert(!ro_memory(1)&&!ro_memory(2));
            for(size_t n=0;n<CFG_BYTES+1;n++) assert(a[n]==0x5a&&b[n]==0x5a);
        }
        ro_fault(0);
        assert(!re_apply(dir,parent,entry,r,"{\"local.mode\":\"off\"}",0,a,b));
        assert(strstr(b,"\"dispatch\":\"direct\""));
        rr_config(1,0,0);
        assert(!re_apply(dir,parent,entry,r,"{\"local.mode\":\"regex\"}",0,a,b));
        int allocations=rr_stat(2);assert(allocations>0);
        for(int at=1;at<=allocations;at++) {
            rr_config(1,0,at);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            assert(re_apply(dir,parent,entry,r,"{\"local.mode\":\"off\"}",0,a,b)==-3);
            for(size_t n=0;n<CFG_BYTES+1;n++) assert(a[n]==0x5a&&b[n]==0x5a);
        }
        rr_config(1,0,0);wo_fault(2);
        assert(re_apply(dir,parent,entry,r,"{\"local.mode\":\"off\"}",0,a,b)==1);
        wo_fault(0);assert(re_apply(dir,parent,entry,r,"{}",0,a,b)==-2);
        ctl_owner_release(r);r=NULL;
        assert(!ctl_owner_load_at(dir,parent,entry,"entry.sh",&r,a));
        assert(!re_apply(dir,parent,entry,r,"{}",0,a,b));ctl_owner_release(r);
        assert(!ro_memory(1)&&!ro_memory(2)&&re_fds()==fds);
    }
    rr_config(1,0,0);assert(rec_test_calls()==0);free(a);free(b);
    close(store);close(dir);close(parent);
    puts("40 entry owner cycles; zero/multi App; preview/save/fault/allocations; zero matcher; FD stable");return 0;
}
#endif
