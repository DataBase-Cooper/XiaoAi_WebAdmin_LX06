/* Keep inherited faults; mutate ONLY a nominated resource after real rename. */
#define __wrap_renameat rxst_prior_renameat
#include "test-recognition-unbind-io.c"
#undef __wrap_renameat
static int rxst_rename_mode;
void rxst_rename_fault(int mode) {rxst_rename_mode=mode;}
int __wrap_renameat(int from,const char *name,int to,const char *dest) {
    int rc=rxst_prior_renameat(from,name,to,dest);
    if(!rc&&((rxst_rename_mode==1&&!strcmp(dest,"state.json"))||
             (rxst_rename_mode==2&&!strcmp(dest,"input.new")))) {
        rxst_rename_mode=0;
        int fd=openat(to,dest,O_WRONLY|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
        struct stat st;assert(!fstat(fd,&st)&&st.st_size>0);
        assert(!ftruncate(fd,st.st_size-1));assert(!close(fd));
    }
    return rc;
}
