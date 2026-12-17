/* Synthetic accessors and inert native harness only. */
int rkg_test_arm(void) {return rkg_arm();}
int rkg_test_active(void) {return !!rkg_active;}
int rkg_test_busy(void) {return rkg.busy;}
int rkg_test_reentry(void) {
    struct rkg_work *h=rkg_active;
    if(!h||!rkg.busy) return -1;
    struct rxr_work *w=h->phase;
    enum rxr_phase phase=w->phase;
    /* Use the REAL borrowed view, not a null/alien pointer, while saving. */
    if(rxr_current(&w->view)>=0||rkc_cancel()>=0||rkn_observe(&w->view)>=0||
       w->phase!=phase||!w->checking||!rkg.busy||rkg.calls!=1) return -1;
    return 0;
}
int rkg_test_value(int key) {
    switch(key) {
    case 0:return rkg.state;case 1:return rkg.calls;case 2:return rkg.error;
    case 3:return rkg.busy;case 4:return rkg.enabled;default:assert(0);return -1;
    }
}
void rkg_fixture_discard(void) {
    assert(!rxr_active&&!rkg.busy&&!rkg_active);
    memset(&rkg,0,sizeof(rkg));
}
#ifdef RKG_NATIVE
extern void rkc_fixture_discard(void),rkd_fixture_discard(void);
extern int rkc_config(int);
static int rkg_native_entered,rkg_native_commits;
#include "job-handoff-native-observers.generated.h"
static int rkg_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    rxx_control("reset:normal");rkc_fixture_discard();rkd_fixture_discard();rkg_fixture_discard();
    assert(!rkc_config(1)&&!rkg_arm());
    rkg_native_entered=0;
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rxx_handoff,observed,&receipt,dynamic);
    if(receipt.entered==1) {
        assert(!rc&&!receipt.consumer_result&&!receipt.current_failed&&rkh_test_loaded()==-1);
        memcpy(action,observed,33);rkg_native_entered=1;rkg_native_commits++;
        assert(rkg.state==RKG_COMMITTED&&rkg.calls==1&&!rkg_active);
    } else assert(receipt.entered==77&&rc<0);
    /* Only after destroying the inert fixture peer, never a runtime API. */
    rxx_control("reset:normal");rkc_fixture_discard();rkd_fixture_discard();rkg_fixture_discard();return rc;
}
#include "job-handoff-native-main.generated.h"
#endif
