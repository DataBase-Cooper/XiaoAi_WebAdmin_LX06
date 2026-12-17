/* Synthetic paths, keeper/model/audit owners only. No script execution. */
static struct rec_uninstall_binding_receipt ub_last;
static char ub_wake[4096];static int ub_mode,ub_renames,ub_filesyncs,ub_dirsyncs,ub_gate_events;
void ub_config(const char *wake,int mode) {
    assert(strlen(wake)<sizeof(ub_wake));strcpy(ub_wake,wake);ub_mode=mode;
    ub_renames=ub_filesyncs=ub_dirsyncs=ub_gate_events=0;
    ub_last=(struct rec_uninstall_binding_receipt){77,77,77,77,77,77,77};
}
int ub_value(int i) {
    int v[]={ub_last.snapshots,ub_last.required,ub_last.attempted,ub_last.renamed,
        ub_last.binding_result,ub_last.sync_result,ub_last.release_failed,
        ub_renames,ub_filesyncs,ub_dirsyncs,rec_uninstall_binding_active!=NULL};
    return i<0||i>10?-1:v[i];
}
void ub_enable_gate_events(int on) {ub_gate_events=on;}
static int ub_dependency(void *ctx) {
    (void)ctx;
    if(rec_uninstall_binding_active&&rec_uninstall_binding_active->committing&&u_event) u_event(2002);
    return 0;
}
int ub_run(const char *name,web_writer_review review,int *removed,int *sync,const char *locks) {
    const struct rec_uninstall_options options={"fixture_rec",rr_resolve,ru_ready,NULL};
    if(ub_gate_events) {u_request.dependency=ub_dependency;u_request.dependency_ctx=NULL;}
    return rec_uninstall_binding_request_run_body_fd(&u_request,-1,name,name,review,NULL,
        removed,sync,&options,ub_wake,locks,&ub_last);
}
int __wrap_fsync(int fd) {
    char proc[80],path[4096];snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    ssize_t n=readlink(proc,path,sizeof(path)-1);assert(n>=0);path[n]=0;
    size_t size=strlen(ub_wake);
    int dir=!strcmp(path,ub_wake),file=!strncmp(path,ub_wake,size)&&!strcmp(path+size,"/official_bind.tmp");
    ub_filesyncs+=file;ub_dirsyncs+=dir;
    if((ub_mode==1&&file)||(ub_mode==2&&dir)) {errno=EIO;return -1;}
    return ub_prior_fsync(fd);
}
int __real_rename(const char *,const char *);
int __wrap_rename(const char *from,const char *to) {
    ub_renames++;
    if(u_event) u_event(2000);
    if(ub_mode==3) {errno=EIO;return -1;}
    int rc=__real_rename(from,to);
    if(!rc&&u_event) u_event(2001);
    return rc;
}
#ifdef UNINSTALL_BINDING_RUNNER
int main(void) {
    const char *roots[]={APPDIR,APPPERSIST,WEB_META_DIR,APPLOGDIR,LOGDIR,BKDIR};
    for(unsigned i=0;i<6;i++) assert(!mkdir(roots[i],i==0||i==5?0700:0755));
    char wake[4096],locks[4096],binding[4200],lock[4200];
    snprintf(wake,sizeof(wake),"%s/wake",BKDIR);snprintf(locks,sizeof(locks),"%s/locks",BKDIR);
    assert(!mkdir(wake,0700));assert(!mkdir(locks,0700));
    snprintf(binding,sizeof(binding),"%s/official_bind",wake);
    snprintf(lock,sizeof(lock),"%s/lx06-ww-mutate.lock",locks);assert(!u_write(lock,"",0600));
    int baseline=u_fdcount(),cases=0;
    for(int cycle=0;cycle<20;cycle++) for(int mode=0;mode<4;mode++) {
        assert(!u_seed());assert(!u_write(binding,"uninstall.sh\n",0600));
        int sockets[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,sockets));
        uninst_config(0,0,1,0,0,0);rr_config(1,0,0);ro_fault(0);ru_unlink_fault(0);
        ub_config(wake,mode);assert(!uninst_begin(sockets[0]));int removed=77,sync=77;
        assert(!ub_run("uninstall.sh",u_review,&removed,&sync,locks));
        assert(removed==1&&!sync&&ub_last.snapshots==6&&ub_last.required&&ub_last.attempted);
        assert(ub_last.renamed==(mode==0||mode==2));assert(u_status==(mode?503:200));
        assert(!rec_uninstall_active&&!rec_uninstall_options&&!rec_uninstall_binding_active);
        assert(!ro_memory(1)&&!ro_memory(2)&&!u_lock_errors&&!rec_test_calls());
        close(sockets[0]);close(sockets[1]);assert(u_fdcount()==baseline);cases++;
    }
    printf("20 joint uninstall cycles; %d commit/failure cases; FD stable; no matcher\n",cases);
    return 0;
}
#endif
