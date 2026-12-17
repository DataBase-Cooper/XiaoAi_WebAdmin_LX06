/* Trusted test dispatcher, no production route or capability grant. */
int rho_fixture(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,ctl_scoped_audit audit,ctl_owner_gate gate,
        const char *wake,const char *locks,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],int *result) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_helper_options_loaded(scripts,parent,entry,name,revision,"fixture_rec",
        rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,result);
}
#ifdef REC_HELPER_OPTIONS_RUNNER
#include <assert.h>
/* This runner calls rho_fixture; ancestor runners compiled by setup do not
 * count as executed coverage. */
static int rho_cache,rho_mode,rho_allowed;
static int rho_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static void rho_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int rho_gate(void *ctx) {(void)ctx;return rho_allowed?0:-1;}
static int rho_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&rh_buffers_clear());struct ctl_owner_edit *o=scope;
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    fd=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    assert(fd>=0&&flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    if(rho_mode==3) rho_allowed=0;
    if(rho_mode==4) rho_write(rho_cache,"dynamic.reset","");
    if(rho_mode==5) assert(!unlinkat(rho_cache,"dynamic.json",0));
    return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    snprintf(path,sizeof(path),"%s/native-options",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-options/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);rho_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-options/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-options/locks",argv[1]);
    assert(!mkdir(EXT_OPTIONS_ROOT,0755)||errno==EEXIST);assert(!chmod(EXT_OPTIONS_ROOT,0755));
    snprintf(path,sizeof(path),"%s/ext-abcdef0123456789abcdef0123456789",EXT_OPTIONS_ROOT);
    assert(!mkdir(path,0700)||errno==EEXIST);assert(!setenv("LX06_EXTENSION_DIR",path,1));
    rho_cache=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(rho_cache>=0);
    const char *declaration="{\"version\":1,\"title\":\"Fixture\",\"fields\":["
        "{\"name\":\"model\",\"label\":\"Model\",\"type\":\"select\",\"dynamic\":true,\"options\":[\"seed\"]}],"
        "\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"model\"]}]}";
    char script[2048],cached[4096];
    snprintf(script,sizeof(script),"# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\n"
        "# LX06-EXTENSION-BEGIN\n# %s\n# LX06-EXTENSION-END\nexit 2\n",declaration);
    const char *options="{\"options\":{\"model\":[{\"value\":\"fresh\",\"label\":\"Fresh\"}]}}";
    snprintf(cached,sizeof(cached),"%zu %zu 0\n%s\n%s",strlen(declaration)+1,strlen(options),declaration,options);
    char *ctl=malloc(CFG_BYTES+1);assert(ctl);int fds=rho_fds(),count=0;
    for(unsigned loop=0;loop<20;loop++) for(rho_mode=0;rho_mode<6;rho_mode++) {
        unlinkat(rho_cache,"dynamic.reset",0);unlinkat(rho_cache,"dynamic.json",0);
        if(rho_mode!=1) rho_write(rho_cache,"dynamic.json",rho_mode==2?"bad":cached);
        rho_write(roots[1].dir,"target.sh",script);rho_write(store,"target.sh.json","{\"model\":\"seed\"}");
        rho_write(wake,"official_bind","target.sh\n");rho_allowed=1;
        struct ctl_revision *r=NULL;ro_fault(0);wo_fault(0);rr_config(1,0,0);
        assert(!ctl_owner_load_rooted(roots[1].dir,base,entries[1],"target.sh",&r,chains[1],ctl));
        int result=77;
        int rc=rho_fixture(roots[1].dir,base,entries[1],"target.sh",r,rho_audit,rho_gate,
            wake_path,lock_path,roots,chains,&result);
        assert(rho_mode>=2?rc<0:rc==0);assert(result==(rho_mode>=2?77:rho_mode));
        char record[CFG_BYTES+1];assert(cfg_store_read(store,"target.sh",record)==1);
        assert(!strcmp(record,"{\"model\":\"seed\"}"));assert(r->record_ready);
        ctl_owner_release(r);assert(rh_private_clear()&&rho_fds()==fds);
        assert(!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());count++;
    }
    free(ctl);close(rho_cache);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 options cycles; cases=%d same_joint_owner=1 both_locks=1 zero_writes=1 zero_matcher=1 fd_stable=1\n",count);
    return 0;
}
#endif
