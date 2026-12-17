/* Included in private wrapper: real original functions, synthetic owner. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "web writer tests are fixture-only"
#endif
static int fault_at,sync_count,active_syncs,lock_errors;
void web_test_fault(int at) { fault_at=at; sync_count=active_syncs=lock_errors=0; }
int web_test_syncs(void) { return sync_count; }
int web_test_active_syncs(void) { return active_syncs; }
int web_test_lock_errors(void) { return lock_errors; }
static void web_test_locked(void) {
    int dir=cfg_store_open(0);
    int fd=dir<0?-1:openat(dir,".lock",O_WRONLY|O_CLOEXEC);
    if(fd<0||flock(fd,LOCK_EX|LOCK_NB)==0||errno!=EWOULDBLOCK) lock_errors++;
    if(fd>=0) close(fd);
    if(dir>=0) close(dir);
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    sync_count++;
    if(web_active) { active_syncs++; web_test_locked(); }
    /* Real syscall first: error means durability unconfirmed, never rollback. */
    int rc=__real_fsync(fd);
    if(sync_count==fault_at) { errno=EIO; return -1; }
    return rc;
}
static int web_test_review(void *scope,int op,const char *name,
                            const unsigned char *data,size_t length,void *ctx) {
    (void)op; (void)name; (void)data; (void)length; (void)ctx;
    web_test_locked();
    return ctl_writer_current(scope);
}
#ifndef WEB_WRITER_NO_MAIN
int main(int argc,char **argv) {
    if(argc==4) {
        int value=777;
        int rc=web_writer_run(atoi(argv[1]),argv[2],(unsigned char *)argv[3],strlen(argv[3]),
                              web_test_review,NULL,NULL,NULL,&value);
        printf("%d %d %d\n",rc,value,lock_errors);
        return 0;
    }
    for(int i=0;i<20;i++) {
        const unsigned char content[]="#!/bin/sh\r\n# fixture only\r\nexit 2\r\n";
        int value=777;
        web_test_fault(0);
        if(web_writer_run(1,"cycle.sh",content,sizeof(content)-1,web_test_review,NULL,NULL,NULL,&value)||
           value||lock_errors||active_syncs<7) return 10;
        if(web_writer_run(2,"cycle.sh",NULL,0,web_test_review,NULL,NULL,NULL,&value)||
           value||lock_errors) return 11;
    }
    puts("20 real managed upload/remove cycles; original lock held at review and fsync");
    return 0;
}
#endif
