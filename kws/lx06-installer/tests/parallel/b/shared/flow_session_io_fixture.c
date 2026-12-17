/* LX06_TEST_FIXTURE_ONLY: production adapter, injected authenticated transport
 * and resource registry. No device resource or TLS acceptance claimed. */
#include "session_fixture.c"
#include "../../../../runtime/dialogue-core/bridge/flow_session.h"
typedef struct {
    fixture transport;br_flow flow;br_flow_session adapter;
    unsigned char wire[BR_FLOW_SESSION_WIRE];
    int sends,send_rc,events,event,reenter,reentered,dirty,checkpoints[5];
    uint64_t hash;
} io_fixture;
_Static_assert(sizeof(br_discovery)+sizeof(br_session)+sizeof(br_flow)+
    sizeof(br_flow_session)+BR_FLOW_SESSION_WIRE<=262144,"production adapter combination");
static uint64_t hash(const void *p,size_t n){
    const unsigned char *s=p;uint64_t v=1469598103934665603ULL;
    for(size_t i=0;i<n;i++){v^=s[i];v*=1099511628211ULL;}return v;
}
static void recurse(io_fixture *f){
    if(!f->reenter)return;
    br_flow_session *a=&f->adapter;
    f->reentered=br_flow_session_poll(a,a->run,101,1);
    if(br_session_close(&f->transport.session,a->session_run,a->epoch)!=-1)f->dirty++;
}
static int payload(void *p,const dc_wire_header *h,const unsigned char *data,size_t n){
    io_fixture *f=p;br_flow_session *a=&f->adapter;
    return h->type==1&&h->generation==a->generation&&!h->sequence&&!h->flags&&
        n==f->flow.request_length&&!memcmp(data,f->flow.request,n);
}
static int send_frame(void *p,uint64_t run,uint64_t sr,uint64_t ticket,uint64_t ep,uint64_t gen,
                       const void *data,size_t n){
    io_fixture *f=p;f->sends++;br_flow_session *a=&f->adapter;
    if(run!=a->run||sr!=a->session_run||ticket!=f->flow.ticket||ep!=a->epoch||gen!=a->generation)f->dirty++;
    br_discovery *d=&f->transport.discovery;
    if(br_wire_decode(data,n,BR_FROM_SPEAKER,ep,payload,f,&d->packet)!=BR_WIRE_OK)f->dirty++;
    memset(&d->packet,0,sizeof(d->packet));
    f->hash=hash(data,n);recurse(f);
    return f->send_rc;
}
static void event(void *p,uint64_t run,uint64_t ticket,const br_operation *op,int ev){
    io_fixture *f=p;f->events++;f->event=ev;
    if(run!=f->flow.run||ticket!=f->flow.ticket)f->dirty++;
    if(ev==BR_OP_READY&&(!op->completed||!op->response.count))f->dirty++;
    if(ev==BR_OP_ERROR&&(!op->error||!op->response.count))f->dirty++;
    recurse(f);
}
size_t io_size(void){return sizeof(io_fixture);}
size_t io_adapter_size(void){return sizeof(br_flow_session);}
int io_init(io_fixture *f,const void *caps,size_t n){
    memset(f,0,sizeof(*f));f->send_rc=1;
    if(session_start(&f->transport,7,100,caps,n)!=1||session_begin(&f->transport,91,100,0)!=1)return -1;
    return br_flow_session_init(&f->adapter,&f->flow,&f->transport.session,f->wire,sizeof(f->wire),
        (br_flow_session_io){f,send_frame,event});
}
int io_begin(io_fixture *f,const br_flow_definition *d,const br_flow_binding *b,size_t n,
              uint64_t run,uint64_t now,const char *source,const char *wake){
    return br_flow_begin(&f->flow,run,now,d,b,n,"fixture",source,wake,&f->transport.discovery.scratch);
}
int io_bind(io_fixture *f,uint64_t run,uint64_t sr,uint64_t ep,uint64_t gen){
    return br_flow_session_bind(&f->adapter,run,sr,ep,gen);
}
int io_dispatch(io_fixture *f,uint64_t run,uint64_t ticket,uint64_t now,const char *command){
    return br_flow_session_dispatch(&f->adapter,run,ticket,now,command);
}
int io_receive(io_fixture *f,uint64_t run,uint64_t ticket,uint64_t now,const void *data,size_t n){
    return br_flow_session_receive(&f->adapter,run,ticket,now,data,n);
}
int io_poll(io_fixture *f,uint64_t run,uint64_t now,int preempt){return br_flow_session_poll(&f->adapter,run,now,preempt);}
int io_clear(io_fixture *f){return br_flow_session_clear(&f->adapter);}
int io_output(io_fixture *f,void *out,size_t cap,size_t *n){return br_flow_output(&f->flow,&f->transport.discovery.scratch,out,cap,n);}
int io_closed_release(io_fixture *f,uint64_t run,uint64_t ep,unsigned slot,uint64_t gen){
    return br_session_release_closed(&f->transport.session,run,ep,slot,gen);
}
int io_close_ticket(io_fixture *f,uint64_t run,uint64_t ep,unsigned slot,uint64_t gen){
    return br_session_close_ticket(&f->transport.session,run,ep,slot,gen);
}
int io_close(io_fixture *f){return br_session_close(&f->transport.session,91,7);}
int io_heartbeat(io_fixture *f,uint64_t now){return br_discovery_heartbeat(&f->transport.discovery,7,now);}
int io_replace(io_fixture *f,uint64_t ep,uint64_t now){return br_discovery_begin(&f->transport.discovery,ep,now);}
int io_connect(io_fixture *f,uint64_t ep,uint64_t now,const void *caps,size_t n){
    return session_connect(&f->transport,ep,now,caps,n);
}
int io_session_begin(io_fixture *f,uint64_t run,uint64_t now){return session_begin(&f->transport,run,now,0);}
static int io_checkpoint(void *p,const br_flow *flow,unsigned ev){
    io_fixture *f=p;(void)flow;
    if(ev<5)f->checkpoints[ev]++;
    return 1;
}
int io_checkpoint_set(io_fixture *f){return br_flow_set_session_checkpoint(&f->flow,
    f->flow.run,io_checkpoint,f);}
