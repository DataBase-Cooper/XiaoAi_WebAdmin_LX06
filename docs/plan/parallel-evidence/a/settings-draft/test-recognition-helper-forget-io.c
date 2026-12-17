/* Test only. Refuse the actual settings unlink, not binding-temp cleanup. */
#include <errno.h>
#include <string.h>
static int rfh_unlink_failure;
void rfh_io_fault(int mode) {rfh_unlink_failure=mode;}
int __real_unlinkat(int,const char *,int);
int __wrap_unlinkat(int dir,const char *name,int flags) {
    if(rfh_unlink_failure&&!strcmp(name,"target.sh.json")) {errno=EACCES;return -1;}
    return __real_unlinkat(dir,name,flags);
}
