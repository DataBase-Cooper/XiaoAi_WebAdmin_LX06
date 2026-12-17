/* Faults apply only to the new association; inherited IO stays unchanged. */
#include "job-handoff-intent-io.generated.h"
extern int rkg_test_active(void);
static int rkg_fault,rkg_syncs;
void rkg_io_fault(int mode) {rkg_fault=mode;rkg_syncs=0;}
int rkg_io_count(void) {return rkg_syncs;}
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if(rkg_test_active()) {
        rkg_syncs++;
        if((rkg_fault==1&&S_ISREG(st.st_mode))||(rkg_fault==2&&S_ISDIR(st.st_mode))) {
            errno=EIO;return -1;
        }
        if(rkg_fault==3&&S_ISDIR(st.st_mode)) {
            int out=openat(fd,"target.sh.json",O_WRONLY|O_TRUNC|O_NOFOLLOW|O_CLOEXEC);assert(out>=0);
            const char *raw="{\"model\":\"foreign\"}";
            assert(write(out,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(out));
        }
        if(rkg_fault==4&&S_ISDIR(st.st_mode)) {
            assert(!renameat(fd,".lock",fd,".rkg-old-lock"));
            int out=openat(fd,".lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
            assert(out>=0&&!close(out));
        }
    }
    return rkg_prior_fsync(fd);
}
