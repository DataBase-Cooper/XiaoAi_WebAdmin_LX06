/* Host helper fault injection only; linked with --wrap=fsync in tests. */
#define _GNU_SOURCE
#include <assert.h>
#include <fcntl.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>
int __real_fsync(int);
int __wrap_fsync(int fd) {
    static int replaced;
    int rc=__real_fsync(fd);struct stat st;
    if(!rc&&!replaced&&getenv("LX06_TEST_REPLACE_LOCK")&&!fstat(fd,&st)&&S_ISREG(st.st_mode)) {
        replaced=1;assert(!unlink(LX06_SETTINGS_DIR "/.lock"));
        int lock=open(LX06_SETTINGS_DIR "/.lock",O_WRONLY|O_CREAT|O_EXCL,0600);assert(lock>=0);close(lock);
    }
    return rc;
}
