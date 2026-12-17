/* Synthetic host lifecycle/fault checks. No production/ARM/device claims. */
#ifdef REC_SELECTION_RUNNER
#include <assert.h>
#include <dirent.h>
void rc_io_fault(const char *,int);
static int rs_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;assert(!closedir(d));return n;
}
static void rs_write(int dir,const char *name,const char *raw) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,raw,strlen(raw))==(ssize_t)strlen(raw));assert(!close(fd));
}
static int rs_apply(int selected,int parent,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],struct ctl_revision *r,
        const char *patch,int preview,char *a,char *b) {
    return rec_selection_apply_loaded(roots[selected].dir,parent,roots[selected].entry,"target.sh",r,
        "fixture_rec",NULL,patch,strlen(patch),NULL,0,0,preview,rr_resolve,rr_ready,NULL,
        ro_audit,NULL,NULL,NULL,a,b,roots,chains);
}
static void rs_sentinels(char *a,char *b) {
    for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]==0x5a&&b[i]==0x5a);
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096];assert(strlen(argv[1])+40<sizeof(path));
    snprintf(path,sizeof(path),"%s/native-selection",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);
        snprintf(path,sizeof(path),"%s/native-selection/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);int fds=rs_fds();size_t peak=0;
    for(int loop=0;loop<40;loop++) {
        unsigned selected=(unsigned)loop%2;
        unlinkat(roots[1-selected].dir,"target.sh",0);unlinkat(roots[2].dir,".appmeta",0);
        rs_write(roots[selected].dir,"target.sh","# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n");
        rs_write(roots[1].dir,"peer.sh","# invalid shadow \xff\nexit 2\n");
        rs_write(roots[0].dir,"peer.sh",loop%2?
            "# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n":
            "# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n");
        unlinkat(store,"target.sh.json",0);unlinkat(store,"peer.sh.json",0);
        rr_config(1,0,0);wo_fault(0);ro_fault(0);
        struct ctl_revision *r=NULL;
        assert(!ctl_owner_load_rooted(roots[selected].dir,base,entries[selected],"target.sh",&r,chains[selected],a));
        assert(!rs_apply(selected,base,roots,chains,r,"{\"local.mode\":\"off\"}",1,a,b));
        assert(faccessat(store,"target.sh.json",F_OK,0)==-1&&errno==ENOENT);
        ro_fault(0);assert(!rs_apply(selected,base,roots,chains,r,"{}",1,a,b));
        int allocations=ro_memory(0);assert(allocations>5);
        if((size_t)ro_memory(3)>peak) peak=(size_t)ro_memory(3);
        for(int at=1;at<=allocations;at++) {
            ro_fault(at);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            int rc=rs_apply(selected,base,roots,chains,r,"{}",1,a,b);assert(rc==-1||rc==-3);
            assert(!ro_memory(1)&&!ro_memory(2));rs_sentinels(a,b);
        }
        ro_fault(0);rr_config(1,0,0);assert(!rs_apply(selected,base,roots,chains,r,"{}",1,a,b));
        int records=rr_stat(2);assert(records>3);
        for(int at=1;at<=records;at++) {
            rr_config(1,0,at);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            assert(rs_apply(selected,base,roots,chains,r,"{}",1,a,b)==-3);
            assert(!ro_memory(1)&&!ro_memory(2));rs_sentinels(a,b);
        }
        rr_config(1,0,0);ro_fault(0);
        /* Same original fsync->guard boundary, selected dependency presence. */
        snprintf(path,sizeof(path),"%s/peer.sh.json",LX06_SETTINGS_DIR);rc_io_fault(path,2);
        memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
        assert(rs_apply(selected,base,roots,chains,r,"{\"local.mode\":\"off\"}",0,a,b)==-3);
        rs_sentinels(a,b);rc_io_fault("",0);unlinkat(store,"peer.sh.json",0);
        assert(!rs_apply(selected,base,roots,chains,r,"{\"local.mode\":\"off\"}",0,a,b));
        assert(strstr(b,"\"dispatch\":\"direct\""));
        wo_fault(2);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
        assert(rs_apply(selected,base,roots,chains,r,"{\"local.mode\":\"regex\"}",0,a,b)==1);
        rs_sentinels(a,b);wo_fault(0);
        assert(rs_apply(selected,base,roots,chains,r,"{}",0,a,b)==-2);
        ctl_owner_release(r);assert(!ro_memory(1)&&!ro_memory(2)&&rs_fds()==fds);
    }
    assert(!rec_test_calls());free(a);free(b);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(store);close(base);
    printf("40 recognition selection cycles; persistent/upload targets; shadow/zero/multi App; every observed owner/record allocation fault; post-fsync record presence refusal; wiped; uncertainty; FD stable; owner_tracked_peak_bytes=%zu\n",peak);
    return 0;
}
#endif
