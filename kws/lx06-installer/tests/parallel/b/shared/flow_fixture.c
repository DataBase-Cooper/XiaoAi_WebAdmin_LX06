/* LX06_TEST_FIXTURE_ONLY: real C operation/system adapters, injected owners. */
#include "../../../../runtime/dialogue-core/bridge/flow.h"
#include <string.h>
typedef struct {
    br_flow flow;br_discovery discovery;br_operation operation;br_system system;
    br_json scratch,row;
    unsigned char wire[8240],last_request[8193];size_t wire_length;
    int start_rc,reaped,receipt,starts,cancels,local;uint64_t remaining;
} fixture;
static int tts(void *p,uint64_t t,const char *s,uint64_t now,uint64_t remaining){
    (void)p;(void)t;(void)s;(void)now;(void)remaining;return 0;
}
static int file(void *p,uint64_t t,int fd,uint64_t now,uint64_t remaining){
    (void)p;(void)t;(void)fd;(void)now;(void)remaining;return 0;
}
static enum br_system_io_status system_poll(void *p,uint64_t t,uint64_t now){
    (void)p;(void)t;(void)now;return BR_SYSTEM_IO_CANCELLED;
}
static void system_cancel(void *p,uint64_t t,uint64_t now){(void)p;(void)t;(void)now;}
static int start(void *p,uint64_t ticket,uint64_t epoch,int local,const void *data,size_t n,uint64_t now,uint64_t remaining){
    fixture *f=p;f->starts++;f->local=local;f->remaining=remaining;
    memcpy(f->last_request,data,n);f->last_request[n]=0;
    if(f->start_rc!=1)return f->start_rc;
    if(local){
        br_system_rule rules[]={ {"accept",BR_SYSTEM_ACK,1000,-1,NULL,0},{"say",BR_SYSTEM_TTS,1000,-1,NULL,0} };
        return br_system_submit(&f->system,&f->discovery.caps,epoch,ticket,now,data,n,rules,2,&f->scratch)==1?1:-1;
    }
    return br_operation_prepare(&f->operation,epoch,now,data,n,f->wire,sizeof(f->wire),&f->wire_length)==BR_OP_PREPARED?1:-1;
}
static void cancel(void *p,uint64_t ticket,uint64_t now){
    fixture *f=p;f->cancels++;
    if(f->local)(void)br_system_cancel(&f->system,ticket,now,&f->scratch);
    else br_operation_abort(&f->operation);
}
static int reaped(void *p,uint64_t ticket,uint64_t now){(void)ticket;(void)now;return ((fixture *)p)->reaped;}
static int receipt(void *p,const br_json *d,unsigned row){(void)d;(void)row;return ((fixture *)p)->receipt;}
size_t fixture_size(void){return sizeof(fixture);}
size_t fixture_flow_size(void){return sizeof(br_flow);}
int fixture_init(fixture *f){
    memset(f,0,sizeof(*f));f->start_rc=f->reaped=f->receipt=1;
    (void)br_system_init(&f->system,(br_system_io){f,tts,file,system_poll,system_cancel});
    return br_flow_init(&f->flow,(br_flow_io){f,start,cancel,reaped});
}
int fixture_caps(fixture *f,uint64_t epoch,uint64_t now,const void *data,size_t n){
    if(br_discovery_begin(&f->discovery,epoch,now)!=1||br_discovery_authenticated(&f->discovery,epoch,now)!=1)return -1;
    if(br_caps_accept(&f->discovery.caps,epoch,32,data,n)!=1)return -1;
    f->discovery.phase=BR_DISC_READY;br_operation_init(&f->operation,&f->discovery);return 1;
}
int fixture_begin(fixture *f,const br_flow_definition *d,const br_flow_binding *b,size_t n,uint64_t run,uint64_t now,
                  const char *source,const char *wake){return br_flow_begin(&f->flow,run,now,d,b,n,"fixture",source,wake,&f->scratch);}
