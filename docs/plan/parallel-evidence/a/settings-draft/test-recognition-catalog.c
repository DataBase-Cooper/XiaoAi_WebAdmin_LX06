/* Native lifecycle/fault runner, not product code or runtime authority. */
#ifdef REC_CATALOG_RUNNER
#include <assert.h>
#include <dirent.h>
static int rc_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;assert(!closedir(d));return n;
}
static int rc_apply(int dir,int parent,const char *entry,struct ctl_revision *r,
        const char *patch,int preview,char *a,char *b) {
    return rec_catalog_apply_loaded(dir,parent,entry,"target.sh",r,"fixture_rec",NULL,
        patch,strlen(patch),NULL,0,0,preview,rr_resolve,rr_ready,NULL,ro_audit,NULL,NULL,NULL,a,b);
}
static void rc_write(int dir,const char *name,const char *raw) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,raw,strlen(raw))==(ssize_t)strlen(raw));assert(!close(fd));
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096];assert(strlen(argv[1])+20<sizeof(path));
    snprintf(path,sizeof(path),"%s/managed",argv[1]);
    assert(!mkdir(path,0700)||errno==EEXIST);
    int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    int dir=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);
    assert(parent>=0&&dir>=0&&store>=0);
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);int fds=rc_fds();size_t peak=0;
    for(int loop=0;loop<40;loop++) {
        rc_write(dir,"target.sh","# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n");
        rc_write(dir,"peer.sh",loop%2?
            "# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n":
            "# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n");
        unlinkat(store,"target.sh.json",0);unlinkat(store,"peer.sh.json",0);
        rr_config(1,0,0);wo_fault(0);ro_fault(0);
        struct ctl_revision *r=NULL;assert(!ctl_owner_load_at(dir,parent,"managed","target.sh",&r,a));
        assert(!rc_apply(dir,parent,"managed",r,"{\"local.mode\":\"off\"}",1,a,b));
        assert(faccessat(store,"target.sh.json",F_OK,0)==-1&&errno==ENOENT);
        ro_fault(0);assert(!rc_apply(dir,parent,"managed",r,"{}",1,a,b));
        int allocations=ro_memory(0);assert(allocations>5);
        if((size_t)ro_memory(3)>peak) peak=(size_t)ro_memory(3);
        for(int at=1;at<=allocations;at++) {
            ro_fault(at);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            int rc=rc_apply(dir,parent,"managed",r,"{}",1,a,b);assert(rc==-1||rc==-3);
            assert(!ro_memory(1)&&!ro_memory(2));
            for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]==0x5a&&b[i]==0x5a);
        }
        ro_fault(0);rr_config(1,0,0);assert(!rc_apply(dir,parent,"managed",r,"{}",1,a,b));
        int records=rr_stat(2);assert(records>3);
        for(int at=1;at<=records;at++) {
            rr_config(1,0,at);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            assert(rc_apply(dir,parent,"managed",r,"{}",1,a,b)==-3);
            assert(!ro_memory(1)&&!ro_memory(2));
            for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]==0x5a&&b[i]==0x5a);
        }
        rr_config(1,0,0);
        ro_fault(0);assert(!rc_apply(dir,parent,"managed",r,"{\"local.mode\":\"off\"}",0,a,b));
        assert(strstr(b,"\"dispatch\":\"direct\""));
        wo_fault(2);memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
        assert(rc_apply(dir,parent,"managed",r,"{\"local.mode\":\"regex\"}",0,a,b)==1);
        for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]==0x5a&&b[i]==0x5a);
        wo_fault(0);assert(rc_apply(dir,parent,"managed",r,"{}",0,a,b)==-2);
        ctl_owner_release(r);assert(!ro_memory(1)&&!ro_memory(2)&&rc_fds()==fds);
    }
    assert(!rec_test_calls());free(a);free(b);close(store);close(dir);close(parent);
    printf("40 recognition catalog cycles; zero/multi App peers; every new and record allocation fault; wiped; uncertain invalidation; no matcher; FD stable; tracked_peak_bytes=%zu\n",peak);
    return 0;
}
#endif
