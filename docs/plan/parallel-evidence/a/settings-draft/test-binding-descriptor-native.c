/* Exercise descriptor failure in the REAL isolated owners under sanitizers. */
#if defined(BD_SAVE_RUNNER) || defined(BD_UNINSTALL_RUNNER)
static int bd_case,bd_wake_fd;
static void bd_write(int dir,const char *name,const char *raw) {
    int f=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);assert(f>=0);
    assert(write(f,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(f));
}
static int bd_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;assert(!closedir(d));return n;
}
static void bd_native_event(int stage) {
    assert(stage==3000);const char *name="official_bind.tmp";
    char lock[4200];snprintf(lock,sizeof(lock),"%s/../locks/lx06-ww-mutate.lock",bd_wake);
    int f=open(lock,O_RDONLY|O_CLOEXEC);assert(f>=0);
    assert(flock(f,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(f));
    f=open(LX06_SETTINGS_DIR "/.lock",O_RDONLY|O_CLOEXEC);assert(f>=0);
    assert(flock(f,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(f));
    if(bd_case>=3&&bd_case<=8) {
        assert(!renameat(bd_wake_fd,name,bd_wake_fd,"displaced.tmp"));
        if(bd_case==3||bd_case==4)bd_write(bd_wake_fd,name,bd_case==3?"":"foreign");
        if(bd_case==5)assert(!symlinkat("official_bind",bd_wake_fd,name));
        if(bd_case==6)assert(!linkat(bd_wake_fd,"official_bind",bd_wake_fd,name,0));
        if(bd_case==7)assert(!mkfifoat(bd_wake_fd,name,0600));
        if(bd_case==8)assert(!mkdirat(bd_wake_fd,name,0700));
    }
    if(bd_case==9)assert(!unlinkat(bd_wake_fd,name,0));
    if(bd_case==10)bd_write(bd_wake_fd,name,"mutated original");
}
static void bd_clean(void) {
    struct stat st;if(!fstatat(bd_wake_fd,"official_bind.tmp",&st,AT_SYMLINK_NOFOLLOW))
        assert(!unlinkat(bd_wake_fd,"official_bind.tmp",S_ISDIR(st.st_mode)?AT_REMOVEDIR:0));
    unlinkat(bd_wake_fd,"displaced.tmp",0);
}
#ifdef BD_SAVE_RUNNER
void rc_io_fault(const char *,int);
void ru_io_config(const char *,int);
static int bd_gate(void *ctx) {(void)ctx;return 0;}
static int bd_audit(const char *raw,void *scope,void *ctx) {
    (void)raw;(void)ctx;struct ctl_owner_edit *o=scope;
    int f=openat(o->store,".lock",O_RDONLY|O_CLOEXEC);assert(f>=0);
    assert(flock(f,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(f));
    f=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDONLY|O_CLOEXEC);
    assert(f>=0&&flock(f,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(f));return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake[4096],locks[4096];
    snprintf(path,sizeof(path),"%s/descriptor-native",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    const char *entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/descriptor-native/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    bd_wake_fd=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    int lockdir=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(bd_wake_fd>=0&&lockdir>=0);
    bd_write(lockdir,"lx06-ww-mutate.lock","");
    snprintf(wake,sizeof(wake),"%s/descriptor-native/wake",argv[1]);
    snprintf(locks,sizeof(locks),"%s/descriptor-native/locks",argv[1]);
    bd_write(roots[1].dir,"target.sh","# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\nexit 2\n");
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);int baseline=bd_fds(),count=0;
    for(unsigned loop=0;loop<20;loop++)for(bd_case=0;bd_case<12;bd_case++) {
        bd_clean();assert(!unlinkat(store,"target.sh.json",0)||errno==ENOENT);
        bd_write(bd_wake_fd,"official_bind","target.sh\n");ro_fault(0);wo_fault(0);rr_config(1,0,0);rc_io_fault("",0);
        ru_io_config(wake,0);struct ctl_revision *r=NULL;struct rec_unbind_receipt receipt;
        assert(!ctl_owner_load_rooted(roots[1].dir,base,entries[1],"target.sh",&r,chains[1],a));
        bd_config(wake,bd_case==1?2:bd_case==2?3:1,bd_case==11);bd_callback(bd_native_event);
        memset(a,'Z',CFG_BYTES+1);memset(b,'Z',CFG_BYTES+1);
        assert(ru_fixture_apply(roots[1].dir,base,entries[1],"target.sh",r,"{\"official.mode\":\"off\"}",
            NULL,0,0,bd_audit,bd_gate,wake,locks,roots,chains,a,b,&receipt)==2);
        assert(receipt.settings_result==0&&receipt.required&&receipt.attempted&&receipt.binding_result==-1&&!r->record_ready);
        for(size_t i=0;i<CFG_BYTES+1;i++)assert(a[i]=='Z'&&b[i]=='Z');
        assert(bd_hits==1&&bd_error==(bd_case==1?ENFILE:EMFILE)&&bd_close_error==bd_error);
        assert(bd_own_left==(bd_case==11)&&bd_foreign_left==(bd_case>=3&&bd_case<=8)&&bd_full==(bd_case==2));
        assert(bd_removes==((bd_case<3||bd_case>9)?1:0)&&!bd_value(7));
        bd_callback(NULL);bd_config(wake,0,0);bd_clean();ctl_owner_release(r);r=NULL;
        /* A NEW explicit load is required. There is no coordinator retry. */
        assert(!ctl_owner_load_rooted(roots[1].dir,base,entries[1],"target.sh",&r,chains[1],a));
        assert(!ru_fixture_apply(roots[1].dir,base,entries[1],"target.sh",r,"{}",NULL,0,0,
            bd_audit,bd_gate,wake,locks,roots,chains,a,b,&receipt));
        ctl_owner_release(r);assert(!rec_unbind_active&&!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());
        assert(bd_fds()==baseline);count++;
    }
    free(a);free(b);for(unsigned i=0;i<3;i++){ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(bd_wake_fd);close(lockdir);close(store);close(base);
    printf("20 descriptor save cycles; cases=%d kernel_EMFILE=20 foreign_preserved=1 explicit_reload=1 fd_stable=1 both_locks=1\n",count);return 0;
}
#else
int main(void) {
    const char *paths[]={APPDIR,APPPERSIST,WEB_META_DIR,APPLOGDIR,LOGDIR,BKDIR};
    for(unsigned i=0;i<6;i++)assert(!mkdir(paths[i],i==0||i==5?0700:0755));
    char wake[4096],locks[4096],lock[4200],binding[4200];
    snprintf(wake,sizeof(wake),"%s/wake",BKDIR);snprintf(locks,sizeof(locks),"%s/locks",BKDIR);
    assert(!mkdir(wake,0700)&&!mkdir(locks,0700));bd_wake_fd=open(wake,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(bd_wake_fd>=0);
    snprintf(lock,sizeof(lock),"%s/lx06-ww-mutate.lock",locks);assert(!u_write(lock,"",0600));
    snprintf(binding,sizeof(binding),"%s/official_bind",wake);int baseline=bd_fds(),count=0;
    for(unsigned loop=0;loop<20;loop++)for(bd_case=0;bd_case<12;bd_case++) {
        bd_clean();assert(!u_seed()&&!u_write(binding,"uninstall.sh\n",0600));
        int sockets[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sockets));
        uninst_config(0,0,1,0,0,0);rr_config(1,0,0);ro_fault(0);ru_unlink_fault(0);ub_config(wake,0);
        bd_config(wake,bd_case==1?2:bd_case==2?3:1,bd_case==11);bd_callback(bd_native_event);
        assert(!uninst_begin(sockets[0]));int removed=77,sync=77;
        assert(!ub_run("uninstall.sh",u_review,&removed,&sync,locks));
        assert(removed==1&&!sync&&u_status==503&&ub_last.required&&ub_last.attempted&&!ub_last.renamed);
        assert(bd_hits==1&&bd_error==(bd_case==1?ENFILE:EMFILE)&&bd_close_error==bd_error);
        assert(bd_own_left==(bd_case==11)&&bd_foreign_left==(bd_case>=3&&bd_case<=8)&&bd_full==(bd_case==2));
        assert(bd_removes==((bd_case<3||bd_case>9)?1:0)&&!bd_value(7));
        assert(!rec_uninstall_active&&!rec_uninstall_options&&!rec_uninstall_binding_active);
        assert(!ro_memory(1)&&!ro_memory(2)&&!u_lock_errors&&!rec_test_calls());
        bd_callback(NULL);bd_config(wake,0,0);bd_clean();close(sockets[0]);close(sockets[1]);
        assert(bd_fds()==baseline);count++;
    }
    close(bd_wake_fd);
    printf("20 descriptor uninstall cycles; cases=%d kernel_EMFILE=20 foreign_preserved=1 partial_result=1 fd_stable=1 both_locks=1\n",count);return 0;
}
#endif
#endif
