/* Synthetic callers only; the overlay is private, never a public JSON view. */
int re_fixture(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,ctl_scoped_audit audit,ctl_owner_gate gate,
        const char *wake,const char *locks,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],struct rec_helper_overlay *out,int dynamic) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_helper_run_project_loaded(scripts,parent,entry,name,revision,"fixture_rec",
        rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,out,dynamic);
}
#ifdef REC_HELPER_RUN_ORIGINAL
/* Execute the original helper's run branch, replacing BOTH side effects at
 * link time. Observe assignments in declaration order, without executing argv
 * or changing this subprocess's environment. Never include bytes in reports. */
int __wrap_setenv(const char *name,const char *value,int overwrite) {
    assert(overwrite==1);
    assert(fwrite(name,1,strlen(name)+1,stdout)==strlen(name)+1);
    assert(fwrite(value,1,strlen(value)+1,stdout)==strlen(value)+1);return 0;
}
int __wrap_execvp(const char *file,char *const argv[]) {
    assert(!strcmp(file,"--never-exec-fixture")&&!strcmp(argv[0],file)&&!argv[1]);
    assert(!fflush(stdout));exit(0);
}
int main(int argc,char **argv) {
    assert(argc==5&&!strcmp(argv[1],"run")&&!strcmp(argv[3],"--never-exec-fixture"));
    /* The last argument is a guard for the test caller, not helper argv. */
    assert(!strcmp(argv[4],"fixture-only"));argv[4]=NULL;
    return rr_original_helper_main(4,argv);
}
#endif
#ifdef REC_HELPER_RUN_PROJECT_RUNNER
static int re_mode,re_allowed,re_cache,re_script,re_store,re_audited;
static void re_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int re_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static int re_gate(void *ctx) {
    (void)ctx;
    if(re_mode==5&&re_audited) assert(!unlinkat(re_cache,"dynamic.json",0)||errno==ENOENT);
    return re_allowed?0:-1;
}
static int re_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&rh_buffers_clear()&&!strstr(public,"fixture_private"));
    struct ctl_owner_edit *o=scope;
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    fd=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    assert(fd>=0&&flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    if(re_mode==2) re_allowed=0;
    if(re_mode==3) re_write(re_cache,"dynamic.reset","");
    if(re_mode==4) re_write(re_script,"target.sh","exit 2\n");
    if(re_mode==6) re_write(re_store,"target.sh.json","{\"model\":\"changed\"}");
    re_audited=1;return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    snprintf(path,sizeof(path),"%s/native-run-project",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);re_store=cfg_store_open(0);assert(base>=0&&re_store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-run-project/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    re_script=roots[1].dir;
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);re_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-run-project/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-run-project/locks",argv[1]);
    assert(!mkdir(EXT_OPTIONS_ROOT,0755)||errno==EEXIST);assert(!chmod(EXT_OPTIONS_ROOT,0755));
    snprintf(path,sizeof(path),"%s/ext-0123456789abcdef0123456789abcdef",EXT_OPTIONS_ROOT);
    assert(!mkdir(path,0700)||errno==EEXIST);assert(!setenv("LX06_EXTENSION_DIR",path,1));
    re_cache=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(re_cache>=0);
    const char *decl="{\"version\":1,\"title\":\"Fixture\",\"fields\":["
        "{\"name\":\"model\",\"label\":\"Model\",\"type\":\"select\",\"dynamic\":true,\"options\":[\"seed\"],\"env\":\"LX06_FIXTURE_RUN_MODEL\"},"
        "{\"name\":\"credential\",\"label\":\"Credential\",\"type\":\"password\",\"env\":\"LX06_FIXTURE_RUN_SECRET\"}],"
        "\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"model\",\"credential\"]}]}";
    const char *options="{\"options\":{\"model\":[{\"value\":\"fresh\",\"label\":\"Fresh\"}]}}";
    char script[2048],cached[4096];
    snprintf(script,sizeof(script),"# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\n"
        "# LX06-EXTENSION-BEGIN\n# %s\n# LX06-EXTENSION-END\nexit 2\n",decl);
    snprintf(cached,sizeof(cached),"%zu %zu 0\n%s\n%s",strlen(decl)+1,strlen(options),decl,options);
    struct rec_helper_overlay *out=malloc(sizeof(*out));char *view=malloc(CFG_BYTES+1);assert(out&&view);
    int count=0,fds=re_fds();
    for(unsigned loop=0;loop<20;loop++) for(re_mode=0;re_mode<7;re_mode++) {
        unlinkat(re_cache,"dynamic.reset",0);re_write(re_cache,"dynamic.json",cached);
        re_write(re_script,"target.sh",script);re_write(wake,"official_bind","target.sh\n");
        if(re_mode==1) unlinkat(re_store,"target.sh.json",0);
        else re_write(re_store,"target.sh.json","{\"model\":\"fresh\",\"credential\":\"fixture_private\"}");
        re_allowed=1;re_audited=0;ro_fault(0);wo_fault(0);rr_config(1,0,0);
        struct ctl_revision *r=NULL;
        assert(!ctl_owner_load_rooted(re_script,base,entries[1],"target.sh",&r,chains[1],view));
        memset(out,'Z',sizeof(*out));
        int rc=re_fixture(re_script,base,entries[1],"target.sh",r,re_audit,re_gate,wake_path,lock_path,roots,chains,out,1);
        assert(re_mode>=2?rc<0:rc==0);
        if(re_mode>=2) {for(size_t i=0;i<sizeof(*out);i++) assert(((char *)out)[i]=='Z');}
        else if(re_mode==1) assert(!out->count&&!out->size);
        else assert(out->count==2&&memmem(out->bytes,out->size,"fixture_private",15));
        char record[CFG_BYTES+1];int exists=cfg_store_read(re_store,"target.sh",record);
        assert(re_mode==1?exists==0:exists==1);
        if(exists) assert(strstr(record,re_mode==6?"changed":"fixture_private"));
        rec_owner_wipe(out,sizeof(*out));ctl_owner_release(r);
        assert(rh_private_clear()&&re_fds()==fds&&!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());count++;
    }
    free(out);free(view);close(re_cache);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(re_store);close(base);
    printf("20 run-projection cycles; cases=%d saved_only=1 both_locks=1 zero_exec=1 zero_matcher=1 fd_stable=1\n",count);
    return 0;
}
#endif
