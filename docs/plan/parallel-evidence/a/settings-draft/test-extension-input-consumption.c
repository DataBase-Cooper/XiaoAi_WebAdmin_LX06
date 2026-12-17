/* Host diagnostics and a synthetic consumer, never an execution receipt. */
int rky_test_grant(const struct rec_extension_running *v) {return rec_extension_input_consumption(v);}
int rky_test_value(int key) {
    struct rkp_owner *p=rkp_pending;if(!p) return -1;
    switch(key) {
    case 0:return p->consume_attempted;case 1:return p->consume_busy;
    case 2:return p->consume_granted;case 3:return p->consume_failed;
    case 4:return (int)p->consume_length;
    case 5:return (int)sizeof(*p);case 6:return (int)sizeof(p->consume_original);
    default:assert(0);return -1;
    }
}
#ifdef RKY_NATIVE
void rky_native_consume(void) {
    struct rkp_owner *p=rkp_pending;assert(p&&p->consume_granted);
    pid_t child=fork();assert(child>=0);
    if(!child) {
        if(setgid(p->job.uid)||setuid(p->job.uid)) _exit(90);
        int fd=openat(p->dir,"input.json",O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        struct stat st;
        if(fd<0||fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_uid!=getuid()||
           st.st_gid!=getgid()||st.st_nlink!=1||(st.st_mode&07777)!=0600||
           st.st_size!=(off_t)p->consume_length||unlinkat(p->dir,"input.json",0)) _exit(91);
        char bytes[EXT_CAP];
        if(ctl_pread_exact(fd,bytes,p->consume_length,0)||
           memcmp(bytes,p->consume_original,p->consume_length)||close(fd)) _exit(92);
        rec_owner_wipe(bytes,sizeof(bytes));_exit(0);
    }
    int status;assert(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
}
void rky_native_verify(void) {
    struct rkp_owner *p=rkp_pending;struct stat st;if(!p) return;
    assert(p->consume_attempted&&p->consume_granted&&!p->consume_busy&&!p->consume_failed);
    assert(!fstat(p->input,&st)&&st.st_nlink==0&&!rkp_audit());
    assert(fstatat(p->dir,"input.json",&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT);
    puts("input_consumption_cycles=1 original_input_fd_retained=1 execution_receipt=0 inert_job=1");
}
#endif
