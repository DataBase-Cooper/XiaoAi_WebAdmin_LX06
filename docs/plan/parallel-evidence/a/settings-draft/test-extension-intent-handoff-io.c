/* Wrap only the new intent commit; inherited resource IO remains unchanged. */
#include "handoff-state-io.generated.h"
extern int rkh_test_active(void);
static int rkh_fault,rkh_syncs;
void rkh_io_fault(int mode) {rkh_fault=mode;rkh_syncs=0;}
int rkh_io_count(void) {return rkh_syncs;}
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if(rkh_test_active()) {
        rkh_syncs++;
        if((rkh_fault==1&&S_ISREG(st.st_mode))||(rkh_fault==2&&S_ISDIR(st.st_mode))) {
            errno=EIO;return -1;
        }
        if(rkh_fault==3&&S_ISDIR(st.st_mode)) {
            int out=openat(fd,"target.sh.json",O_WRONLY|O_TRUNC|O_NOFOLLOW|O_CLOEXEC);assert(out>=0);
            const char *raw="{\"model\":\"foreign\"}";
            assert(write(out,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(out));
        }
        if(rkh_fault==4&&S_ISDIR(st.st_mode)) {
            assert(!renameat(fd,".lock",fd,".rkh-old-lock"));
            int out=openat(fd,".lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
            assert(out>=0&&!close(out));
        }
    }
    return rkh_prior_fsync(fd);
}
