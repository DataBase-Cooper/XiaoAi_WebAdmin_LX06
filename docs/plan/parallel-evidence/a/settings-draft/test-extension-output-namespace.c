/* Host diagnostics and synthetic writer; not a runtime output receipt. */
#include <sys/wait.h>
#include "namespace-original-writer.generated.h"
int rkx_test_grant(const struct rec_extension_running *v) {return rec_extension_output_namespace(v);}
int rkx_test_value(int key) {
    struct rkp_owner *p=rkp_pending;if(!p) return -1;
    switch(key) {
    case 0:return p->output_attempted;case 1:return p->output_busy;
    case 2:return p->output_granted;case 3:return p->output_failed;
    case 4:return (int)p->output_length;
    default:assert(0);return -1;
    }
}
int rkx_test_write(int running,int exitcode,const char *event) {
    assert(rkp_pending);return ext_save_state(rkp_pending->dir,running,exitcode,event);
}
#ifdef RKX_NATIVE
void rkx_native_write(void) {
    struct rkp_owner *p=rkp_pending;assert(p&&p->output_granted);
    pid_t child=fork();assert(child>=0);
    if(!child) {
        if(setgid(p->job.uid)||setuid(p->job.uid)) _exit(90);
        int rc=ext_save_state(p->dir,0,0,"{\"message\":\"synthetic output\"}");
        _exit(rc?91:0);
    }
    int status;assert(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
}
void rkx_native_verify(void) {
    struct rkp_owner *p=rkp_pending;struct stat old,named;
    /* The inherited native runner also exercises pre-START rejections with
     * no responsibility at all. The same parent verifier skips those. */
    if(!p) return;
    assert(p->output_attempted&&p->output_granted&&!p->output_busy&&!p->output_failed);
    assert(!fstat(p->state,&old)&&old.st_nlink==0&&!rkp_audit());
    assert(!fstatat(p->dir,"state.json",&named,AT_SYMLINK_NOFOLLOW));
    assert(!rkp_same_inode(&old,&named)&&named.st_uid==p->job.uid&&named.st_gid==p->job.uid);
    puts("output_namespace_cycles=1 original_unlinked_inode_retained=1 output_not_adopted=1 inert_job=1");
}
#endif
