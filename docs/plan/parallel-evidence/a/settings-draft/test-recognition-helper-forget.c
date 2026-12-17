/* Synthetic callers; no production registration or runtime grant. */
int rfh_fixture(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,int preview,ctl_scoped_audit audit,ctl_owner_gate gate,
        const char *wake,const char *locks,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],char *a,char *b,struct rec_helper_forget_receipt *receipt) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_helper_forget_loaded(scripts,parent,entry,name,revision,"fixture_rec",preview,
        rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,a,b,receipt);
}
#ifdef REC_HELPER_FORGET_ORIGINAL
int main(int argc,char **argv) {
    assert(argc==3&&!strcmp(argv[1],"forget")&&!strncmp(argv[2],"/tmp/",5));
    return rr_original_helper_main(argc,argv);
}
#endif
#ifdef REC_HELPER_FORGET_RUNNER
void rfh_io_fault(int);
void rc_io_fault(const char *,int);
void ru_io_config(const char *,int);
static int rfh_mode,rfh_allowed;
static void rfh_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int rfh_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static int rfh_gate(void *ctx) {(void)ctx;return rfh_allowed?0:-1;}
static int rfh_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&rh_buffers_clear()&&!strstr(public,"fixture_private"));
    struct ctl_owner_edit *o=scope;
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    fd=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    assert(fd>=0&&flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    assert(!strcmp(rec_unbind_active->catalog.target_record,"{}"));
    if(rfh_mode==6) rfh_allowed=0;
    return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    snprintf(path,sizeof(path),"%s/native-helper-forget",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-helper-forget/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);rfh_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-helper-forget/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-helper-forget/locks",argv[1]);
    const char *script="# LX06-OFFICIALWAKEUP: on\n# LX06-EXTENSION-BEGIN\n"
        "# {\"version\":1,\"title\":\"Fixture\",\"fields\":["
        "{\"name\":\"credential\",\"label\":\"Credential\",\"type\":\"password\"}],"
        "\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"credential\"]}]}\n"
        "# LX06-EXTENSION-END\nexit 2\n";
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);int cases=0,fds=rfh_fds();
    for(unsigned loop=0;loop<20;loop++) for(rfh_mode=0;rfh_mode<8;rfh_mode++) {
        unsigned selected=loop%2;unlinkat(roots[1-selected].dir,"target.sh",0);
        rfh_write(roots[selected].dir,"target.sh",script);
        rfh_io_fault(0);wo_fault(0);ro_fault(0);rr_config(1,0,0);rc_io_fault("",0);ru_io_config(wake_path,0);
        if(rfh_mode==1) unlinkat(store,"target.sh.json",0);
        else rfh_write(store,"target.sh.json","{\"credential\":\"fixture_private\"}");
        rfh_write(wake,"official_bind","target.sh\n");rfh_allowed=1;
        struct ctl_revision *r=NULL;
        assert(!ctl_owner_load_rooted(roots[selected].dir,base,entries[selected],"target.sh",&r,chains[selected],a));
        if(rfh_mode==2) rfh_io_fault(1);
        if(rfh_mode==3) wo_fault(2);
        if(rfh_mode==4) ru_io_config(wake_path,1);
        if(rfh_mode==5) ru_io_config(wake_path,2);
        struct rec_helper_forget_receipt receipt;memset(&receipt,77,sizeof(receipt));
        memset(a,'Z',CFG_BYTES+1);memset(b,'Z',CFG_BYTES+1);
        int rc=rfh_fixture(roots[selected].dir,base,entries[selected],"target.sh",r,rfh_mode==7,
            rfh_audit,rfh_gate,wake_path,lock_path,roots,chains,a,b,&receipt);
        int refused=rfh_mode==2||rfh_mode==6;
        assert(refused?rc<0:rc==(rfh_mode==3||rfh_mode==5?1:rfh_mode==4?2:0));
        char record[CFG_BYTES+1];int exists=cfg_store_read(store,"target.sh",record);
        assert(exists==(refused||rfh_mode==7));
        if(!refused) {
            assert(receipt.unlinked==(rfh_mode!=1&&rfh_mode!=7));
            assert(receipt.sync_failed==(rfh_mode==3));
            assert(rfh_mode==7?r->record_ready:!r->record_ready);
        }
        if(rc) for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]=='Z'&&b[i]=='Z');
        struct stat st;assert(!fstatat(wake,"official_bind",&st,AT_SYMLINK_NOFOLLOW));
        assert(st.st_size==((rfh_mode==0||rfh_mode==1||rfh_mode==5)?0:10));
        ctl_owner_release(r);rfh_io_fault(0);
        assert(rh_private_clear()&&rfh_fds()==fds&&!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());cases++;
    }
    free(a);free(b);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 helper-forget cycles; cases=%d absent_candidate=1 both_locks=1 zero_exec=1 zero_matcher=1 fd_stable=1\n",cases);
    return 0;
}
#endif
