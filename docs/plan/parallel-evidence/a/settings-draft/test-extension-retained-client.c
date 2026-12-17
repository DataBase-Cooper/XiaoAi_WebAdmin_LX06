#ifndef LX06_EXTENSION_RETAINED_FIXTURE
#error "retained client is fixture-only"
#endif
#include "retained-budget.generated.c"
/* Test ONLY, after reset of the whole inert table, never product retirement. */
void rkc_fixture_discard(void) {
    assert(!rks.active&&!rks.busy&&!rxb.active&&!rko.busy);
    memset(&rkc,0,sizeof(rkc));memset(&rko,0,sizeof(rko));
}
#ifdef RKC_NATIVE
int main(int argc,char **argv) {
    assert(argc==2&&strlen(argv[1])<LK_NAME_LEN);
    for(int cycle=0;cycle<16;cycle++) {
        rxx_control("reset:normal");rkc_fixture_discard();
        assert(!rxb_config(2000,128)&&!rkc_config(1)&&!rxb_begin());
        struct lk_reply reply;struct lk_request status={0},q={0};
        status.magic=LK_MAGIC;status.action=LK_STATUS;
        assert(!rxb_call(&status,&reply,500));
        q.magic=LK_MAGIC;q.action=LK_START;q.flags=LK_LOG_OFF;q.argc=5;
        strcpy(q.name,argv[1]);
        const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/inert-input.json",
                            "/data/uploads/example.sh","connect"};
        for(int i=0;i<5;i++)strcpy(q.argv[i],args[i]);
        assert(!rkc_starting(&q)&&!rxb_call(&q,&reply,500));
        assert(!rkc_capture(&q,&reply.job[0])&&!rkc_request(&q,&reply.job[0]));
        assert(rko_observe()==RKO_PRESENT&&rko.last==RKO_PRESENT);
        rxx_control(cycle%2?"mode:missing":"mode:ticks-change");
        int rc=rko_observe();
        assert((cycle%2?rc==RKO_ABSENT:rc<0)&&rko.calls==2&&rkc.pending);
        unsigned used=rxb.used;
        assert(rko_observe()<0&&rxb.used==used);
        assert(!rxb_finish()&&rkc.pending&&rxb_begin()<0);
    }
    rxx_control("reset:normal");rkc_fixture_discard();
    puts("retained_native=1 cycles=16 absent=8 changed_identity=8 actual_completion=0 persistent=0");
    return 0;
}
#endif
