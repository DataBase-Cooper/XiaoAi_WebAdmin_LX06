/* Synthetic dispatcher and deterministic cache syscall faults. No route. */
static int rhcf_fault_mode;
void rhcf_fault(int mode) {rhcf_fault_mode=mode;}
static int rhcf_test_unlink(int dir,const char *name,int flags) {
    if((rhcf_fault_mode==1&&!strcmp(name,"dynamic.json"))||
       (rhcf_fault_mode==2&&!strcmp(name,"dynamic.new"))) {errno=EIO;return -1;}
    return unlinkat(dir,name,flags);
}
static int rhcf_test_open(int dir,const char *name,int flags,mode_t mode) {
    if(rhcf_fault_mode==3&&!strcmp(name,"dynamic.reset")) {errno=ENOSPC;return -1;}
    return openat(dir,name,flags,mode);
}
#define unlinkat rhcf_test_unlink
#define openat rhcf_test_open
#define calloc ro_calloc
#define free ro_free
#include "recognition-helper-cache-forget.inc"
#undef free
#undef calloc
#undef openat
#undef unlinkat
int rhcf_fixture(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,int preview,ctl_scoped_audit audit,ctl_owner_gate gate,
        const char *wake,const char *locks,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],struct rec_helper_cache_receipt *receipt) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_helper_cache_forget_loaded(scripts,parent,entry,name,revision,"fixture_rec",preview,
        rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,receipt);
}
