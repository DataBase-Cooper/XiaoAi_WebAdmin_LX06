/* Actual native forget/fault lifecycle; synthetic private TMP only. */
#ifdef REC_FORGET_RUNNER
#include <assert.h>
#include <dirent.h>
static int rf_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;assert(!closedir(d));return n;
}
static void rf_write(int dir,const char *name,const char *raw) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,raw,strlen(raw))==(ssize_t)strlen(raw));assert(!close(fd));
}
static int rf_gate(void *ctx) {(void)ctx;return 0;}
static int rf_audit(const char *view,void *scope,void *ctx) {
    (void)ctx;assert(view&&scope);return 0;
}
static int rf_forget(unsigned selected,int base,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],struct ctl_revision *r,struct rec_forget_receipt *receipt) {
    return rec_selection_forget_loaded(roots[selected].dir,base,roots[selected].entry,"target.sh",r,
        "fixture_rec",rr_resolve,rr_ready,NULL,rf_audit,NULL,rf_gate,NULL,roots,chains,receipt);
}
static struct ctl_revision *rf_load(unsigned selected,int base,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],char *out) {
    struct ctl_revision *r=NULL;
    assert(!ctl_owner_load_rooted(roots[selected].dir,base,roots[selected].entry,"target.sh",&r,chains[selected],out));
    return r;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096];assert(strlen(argv[1])+40<sizeof(path));
    snprintf(path,sizeof(path),"%s/native-forget",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);
        snprintf(path,sizeof(path),"%s/native-forget/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    char *out=malloc(CFG_BYTES+1);assert(out);int fds=rf_fds();size_t peak=0;
    for(unsigned loop=0;loop<20;loop++) {
        unsigned selected=loop%2;unlinkat(roots[1-selected].dir,"target.sh",0);
        rf_write(roots[selected].dir,"target.sh","# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n");
        rf_write(roots[0].dir,"peer.sh",loop%2?
            "# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: pause => pause\n# LX06-LAST-CTL: play{query} => play q={query}\nexit 2\n":
            "# LX06-LOCAL-CHANNEL: peer\nexit 2\n");
        rf_write(roots[1].dir,"peer.sh","bad\xff\n");
        rf_write(roots[2].dir,".appmeta","ghost.sh|1\npeer.sh|2\ntarget.sh|3\n");
        unlinkat(store,"peer.sh.json",0);rr_config(1,0,0);wo_fault(0);ro_fault(0);
        rf_write(store,"target.sh.json","{\"opaque\":\"fixture_private\"}");
        struct ctl_revision *r=rf_load(selected,base,roots,chains,out);
        ro_fault(0);struct rec_forget_receipt receipt;
        assert(!rf_forget(selected,base,roots,chains,r,&receipt));
        assert(receipt.helper_result==0&&receipt.unlinked==1&&!receipt.sync_failed&&!r->record_ready);
        int allocations=ro_memory(0);assert(allocations>5);
        if((size_t)ro_memory(3)>peak) peak=(size_t)ro_memory(3);
        ctl_owner_release(r);
        for(int at=1;at<=allocations;at++) {
            rf_write(store,"target.sh.json","{\"opaque\":\"fixture_private\"}");
            r=rf_load(selected,base,roots,chains,out);ro_fault(at);memset(&receipt,0x5a,sizeof(receipt));
            assert(rf_forget(selected,base,roots,chains,r,&receipt)<0);
            for(size_t n=0;n<sizeof(receipt);n++) assert(((unsigned char *)&receipt)[n]==0x5a);
            assert(!ro_memory(1)&&!ro_memory(2)&&r->record_ready);
            assert(!faccessat(store,"target.sh.json",F_OK,0));ctl_owner_release(r);
        }
        ro_fault(0);r=rf_load(selected,base,roots,chains,out);wo_fault(2);
        assert(rf_forget(selected,base,roots,chains,r,&receipt)==1);
        assert(receipt.helper_result==0&&receipt.unlinked==1&&receipt.sync_failed&&!r->record_ready);
        assert(rf_forget(selected,base,roots,chains,r,&receipt)<0);ctl_owner_release(r);wo_fault(0);
        r=rf_load(selected,base,roots,chains,out);
        assert(!rf_forget(selected,base,roots,chains,r,&receipt)&&!receipt.unlinked);
        ctl_owner_release(r);assert(!ro_memory(1)&&!ro_memory(2)&&rf_fds()==fds);
    }
    assert(!rec_test_calls());free(out);
    for(unsigned i=0;i<3;i++) {close(roots[i].dir);ctl_path_root_release(chains[i]);}
    close(base);close(store);
    printf("20 native forget cycles; both roots; every observed allocation fault; wiped; uncertain/no-op invalidation; FD stable; tracked_peak_bytes=%zu\n",peak);
    return 0;
}
#endif
