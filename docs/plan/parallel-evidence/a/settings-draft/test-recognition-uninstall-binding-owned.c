/* Extra adversarial IO for the real isolated uninstall owner. TMP only. */
static int ubo_close_events,ubo_sync_fault,ubo_dir_events,ubo_original_fd=-1;
void ubo_config(int close_events,int sync_fault,int dir_events) {
    ubo_close_events=close_events;ubo_sync_fault=sync_fault;ubo_dir_events=dir_events;ubo_original_fd=-1;
}
static int ubo_path(int fd,const char *suffix) {
    char proc[80],path[4096];snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    ssize_t n=readlink(proc,path,sizeof(path)-1);if(n<0) return 0;path[n]=0;
    size_t size=strlen(ub_wake);
    return !strncmp(path,ub_wake,size)&&!strcmp(path+size,suffix);
}
int __real_close(int);
int __wrap_close(int fd) {
    int event=ubo_close_events&&fd==ubo_original_fd&&rec_uninstall_binding_active&&
        rec_uninstall_binding_active->committing&&ubo_path(fd,"/official_bind.tmp");
    if(fd==ubo_original_fd) ubo_original_fd=-1;
    int rc=__real_close(fd),saved=errno;
    /* Original writer has CLOSED its fd, before the rename hook can reopen
     * anything. The extra owned descriptor must already exist here. */
    if(!rc&&event&&u_event) u_event(2003);
    errno=saved;return rc;
}
int __wrap_fsync(int fd) {
    int file=ubo_path(fd,"/official_bind.tmp"),dir=ubo_path(fd,"");
    if(file&&rec_uninstall_binding_active&&rec_uninstall_binding_active->committing) ubo_original_fd=fd;
    int rc=ubo_prior_fsync(fd),saved=errno;
    if(file&&ubo_sync_fault) {
        if(u_event) u_event(2004);
        errno=EIO;return -1;
    }
    if(dir&&ubo_dir_events&&u_event) u_event(2005);
    errno=saved;return rc;
}
#ifdef UNINSTALL_BINDING_OWNED_RUNNER
static int ubo_case,ubo_fired,ubo_held,ubo_after_rename;
static char ubo_temp[4200],ubo_displaced[4200],ubo_binding[4200];
static int ubo_refs(const struct stat *wanted) {
    DIR *dir=opendir("/proc/self/fd");assert(dir);struct dirent *entry;int count=0;
    while((entry=readdir(dir))) {
        char *end;long fd=strtol(entry->d_name,&end,10);struct stat st;
        if(*end||fd<0||fd==dirfd(dir)) continue;
        if(!fstat((int)fd,&st)&&st.st_dev==wanted->st_dev&&st.st_ino==wanted->st_ino) count++;
    }
    assert(!closedir(dir));return count;
}
static void ubo_event(int stage) {
    if(stage==2003) {
        struct stat st;assert(!lstat(ubo_temp,&st)&&ubo_refs(&st)>=1);ubo_held++;
        if(ubo_case==1) {assert(!unlink(ubo_temp));assert(!u_write(ubo_temp,"",0600));ubo_fired=1;}
    }
    if(stage==2002&&!ubo_fired&&ubo_case>=2&&ubo_case<=7) {
        struct stat st;assert(!lstat(ubo_temp,&st));assert(ubo_refs(&st)>=1);
        if(ubo_case==2) assert(!u_write(ubo_temp,"changed",0600));
        else {
            assert(!__real_rename(ubo_temp,ubo_displaced));
            if(ubo_case==3) assert(!u_write(ubo_temp,"",0600));
            else if(ubo_case==4) assert(!symlink(ubo_binding,ubo_temp));
            else if(ubo_case==5) assert(!mkfifo(ubo_temp,0600));
            else if(ubo_case==6) assert(!mkdir(ubo_temp,0700));
            else {assert(!u_write(ubo_temp,"foreign",0600));uninst_cancel();}
        }
        ubo_fired=1;
    }
    if(stage==2004) {
        assert(!__real_rename(ubo_temp,ubo_displaced));assert(!u_write(ubo_temp,"foreign",0600));ubo_fired=1;
    }
    if(stage==2001) {
        struct stat st;assert(!lstat(ubo_binding,&st)&&ubo_refs(&st)>=1);ubo_after_rename++;
        if(ubo_case==9) {assert(!unlink(ubo_binding));assert(!u_write(ubo_binding,"",0600));ubo_fired=1;}
        if(ubo_case==10) {uninst_cancel();ubo_fired=1;}
    }
    if(stage==2005&&ubo_case==11) {
        assert(!unlink(ubo_binding));assert(!u_write(ubo_binding,"peer.sh\n",0600));ubo_fired=1;
    }
}
int main(void) {
    const char *roots[]={APPDIR,APPPERSIST,WEB_META_DIR,APPLOGDIR,LOGDIR,BKDIR};
    for(unsigned i=0;i<6;i++) assert(!mkdir(roots[i],i==0||i==5?0700:0755));
    char wake[4096],locks[4096],lock[4200];
    snprintf(wake,sizeof(wake),"%s/wake",BKDIR);snprintf(locks,sizeof(locks),"%s/locks",BKDIR);
    assert(!mkdir(wake,0700));assert(!mkdir(locks,0700));
    snprintf(ubo_binding,sizeof(ubo_binding),"%s/official_bind",wake);
    snprintf(ubo_temp,sizeof(ubo_temp),"%s/official_bind.tmp",wake);
    snprintf(ubo_displaced,sizeof(ubo_displaced),"%s/displaced.tmp",wake);
    snprintf(lock,sizeof(lock),"%s/lx06-ww-mutate.lock",locks);assert(!u_write(lock,"",0600));
    int baseline=u_fdcount(),cases=0;
    for(int cycle=0;cycle<20;cycle++) for(ubo_case=0;ubo_case<12;ubo_case++) {
        struct stat st;
        if(!lstat(ubo_temp,&st)) {if(S_ISDIR(st.st_mode)) assert(!rmdir(ubo_temp));else assert(!unlink(ubo_temp));}
        if(!lstat(ubo_displaced,&st)) assert(!unlink(ubo_displaced));
        assert(!u_seed());assert(!u_write(ubo_binding,"uninstall.sh\n",0600));
        int sockets[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sockets));
        uninst_config(0,0,1,0,0,0);rr_config(1,0,0);ro_fault(0);ru_unlink_fault(0);
        ub_config(wake,0);ubo_config(1,ubo_case==8,1);ub_enable_gate_events(1);
        ubo_fired=ubo_held=ubo_after_rename=0;u_event=ubo_event;
        assert(!uninst_begin(sockets[0]));int removed=77,sync=77;
        assert(!ub_run("uninstall.sh",u_review,&removed,&sync,locks));u_event=NULL;
        assert(removed==1&&!sync&&ubo_held==(ubo_case!=8)&&ubo_fired==(ubo_case!=0));
        assert(u_status==(ubo_case?503:200));assert(ub_last.renamed==(ubo_case==0||ubo_case>=9));
        assert(ubo_after_rename==ub_last.renamed);
        assert(ub_dirsyncs==ub_last.renamed); /* even post-commit cancellation */
        assert(!lstat(ubo_binding,&st));
        assert(st.st_size==((ubo_case==0||ubo_case==9||ubo_case==10)?0:ubo_case==11?8:13));
        if(ubo_case==1||(ubo_case>=3&&ubo_case<=8)) assert(!lstat(ubo_temp,&st));
        else assert(lstat(ubo_temp,&st)&&errno==ENOENT);
        assert(!rec_uninstall_active&&!rec_uninstall_options&&!rec_uninstall_binding_active);
        assert(!ro_memory(1)&&!ro_memory(2)&&!u_lock_errors&&!rec_test_calls());
        close(sockets[0]);close(sockets[1]);assert(u_fdcount()==baseline);cases++;
    }
    printf("20 owned uninstall cycles; cases=%d held_before_rename=1 foreign_cleanup_refused=1 post_commit_sync=1 fd_stable=1 no_matcher=1\n",cases);
    return 0;
}
#endif
