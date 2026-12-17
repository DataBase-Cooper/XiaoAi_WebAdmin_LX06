/* LX06_TEST_FIXTURE_ONLY. Link-time faults in the EXISTING native transaction. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "settings write outcome fixture-only"
#endif
#include <assert.h>
#include <errno.h>
#include <sys/stat.h>
static int wo_mode,wo_syncs,wo_renames;
void wo_fault(int mode) { wo_mode=mode;wo_syncs=wo_renames=0; }
int wo_count(int index) { return index?wo_renames:wo_syncs; }
int __real_fsync(int);
int __real_renameat(int,const char *,int,const char *);
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));wo_syncs++;
    if((wo_mode==1&&S_ISREG(st.st_mode))||(wo_mode==2&&S_ISDIR(st.st_mode))) {
        errno=EIO;return -1;
    }
    return __real_fsync(fd);
}
int __wrap_renameat(int from,const char *src,int to,const char *dst) {
    wo_renames++;
    if(wo_mode==3) { errno=EIO;return -1; }
    return __real_renameat(from,src,to,dst);
}
