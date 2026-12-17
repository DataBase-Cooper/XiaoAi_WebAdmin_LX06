/* Linux TMP fixtures only. Inject syscall results at the actual signal fd;
 * every other write/close delegates to the original test machinery. */
static int rp_fault,rp_writes,rp_closes,rp_order_errors;
ssize_t __real_write(int,const void *,size_t);
static int rp_signal_fd(int fd) {
    char path[80],name[512];
    snprintf(path,sizeof(path),"/proc/self/fd/%d",fd);
    ssize_t n=readlink(path,name,sizeof(name)-1);
    if(n<0||(size_t)n>=sizeof(name)-1) return 0;
    name[n]=0;
    return !strcmp(name,LX06_OFFICIAL_BIND_EVENT ".tmp");
}
static void rp_order(void) {
    if(cr_records||cr_preempts||!stream_allowed||es_opens||es_sinks||es_matches)
        rp_order_errors++;
}
ssize_t __wrap_write(int fd,const void *bytes,size_t size) {
    if(!rp_signal_fd(fd)) return __real_write(fd,bytes,size);
    rp_writes++;rp_order();
    if(rp_fault==1||rp_fault==3) {errno=rp_fault==3?EINTR:EIO;return -1;}
    if(rp_fault==2) return __real_write(fd,bytes,size?size-1:0);
    return __real_write(fd,bytes,size);
}
int __wrap_close(int fd) {
    int signal=rp_signal_fd(fd);
    if(signal) {rp_closes++;rp_order();}
    int rc=rp_prior_close(fd);
    /* Actual close first; the caller must never retry an ambiguous close. */
    if(signal&&rp_fault==4) {errno=EIO;return -1;}
    return rc;
}
void rp_config(int fault) {rp_fault=fault;rp_writes=rp_closes=rp_order_errors=0;}
int rp_stat(int key) {
    int values[]={rp_writes,rp_closes,rp_order_errors};
    return key>=0&&key<3?values[key]:-1;
}
#ifdef REC_PUBLICATION_RUNNER
static int rp_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=rp_fds(),failures=0,successes=0;
    const char *script="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n"
        "# 小爱通道唤醒词: 官方{query}\n# LX06-LOCAL-CHANNEL: 本地{query}\nexit 2\n";
    for(int round=0;round<20;round++) {
        for(int fault=0;fault<=5;fault++) {
            uh_init();rb_reset();wm_config(0,1,fault==5,0);cr_config(1,1,0);rp_config(fault);
            es_write(APPPERSIST "/demo.sh",script,O_TRUNC);
            es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
            unlink(LX06_OFFICIAL_BIND_EVENT);unlink(LX06_OFFICIAL_BIND_EVENT ".tmp");
            assert(rb_run(2,1)==(fault?0:1));
            assert(!rp_order_errors&&rp_writes==1&&rp_closes==1);
            assert(!es_opens&&!es_sinks&&!es_matches&&!rbc);
            assert(access(LX06_OFFICIAL_BIND_EVENT ".tmp",F_OK)<0&&errno==ENOENT);
            if(fault) {
                assert(!cr_records&&!cr_preempts&&stream_allowed);
                assert(access(LX06_OFFICIAL_BIND_EVENT,F_OK)<0&&errno==ENOENT);
                failures++;
            } else {
                assert(cr_records==1&&cr_preempts==1&&!stream_allowed);
                /* Clear effect counters before poll; injected order checks
                 * apply only to signal publication. */
                cr_config(0,0,0);
                assert(rb_run(1,1)==0&&es_opens==1);
                struct lx06_listen_outcome out;
                assert(rb_poll("官方 A B，C！",&out)==1&&out.status==LX06_LISTEN_HIT);
                assert(rb_take(3,4)==0&&rb_take(3,4)<0&&es_sinks==1);
                rb_release();successes++;
            }
            assert(rp_fds()==before);
        }
    }
    puts("publication rounds=20 success=20 syscall_refusal=100 signal_before_effects=1 fd_stable=1");
    assert(successes==20&&failures==100);return 0;
}
#endif
