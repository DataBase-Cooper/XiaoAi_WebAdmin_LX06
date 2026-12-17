/* LX06_TEST_FIXTURE_ONLY: original CTL/fence/FLOW/session, injected IO only.
 * P-20261112-0050-B: full composition with lossless compact JSON tokens. */
#include "flow_session_io_fixture.c"
#include "../../../../runtime/dialogue-core/bridge/ctl_flow.h"
typedef struct {
    io_fixture core;br_ctl ctl;br_ctl_fence fence;br_ctl_flow adapter;
    int opts[8],counts[10],start_rc,reentered;
    uint64_t next_flow_run,sequence;
} cf_fixture;
_Static_assert(sizeof(cf_fixture)<=262144,"complete CTL FLOW fixture budget");
static int cf_quiesce(void *p,uint64_t cycle){(void)cycle;((cf_fixture *)p)->counts[0]++;return 1;}
static int cf_quiet(void *p,uint64_t cycle){(void)cycle;return ((cf_fixture *)p)->opts[0];}
static int cf_window(void *p,uint64_t cycle,const char *script,unsigned start,unsigned max){
    (void)cycle;(void)script;(void)start;(void)max;((cf_fixture *)p)->counts[1]++;return 1;
}
static void cf_window_close(void *p,uint64_t cycle){(void)cycle;((cf_fixture *)p)->counts[2]++;}
static int cf_window_reaped(void *p,uint64_t cycle){(void)cycle;return ((cf_fixture *)p)->opts[1];}
static int cf_start(void *p,uint64_t cycle,uint64_t job,const br_ctl_route *route,
                     br_text end,uint64_t now,uint64_t left){
    (void)end;(void)left;cf_fixture *j=p;j->counts[3]++;
    if(route->kind!=BR_CTL_FLOW)return -1;
    j->start_rc=br_ctl_flow_start(&j->adapter,j->ctl.run,cycle,job,j->next_flow_run,now,"local",NULL);
    return j->start_rc;
}
static void cf_cancel(void *p,uint64_t cycle,uint64_t job){
    cf_fixture *j=p;j->counts[4]++;
    (void)br_ctl_flow_cancel(&j->adapter,j->ctl.run,cycle,job,j->ctl.now_ms);
}
static int cf_work_reaped(void *p,uint64_t cycle,uint64_t job){
    cf_fixture *j=p;
    if(j->ctl.work_cancelled)(void)br_ctl_flow_poll(&j->adapter,j->ctl.run,cycle,job,j->ctl.now_ms);
    return br_ctl_flow_reaped(&j->adapter,j->ctl.run,cycle,job);
}
static int cf_control(void *p,unsigned type,uint64_t ep){
    cf_fixture *j=p;(void)ep;br_discovery *d=&j->core.transport.discovery;size_t n=0;int rc=1;
    if(type==BR_WIRE_CANCEL)rc=br_ctl_fence_cancel(&j->fence,j->ctl.run,j->ctl.cycle,++j->sequence,
        j->ctl.now_ms,&d->packet,j->core.wire,sizeof(j->core.wire),&n);
    if(type==BR_WIRE_RESUME){j->counts[5]++;
        rc=br_ctl_fence_resume(&j->fence,j->ctl.run,j->ctl.cycle,j->fence.generation+1,
            j->fence.confirmed_audio,j->ctl.now_ms,&d->packet,j->core.wire,sizeof(j->core.wire),&n);
    }
    if(type==BR_WIRE_CLOSE)j->counts[6]++;
    if(type==BR_WIRE_WAKE)j->counts[7]++;
    memset(j->core.wire,0,sizeof(j->core.wire));return rc;
}
static int cf_restore(void *p,const void *data,size_t n){
    (void)data;(void)n;cf_fixture *j=p;j->counts[8]++;return j->opts[2];
}
static void cf_teardown(void *p,uint64_t run){(void)run;((cf_fixture *)p)->counts[9]++;}
static int cf_all_reaped(void *p,uint64_t run){(void)run;return ((cf_fixture *)p)->opts[3];}
static void cf_notice(void *p,enum br_ctl_match m){(void)p;(void)m;}
static int cf_turn(void *p,uint64_t run,uint64_t ep,uint64_t cycle,uint64_t seq,uint64_t old,uint64_t next){
    (void)run;(void)ep;(void)cycle;(void)seq;(void)old;(void)next;return ((cf_fixture *)p)->opts[4];
}
static int cf_send(void *p,uint64_t run,uint64_t sr,uint64_t ticket,uint64_t ep,uint64_t gen,const void *data,size_t n){
    cf_fixture *j=p;
    if(j->opts[5])j->reentered=br_ctl_flow_poll(&j->adapter,j->ctl.run,j->ctl.cycle,j->ctl.job,UINT64_MAX);
    return send_frame(&j->core,run,sr,ticket,ep,gen,data,n);
}
static void cf_event(void *p,uint64_t run,uint64_t ticket,const br_operation *op,int ev){
    cf_fixture *j=p;
    if(j->opts[5])j->reentered=br_ctl_flow_cancel(&j->adapter,j->ctl.run,j->ctl.cycle,j->ctl.job,UINT64_MAX);
    event(&j->core,run,ticket,op,ev);
}
static int cf_command_reaped(void *p,uint64_t run,uint64_t ep,const char *command,const char *task){
    cf_fixture *j=p;
    if(j->opts[5])j->reentered=br_ctl_flow_clear(&j->adapter);
    return reaped(&j->core.transport,run,ep,command,task);
}
static int cf_receipt(void *p,uint64_t run,uint64_t ep,const char *command,const char *task){
    cf_fixture *j=p;return receipt(&j->core.transport,run,ep,command,task);
}
static void cf_closed(void *p,uint64_t run,uint64_t ep){cf_fixture *j=p;closed(&j->core.transport,run,ep);}
size_t cf_size(void){return sizeof(cf_fixture);}
size_t cf_binding_size(void){return sizeof(br_ctl_flow);}
int cf_state(cf_fixture *j,uint64_t now,const void *data,size_t n){
    return br_ctl_state(&j->ctl,91,7,now,data,n,&j->core.transport.discovery.scratch);
}
const void *cf_buffer(cf_fixture *j,unsigned key,size_t *n){
    const br_discovery *d=&j->core.transport.discovery;
    switch(key){
    case 0:*n=sizeof(j->ctl.state);return j->ctl.state;
    case 1:*n=sizeof(j->ctl.s0);return j->ctl.s0;
    case 2:*n=sizeof(j->ctl.request);return j->ctl.request;
    case 3:*n=sizeof(d->caps.document);return &d->caps.document;
    case 4:*n=sizeof(d->description);return &d->description;
    case 5:*n=sizeof(d->scratch);return &d->scratch;
    case 6:*n=sizeof(j->core.transport.session.operation.response);return &j->core.transport.session.operation.response;
    case 7:*n=sizeof(j->core.flow.arena);return j->core.flow.arena;
    case 8:*n=sizeof(j->core.flow.request);return j->core.flow.request;
    case 9:*n=sizeof(j->core.wire);return j->core.wire;
    default:*n=0;return NULL;
    }
}
int cf_init(cf_fixture *j,const void *caps,size_t n){
    memset(j,0,sizeof(*j));for(unsigned i=0;i<5;i++)j->opts[i]=1;j->next_flow_run=1;
    if(io_init(&j->core,caps,n)!=1)return -1;
    j->core.adapter.io=(br_flow_session_io){j,cf_send,cf_event};
    j->core.transport.session.io=(br_session_io){j,cf_receipt,cf_command_reaped,cf_closed};
    br_ctl_io io={j,cf_quiesce,cf_quiet,cf_window,cf_window_close,cf_window_reaped,
        cf_start,cf_cancel,cf_work_reaped,cf_control,cf_restore,cf_teardown,cf_all_reaped,cf_notice};
    if(br_ctl_init(&j->ctl,io)!=1||br_ctl_begin(&j->ctl,91,7,100,&j->core.transport.discovery.caps,
        "demo","fixture",(br_ctl_config){1,0,5000,10000})!=1)return -1;
    if(br_ctl_fence_begin(&j->fence,&j->ctl,91,5,2,100,cf_turn,j)!=1)return -1;
    return br_ctl_flow_init(&j->adapter,&j->core.adapter,&j->fence,100);
}
int cf_barge(cf_fixture *j,uint64_t cycle,uint64_t now){return br_ctl_barge(&j->ctl,91,cycle,now);}
int cf_ctl_poll(cf_fixture *j,uint64_t now){return br_ctl_poll(&j->ctl,91,now,&j->core.transport.discovery.scratch);}
int cf_route(cf_fixture *j,uint64_t cycle,uint64_t now,const br_flow_definition *d,const br_flow_binding *b,size_t n){
    br_ctl_route r={.kind=BR_CTL_FLOW,.flow=d,.inputs=b,.input_count=n};
    return br_ctl_window(&j->ctl,91,cycle,now,&r,&j->core.transport.discovery.scratch);
}
int cf_fence(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t now,const void *data,size_t n){
    return br_ctl_fence_receive(&j->fence,run,cycle,now,data,n,&j->core.transport.discovery.packet);
}
int cf_dispatch(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t job,uint64_t ticket,uint64_t now,const char *command){
    return br_ctl_flow_dispatch(&j->adapter,run,cycle,job,ticket,now,command);
}
int cf_receive(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t job,uint64_t ticket,uint64_t now,const void *data,size_t n){
    return br_ctl_flow_receive(&j->adapter,run,cycle,job,ticket,now,data,n);
}
int cf_poll(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t job,uint64_t now){
    return br_ctl_flow_poll(&j->adapter,run,cycle,job,now);
}
int cf_cancel_api(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t job,uint64_t now){
    return br_ctl_flow_cancel(&j->adapter,run,cycle,job,now);
}
int cf_finish(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t job,uint64_t now,const void *data,size_t n){
    return br_ctl_flow_finish(&j->adapter,run,cycle,job,now,data,n);
}
int cf_reaped(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t job){return br_ctl_flow_reaped(&j->adapter,run,cycle,job);}
int cf_clear(cf_fixture *j){return br_ctl_flow_clear(&j->adapter);}
int cf_start_api(cf_fixture *j,uint64_t run,uint64_t cycle,uint64_t job,uint64_t fr,uint64_t now){
    return br_ctl_flow_start(&j->adapter,run,cycle,job,fr,now,"local",NULL);
}
int cf_official(cf_fixture *j,uint64_t now){return br_ctl_official(&j->ctl,91,now,1);}
int cf_heartbeat(cf_fixture *j,uint64_t now){return session_heartbeat(&j->core.transport,now);}
int cf_output(cf_fixture *j,void *data,size_t n,size_t *length){
    return br_flow_output(&j->core.flow,&j->core.transport.discovery.scratch,data,n,length);
}
int cf_clean(cf_fixture *j){return io_clean(&j->core);}
void cf_option(cf_fixture *j,unsigned key,int value){
    if(key<8)j->opts[key]=value;
    if(key==10)j->core.transport.reaped=value;
    if(key==11)j->core.send_rc=value;
    if(key==12)j->fence.generation=(uint64_t)value;
    if(key==13)(void)br_discovery_begin(&j->core.transport.discovery,(uint64_t)value,200);
    if(key==14)br_caps_forget(&j->core.transport.discovery.caps);
    if(key==15)j->next_flow_run=(uint64_t)value;
}
uint64_t cf_get(cf_fixture *j,unsigned key){
    switch(key){case 0:return j->ctl.phase;case 1:return j->core.flow.status;case 2:return j->core.sends;
    case 3:return j->core.transport.session.owned;case 4:return j->core.adapter.active;
    case 5:return j->adapter.active;case 6:return j->adapter.delivered;case 7:return j->adapter.released;
    case 8:return j->adapter.cancelled;case 9:return j->core.transport.closes;
    case 10:return j->fence.generation;case 11:return j->core.transport.session.count;
    case 12:return j->adapter.now_ms;case 13:return j->core.transport.discovery.now_ms;
    case 14:return j->ctl.work_owned;case 15:return j->ctl.ending;case 16:return j->core.transport.session.ended;
    case 17:return j->core.transport.proof_run;case 18:return j->core.transport.proof_epoch;
    case 19:return (uint64_t)j->reentered;case 20:return (uint64_t)j->start_rc;
    case 21:return j->core.events;case 22:return (uint64_t)j->core.event;
    case 23:return j->core.flow.last_run;case 24:return j->core.flow.last_ticket;
    case 25:return j->core.transport.discovery.epoch;case 26:return j->ctl.now_ms;
    case 27:return j->fence.phase;case 28:return j->core.dirty;case 29:return j->core.transport.reaps;
    default:return key>=30&&key<40?(uint64_t)j->counts[key-30]:0;}
}
const char *cf_text(cf_fixture *j,unsigned key){
    if(key==0)return (const char *)j->ctl.state;
    if(key==1)return j->core.transport.proof_command;
    if(key==2)return j->core.transport.proof_task;
    if(key==3)return j->core.flow.error;
    return NULL;
}
#ifdef CTL_FLOW_SANITIZE_MAIN
#include <assert.h>
#include <stdio.h>
static cf_fixture state;static unsigned char caps[8192],wire[8240];static size_t caps_n;
static const br_flow_binding query={"query",{BR_FLOW_LITERAL,"\"test\"",NULL,NULL}};
static const br_flow_step steps[]={{.id="one",.action="demo.search",.params=&query,.param_count=1}};
static const br_flow_definition definition={steps,1,NULL};
static void prime(void){
    assert(cf_init(&state,caps,caps_n)==1);assert(cf_barge(&state,1,101)==BR_CTL_QUIET);
    assert(cf_ctl_poll(&state,101)==BR_CTL_WINDOW);
    unsigned char ack[48]={'D','C','G','1',1,0,39,0};ack[16]=7;ack[24]=5;ack[32]=1;
    assert(cf_fence(&state,91,1,102,ack,sizeof(ack))==3);
    assert(cf_route(&state,1,103,&definition,NULL,0)==BR_CTL_RELEASE);
    assert(cf_ctl_poll(&state,103)==BR_CTL_WORK);
    assert(cf_dispatch(&state,91,1,1,1,104,"01939000-0000-7000-8000-000000000001")==BR_FLOW_WAIT);
}
int main(void){
    FILE *f=fopen(CTL_FLOW_CAPS,"rb");assert(f);caps_n=fread(caps,1,sizeof(caps),f);fclose(f);
    const char ready[]="{\"kind\":\"result\",\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"task_id\":\"one\",\"text\":\"ok\"}";
    size_t n=sizeof(ready)-1;memset(wire,0,48);wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;wire[6]=32;
    wire[8]=(unsigned char)n;wire[9]=(unsigned char)(n>>8);wire[16]=7;wire[24]=5;memcpy(wire+48,ready,n);
    prime();assert(cf_receive(&state,91,1,1,1,105,wire,48+n)==BR_FLOW_DRAINING);
    assert(cf_poll(&state,91,1,1,106)==BR_FLOW_DONE);
    assert(cf_finish(&state,91,1,1,106,NULL,0)==BR_CTL_WORK_DRAIN);
    assert(cf_ctl_poll(&state,107)==BR_CTL_RESUMING);assert(cf_clean(&state));
    for(size_t i=0;i<48+n;i++){
        prime();(void)cf_receive(&state,91,1,1,1,105,wire,i);assert(cf_clean(&state));
        prime();unsigned char old=wire[i];wire[i]^=128;(void)cf_receive(&state,91,1,1,1,105,wire,48+n);
        wire[i]=old;assert(cf_clean(&state));
    }
    for(int proof=-1;proof<=2;proof++)if(proof!=1){
        prime();cf_option(&state,10,proof);assert(cf_official(&state,105)==BR_CTL_DRAINING);
        assert(cf_ctl_poll(&state,106)==BR_CTL_DRAINING);assert(state.core.transport.session.owned);
        cf_option(&state,10,1);assert(cf_ctl_poll(&state,107)==BR_CTL_CLOSED);assert(cf_clean(&state));
    }
    puts("ctl flow sanitize: pass");return 0;
}
#endif