void io_option(io_fixture *f,unsigned key,int v){
    if(key==0)f->send_rc=v;
    if(key==1)f->transport.reaped=v;
    if(key==2)f->reenter=v;
    if(key==3)f->transport.reenter=v;
    if(key==4)br_caps_forget(&f->transport.discovery.caps);
    if(key==5)f->transport.proof_fault=v;
}
uint64_t io_get(io_fixture *f,unsigned key){
    switch(key){case 0:return f->flow.status;case 1:return f->sends;case 2:return f->events;
    case 3:return (uint64_t)f->event;case 4:return f->adapter.active;case 5:return f->transport.session.live;
    case 6:return f->transport.session.owned;case 7:return f->transport.closes;case 8:return f->transport.reaps;
    case 9:return f->transport.session.count;case 10:return f->flow.index;case 11:return f->hash;
    case 12:return (uint64_t)f->reentered;case 13:return f->dirty;case 14:return f->transport.proof_run;
    case 15:return f->transport.proof_epoch;case 16:return (uint64_t)f->transport.reentered;
    case 17:return f->flow.now_ms;case 18:return f->adapter.bound;case 19:return f->transport.discovery.epoch;
    case 20:return f->flow.last_ticket;case 21:return f->flow.after_drain;
    case 22:return f->transport.session.run;case 23:return f->transport.session.epoch;
    case 24:return f->transport.discovery.business_used;
    case 25:return f->checkpoints[BR_FLOW_REAPED];
    case 26:return f->checkpoints[BR_FLOW_SUCCESS];
    }return 0;
}
const char *io_text(io_fixture *f,unsigned key){
    if(key==0)return f->flow.error;
    if(key==1)return f->transport.proof_command;
    if(key==2)return f->transport.proof_task;
    return NULL;
}
int io_clean(io_fixture *f){
    for(size_t i=0;i<sizeof(f->wire);i++)if(f->wire[i])return 0;
    return session_clean(&f->transport);
}
#ifdef FLOW_SESSION_IO_SANITIZE_MAIN
#include <assert.h>
#include <stdio.h>
static io_fixture state;static unsigned char caps[8192],wire[8240];
static const br_flow_binding query={"query",{BR_FLOW_LITERAL,"\"test\"",NULL,NULL}};
static const br_flow_binding choice={"index",{BR_FLOW_LITERAL,"1",NULL,NULL}};
static const br_flow_step steps[]={
    {.id="one",.action="demo.search",.params=&query,.param_count=1},
    {.id="two",.action="demo.choose",.params=&choice,.param_count=1}};
