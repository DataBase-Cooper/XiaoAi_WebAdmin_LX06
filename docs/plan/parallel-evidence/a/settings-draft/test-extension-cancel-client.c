#ifndef LX06_EXTENSION_CANCEL_FIXTURE
#error "extension cancel client is fixture-only"
#endif
#include "cancel-budget.generated.c"
/* Test driver ONLY: after its inert peer is destroyed. No runtime retirement
 * API is provided: a real task cannot be forgotten using this fixture seam. */
void rkc_fixture_discard(void) {
    assert(!rks.active&&!rks.busy&&!rxb.active);
    memset(&rkc,0,sizeof(rkc));
}
#ifdef RKC_NATIVE
int main(int argc,char **argv) {
    assert(argc==2&&strlen(argv[1])<LK_NAME_LEN);
    for(int cycle=0;cycle<16;cycle++) {
        rxx_control("reset:normal");rkc_fixture_discard();
        assert(!rxb_config(2000,128)&&!rkc_config(1)&&!rxb_begin());
        struct lk_reply reply;struct lk_request status={0},q={0};
        status.magic=LK_MAGIC;status.action=LK_STATUS;
        assert(!rxb_call(&status,&reply,500)&&rks.has_source);
        q.magic=LK_MAGIC;q.action=LK_START;q.flags=LK_LOG_OFF;q.argc=5;
        strcpy(q.name,argv[1]);
        const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/inert-input.json",
                            "/data/uploads/example.sh","connect"};
        for(int i=0;i<5;i++)strcpy(q.argv[i],args[i]);
        assert(!rkc_starting(&q)&&!rxb_call(&q,&reply,500));
        assert(reply.jobs==1&&reply.pid==reply.job[0].pid&&
               reply.start_ticks==reply.job[0].start_ticks);
        assert(!rkc_capture(&q,&reply.job[0]));
        if(cycle%2) rxx_control("mode:stop-lost");
        int rc=rkc_request(&q,&reply.job[0]);
        assert((cycle%2?rc<0:rc==0)&&rkc.attempted&&rkc.pending&&
               rkc.outcome==(cycle%2?2:1)&&rxb.stops==1);
        unsigned used=rxb.used;
        assert(rkc_request(&q,&reply.job[0])<0&&rxb.used==used);
        int finished=rxb_finish();assert(cycle%2?finished<0:finished==0);
        assert(rkc.pending&&rkc.has_job&&rxb_begin()<0);
    }
    rxx_control("reset:normal");rkc_fixture_discard();
    puts("cancel_native=1 cycles=16 requested=8 lost_reply=8 actual_stop_signals=0 persistent=0");
    return 0;
}
#endif
