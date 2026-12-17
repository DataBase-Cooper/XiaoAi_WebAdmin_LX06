/* HOST syscall faults apply only to the original event path/fd. */
static int rm_fault,rm_reads,rm_stats,rm_closes,rm_unlinks;
ssize_t __real_read(int,void *,size_t);
int __real_fstat(int,struct stat *);
int __real_lstat(const char *,struct stat *);
int __real_unlink(const char *);
static int rm_event_fd(int fd) {
    char path[80],name[512];
    snprintf(path,sizeof(path),"/proc/self/fd/%d",fd);
    ssize_t n=readlink(path,name,sizeof(name)-1);
    if(n<0||(size_t)n>=sizeof(name)-1) return 0;
    name[n]=0;return !strcmp(name,LX06_OFFICIAL_BIND_EVENT);
}
ssize_t __wrap_read(int fd,void *out,size_t cap) {
    if(!rm_event_fd(fd)) return rm_prior_read(fd,out,cap);
    rm_reads++;
    if(rm_fault==1||rm_fault==2) {errno=rm_fault==2?EINTR:EIO;return -1;}
    if(rm_fault==4) return 0;
    if(rm_fault==3) return __real_read(fd,out,3);
    ssize_t n=__real_read(fd,out,cap);
    if(rm_fault==10) {
        assert(!rename(LX06_OFFICIAL_BIND_EVENT,LX06_OFFICIAL_BIND_EVENT ".replaced"));
        es_write(LX06_OFFICIAL_BIND_EVENT,"new.sh\n",O_CREAT|O_EXCL);
    }
    if(rm_fault==11) es_write(LX06_OFFICIAL_BIND_EVENT,"changed.sh\n",O_TRUNC);
    return n;
}
int __wrap_fstat(int fd,struct stat *out) {
    if(rm_event_fd(fd)) {
        rm_stats++;
        if((rm_fault==5&&rm_stats==1)||(rm_fault==6&&rm_stats==2)) {errno=EIO;return -1;}
    }
    return __real_fstat(fd,out);
}
int __wrap_close(int fd) {
    int event=rm_event_fd(fd);
    if(event) rm_closes++;
    int rc=rm_prior_close(fd);
    if(event&&rm_fault==7) {errno=EIO;return -1;}
    return rc;
}
int __wrap_lstat(const char *path,struct stat *out) {
    if(!strcmp(path,LX06_OFFICIAL_BIND_EVENT)&&rm_fault==8) {errno=EIO;return -1;}
    return __real_lstat(path,out);
}
int __wrap_unlink(const char *path) {
    if(!strcmp(path,LX06_OFFICIAL_BIND_EVENT)) {
        rm_unlinks++;
        if(rm_fault==9) {errno=EACCES;return -1;}
    }
    return __real_unlink(path);
}
void rm_config(int fault) {rm_fault=fault;rm_reads=rm_stats=rm_closes=rm_unlinks=0;}
int rm_stat(int key) {
    int values[]={rm_reads,rm_stats,rm_closes,rm_unlinks};
    return key>=0&&key<4?values[key]:-1;
}
/* Isolated transport unit probe: grants no script execution/owner permission. */
int rm_probe(char *out,size_t cap) {return rec_mailbox_take_at(LX06_OFFICIAL_BIND_EVENT,out,cap);}
#ifdef REC_CONSUMPTION_RUNNER
static int rm_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=rm_fds(),refused=0,delivered=0;
    const char *script="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n"
        "# 小爱通道唤醒词: 官方{query}\n# LX06-LOCAL-CHANNEL: 本地{query}\nexit 2\n";
    for(int round=0;round<20;round++) for(int fault=1;fault<=9;fault++) {
        rm_config(0);uh_init();rb_reset();wm_config(0,1,0,0);cr_config(0,0,0);rp_config(0);
        es_write(APPPERSIST "/demo.sh",script,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
        assert(rb_run(2,1)==1);struct stat prior,later;
        assert(!stat(LX06_OFFICIAL_BIND_EVENT,&prior));rm_config(fault);
        assert(!rb_run(1,1)&&!rbc&&!rbc_starts&&!es_opens&&!es_sinks&&!es_matches);
        assert(!stat(LX06_OFFICIAL_BIND_EVENT,&later)&&prior.st_ino==later.st_ino);
        assert(rm_closes==1&&rm_fds()==before);refused++;
        rm_config(0);assert(!rb_run(1,1)&&rbc_starts==1&&es_opens==1);
        assert(access(LX06_OFFICIAL_BIND_EVENT,F_OK)<0&&errno==ENOENT);
        struct lx06_listen_outcome out;
        assert(rb_poll("官方 A B，C！",&out)==1&&out.status==LX06_LISTEN_HIT);
        assert(!rb_take(3,4)&&rb_take(3,4)<0&&es_sinks==1);
        rb_release();assert(!rb_run(1,1)&&rbc_starts==1&&es_sinks==1);
        assert(rm_fds()==before);delivered++;
    }
    assert(refused==180&&delivered==180);
    puts("consumption rounds=20 read_claim_refusal=180 retry_delivery=180 no_replay=180 fd_stable=1");return 0;
}
#endif
