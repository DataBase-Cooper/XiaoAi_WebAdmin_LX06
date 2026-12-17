/* Synthetic ASR/model responses, real unchanged generated script, retained
 * source, local WINDOW, typed preparation, caps, FLOW and OPEN wire encoder. */
#include "recognition-channel-source.inc"
#include "recognition-flow-delivery.inc"
#include "parameter-open.inc"
#include <openssl/sha.h>
static struct rec_entry *ge_entry;
static struct rm_chain *ge_chain;
static struct eo_owner *ge_owner;
static struct eo_saved_source ge_saved;
static int ge_flow,ge_fault,ge_calls,ge_deliveries,ge_starts;
static const char *ge_expected;
static br_discovery ge_discovery;
static br_operation ge_operation;
static br_json ge_scratch;
static unsigned char ge_wire[8240];
static size_t ge_wire_length;
static int ge_available(void *ctx,const struct rm_connection *c){(void)ctx;return c->type==RM_LOCAL;}
static int ge_invoke(void *ctx,const struct rm_connection *c,const char *request,const char *prompt,
        unsigned timeout,uint64_t deadline,char out[RM_BYTES+1],size_t *length){
    (void)ctx;(void)c;assert(!es_active&&timeout&&deadline>100&&prompt&&*prompt);ge_calls++;
    xz_json_doc doc;char id[96];assert(rm_json(&doc,request)&&ext_text(&doc,0,"request_id",id,sizeof(id),1));
    assert(!strstr(request,"mapping"));
    int n=snprintf(out,RM_BYTES+1,"{\"version\":1,\"request_id\":\"%s\",\"scores\":[{\"intent\":\"demo.perform\",\"score\":0.99}],\"intent\":\"demo.perform\",\"confidence\":0.99,\"fields\":%s}",id,
        !strcmp(ge_expected,"spoken")?"{\"detail\":\"spoken\"}":"{}");
    assert(n>0&&n<=RM_BYTES);*length=(size_t)n;return 0;
}
static int ge_current(void *ctx,const struct wt1_dispatch *d,int branch){
    (void)ctx;return branch!=0||d->owner!=3||d->epoch!=4||strcmp(d->script,"demo.sh")||
        rec_entry_current(ge_entry,"demo.sh",3,4);
}
static int ge_validate(void *ctx,const struct pp_plan *p,const struct pp_values *v,int complete){
    (void)ctx;return ac_validate_plan(p,v,complete);
}
static int ge_flow_current(void *ctx,const struct rec_flow_delivery *d){
    (void)ctx;return d->owner!=3||d->epoch!=4||strcmp(d->script,"demo.sh")||
        strcmp(d->name,"sample")||strcmp(d->intent,"demo.perform");
}
static int ge_sink(void *ctx,const struct wt1_dispatch *d,const struct pp_values *v){
    (void)ctx;assert(!es_active&&d->consumed&&!strcmp(d->source,"local"));
    assert(v->count==1&&!strcmp(v->params[0].key,"detail")&&!strcmp(v->params[0].value,ge_expected));
    int rc=pp_scalar_open_prepare(&ge_operation,7,100,d,v,ge_fault==5?"invalid-command-identity-0000000000000":"01939000-0000-7000-8000-000000000001",0,
        &ge_scratch,ge_wire,ge_fault==6?48:sizeof(ge_wire),&ge_wire_length);
    if(!rc){ge_deliveries++;ge_starts++;}return rc;
}
static int ge_start(void *ctx,uint64_t ticket,uint64_t epoch,int local,const void *raw,size_t n,uint64_t now,uint64_t remaining){
    (void)ctx;assert(ticket==1&&epoch==7&&!local&&remaining);
    char request[8193];assert(n<sizeof(request));memcpy(request,raw,n);request[n]=0;
    assert(strstr(request,"\"action\":\"demo.perform\"")&&strstr(request,"\"script_id\":\"demo.sh\""));
    assert(strstr(request,ge_expected));
    int rc=br_operation_prepare(&ge_operation,epoch,now,raw,n,ge_wire,sizeof(ge_wire),&ge_wire_length);
    if(rc==BR_OP_PREPARED)ge_starts++;
    return rc==BR_OP_PREPARED?1:-1;
}
static void ge_stop(void *ctx,uint64_t ticket,uint64_t now){(void)ctx;(void)ticket;(void)now;br_operation_abort(&ge_operation);}
static int ge_reaped(void *ctx,uint64_t ticket,uint64_t now){(void)ctx;(void)ticket;(void)now;return 1;}
static int ge_flow_sink(void *ctx,struct rec_flow_delivery *delivery){
    (void)ctx;assert(delivery->ready&&delivery->consumed&&!delivery->canceled&&!es_active);
    br_object_flow *object=&delivery->object;assert(object->inputs_verified&&object->input_count==1);
    assert(!strcmp(object->inputs[0].key,"TEXT"));
    br_flow *flow=calloc(1,sizeof(*flow));assert(flow);
    assert(br_flow_init(flow,(br_flow_io){NULL,ge_start,ge_stop,ge_reaped})==1);
    assert(br_flow_begin(flow,1,100,&object->definition,object->inputs,object->input_count,
        delivery->script,delivery->source,delivery->text,&ge_scratch)==1);
    int status=br_flow_dispatch(flow,1,1,7,"01939000-0000-7000-8000-000000000001",100,&ge_discovery.caps,&ge_scratch);
    int success=status==BR_FLOW_WAIT;
    if(success){ge_deliveries++;(void)br_flow_poll(flow,1,101,1,&ge_scratch);
        assert(br_flow_poll(flow,1,102,0,&ge_scratch)==BR_FLOW_CANCELLED);}
    else {assert(status==BR_FLOW_FAILED&&!ge_starts);
        if(ge_fault==7||ge_fault==8)assert(flow->error&&!strcmp(flow->error,"unsupported"));}
    assert(br_flow_clear(flow)==1);free(flow);return success?0:-1;
}
static int ge_capture(void *scope,void *ctx){
    (void)ctx;int scripts=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);assert(scripts>=0);
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    ge_entry=rec_entry_open_script(scope,scripts,APPPERSIST,"demo.sh","local","wake",3,4,es_review,NULL,
        es_current,NULL,rm_effective_prompt,rm_ready,ge_chain,"fixture_rec",&asr,0);close(scripts);
    if(!ge_entry)return -1;
    assert(!strcmp(cfg_value(&ge_entry->record->cfg,"LX06-LOCAL-CHANNEL"),"saved fixed"));
    return ge_flow?rec_entry_bind_flow(ge_entry,ge_flow_current,ge_flow_sink,NULL):
        rec_entry_bind_model(ge_entry,ge_current,ge_validate,ge_sink,NULL);
}
static int ge_digest(const void *raw,size_t n,char out[65]){
    unsigned char bytes[32];SHA256(raw,n,bytes);static const char hex[]="0123456789abcdef";
    for(unsigned i=0;i<32;i++){out[2*i]=hex[bytes[i]>>4];out[2*i+1]=hex[bytes[i]&15];}out[64]=0;return 1;
}
static int ge_nfc(void *ctx,const char *s){(void)ctx;return !strcmp(s,"sample");}
static void ge_load_flow(void){
    const char *paths[]={APPPERSIST,LX06_SETTINGS_DIR,GE_WORK "/flows"};
    const char *names[]={"demo.sh","demo.sh.json","saved.json"};
    int dirs[3],parents[3];char entries[3][256];const char *spaces[3];
    for(unsigned i=0;i<3;i++){
        char parent[1024];strcpy(parent,paths[i]);char *last=strrchr(parent,'/');assert(last);
        strcpy(entries[i],last+1);*last=0;spaces[i]=entries[i];
        dirs[i]=open(paths[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC);parents[i]=open(parent,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
        assert(dirs[i]>=0&&parents[i]>=0);
    }
    ge_owner=eo_new();assert(ge_owner);
    assert(!eo_saved_load(&ge_saved,ge_owner,dirs,parents,spaces,names,9,ge_digest,ge_nfc,NULL));
    for(unsigned i=0;i<3;i++){close(dirs[i]);close(parents[i]);}
}
static int ge_legacy(void *ctx,const struct wt1_dispatch *d){(void)ctx;(void)d;assert(!"unexpected deterministic fallback");return -1;}
#ifdef GE_RUNNER
int main(int argc,char **argv){
    assert(argc==4);ge_flow=atoi(argv[1]);ge_fault=atoi(argv[2]);ge_expected=argv[3];uh_first_init();
    assert(!chmod(APPPERSIST "/demo.sh",0700));
    assert(br_caps_validate(&ac_snapshot,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    assert(br_discovery_begin(&ge_discovery,7,100)==1&&br_discovery_authenticated(&ge_discovery,7,100)==1);
    assert(br_caps_accept(&ge_discovery.caps,7,32,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    ge_discovery.phase=BR_DISC_READY;br_operation_init(&ge_operation,&ge_discovery);
    if(ge_flow)ge_load_flow();
    ge_chain=calloc(1,sizeof(*ge_chain));assert(ge_chain);
    struct rm_io io={ac_now,ac_io_current,ge_available,ge_invoke,ac_cancel_io,NULL,NULL,NULL};
    struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_LOCAL,
        .validate=ac_plan,.caps_snapshot=&ac_snapshot,.flow_source=ge_flow?&ge_saved:NULL};
    assert(!rm_effective_load(ge_chain,&spec,1,&io,4,9));ge_chain->text_id=1;
    int result=-1;
    assert(!(ge_flow?rec_flow_source_run(&ge_saved,ge_capture,NULL,NULL,NULL,&result):
        ctl_writer_run(ge_capture,NULL,NULL,NULL,&result))&&!result);
    es_text="spoken";struct lx06_listen_outcome outcome;
    assert(rec_entry_poll(ge_entry,10,&outcome)==1&&!es_active&&ge_calls==1);
    assert(ge_entry->status==(ge_flow?REC_MODEL_FLOW_RESULT:REC_MODEL_RESULT));
    assert(ge_entry->branch==-1&&outcome.match.kind==LX06_MATCH_NONE);
    if(ge_fault==1)es_write(APPPERSIST "/demo.sh","# changed after prepare\n",O_APPEND);
    if(ge_fault==2)rec_entry_cancel(ge_entry,11);
    if(ge_fault==3)es_write(LX06_SETTINGS_DIR "/demo.sh.json"," ",O_APPEND);
    if(ge_fault==4)br_caps_begin(&ge_discovery.caps,8);
    if(ge_fault==7||ge_fault==8){
        char changed[8193];assert(strlen(ac_caps_json)<sizeof(changed));strcpy(changed,ac_caps_json);
        if(ge_fault==7){char *op=strstr(changed,"perform");assert(op);memcpy(op,"missing",7);}
        else {char *limit=strstr(changed,"\"max\":64");assert(limit);limit[6]='3';memmove(limit+7,limit+8,strlen(limit+8)+1);}
        br_caps_begin(&ge_discovery.caps,7);
        assert(br_caps_accept(&ge_discovery.caps,7,32,changed,strlen(changed))==BR_CAPS_OK);
    }
    int taken=ge_flow?rec_entry_take_flow(ge_entry,3,4):rec_entry_take(ge_entry,3,4,ge_legacy,NULL);
    if(ge_fault){assert(taken<0&&!ge_deliveries&&!ge_starts&&!ge_wire_length);
        if(!ge_flow&&(ge_fault==7||ge_fault==8))assert(ge_operation.error&&!strcmp(ge_operation.error,"unsupported"));}
    else {
        assert(!taken&&ge_deliveries==1&&ge_starts==1&&ge_wire_length>48&&!memcmp(ge_wire,"DCG1",4));
        assert(br_json_parse(&ge_scratch,ge_wire+48,ge_wire_length-48)==1);
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,1,"action"),"demo.perform"));
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,1,"script_id"),"demo.sh"));
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,1,"wake_source"),"local"));
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,1,"wake_text"),"spoken"));
        unsigned params=br_json_field(&ge_scratch,1,"params");
        assert(br_json_is(&ge_scratch,br_json_field(&ge_scratch,params,"detail"),ge_expected));
        assert(ge_flow?rec_entry_take_flow(ge_entry,3,4)<0:rec_entry_take(ge_entry,3,4,ge_legacy,NULL)<0);
    }
    rec_entry_close(ge_entry);ge_entry=NULL;rm_cancel(ge_chain);free(ge_chain);
    if(ge_saved.active)assert(!eo_saved_close(&ge_saved));if(ge_owner)eo_free(ge_owner);
    br_operation_abort(&ge_operation);assert(!es_active&&es_opens==es_closes);
    printf("PASS generated exact script -> local %s -> original OPEN wire; delivered=%d invalidation=%d\n",ge_flow?"FLOW":"PP",ge_deliveries,ge_fault);
    return 0;
}
#endif
