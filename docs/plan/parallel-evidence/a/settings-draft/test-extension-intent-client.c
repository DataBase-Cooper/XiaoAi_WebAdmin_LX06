#ifndef LX06_EXTENSION_INTENT_FIXTURE
#error "extension intent client is fixture-only"
#endif
#include "test-extension-observation-client.c"
/* Private test reset after inert peer destruction/reset. Never a runtime
 * forget, persistent-record deletion or task retirement interface. */
void rkd_fixture_discard(void) {
    assert(!rks.active&&!rkc.pending&&!rkd.busy);
    memset(&rkd,0,sizeof(rkd));
}
#ifdef RKD_NATIVE
static int writer_mode,writer_calls;
static int write_intent(const void *bytes,size_t size,void *ctx) {
    assert(ctx==&writer_mode&&size==sizeof(struct rkd_intent));
    const struct rkd_intent *record=bytes;
    assert(record->version==1&&record->deadline_ms==rxb.until&&lki_equal(&record->keeper,&rks.fixed)&&
           !memcmp(&record->start,&rkc.start,sizeof(rkc.start)));
    writer_calls++;
    assert(rkd_config(0,NULL,NULL)<0&&rkc_config(0)<0&&rxb_begin()<0);
    if(writer_mode==3) ((struct rkd_intent *)bytes)->keeper.start_ticks^=UINT64_C(1)<<40;
    return writer_mode==3?0:writer_mode;
}
int main(int argc,char **argv) {
    assert(argc==2&&strlen(argv[1])<LK_NAME_LEN);
    for(int cycle=0;cycle<16;cycle++) {
        rxx_control("reset:normal");rkc_fixture_discard();rkd_fixture_discard();
        writer_mode=cycle%4;writer_calls=0;
        assert(!rkd_config(1,write_intent,&writer_mode)&&!rkc_config(1)&&
               !rxb_config(2000,128)&&!rxb_begin());
        struct lk_reply reply;struct lk_request status={0},q={0};
        status.magic=LK_MAGIC;status.action=LK_STATUS;
        assert(!rxb_call(&status,&reply,500));
        q.magic=LK_MAGIC;q.action=LK_START;q.flags=LK_LOG_OFF;q.argc=5;
        strcpy(q.name,argv[1]);
        const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/inert-input.json",
                            "/data/uploads/example.sh","connect"};
        for(int i=0;i<5;i++)strcpy(q.argv[i],args[i]);
        int64_t until=rxb.until;unsigned used=rxb.used;
        int rc=rkc_starting(&q);
        assert(writer_calls==1&&rkc.pending&&!rkc.has_job&&rxb.until==until&&rxb.used==used);
        if(!writer_mode) {
            assert(!rc&&rkd.state==RKD_COMMITTED&&!rxb_call(&q,&reply,500));
            assert(!rkc_capture(&q,&reply.job[0])&&rxb.starts==1);
        } else assert(rc<0&&!rxb.starts&&rkd.state==(writer_mode==1?RKD_REJECTED:RKD_UNCERTAIN));
        used=rxb.used;
        assert(rkc_starting(&q)<0&&rkd_config(0,NULL,NULL)<0&&writer_calls==1&&rxb.used==used);
        assert(!rxb_finish()&&rkc.pending&&rxb_begin()<0);
    }
    rxx_control("reset:normal");rkc_fixture_discard();rkd_fixture_discard();
    puts("intent_core_native=1 cycles=16 committed_start=4 rejected=4 uncertain=4 mutated=4 real_persistence=0");
    return 0;
}
#endif
