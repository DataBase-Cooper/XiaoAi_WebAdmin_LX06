#ifndef LX06_EXTENSION_OBSERVATION_FIXTURE
#error "natural observation client is fixture-only"
#endif
#include "test-extension-retained-client.c"
#ifdef RKN_NATIVE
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
        assert(!rkc_capture(&q,&reply.job[0]));
        struct lk_job_info fixed=rkc.job;struct lk_instance keeper=rkc.keeper;
        int64_t until=rxb.until;unsigned used=rxb.used;
        assert(rko_running_sample(&q,&fixed)==RKO_PRESENT&&rxb.used==used+1);
        assert(rxb.until==until&&!rkc.attempted&&!rxb.stops);
        rxx_control(cycle%2?"mode:missing":"mode:ticks-change");
        int rc=rko_running_sample(&q,&fixed);
        assert((cycle%2?rc==RKO_ABSENT:rc<0)&&rko.calls==2&&rkc.pending);
        used=rxb.used;
        assert(rko_running_sample(&q,&fixed)<0&&rxb.used==used);
        assert(!memcmp(&fixed,&rkc.job,sizeof(fixed))&&lki_equal(&keeper,&rkc.keeper));
        assert(!rkc.attempted&&!rxb.stops&&!rxb_finish()&&rkc.pending&&rxb_begin()<0);
    }
    rxx_control("reset:normal");rkc_fixture_discard();
    puts("natural_core_native=1 cycles=16 absent=8 changed_identity=8 stop_packets=0 persistent=0");
    return 0;
}
#endif
