/* Synthetic paths/callbacks and host assertions only; never a product entry. */
#define __wrap_fsync gsn_previous_fsync
#include "test-generated-settings.c"
#undef __wrap_fsync
#include "generated-settings-named.inc"
#include <assert.h>
#include <dirent.h>
static int gsn_after_file,gsn_after_dir;
static void gsn_held(int dir,const char *name) {
    int fd=openat(dir,name,O_WRONLY|O_CLOEXEC|O_NOFOLLOW);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)<0&&(errno==EWOULDBLOCK||errno==EAGAIN));
    assert(!close(fd));
}
static int gsn_test_owner(int dir,int lock,const char *name,void *ctx) {
    assert(ctx==&gsn_after_file&&!strcmp(name,"demo.sh")&&!cfg_store_lock_valid(dir,lock));
    assert(rhm_active&&rhm_active->view->catalog&&rhm_active->wake);
    gsn_held(dir,".lock");gsn_held(rhm_active->wake->locks,"lx06-ww-mutate.lock");
    return gs_test_owner(NULL);
}
static int gsn_test_resolve(void *ctx,int scope,const char *connection,const char *prompt,
        char out[CFG_BYTES+1]) {
    assert(ctx==&gsn_after_file);return rr_resolve(ctx,scope,connection,prompt,out);
}
static int gsn_test_ready(void *ctx,int scope,const struct rec_channel *channel) {
    assert(ctx==&gsn_after_file);return rr_ready(ctx,scope,channel);
}
int __wrap_fsync(int fd) {
    int rc=gsn_previous_fsync(fd);struct stat st;assert(!fstat(fd,&st));
    int after=S_ISDIR(st.st_mode)?gsn_after_dir:gsn_after_file;
    if(after&&gs_event) assert(!gs_event(after));
    return rc;
}
void gsn_test_after(int file,int dir) {gsn_after_file=file;gsn_after_dir=dir;}
int gsn_test_save(const char *const paths[7],int operation,const char *payload,
        const struct gen_field *fields,size_t nf,const struct gen_candidate *c,size_t nc,
        int missing_owner) {
    struct rhm_dependencies deps={{paths[5],paths[3]},paths[4],paths[0],paths[1],paths[2]};
    struct gs_expected expected={"qishui",fields,nf,c,nc};
    struct gsn_request q={&deps,paths[6],"fixture_rec",payload,operation,&expected,
        gsn_test_resolve,gsn_test_ready,missing_owner?NULL:gsn_test_owner,&gsn_after_file};
    return gsn_save(&q);
}
int gsn_test_idle(void) {
    return !gsn_active&&!rhm_active&&!web_active&&!rhd_active&&!rkm_active&&!rhf_owner;
}
#ifdef GENERATED_NAMED_RUNNER
#include "generated-settings-expected.generated.h"
static int gsn_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==8);int initial=gsn_fds();
    const char *requests[]={"{}",
        "{\"version\":1,\"values\":{\"LX06-QISHUI-CTL-WINDOW-START-MS\":\"6500\"}}",
        "{\"version\":1,\"keys\":[\"LX06-QISHUI-CTL-WINDOW-START-MS\"]}","{}"};
    for(int loop=0;loop<40;loop++) {
        for(int op=GS_POLICY;op<=GS_REUPLOAD;op++) {
            gs_test_config(0,0,NULL);
            assert(!gsn_test_save((const char *const *)(argv+1),op,requests[op],
                gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),gs_candidates,
                sizeof(gs_candidates)/sizeof(*gs_candidates),0));
            assert(gs_parses==1&&gs_owner_calls==4&&gsn_test_idle()&&gsn_fds()==initial);
            gs_test_config(1,0,NULL);
            assert(gsn_test_save((const char *const *)(argv+1),op,requests[op],
                gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),gs_candidates,
                sizeof(gs_candidates)/sizeof(*gs_candidates),0)==-1);
            assert(!gs_parses&&gs_owner_calls==1&&gsn_test_idle()&&gsn_fds()==initial);
        }
    }
    puts("160 named full-generated transactions; 160 owner refusals; FD/borrow/locks stable");
    return 0;
}
#endif
