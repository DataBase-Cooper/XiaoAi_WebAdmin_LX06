#ifdef REC_HELPER_CACHE_FORGET_RUNNER
#include <assert.h>
static int cf_cache,cf_mode,cf_allowed;
static int cf_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static void cf_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int cf_gate(void *ctx) {(void)ctx;return cf_allowed?0:-1;}
static int cf_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&rh_buffers_clear());struct ctl_owner_edit *o=scope;
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    fd=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    assert(fd>=0&&flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    if(cf_mode==4) cf_allowed=0;
    if(cf_mode==5) cf_write(cf_cache,"dynamic.new","changed");
    return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    snprintf(path,sizeof(path),"%s/native-cache-forget",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-cache-forget/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);cf_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-cache-forget/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-cache-forget/locks",argv[1]);
    assert(!mkdir(EXT_OPTIONS_ROOT,0755)||errno==EEXIST);assert(!chmod(EXT_OPTIONS_ROOT,0755));
    snprintf(path,sizeof(path),"%s/ext-fedcba9876543210fedcba9876543210",EXT_OPTIONS_ROOT);
    assert(!mkdir(path,0700)||errno==EEXIST);assert(!setenv("LX06_EXTENSION_DIR",path,1));
    cf_cache=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(cf_cache>=0);
    const char *script="# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\n"
        "# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"Fixture\",\"fields\":["
        "{\"name\":\"model\",\"label\":\"Model\",\"type\":\"select\",\"dynamic\":true,\"options\":[\"seed\"]}],"
        "\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"model\"]}]}\n# LX06-EXTENSION-END\nexit 2\n";
    char *ctl=malloc(CFG_BYTES+1);assert(ctl);int fds=cf_fds(),count=0;
    for(unsigned loop=0;loop<20;loop++) for(cf_mode=0;cf_mode<8;cf_mode++) {
        unlinkat(cf_cache,"dynamic.reset",0);unlinkat(cf_cache,"dynamic.json",0);unlinkat(cf_cache,"dynamic.new",0);
        if(cf_mode!=6) {cf_write(cf_cache,"dynamic.json","malformed");cf_write(cf_cache,"dynamic.new","partial");}
        if(cf_mode==7) cf_write(cf_cache,"dynamic.reset","");
        cf_write(roots[1].dir,"target.sh",script);cf_write(store,"target.sh.json","{\"model\":\"seed\"}");
        cf_write(wake,"official_bind","target.sh\n");cf_allowed=1;
        struct ctl_revision *r=NULL;ro_fault(0);wo_fault(0);rr_config(1,0,0);rhcf_fault(cf_mode==2?2:cf_mode==3?3:0);
        assert(!ctl_owner_load_rooted(roots[1].dir,base,entries[1],"target.sh",&r,chains[1],ctl));
        struct rec_helper_cache_receipt receipt={77,77,77,77,77};
        int rc=rhcf_fixture(roots[1].dir,base,entries[1],"target.sh",r,cf_mode==1,cf_audit,cf_gate,
            wake_path,lock_path,roots,chains,&receipt);
        assert(cf_mode==4||cf_mode==5?rc<0:cf_mode==2||cf_mode==3?rc==1:rc==0);
        assert(r->record_ready==(cf_mode==1||cf_mode==4||cf_mode==5));
        if(rc<0) assert(receipt.helper_result==77&&receipt.removed_json==77&&receipt.reset_created==77);
        else if(cf_mode==1) assert(receipt.helper_result==-1&&!receipt.removed_json&&!receipt.reset_created);
        else if(rc==1) assert(receipt.helper_result==2&&receipt.removed_json&&!receipt.reset_created);
        else assert(!receipt.helper_result&&receipt.reset_created==(cf_mode!=7));
        char record[CFG_BYTES+1];assert(cfg_store_read(store,"target.sh",record)==1);
        assert(!strcmp(record,"{\"model\":\"seed\"}"));
        char bound[80];int fd=openat(wake,"official_bind",O_RDONLY|O_CLOEXEC);assert(fd>=0);
        ssize_t n=read(fd,bound,sizeof(bound));assert(n==10&&!memcmp(bound,"target.sh\n",10));assert(!close(fd));
        ctl_owner_release(r);assert(rh_private_clear()&&cf_fds()==fds);
        assert(!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());count++;
    }
    free(ctl);close(cf_cache);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 cache-forget cycles; cases=%d same_joint_owner=1 both_locks=1 settings_binding_unchanged=1 zero_matcher=1 fd_stable=1\n",count);
    return 0;
}
#endif