int fixture_silent(fixture *f,uint64_t run,int kind){
    static const br_system_rule ack={"accept",BR_SYSTEM_ACK,1000,-1,NULL,0};
    static const br_system_rule tts_rule={"say",BR_SYSTEM_TTS,1000,-1,NULL,0};
    return br_flow_require_silent(&f->flow,run,kind==3?&ack:kind==1?&tts_rule:NULL,kind?1:0);
}
int fixture_dispatch(fixture *f,uint64_t run,uint64_t ticket,uint64_t epoch,uint64_t now,const char *command){
    return br_flow_dispatch(&f->flow,run,ticket,epoch,command,now,&f->discovery.caps,&f->scratch);
}
int fixture_receive(fixture *f,uint64_t run,uint64_t ticket,uint64_t epoch,uint64_t now,const void *data,size_t n){
    int event=br_operation_receive(&f->operation,epoch,now,data,n);
    return br_flow_operation(&f->flow,run,ticket,now,&f->operation,event,&f->scratch);
}
int fixture_local(fixture *f,uint64_t run,uint64_t ticket,uint64_t now){
    (void)br_system_poll(&f->system,ticket,now,0,&f->scratch);
    return br_flow_system(&f->flow,run,ticket,now,&f->system,&f->scratch);
}
int fixture_task(fixture *f,uint64_t run,uint64_t ticket,uint64_t now,const void *data,size_t n){
    if(br_json_parse(&f->row,data,n)!=1)return -1;
    unsigned row=br_json_field(&f->row,1,"row");if(!row)row=1;
    return br_flow_task(&f->flow,run,ticket,now,&f->row,row,receipt,f,&f->scratch);
}
int fixture_poll(fixture *f,uint64_t run,uint64_t now,int preempt){return br_flow_poll(&f->flow,run,now,preempt,&f->scratch);}
int fixture_clear(fixture *f){return br_flow_clear(&f->flow);}
void fixture_io(fixture *f,int start_rc,int released,int durable){f->start_rc=start_rc;f->reaped=released;f->receipt=durable;}
void fixture_forget(fixture *f){br_caps_forget(&f->discovery.caps);}
int fixture_get(fixture *f,unsigned key){
    switch(key){case 0:return f->flow.status;case 1:return f->starts;case 2:return f->cancels;
    case 3:return (int)f->flow.index;case 4:return (int)f->flow.used;default:return -1;}
}
int fixture_clean(fixture *f){
    const unsigned char *p=(void *)&f->scratch;for(size_t i=0;i<sizeof(f->scratch);i++)if(p[i])return 0;
    return 1;
}
int fixture_erased(fixture *f){
    for(size_t i=0;i<sizeof(f->flow.arena);i++)if(f->flow.arena[i])return 0;
    for(size_t i=0;i<sizeof(f->flow.request);i++)if(f->flow.request[i])return 0;
    return 1;
}
uint64_t fixture_remaining(fixture *f){return f->remaining;}
const char *fixture_request(fixture *f){return (const char *)f->last_request;}
const char *fixture_error(fixture *f){return f->flow.error;}
int fixture_output(fixture *f,void *out,size_t cap,size_t *n){return br_flow_output(&f->flow,&f->scratch,out,cap,n);}
#ifdef FLOW_SANITIZE_MAIN
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static const char caps[]={"{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
    "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"output\",\"ring\":\"none\"},"
    "\"ops\":[{\"name\":\"search\",\"params\":{},\"oneway\":true,\"timeout_ms\":5000,\"returns\":{\"json_fields\":[\"value\"]}}]}]}"};
static const char ack[]={"{\"state\":\"started\",\"task_id\":\"fixture-task\",\"command_id\":\"01939000-0000-7000-8000-000000000001\"}"};
static const char task[]={"{\"kind\":\"result\",\"task_id\":\"fixture-task\",\"command_id\":\"01939000-0000-7000-8000-000000000001\","
    "\"epoch\":7,\"app_version\":\"1\",\"hook_version\":\"1\",\"json\":{\"value\":\"synthetic\"},\"text\":\"synthetic\"}"};
static const br_flow_step steps[]={ {.id="one",.action="demo.search"} };
static const br_flow_definition definition={steps,1,NULL};
static void prime(fixture *f){
    assert(fixture_init(f)==1);assert(fixture_caps(f,7,100,caps,strlen(caps))==1);
    assert(fixture_begin(f,&definition,NULL,0,1,100,"scheduled",NULL)==1);
    assert(fixture_dispatch(f,1,1,7,100,"01939000-0000-7000-8000-000000000001")==BR_FLOW_WAIT);
    unsigned char wire[8240]={0};size_t n=strlen(ack);wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;wire[6]=6;wire[8]=(unsigned char)n;wire[16]=7;
    memcpy(wire+48,ack,n);assert(fixture_receive(f,1,1,7,101,wire,n+48)==BR_FLOW_WAIT);
}
int main(void){
    fixture *f=calloc(1,sizeof(*f));assert(f);unsigned char bytes[sizeof(task)];size_t n=strlen(task);
    for(size_t i=0;i<n;i++){
        prime(f);(void)fixture_task(f,1,1,102,task,i);assert(fixture_clean(f));
        memcpy(bytes,task,n);bytes[i]^=0x80;prime(f);(void)fixture_task(f,1,1,102,bytes,n);assert(fixture_clean(f));
        (void)fixture_poll(f,1,103,1);(void)fixture_poll(f,1,104,0);
    }
    prime(f);assert(fixture_task(f,1,1,102,task,n)==BR_FLOW_DRAINING);assert(fixture_poll(f,1,103,0)==BR_FLOW_DONE);
    free(f);puts("flow sanitize: pass");return 0;
}
#endif