static const br_flow_definition def={steps,1,NULL};static size_t caps_n;
static void prime(void){
    assert(io_init(&state,caps,caps_n)==1);assert(io_begin(&state,&def,NULL,0,1,100,"local",NULL)==1);
    assert(io_bind(&state,1,91,7,5)==1);
}
int main(void){
    FILE *file=fopen(FLOW_SESSION_IO_CAPS,"rb");assert(file);caps_n=fread(caps,1,sizeof(caps),file);fclose(file);
    const char ready[]="{\"kind\":\"result\",\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"task_id\":\"one\",\"text\":\"ok\"}";
    size_t n=sizeof(ready)-1;memset(wire,0,48);wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;wire[6]=32;
    wire[8]=(unsigned char)n;wire[9]=(unsigned char)(n>>8);wire[16]=7;wire[24]=5;memcpy(wire+48,ready,n);
    prime();assert(io_dispatch(&state,1,1,100,"01939000-0000-7000-8000-000000000001")==BR_FLOW_WAIT);
    assert(io_receive(&state,1,1,101,wire,48+n)==BR_FLOW_DRAINING);assert(io_poll(&state,1,102,0)==BR_FLOW_DONE);
    for(size_t i=0;i<n+48;i++){
        prime();assert(io_dispatch(&state,1,1,100,"01939000-0000-7000-8000-000000000001")==BR_FLOW_WAIT);
        (void)io_receive(&state,1,1,101,wire,i);assert(io_clean(&state));
        prime();assert(io_dispatch(&state,1,1,100,"01939000-0000-7000-8000-000000000001")==BR_FLOW_WAIT);
        unsigned char old=wire[i];wire[i]^=128;(void)io_receive(&state,1,1,101,wire,48+n);wire[i]=old;assert(io_clean(&state));
    }
    for(int rc=-1;rc<=2;rc++)if(rc!=1){
        prime();io_option(&state,0,rc);io_option(&state,1,0);
        assert(io_dispatch(&state,1,1,100,"01939000-0000-7000-8000-000000000001")==BR_FLOW_DRAINING);
        assert(io_poll(&state,1,101,0)==BR_FLOW_DRAINING);io_option(&state,1,1);
        assert(io_poll(&state,1,102,0)==BR_FLOW_FAILED);assert(io_clean(&state));
    }
    prime();assert(io_dispatch(&state,1,1,100,"01939000-0000-7000-8000-000000000001")==BR_FLOW_WAIT);
    io_option(&state,1,0);assert(io_close(&state)==BR_OP_CLOSED);
    assert(io_connect(&state,8,102,caps,caps_n)==1);
    assert(io_session_begin(&state,92,102)==BR_OP_INVALID);
    assert(io_poll(&state,1,103,0)==BR_FLOW_DRAINING);
    assert(state.transport.session.owned&&state.transport.session.run==91&&state.transport.discovery.epoch==8);
    io_option(&state,1,1);assert(io_poll(&state,1,104,0)==BR_FLOW_FAILED);
    assert(io_clear(&state)==1);assert(io_session_begin(&state,92,104)==1);assert(io_clean(&state));
    /* Real session -> actual adapter -> original checkpoint admission under
     * ASan/UBSan, including final and nonfinal success drains. */
    const int proofs[]={0,1,-1,2};
    for(unsigned count=1;count<=2;count++)for(unsigned fault=1;fault<=4;fault++)
        for(unsigned p=0;p<sizeof proofs/sizeof *proofs;p++){
            br_flow_definition d={steps,count,NULL};
            assert(io_init(&state,caps,caps_n)==1);
            assert(io_begin(&state,&d,NULL,0,1,100,"local",NULL)==1);
            assert(io_bind(&state,1,91,7,5)==1);assert(io_checkpoint_set(&state)==1);
            assert(io_dispatch(&state,1,1,100,"01939000-0000-7000-8000-000000000001")==BR_FLOW_WAIT);
            assert(io_receive(&state,1,1,101,wire,48+n)==BR_FLOW_DRAINING);
            io_option(&state,1,proofs[p]);io_option(&state,5,(int)fault);
            assert(io_poll(&state,1,102,0)==BR_FLOW_DRAINING);
            assert(state.transport.session.owned&&!state.transport.session.live&&state.adapter.active);
            assert(!state.checkpoints[BR_FLOW_REAPED]&&state.checkpoints[BR_FLOW_SUCCESS]==1);
            assert(io_dispatch(&state,1,2,103,"01939000-0000-7000-8000-000000000002")==-1);
            io_option(&state,5,0);io_option(&state,1,0);
            assert(io_poll(&state,1,104,0)==BR_FLOW_DRAINING);
            io_option(&state,1,-1);assert(io_poll(&state,1,105,0)==BR_FLOW_DRAINING);
            io_option(&state,1,2);assert(io_poll(&state,1,106,0)==BR_FLOW_DRAINING);
            io_option(&state,1,1);assert(io_poll(&state,1,107,0)==BR_FLOW_CANCELLED);
            assert(!state.adapter.active&&!state.transport.session.owned&&state.sends==1);
            assert(!state.checkpoints[BR_FLOW_REAPED]&&io_clean(&state));
            if(fault==2)assert(state.transport.discovery.epoch==8);
        }
    puts("flow session IO sanitize: pass");return 0;
}
#endif
