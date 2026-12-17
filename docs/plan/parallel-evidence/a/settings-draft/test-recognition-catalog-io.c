/* Synthetic fault AFTER the original temp-file fsync, before its final guard. */
#define _GNU_SOURCE
#define __wrap_fsync rc_original_fsync
#include "test-settings-write-outcome.c"
#undef __wrap_fsync
#include <fcntl.h>
#include <string.h>
#include <unistd.h>
static int rc_io_mode;
static char rc_io_path[4096];
void rc_io_fault(const char *path,int mode) {
    assert(path&&strlen(path)<sizeof(rc_io_path));strcpy(rc_io_path,path);rc_io_mode=mode;
}
int __wrap_fsync(int fd) {
    int rc=rc_original_fsync(fd);struct stat st;
    if(!rc&&rc_io_mode&&!fstat(fd,&st)&&S_ISREG(st.st_mode)) {
        int mode=rc_io_mode;rc_io_mode=0;
        int f=open(rc_io_path,O_WRONLY|O_CREAT|O_CLOEXEC|(mode==1?O_APPEND:O_TRUNC),0600);
        assert(f>=0);const char *bytes=mode==1?"# changed body\n":"{}";
        assert(write(f,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(f));
    }
    return rc;
}
