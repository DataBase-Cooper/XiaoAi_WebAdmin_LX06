/* HOST ONLY. Reuse U40's actual saved files/TLS/session/log/owner/K6 harness.
 * These functions adapt calls to the modified ORIGINAL preparation/consumer;
 * no parser, dispatcher, receipt or production authority is implemented here. */
#include "t276_unified_flow_fixture.c"

int u41_prepare(unified *m,const char *name,const void *raw,size_t length){
    char *http=malloc(length+1);assert(http);memcpy(http,raw,length);http[length]=0;
    int rc=eo_inputs_prepare(&m->saved,name,http,length);
    memset(http,'X',length+1);free(http); /* HTTP storage cannot outlive call. */
    return rc;
}
int u41_start(unified *m,const char *name,int scheduled){
    if(m->run.held||m->adapter.bound)return -1;
    if(br_object_flow_copy_prepared(&m->object,m->source,&m->source->origin,name)!=1)return -1;
    if(br_session_begin(&m->session,&m->discovery,m->session_run,now(),(br_session_io){m,receipt,reaped,close_session})!=1)return -1;
    if(br_profile_session(m->profile,m->session_run,m->epoch,&m->session)!=1)return -1;
    m->binding=(br_flow_session_log_binding){.run=m->flow_run,.session_run=m->session_run,.epoch=m->epoch,.generation=m->generation,
        .count=(unsigned)m->object.definition.count,.source=scheduled?BR_LOG_SCHEDULED:BR_LOG_LOCAL};
    strcpy(m->binding.script,"target.sh");strcpy(m->binding.flow_sha256,m->source->origin.flow);
    strcpy(m->binding.revision,m->source->origin.settings);char input[193];memcpy(input,m->source->origin.flow,64);
    size_t namesize=strlen(name);assert(namesize<=128);memcpy(input+64,name,namesize);digest(input,64+namesize,m->binding.definition_sha256);
    strcpy(m->binding.inputs_sha256,m->object.inputs_sha256);
    if(br_flow_session_log_open(&m->log,&m->log_disk,&m->binding,m->log_wire,sizeof m->log_wire,log_current,m)!=0)return -1;
    int rc=br_object_flow_start_prepared(&m->run,&m->object,m->source,&m->source->origin,name,
        &m->adapter,&m->log,&m->owner,now(),eo_saved_current,&m->saved,previous,m);
    if(rc==1)assert(br_profile_events(m->profile,m->session_run,m->epoch,profile_event,m)==1);
    return rc;
}
int u41_new_intent(unified *m,const char *name){
    if(!m->old_completed||m->run.held)return -1;
    if(br_object_flow_copy_prepared(&m->object,m->source,&m->source->origin,name)!=1)return -1;
    if(br_session_begin(&m->session,&m->discovery,m->session_run,now(),(br_session_io){m,receipt,reaped,close_session})!=1)return -1;
    if(br_profile_session(m->profile,m->session_run,m->epoch,&m->session)!=1)return -1;
    m->binding=m->old_binding;m->binding.run=m->flow_run;m->binding.session_run=m->session_run;
    m->binding.epoch=m->epoch;m->binding.generation=m->generation;
    strcpy(m->binding.inputs_sha256,m->object.inputs_sha256);
    int rc=br_object_flow_new_intent_prepared(&m->run,&m->object,m->source,&m->source->origin,name,
        &m->adapter,&m->recovered,&m->recovered_owner,&m->binding,now(),eo_saved_current,&m->saved,
        previous,m,full_closed,m);
    if(rc==1)assert(br_profile_events(m->profile,m->session_run,m->epoch,profile_event,m)==1);
    return rc;
}
int u41_describe(unified *m,char *out,size_t cap){return eo_inputs_describe(&m->saved,out,cap);}
int u41_count(unified *m){return (int)m->object.input_count;}
int u41_prepared(unified *m){return m->source->prepared!=NULL;}
int u41_discard(unified *m){return eo_inputs_discard(m->source);}
int u41_copy(unified *m,const char *name){return br_object_flow_copy_prepared(&m->object,m->source,&m->source->origin,name);}
const char *u41_literal(unified *m,unsigned i){return i<m->object.input_count?m->object.inputs[i].value.literal:NULL;}
const char *u41_input_hash(unified *m){return m->binding.inputs_sha256;}
void u41_free(unified *m){
    if(!m)return;
    /* Process teardown only. Never a runtime release or retirement operation. */
    m->source->in_flight=0;assert(eo_inputs_discard(m->source)==0);u40_free(m);
}
#ifdef U41_NATIVE_MAIN
int main(int argc,char **argv){
    assert(argc==9);unified *m=u40_new(argv[1],argv[2],argv[3],argv[4]);assert(m);
    unsigned char pin[32];for(unsigned i=0;i<32;i++){unsigned x;assert(sscanf(argv[8]+2*i,"%2x",&x)==1);pin[i]=(unsigned char)x;}
    static const char open[]={"{\"action\":\"caps.request\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"script_id\":\"target.sh\",\"wake_source\":\"local\"}"};
    static const char inputs[]={"{\"FIRST\":\"native first\",\"SECOND\":\"native second\",\"N\":2,\"FLAG\":true}"};
    const char *invalid[]={"{}","null","[]","{\"FIRST\":[]}","{\"FIRST\":null}","{\"FIRST\":1,\"FIRST\":2}"};
    for(unsigned i=0;i<sizeof invalid/sizeof *invalid;i++){
        assert(u41_prepare(m,"sample",invalid[i],strlen(invalid[i]))<0&&!u41_prepared(m)&&m->sends==0);
    }
    assert(u41_prepare(m,"sample",inputs,strlen(inputs))==1);
    assert(u40_start(m,"sample",0)<0); /* old API still refuses */
    assert(u41_copy(m,"sample")==1&&u41_count(m)==4);
    assert(u41_discard(m)==0&&!strcmp(u41_literal(m,0),"\"native first\""));
    assert(u41_prepare(m,"sample",inputs,strlen(inputs))==1);
    assert(u40_dial(m,(unsigned)strtoul(argv[5],NULL,10),argv[6],argv[7],pin,open,strlen(open))==1);
    uint64_t limit=now()+3000;
    while(m->discovery.phase!=BR_DISC_READY&&now()<limit){assert(u40_pump(m)>=0);usleep(1000);}
    assert(m->discovery.phase==BR_DISC_READY&&u41_start(m,"sample",0)==1);
    assert(u41_prepare(m,"sample","{}",2)<0&&u41_discard(m)<0);
    for(unsigned i=1;i<=2;i++){
        assert(u40_dispatch(m,i,0)==BR_FLOW_WAIT);limit=now()+3000;
        while(m->flow.status==BR_FLOW_WAIT&&now()<limit){
            assert(u40_pump(m)>=0);
            if(m->session.operation.last_event==BR_OP_ACK)assert(m->flow.status==BR_FLOW_WAIT);
            usleep(1000);
        }
        assert(m->flow.status==BR_FLOW_DRAINING);assert(u40_poll(m,0)==(i==2?BR_FLOW_DONE:BR_FLOW_NEXT));
    }
    assert(u40_result(m)==1&&m->inbox.count==1&&u40_close(m)==1&&u40_retire(m)==1&&!u41_prepared(m));
    assert(u40_reopen(m)==BR_FLOW_SESSION_LOG_RETIRED&&m->sends==2&&u41_copy(m,"sample")<0);
    assert(u40_source_close(m)==0&&u40_edit(m)==0);u41_free(m);
    printf("U41 original inputs/TLS/FLOW/owner/K6/reopen pass; object=%zu host=%zu owner_view=%zu\n",
        sizeof(br_object_flow),sizeof(unified),eo_view_bytes());return 0;
}
#endif
