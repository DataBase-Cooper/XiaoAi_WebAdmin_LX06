/* Exact saved generator artifact -> original retained FLOW row preparation ->
 * original B typed references/current caps/OPEN encoder. Synthetic ASR/model.
 * No row JSON is constructed here; original rm_flow_prepare/EO owns it. */
static int grf_mode,grf_deliveries,grf_starts;
static const char *grf_caps;
static int grf_invoke(void *ctx,const struct rm_connection *connection,const char *request,const char *prompt,
        unsigned timeout,uint64_t deadline,char out[RM_BYTES+1],size_t *length) {
    (void)ctx;(void)connection;assert(!es_active&&timeout&&deadline>100&&prompt&&*prompt);ge_calls++;
    xz_json_doc doc;char id[96];assert(rm_json(&doc,request)&&ext_text(&doc,0,"request_id",id,sizeof(id),1));
    assert(!strstr(request,"mapping"));
    const char *fields=grf_mode==1?"{\"flow_names\":[\"未知成员\"]}":
        grf_mode==2?"{\"flow_names\":[{\"name\":\"保存成员乙\",\"detail\":\"model-fake\"}]}":
        grf_mode==3?"{\"flow_names\":[\"保存成员乙\",\"保存成员乙\"]}":
        "{\"flow_names\":[\"保存成员乙\",\"保存成员甲\"],\"detail\":\"model-fake\"}";
    int n=snprintf(out,RM_BYTES+1,"{\"version\":1,\"request_id\":\"%s\",\"scores\":[{\"intent\":\"demo.perform\",\"score\":0.99}],\"intent\":\"demo.perform\",\"confidence\":0.99,\"fields\":%s}",id,fields);
    assert(n>0&&n<=RM_BYTES);*length=(size_t)n;return 0;
}
static int grf_start(void *ctx,uint64_t ticket,uint64_t epoch,int local,const void *raw,size_t n,uint64_t now,uint64_t remaining) {
    (void)ctx;assert(ticket==1&&epoch==7&&!local&&remaining);
    char request[8193];assert(n<sizeof(request));memcpy(request,raw,n);request[n]=0;
    assert(strstr(request,"\"action\":\"demo.perform\"")&&strstr(request,"\"script_id\":\"demo.sh\""));
    assert(!strstr(request,"model-fake")&&!strstr(request,"alias")&&!strstr(request,"private_value"));
    int rc=br_operation_prepare(&ge_operation,epoch,now,raw,n,ge_wire,sizeof(ge_wire),&ge_wire_length);
    if(rc==BR_OP_PREPARED)grf_starts++;
    return rc==BR_OP_PREPARED?1:-1;
}
static int grf_sink(void *ctx,struct rec_flow_delivery *delivery) {
    (void)ctx;assert(delivery->ready&&delivery->consumed&&!delivery->canceled&&!es_active);
    br_object_flow *object=&delivery->object;
    assert(object->inputs_verified&&object->input_count==1&&!strcmp(object->inputs[0].key,"MEMBERS"));
    assert(!strcmp(object->inputs[0].value.literal,"[{\"name\":\"保存成员乙\",\"detail\":\"保存资料乙\"},{\"name\":\"保存成员甲\",\"detail\":\"保存资料甲\"}]"));
    assert(object->inputs[0].value.literal>=object->arena&&object->inputs[0].value.literal<object->arena+sizeof(object->arena));
    assert(rec_entry_take_flow(ge_entry,3,4)<0);
    br_flow *flow=calloc(1,sizeof(*flow));assert(flow);
    assert(br_flow_init(flow,(br_flow_io){NULL,grf_start,ge_stop,ge_reaped})==1);
    assert(br_flow_begin(flow,1,100,&object->definition,object->inputs,object->input_count,
        delivery->script,delivery->source,delivery->text,&ge_scratch)==1);
    assert(flow->definition==&object->definition&&flow->inputs==object->inputs);
    int status=br_flow_dispatch(flow,1,1,7,"01939000-0000-7000-8000-000000000001",100,&ge_discovery.caps,&ge_scratch);
    int success=status==BR_FLOW_WAIT;
    if(success){grf_deliveries++;(void)br_flow_poll(flow,1,101,1,&ge_scratch);
        assert(br_flow_poll(flow,1,102,0,&ge_scratch)==BR_FLOW_CANCELLED);}
    else assert(status==BR_FLOW_FAILED&&!grf_starts);
    assert(br_flow_clear(flow)==1);free(flow);return success?0:-1;
}
static int grf_capture(void *scope,void *ctx) {
    (void)ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    if(grf_mode==10) {
        struct rec_entry *explicit_app=rec_entry_open(scope,ge_saved.directory[0],APPPERSIST,"demo","demo.sh","local","wake",3,4,es_review,NULL,
            es_current,NULL,rm_effective_prompt,rm_ready,ge_chain,"fixture_rec",&asr,0);
        assert(!explicit_app); /* Existing explicit-App matcher has no list opt-in. */
    }
    ge_entry=rec_entry_open_script(scope,ge_saved.directory[0],APPPERSIST,"demo.sh","local","wake",3,4,es_review,NULL,
        es_current,NULL,rm_effective_prompt,rm_ready,ge_chain,"fixture_rec",&asr,0);
    return !ge_entry?-1:rec_entry_bind_flow(ge_entry,ge_flow_current,grf_sink,NULL);
}
static int grf_plan(void *ctx,const struct ext_settings_view *source,const struct pp_plan *plan) {
    (void)ctx;(void)plan;return !source||!ext_settings_current((struct ext_settings_view *)source)?-1:0;
}
#ifdef GRF_RUNNER
int main(int argc,char **argv) {
    assert(argc==3);grf_mode=atoi(argv[1]);grf_caps=argv[2];ge_flow=1;uh_first_init();
    assert(br_discovery_begin(&ge_discovery,7,100)==1&&br_discovery_authenticated(&ge_discovery,7,100)==1);
    assert(br_caps_accept(&ge_discovery.caps,7,32,grf_caps,strlen(grf_caps))==BR_CAPS_OK);
    ge_discovery.phase=BR_DISC_READY;br_operation_init(&ge_operation,&ge_discovery);
    ge_load_flow();ge_chain=calloc(1,sizeof(*ge_chain));assert(ge_chain);
    struct rm_io io={ac_now,ac_io_current,ge_available,grf_invoke,ac_cancel_io,NULL,NULL,NULL};
    struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_LOCAL,
        .validate=grf_plan,.flow_source=&ge_saved};
    assert(!rm_effective_load(ge_chain,&spec,1,&io,4,9));ge_chain->text_id=1;
    int result=-1;assert(!rec_flow_source_run(&ge_saved,grf_capture,NULL,NULL,NULL,&result)&&!result);
    es_text=grf_mode==1?"选择未知成员":"选择保存成员乙和保存成员甲";struct lx06_listen_outcome outcome;
    assert(rec_entry_poll(ge_entry,10,&outcome)==1&&!es_active&&ge_calls==1);
    if(grf_mode<1||grf_mode>3)assert(ge_entry->status==REC_MODEL_FLOW_RESULT);
    if(grf_mode==4)es_write(LX06_SETTINGS_DIR "/demo.sh.json"," ",O_APPEND);
    if(grf_mode==5)es_write(APPPERSIST "/demo.sh","# changed after row selection\n",O_APPEND);
    if(grf_mode==6)es_write(GE_WORK "/flows/saved.json"," ",O_APPEND);
    if(grf_mode==7) {
        char changed[8193];assert(strlen(grf_caps)<sizeof(changed));strcpy(changed,grf_caps);
        char *op=strstr(changed,"perform");assert(op);memcpy(op,"missing",7);
        br_caps_begin(&ge_discovery.caps,7);
        assert(br_caps_accept(&ge_discovery.caps,7,32,changed,strlen(changed))==BR_CAPS_OK);
    }
    assert(rec_entry_take_flow(ge_entry,2,4)<0&&rec_entry_take_flow(ge_entry,3,5)<0&&!grf_starts);
    if(grf_mode==8)rec_entry_cancel(ge_entry,11);
    if(grf_mode==9)rm_cancel(ge_chain);
    if(grf_mode==11)ge_chain->epoch++;
    int rc=rec_entry_take_flow(ge_entry,3,4);
    if(grf_mode&&grf_mode!=10)assert(rc<0&&!grf_deliveries&&!grf_starts&&!ge_wire_length);
    else {
        assert(!rc&&grf_deliveries==1&&grf_starts==1&&ge_wire_length>48&&!memcmp(ge_wire,"DCG1",4));
        assert(br_json_parse(&ge_scratch,ge_wire+48,ge_wire_length-48)==1);
        unsigned params=br_json_field(&ge_scratch,1,"params"),members=br_json_field(&ge_scratch,params,"members");
        assert(br_json_kind(&ge_scratch,members)==BR_J_ARRAY);
        unsigned first=br_json_child(&ge_scratch,members),second=br_json_next(&ge_scratch,first);
        assert(br_json_kind(&ge_scratch,first)==BR_J_OBJECT&&br_json_kind(&ge_scratch,second)==BR_J_OBJECT);
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,first,"name"),"保存成员乙"));
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,first,"detail"),"保存资料乙"));
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,second,"name"),"保存成员甲"));
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,second,"detail"),"保存资料甲"));
        assert(!br_json_field(&ge_scratch,first,"alias")&&!br_json_field(&ge_scratch,first,"id"));
        printf("OPEN %.*s\n",(int)(ge_wire_length-48),ge_wire+48);
        assert(rec_entry_take_flow(ge_entry,3,4)<0&&grf_starts==1);
    }
    rec_entry_close(ge_entry);ge_entry=NULL;rm_cancel(ge_chain);free(ge_chain);
    assert(!eo_saved_close(&ge_saved));eo_free(ge_owner);br_operation_abort(&ge_operation);
    assert(!es_active&&es_opens==es_closes);
    printf("PASS same generated roster artifact -> original typed FLOW inputs -> original B OPEN; starts=%d mode=%d\n",grf_starts,grf_mode);
    return 0;
}
#endif
