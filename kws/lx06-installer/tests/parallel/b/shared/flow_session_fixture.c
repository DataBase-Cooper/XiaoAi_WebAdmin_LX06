/* LX06_TEST_FIXTURE_ONLY: joint real session/flow; no production IO adapter.
 * TLS/send/resource proofs are injected. Closed-session drain is a fixture
 * callback only; this does not implement production session retirement. */
#include "session_fixture.c"
#include "../../../../runtime/dialogue-core/bridge/flow.h"

typedef struct {
    fixture transport;
    br_flow flow; /* reuse discovery.scratch, no second JSON allocation */
    unsigned char wire[8241];size_t wire_length;
    int starts,cancels,start_rc,checkpoints,released,poison_scratch;
    uint64_t now,remaining;
} joint_fixture;
_Static_assert(sizeof(joint_fixture)<=262144,"real shared-scratch joint fixture budget");
static int joint_start(void *p,uint64_t ticket,uint64_t epoch,int local,const void *data,size_t n,
                       uint64_t now,uint64_t remaining){
    joint_fixture *f=p;(void)ticket;f->starts++;f->remaining=remaining;
    if(f->start_rc!=1)return f->start_rc;
    if(local||!f->flow.session_epoch)return -1;
    br_session *s=&f->transport.session;
    int rc=br_session_prepare(s,s->run,epoch,f->flow.session_generation,now,data,n,
                             f->wire,sizeof(f->wire),&f->wire_length);
    if(rc!=BR_OP_PREPARED)return -1;
    /* The callback may use this workspace and leave a different document.
     * FLOW must keep no scratch views alive across the borrow. */
    if(f->poison_scratch)(void)br_json_parse(&f->transport.discovery.scratch,"[true,null,7]",13);
    f->wire[f->wire_length]=0;return 1; /* test inspects encoded payload, no duplicate request */
}
static void joint_cancel(void *p,uint64_t ticket,uint64_t now){
    joint_fixture *f=p;(void)ticket;(void)now;f->cancels++;
    br_session *s=&f->transport.session;
    if(s->live)(void)br_session_close(s,s->run,s->epoch);
}
static int joint_reaped(void *p,uint64_t ticket,uint64_t now){
    joint_fixture *f=p;(void)ticket;br_session *s=&f->transport.session;
    if(s->live){
        int rc=br_session_release(s,s->run,s->epoch,now);
        if(rc==1||rc==2){
            if(f->poison_scratch)(void)br_json_parse(&f->transport.discovery.scratch,"[false,8]",9);
            f->released++;return 1;
        }return 0;
    }
    /* No new dispatch after close. Exact original owner proof, not owned=0. */
    if(!s->count)return f->transport.reaped==1;
    br_session_ticket *t=&s->tickets[s->count-1];
    int rc=s->io.reaped(s->io.context,s->run,s->epoch,t->command,t->task);
    if(rc==1){f->released++;return 1;}return 0;
}
static int joint_checkpoint(void *p,const br_flow *f,unsigned event){
    (void)f;(void)event;((joint_fixture *)p)->checkpoints++;return 1;
}
size_t joint_size(void){return sizeof(joint_fixture);}
int joint_init(joint_fixture *f,const void *caps,size_t n){
    memset(f,0,sizeof(*f));f->start_rc=1;f->now=100;
    if(session_start(&f->transport,7,100,caps,n)!=1||session_begin(&f->transport,91,100,0)!=1)return -1;
    return br_flow_init(&f->flow,(br_flow_io){f,joint_start,joint_cancel,joint_reaped});
}
int joint_begin(joint_fixture *f,const br_flow_definition *d,const br_flow_binding *b,size_t n,
                uint64_t run,uint64_t now,const char *source,const char *wake){
    return br_flow_begin(&f->flow,run,now,d,b,n,"fixture",source,wake,&f->transport.discovery.scratch);
}
int joint_pin(joint_fixture *f,uint64_t run,uint64_t epoch,uint64_t generation){
    return br_flow_use_session(&f->flow,run,epoch,generation);
}
int joint_checkpoint_set(joint_fixture *f,uint64_t run){return br_flow_set_checkpoint(&f->flow,run,joint_checkpoint,f);}
int joint_dispatch(joint_fixture *f,uint64_t run,uint64_t ticket,uint64_t epoch,uint64_t now,const char *command){
    return br_flow_dispatch(&f->flow,run,ticket,epoch,command,now,&f->transport.discovery.caps,&f->transport.discovery.scratch);
}
int joint_receive(joint_fixture *f,uint64_t run,uint64_t ticket,uint64_t now,const void *data,size_t n){
    if(run!=f->flow.run||ticket!=f->flow.ticket||f->flow.status!=BR_FLOW_WAIT)return (int)f->flow.status;
    br_session *s=&f->transport.session;
    int event=br_session_receive(s,s->run,s->epoch,now,data,n);
    return br_flow_operation(&f->flow,run,ticket,now,&s->operation,event,&f->transport.discovery.scratch);
}
int joint_poll(joint_fixture *f,uint64_t run,uint64_t now,int preempt){return br_flow_poll(&f->flow,run,now,preempt,&f->transport.discovery.scratch);}
int joint_clear(joint_fixture *f){return br_flow_clear(&f->flow);}
int joint_output(joint_fixture *f,void *out,size_t cap,size_t *n){return br_flow_output(&f->flow,&f->transport.discovery.scratch,out,cap,n);}
int joint_silent(joint_fixture *f,uint64_t run){return br_flow_require_silent(&f->flow,run,NULL,0);}
int joint_caps(joint_fixture *f,uint64_t epoch,const void *data,size_t n){
    return br_caps_accept(&f->transport.discovery.caps,epoch,32,data,n);
}
int joint_heartbeat(joint_fixture *f,uint64_t now){return br_discovery_heartbeat(&f->transport.discovery,7,now);}
void joint_option(joint_fixture *f,unsigned key,int value){
    if(key==0)f->transport.reaped=value;
    if(key==1)f->start_rc=value;
    if(key==2)br_caps_forget(&f->transport.discovery.caps);
    if(key==3)f->transport.reenter=value;
    if(key==4)f->poison_scratch=value;
}
uint64_t joint_get(joint_fixture *f,unsigned key){
    switch(key){case 0:return f->flow.status;case 1:return f->starts;case 2:return f->cancels;
    case 3:return f->flow.index;case 4:return f->flow.used;case 5:return f->flow.session_epoch;
    case 6:return f->flow.session_generation;case 7:return f->transport.session.count;
    case 8:return f->transport.session.live;case 9:return f->transport.session.owned;
    case 10:return f->transport.session.ended;case 11:return f->released;case 12:return f->flow.now_ms;
    case 13:return f->transport.closes;case 14:return f->transport.reaps;case 15:return f->remaining;
    case 16:return f->flow.last_ticket;case 17:return f->transport.discovery.epoch;
    case 18:return f->transport.session.generation;case 19:return f->checkpoints;
    case 20:return f->transport.session.operation.acked;case 21:return f->transport.reentered;
    }return 0;
}
const char *joint_text(joint_fixture *f,unsigned key){
    if(key==0)return f->flow.error;
    if(key==1)return (const char *)f->wire+48;
    if(key==2)return f->transport.proof_command;
    if(key==3)return f->transport.proof_task;
    return NULL;
}
size_t joint_wire(joint_fixture *f,void *out,size_t cap){
    if(cap<f->wire_length)return 0;
    memcpy(out,f->wire,f->wire_length);return f->wire_length;
}
int joint_clean(joint_fixture *f){
    const unsigned char *p=(const void *)&f->transport.discovery.scratch;
    for(size_t i=0;i<sizeof(f->transport.discovery.scratch);i++)if(p[i])return 0;
    return session_clean(&f->transport);
}
int joint_erased(joint_fixture *f){
    for(size_t i=0;i<sizeof(f->flow.arena);i++)if(f->flow.arena[i])return 0;
    for(size_t i=0;i<sizeof(f->flow.request);i++)if(f->flow.request[i])return 0;
    return 1;
}
#ifdef FLOW_SESSION_SANITIZE_MAIN
#include <assert.h>
#include <stdio.h>
static joint_fixture state;
static const br_flow_binding query={"query",{BR_FLOW_LITERAL,"\"test\"",NULL,NULL}};
static const br_flow_binding choice={"index",{BR_FLOW_JSON,NULL,"one","index"}};
static const br_flow_step steps[]={
    {.id="one",.action="demo.search",.params=&query,.param_count=1},
    {.id="two",.action="demo.choose",.params=&choice,.param_count=1}};
