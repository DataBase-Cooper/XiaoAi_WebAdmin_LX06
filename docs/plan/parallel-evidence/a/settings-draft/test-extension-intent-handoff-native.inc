/* The original request/native resource harness supplies the complete chain.
 * This wrapper enables the real intent writer only on actual phase entry. */
#ifdef RKH_NATIVE
extern void rkc_fixture_discard(void),rkd_fixture_discard(void);
extern int rkc_config(int);
static int rkh_native_entered,rkh_native_commits;
#include "handoff-native-observers.generated.h"
static int rkh_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    rxx_control("reset:normal");rkc_fixture_discard();rkd_fixture_discard();
    assert(!rkc_config(1)&&!rkh_arm()); /* before the original budget/source begins */
    rkh_native_entered=0;
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxx_handoff,observed,&receipt,dynamic);
    if(receipt.entered==1) {
        assert(!rc&&!receipt.consumer_result&&!receipt.current_failed&&rkh_test_loaded()==-1);
        memcpy(action,observed,33);rkh_native_entered=1;rkh_native_commits++;
        assert(rkd_value(0)==2&&rkd_value(1)==1&&!rkh_active);
    } else assert(receipt.entered==77&&rc<0);
    /* Test-only destruction of the inert peer/table. No production retirement
     * or removal of the persistent record. The outer fixture seeds each case. */
    rxx_control("reset:normal");rkc_fixture_discard();rkd_fixture_discard();return rc;
}
#include "handoff-native-main.generated.h"
#endif
