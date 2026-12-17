/* HOST ONLY: fault injection and real process bootstrap/lock consumer. */
#define _GNU_SOURCE
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "T21 bootstrap tests are fixture-only"
#endif
#include "ctl-config.h"
#include <assert.h>
#include <dirent.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <errno.h>

typedef int (*gate_fn)(void *);
typedef int (*mutation_fn)(void *,void *);
int ctl_store_prepare(gate_fn,void *);
int ctl_writer_run(mutation_fn,void *,gate_fn,void *,int *);
int ctl_writer_store(void *);
int ctl_writer_lock(void *);
static int failed_sync,sync_count;
static char sync_types[16];
void bootstrap_test_fault(int call) {
    failed_sync=call; sync_count=0; memset(sync_types,0,sizeof(sync_types));
}
int bootstrap_test_sync_count(void) { return sync_count; }
const char *bootstrap_test_sync_types(void) { return sync_types; }
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    if(sync_count<15) sync_types[sync_count]=S_ISREG(st.st_mode)?'f':'d';
    sync_count++;
    if(sync_count==failed_sync) { errno=EIO; return -1; }
    return __real_fsync(fd);
}

#ifndef CTL_BOOTSTRAP_NO_MAIN
static int edit(const char *current,char *next,void *ctx) {
    (void)current; (void)ctx;
    strcpy(next,"{\"model\":\"prepared\"}"); return 0;
}
static int mutate(void *scope,void *ctx) {
    (void)ctx;
    return cfg_store_transaction_locked(ctl_writer_store(scope),ctl_writer_lock(scope),
                                        "prepared.sh",edit,NULL);
}
static int fd_count(void) {
    DIR *dir=opendir("/proc/self/fd"); assert(dir);
    int n=0; while(readdir(dir)) n++;
    assert(!closedir(dir)); return n;
}
static int gate_count,gate_refuse;
static int gate(void *ctx) { (void)ctx; return ++gate_count==gate_refuse; }
int main(int argc,char **argv) {
    assert(argc==2);
    if(!strcmp(argv[1],"once")) {
        /* Parent supplies one pipe byte to release independent contenders. */
        char byte; assert(read(STDIN_FILENO,&byte,1)==1);
        int rc=ctl_store_prepare(NULL,NULL);
        return rc==0?0:rc==-1?75:76;
    }
    assert(!strcmp(argv[1],"lifecycle"));
    int before=fd_count();
    for(int i=0;i<20;i++) {
        bootstrap_test_fault(0);
        assert(!ctl_store_prepare(NULL,NULL));
        assert(sync_count==3&&!strcmp(sync_types,"fdd"));
        int result=999;
        assert(!ctl_writer_run(mutate,NULL,NULL,NULL,&result)&&!result);
        for(int call=1;call<=3;call++) {
            bootstrap_test_fault(call);
            assert(ctl_store_prepare(NULL,NULL)==1&&sync_count==call);
        }
        bootstrap_test_fault(0);
        for(gate_refuse=1;gate_refuse<=5;gate_refuse++) {
            gate_count=0; assert(ctl_store_prepare(gate,NULL)==-2);
        }
        assert(fd_count()==before);
    }
    return 0;
}
#endif
