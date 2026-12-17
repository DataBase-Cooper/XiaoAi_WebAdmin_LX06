/* Test-only actual syscall refusal, not a product filesystem layer. */
#include <errno.h>
static int rf_unlink_failure;
void rf_io_fault(int mode) {rf_unlink_failure=mode;}
void rf_stale_errno(void) {errno=ENOENT;}
int __real_unlinkat(int,const char *,int);
int __wrap_unlinkat(int dir,const char *name,int flags) {
    if(rf_unlink_failure) {errno=EACCES;return -1;}
    return __real_unlinkat(dir,name,flags);
}
