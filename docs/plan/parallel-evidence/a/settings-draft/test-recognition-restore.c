/* Native host restore faults/lifetimes, not device or runtime acceptance. */
#ifdef REC_RESTORE_RUNNER
#include <dirent.h>
void rc_io_fault(const char *,int);
static int restore_fds(void) {
    DIR *dir=opendir("/proc/self/fd");assert(dir);int n=0;
    while(readdir(dir)) n++;
    assert(!closedir(dir));return n;
}
static void restore_write(int dir,const char *name,const char *raw) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,raw,strlen(raw))==(ssize_t)strlen(raw));assert(!close(fd));
}
static int restore_apply(struct ctl_selection_root roots[3],struct ctl_store_root *chains[3],
        struct ctl_revision *r,const char *raw,int preview,char *a,char *b) {
    return rec_selection_apply_loaded(roots[0].dir,roots[0].parent,roots[0].entry,"target.sh",r,
        "fixture_rec",NULL,raw,strlen(raw),NULL,0,0,preview,rr_resolve,rr_ready,NULL,
        ro_audit,NULL,NULL,NULL,a,b,roots,chains);
}
int main(int argc,char **argv) {
    assert(argc==2);int base=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(base>=0);
    char path[4096];struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    const char *const entries[]={"restore-persistent","restore-uploads","restore-meta"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);
        assert(snprintf(path,sizeof(path),"%s/%s",argv[1],entries[i])<(int)sizeof(path));
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    restore_write(roots[0].dir,"target.sh","# LX06-LOCAL-CHANNEL: 播放{query}\n# 小爱通道唤醒词: 暂停\nexit 2\n");
    restore_write(roots[1].dir,"peer.sh","# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n");
    static const char record[]={"{\"opaque\":\"fixture_private\",\"fixture_rec\":\"{"
        "\\\"recognition\\\":{\\\"fixed_enabled\\\":false,\\\"regex_enabled\\\":true},"
        "\\\"model_understanding\\\":{\\\"enabled\\\":false},"
        "\\\"channels\\\":{\\\"official\\\":{\\\"mode\\\":\\\"off\\\"},"
        "\\\"local\\\":{\\\"mode\\\":\\\"off\\\",\\\"wake_dispatch\\\":\\\"direct\\\"}}}\"}"};
    static const char patch[]="{\"$restore\":[\"fixed_enabled\",\"regex_enabled\",\"model_enabled\",\"official\",\"local\"]}";
    int store=cfg_store_open(0);assert(store>=0);
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1),*read=malloc(CFG_BYTES+1);assert(a&&b&&read);
    int fds=restore_fds(),cases=0;size_t peak=0;
    for(int loop=0;loop<20;loop++) {
        ro_fault(0);rr_config(1,0,0);wo_fault(0);rc_io_fault("",0);
        restore_write(store,"target.sh.json",record);
        struct ctl_revision *r=NULL;
        assert(!ctl_owner_load_rooted(roots[0].dir,base,entries[0],"target.sh",&r,chains[0],a));
        ro_fault(0);assert(!restore_apply(roots,chains,r,patch,1,a,b));cases++;
        assert(strstr(b,"\"dispatch\":\"listen\""));
        assert(cfg_store_read(store,"target.sh",read)==1&&!strcmp(read,record));
        int allocations=ro_memory(0);assert(allocations>8);
        if((size_t)ro_memory(3)>peak) peak=(size_t)ro_memory(3);
        for(int at=1;at<=allocations;at++) {
            ro_fault(at);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            int rc=restore_apply(roots,chains,r,patch,1,a,b);assert(rc==-1||rc==-3);cases++;
            assert(!ro_memory(1)&&!ro_memory(2));
            for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]==0x5a&&b[i]==0x5a);
            assert(cfg_store_read(store,"target.sh",read)==1&&!strcmp(read,record));
        }
        ro_fault(0);wo_fault(1);assert(restore_apply(roots,chains,r,patch,0,a,b)==-1);cases++;
        assert(cfg_store_read(store,"target.sh",read)==1&&!strcmp(read,record));
        wo_fault(0);assert(!restore_apply(roots,chains,r,patch,0,a,b));cases++;
        assert(cfg_store_read(store,"target.sh",read)==1&&!strcmp(read,"{\"opaque\":\"fixture_private\"}"));
        assert(!restore_apply(roots,chains,r,patch,0,a,b));cases++;
        ctl_owner_release(r);r=NULL;
        assert(!ctl_owner_load_rooted(roots[0].dir,base,entries[0],"target.sh",&r,chains[0],a));
        assert(!restore_apply(roots,chains,r,"{\"local.mode\":\"off\"}",0,a,b));cases++;
        wo_fault(2);assert(restore_apply(roots,chains,r,"{\"$restore\":[\"local\"]}",0,a,b)==1);cases++;
        wo_fault(0);assert(restore_apply(roots,chains,r,patch,0,a,b)==-2);cases++;
        ctl_owner_release(r);assert(!ro_memory(1)&&!ro_memory(2));assert(restore_fds()==fds);
    }
    assert(!rec_test_calls());
    printf("20 recognition restore cycles; %d fault/preview/save cases; observed peak=%zuB; zero matcher; FD stable\n",cases,peak);
    free(a);free(b);free(read);close(store);
    for(unsigned i=0;i<3;i++) {ctl_store_root_release(chains[i]);close(roots[i].dir);}
    close(base);return 0;
}
#endif