static const br_flow_definition def={steps,2,NULL};
static unsigned char caps[8192],wire[8240];static size_t caps_n;
static const char command1[]="01939000-0000-7000-8000-000000000001";
static const char command2[]="01939000-0000-7000-8000-000000000002";
static size_t ready(unsigned index){
    char json[512];int n=snprintf(json,sizeof(json),"{\"kind\":\"result\",\"command_id\":\"%s\",\"task_id\":\"t%u\",\"json\":{\"index\":1},\"text\":\"test\"}",index==1?command1:command2,index);
    assert(n>0&&(size_t)n<sizeof(json));memset(wire,0,48);
    wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;wire[6]=32;
    wire[8]=(unsigned char)n;wire[9]=(unsigned char)((unsigned)n>>8);wire[16]=7;wire[24]=5;
    memcpy(wire+48,json,(size_t)n);return (size_t)n+48;
}
static void prime(void){
    assert(joint_init(&state,caps,caps_n)==1);
    assert(joint_begin(&state,&def,NULL,0,1,100,"local",NULL)==1);
    assert(joint_pin(&state,1,7,5)==1);
    assert(joint_dispatch(&state,1,1,7,100,command1)==BR_FLOW_WAIT);
}
int main(void){
    FILE *file=fopen(FLOW_SESSION_CAPS,"rb");assert(file);caps_n=fread(caps,1,sizeof(caps),file);fclose(file);
    prime();size_t n=ready(1);assert(joint_receive(&state,1,1,101,wire,n)==BR_FLOW_DRAINING);
    assert(joint_poll(&state,1,102,0)==BR_FLOW_NEXT);
    assert(joint_dispatch(&state,1,2,7,103,command2)==BR_FLOW_WAIT);
    n=ready(2);assert(joint_receive(&state,1,2,104,wire,n)==BR_FLOW_DRAINING);
    assert(joint_poll(&state,1,105,0)==BR_FLOW_DONE);
    for(size_t i=0;i<n;i++){
        prime();n=ready(1);(void)joint_receive(&state,1,1,101,wire,i);assert(joint_clean(&state));
        prime();n=ready(1);unsigned char old=wire[i];wire[i]^=0x80;
        (void)joint_receive(&state,1,1,101,wire,n);wire[i]=old;assert(joint_clean(&state));
    }
    puts("flow session sanitize: pass");return 0;
}
#endif
