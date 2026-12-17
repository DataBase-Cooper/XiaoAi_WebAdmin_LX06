/* Real startup match and typed FLOW prepare -> original FLOW dispatch/OPEN. */
#include "t283_startup_association_fixture.c"
#include "t283_startup_list_witness.inc"
static int sf_current(void *ctx,const struct rec_flow_delivery *f) {
    (void)ctx;return f->owner!=3||f->epoch!=4||strcmp(f->script,"demo.sh")||
        strcmp(f->name,"sample")||strcmp(f->intent,"demo.perform");
}
static int sf_start(void *ctx,uint64_t ticket,uint64_t epoch,int local,const void *raw,size_t n,uint64_t now,uint64_t remaining) {
    (void)ctx;assert(ticket==1&&epoch==7&&!local&&remaining&&!es_active);
    int rc=br_operation_prepare(&ge_operation,epoch,now,raw,n,ge_wire,sizeof(ge_wire),&ge_wire_length);
    if(rc==BR_OP_PREPARED)ge_starts++;return rc==BR_OP_PREPARED?1:-1;
}
static int sf_sink(void *ctx,struct rec_flow_delivery *delivery) {
    (void)ctx;assert(delivery->ready&&delivery->consumed&&!delivery->canceled&&!es_active);
    br_object_flow *object=&delivery->object;assert(object->inputs_verified);
    br_flow *flow=calloc(1,sizeof(*flow));assert(flow);
    assert(br_flow_init(flow,(br_flow_io){NULL,sf_start,ge_stop,ge_reaped})==1);
    assert(br_flow_begin(flow,1,100,&object->definition,object->inputs,object->input_count,
        delivery->script,delivery->source,delivery->text,&ge_scratch)==1);
    int status=br_flow_dispatch(flow,1,1,7,"01939000-0000-7000-8000-000000000001",100,&ge_discovery.caps,&ge_scratch);
    int success=status==BR_FLOW_WAIT;
    if(success){ge_deliveries++;(void)br_flow_poll(flow,1,101,1,&ge_scratch);
        assert(br_flow_poll(flow,1,102,0,&ge_scratch)==BR_FLOW_CANCELLED);}
    else assert(status==BR_FLOW_FAILED&&!ge_starts);
    assert(br_flow_clear(flow)==1);free(flow);return success?0:-1;
}
static int sf_capture(void *scope,void *ctx) {
    const char *source=ctx;struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    su_entry=rec_entry_capture_startup_lists(scope,ge_saved.directory[0],APPPERSIST,"demo.sh",source,"wake",3,4,es_review,NULL,
        es_current,NULL,NULL,su_no_model,NULL,"fixture_rec",0);ge_entry=su_entry;
    if(!su_entry||rec_entry_bind_startup_flow(su_entry,&su_spec,sf_current,sf_sink,NULL))return -1;
    return rec_entry_start(su_entry,&asr,0);
}
#ifdef SF_RUNNER
int main(int argc,char **argv) {
    assert(argc==6);uh_first_init();ge_load_flow();
    const char *caps=argv[1],*text=argv[2],*source=argv[3],*fault=argv[4];int expect=atoi(argv[5]);
    assert(br_caps_validate(&ac_snapshot,caps,strlen(caps))==BR_CAPS_OK);
    assert(br_discovery_begin(&ge_discovery,7,100)==1&&br_discovery_authenticated(&ge_discovery,7,100)==1);
    assert(br_caps_accept(&ge_discovery.caps,7,32,caps,strlen(caps))==BR_CAPS_OK);
    ge_discovery.phase=BR_DISC_READY;br_operation_init(&ge_operation,&ge_discovery);
    su_spec=(struct rm_effective_spec){.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",
        .scopes=1U<<(!strcmp(source,"official")?DECL_OFFICIAL:DECL_LOCAL),.flow_source=&ge_saved};
    int opened=-1,polled=-1,taken=-1;struct lx06_listen_outcome out={0};
    int outer=rec_flow_source_run(&ge_saved,sf_capture,(void *)source,NULL,NULL,&opened);if(outer)opened=outer;
    if(!opened) {
        es_text=text;polled=rec_entry_poll(su_entry,10,&out);
        sl_match_witness(su_entry,text,&out);
        if(!strcmp(fault,"spent")) {
            assert(out.prompt[0]&&rec_entry_prompt_done(su_entry,1,11,3,4)==0);
            es_text="fixed";polled=rec_entry_poll(su_entry,12,&out);
            assert(rec_entry_startup_reply_begin(su_entry,su_play,NULL,13)<0);
        }
        if(!strncmp(fault,"reply:",6)||!strcmp(fault,"reply-cancel")||!strncmp(fault,"stale-reply:",12)) {
            assert(su_entry->model.flow&&su_entry->model.flow->waiting);
            assert(rec_entry_take_flow(su_entry,3,4)<0&&!ge_starts&&!ge_deliveries);
            int reply=rec_entry_startup_reply_begin(su_entry,su_play,!strcmp(fault,"reply-cancel")?(void *)1:NULL,11);
            if(!strcmp(fault,"reply-cancel"))assert(reply<0);
            else {
                assert(!reply);
                if(!strncmp(fault,"stale-reply:",12)) {
                    es_write(LX06_SETTINGS_DIR "/demo.sh.json"," ",O_APPEND);es_text=fault+12;
                } else es_text=fault+6;
                int replied=rec_entry_startup_reply_poll(su_entry,21);
                fprintf(stderr,"startup FLOW reply=%d selection_status=%d\n",replied,su_entry->startup_flow->selection_status);
                assert(expect==1?replied==1:replied<0);
                assert(rec_entry_startup_reply_begin(su_entry,su_play,NULL,22)<0);
            }
        }
        if(!strcmp(fault,"cancel"))rec_entry_cancel(su_entry,11);
        if(!strcmp(fault,"record"))es_write(LX06_SETTINGS_DIR "/demo.sh.json"," ",O_APPEND);
        if(!strcmp(fault,"source"))es_write(APPPERSIST "/demo.sh","\n",O_APPEND);
        if(!strcmp(fault,"flow"))es_write(GE_WORK "/flows/saved.json"," ",O_APPEND);
        if(!strcmp(fault,"caps"))br_caps_begin(&ge_discovery.caps,8);
        taken=rec_entry_take_flow(su_entry,!strcmp(fault,"owner")?8:3,!strcmp(fault,"epoch")?9:4);
    }
    fprintf(stderr,"startup FLOW opened=%d poll=%d status=%d branch=%d take=%d models=%d OPEN=%d ready=%d waiting=%d\n",
        opened,polled,su_entry?su_entry->status:-1,out.branch,taken,su_model_checks,ge_deliveries,
        su_entry&&su_entry->model.flow?su_entry->model.flow->ready:-1,su_entry&&su_entry->model.flow?su_entry->model.flow->waiting:-1);
    if(expect==1) {
        assert(!opened&&polled==1&&out.status==LX06_LISTEN_HIT&&!taken&&ge_deliveries==1&&ge_starts==1&&ge_wire_length>48);
        assert(rec_entry_take_flow(su_entry,3,4)<0&&ge_deliveries==1);
        printf("OPEN_JSON=%.*s\n",(int)(ge_wire_length-48),ge_wire+48);
    } else assert((opened||taken<0)&&!ge_deliveries&&!ge_starts&&!ge_wire_length);
    assert(!su_model_checks&&!ge_calls);if(su_entry)rec_entry_close(su_entry);
    assert(!eo_saved_close(&ge_saved));eo_free(ge_owner);br_operation_abort(&ge_operation);
    assert(!es_active&&es_opens==es_closes);puts("PASS original deterministic startup FLOW");return 0;
}
#endif
