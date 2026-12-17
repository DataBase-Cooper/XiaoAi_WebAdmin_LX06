/* Synthetic callers of the explicit cache borrower. No product registration. */
int rd_fixture(int showing,int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *raw,const char *patch,int preview,
        ctl_scoped_audit audit,ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char *public,char *ctl,char *rec,struct rec_unbind_receipt *receipt) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    if(showing) return rec_helper_show_scoped_loaded(scripts,parent,entry,name,revision,"fixture_rec",
        rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,public,ctl,rec,1);
    return rec_helper_save_scoped_loaded(scripts,parent,entry,name,revision,"fixture_rec",
        raw,strlen(raw),patch,strlen(patch),NULL,0,0,preview,rr_resolve,rr_ready,NULL,
        audit,NULL,gate,NULL,wake,locks,&provider,ctl,rec,receipt,1);
}
#ifdef REC_HELPER_CATALOG_ORIGINAL
int main(int argc,char **argv) {return rr_original_helper_main(argc,argv);}
#endif
#ifdef REC_HELPER_CATALOG_RUNNER
#include <assert.h>
static int rd_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static void rd_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int rd_mode,rd_cache,rd_allowed;
static int rd_gate(void *ctx) {(void)ctx;return rd_allowed?0:-1;}
static int rd_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&rh_buffers_clear());struct ctl_owner_edit *o=scope;
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    fd=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    assert(fd>=0&&flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    if(rd_mode==2) rd_allowed=0;
    if(rd_mode==3) rd_write(rd_cache,"dynamic.reset","");
    if(rd_mode==4) assert(!unlinkat(rd_cache,"dynamic.json",0));
    return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    snprintf(path,sizeof(path),"%s/native-catalog",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-catalog/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);rd_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-catalog/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-catalog/locks",argv[1]);
    assert(!mkdir(EXT_OPTIONS_ROOT,0755)||errno==EEXIST);assert(!chmod(EXT_OPTIONS_ROOT,0755));
    snprintf(path,sizeof(path),"%s/ext-0123456789abcdef0123456789abcdef",EXT_OPTIONS_ROOT);
    assert(!mkdir(path,0700)||errno==EEXIST);assert(!setenv("LX06_EXTENSION_DIR",path,1));
    rd_cache=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(rd_cache>=0);
    const char *declaration="{\"version\":1,\"title\":\"Fixture\",\"fields\":["
        "{\"name\":\"model\",\"label\":\"Model\",\"type\":\"select\",\"dynamic\":true,\"options\":[\"seed\"]}],"
        "\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"model\"]}]}";
    char script[2048],cached[4096];
    snprintf(script,sizeof(script),"# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\n"
        "# LX06-EXTENSION-BEGIN\n# %s\n# LX06-EXTENSION-END\nexit 2\n",declaration);
    const char *options="{\"options\":{\"model\":[{\"value\":\"fresh\",\"label\":\"Fresh\"}]}}";
    snprintf(cached,sizeof(cached),"%zu %zu 0\n%s\n%s",strlen(declaration)+1,strlen(options),declaration,options);
    const char *request="{\"action\":\"save\",\"values\":{\"model\":\"fresh\"}}";
    char *public=malloc(EXT_EVENT_CAP+1),*ctl=malloc(CFG_BYTES+1),*rec=malloc(CFG_BYTES+1);
    assert(public&&ctl&&rec);int fds=rd_fds(),count=0;
    for(unsigned loop=0;loop<20;loop++) for(rd_mode=0;rd_mode<5;rd_mode++) for(int showing=0;showing<2;showing++) {
        unlinkat(rd_cache,"dynamic.reset",0);rd_write(rd_cache,"dynamic.json",cached);
        rd_write(roots[1].dir,"target.sh",script);rd_write(store,"target.sh.json","{\"model\":\"seed\"}");
        rd_write(wake,"official_bind","target.sh\n");rd_allowed=1;
        struct ctl_revision *r=NULL;ro_fault(0);wo_fault(0);rr_config(1,0,0);
        assert(!ctl_owner_load_rooted(roots[1].dir,base,entries[1],"target.sh",&r,chains[1],ctl));
        memset(public,'Z',EXT_EVENT_CAP+1);memset(ctl,'Z',CFG_BYTES+1);memset(rec,'Z',CFG_BYTES+1);
        struct rec_unbind_receipt receipt;
        int rc=rd_fixture(showing,roots[1].dir,base,entries[1],"target.sh",r,request,"{}",rd_mode==1,
            rd_audit,rd_gate,wake_path,lock_path,roots,chains,public,ctl,rec,&receipt);
        assert(rd_mode>=2?rc<0:rc==0);
        if(rd_mode>=2) for(size_t i=0;i<CFG_BYTES+1;i++) assert(ctl[i]=='Z'&&rec[i]=='Z');
        if(showing&&rd_mode>=2) for(size_t i=0;i<EXT_EVENT_CAP+1;i++) assert(public[i]=='Z');
        char record[CFG_BYTES+1];assert(cfg_store_read(store,"target.sh",record)==1);
        assert(strstr(record,!showing&&rd_mode==0?"fresh":"seed"));
        ctl_owner_release(r);assert(rh_private_clear()&&rd_fds()==fds);
        assert(!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());count++;
    }
    free(public);free(ctl);free(rec);close(rd_cache);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 catalogue cycles; cases=%d original_cache=1 same_joint_owner=1 both_locks=1 zero_matcher=1 fd_stable=1\n",count);
    return 0;
}
#endif
