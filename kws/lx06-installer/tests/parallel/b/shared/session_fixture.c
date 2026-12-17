/* LX06_TEST_FIXTURE_ONLY: actual session/caps/operation; injected A/K6 proof. */
#include "../../../../runtime/dialogue-core/bridge/session.h"
#include "../../../../runtime/dialogue-core/bridge/result_fingerprint.h"
#include <string.h>
typedef struct {
    br_discovery discovery;br_session session;
    int receipt,reaped,closes,receipts,reaps,reenter,reentered,proof_fault;
    uint64_t proof_run,proof_epoch;char proof_command[37],proof_task[129];
} fixture;
static int proof(fixture *f,int receipt,uint64_t run,uint64_t ep,const char *c,const char *t){
    f->proof_run=run;f->proof_epoch=ep;memcpy(f->proof_command,c,37);memcpy(f->proof_task,t,129);
    if(f->reenter)f->reentered=br_session_close(&f->session,run,ep);
    /* Inject loss discovered by the original owner DURING its proof lookup.
     * Not permission for production callbacks to mutate another owner. */
    switch(f->proof_fault){
    case 1:br_caps_forget(&f->discovery.caps);break;
    case 2:(void)br_discovery_begin(&f->discovery,ep+1,f->discovery.now_ms);break;
    case 3:br_discovery_close(&f->discovery);break;
    case 4:f->discovery.describing=1;break;
    }
    if(receipt){f->receipts++;return f->receipt;}f->reaps++;return f->reaped;
}
static int receipt(void *p,uint64_t run,uint64_t ep,const char *c,const char *t){return proof(p,1,run,ep,c,t);}
static int reaped(void *p,uint64_t run,uint64_t ep,const char *c,const char *t){return proof(p,0,run,ep,c,t);}
static void closed(void *p,uint64_t run,uint64_t ep){fixture *f=p;f->closes++;f->proof_run=run;f->proof_epoch=ep;
    if(f->reenter)f->reentered=br_session_close(&f->session,run,ep);
}
size_t session_fixture_size(void){return sizeof(fixture);}
size_t session_state_size(void){return sizeof(br_session);}
int session_fingerprint(fixture *f,const void *data,size_t n,void *out){
    if(br_json_parse(&f->discovery.scratch,data,n)!=1)return -1;
    br_result_fingerprint(&f->discovery.scratch,out);
    memset(&f->discovery.scratch,0,sizeof f->discovery.scratch);return 1;
}
void session_hash(const void *data,size_t n,size_t chunk,void *out){
    br_result_hash hash;br_result_hash_init(&hash);const unsigned char *p=data;
    if(!chunk)chunk=n?n:1;
    while(n){size_t take=n<chunk?n:chunk;br_result_hash_add(&hash,p,take);p+=take;n-=take;}
    br_result_hash_finish(&hash,out);
}
int session_connect(fixture *f,uint64_t epoch,uint64_t now,const void *caps,size_t n){
    if(br_discovery_begin(&f->discovery,epoch,now)!=1||br_discovery_authenticated(&f->discovery,epoch,now)!=1)return -1;
    dc_wire_packet *p=&f->discovery.packet; /* actual discovery decoder installs caps */
    p->header=(dc_wire_header){.magic=DC_WIRE_MAGIC,.version=1,.type=32,.epoch=epoch,.length=(uint32_t)n};
    unsigned char wire[8240]; /* nonproduction fixture stack */
    if(n>8192)return -1;
    memset(wire,0,48);wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;wire[6]=32;
    wire[8]=(unsigned char)n;wire[9]=(unsigned char)(n>>8);
    for(unsigned i=0;i<8;i++)wire[16+i]=(unsigned char)(epoch>>(i*8));
    memcpy(wire+48,caps,n);
    return br_discovery_receive(&f->discovery,epoch,now,wire,48+n)==BR_DISC_CAPS?1:-1;
}
int session_start(fixture *f,uint64_t epoch,uint64_t now,const void *caps,size_t n){
    memset(f,0,sizeof(*f));f->receipt=f->reaped=1;return session_connect(f,epoch,now,caps,n);
}
int session_begin(fixture *f,uint64_t run,uint64_t now,unsigned missing){
    br_session_io io={f,receipt,reaped,closed};if(missing==1)io.receipt=NULL;if(missing==2)io.reaped=NULL;if(missing==3)io.close=NULL;
    return br_session_begin(&f->session,&f->discovery,run,now,io);
}
int session_prepare(fixture *f,uint64_t run,uint64_t ep,uint64_t gen,uint64_t now,const void *data,size_t n,
    void *out,size_t cap,size_t *written){return br_session_prepare(&f->session,run,ep,gen,now,data,n,out,cap,written);}
int session_receive(fixture *f,uint64_t run,uint64_t ep,uint64_t now,const void *data,size_t n){
    return br_session_receive(&f->session,run,ep,now,data,n);
}
int session_poll(fixture *f,uint64_t run,uint64_t ep,uint64_t now){return br_session_poll(&f->session,run,ep,now);}
int session_release(fixture *f,uint64_t run,uint64_t ep,uint64_t now){return br_session_release(&f->session,run,ep,now);}
int session_ledger(fixture *f,uint64_t run,uint64_t ep,uint64_t now){return br_session_ledger(&f->session,run,ep,now);}
int session_close(fixture *f,uint64_t run,uint64_t ep){return br_session_close(&f->session,run,ep);}
/* Actual local probe plus exact Wire PONG through the session, not a fabricated
 * timestamp. Only this synthetic peer helper changes a PING into its reply. */
int session_heartbeat(fixture *f,uint64_t now){
    unsigned char wire[64];size_t n=0;
    if(br_discovery_probe(&f->discovery,f->session.epoch,now,wire,sizeof(wire),&n)!=1)return -1;
    wire[6]=BR_WIRE_PONG;return br_session_receive(&f->session,f->session.run,f->session.epoch,now,wire,n);
}
int session_replace(fixture *f,uint64_t ep,uint64_t now){return br_discovery_begin(&f->discovery,ep,now);}
int session_legacy(fixture *f,const void *data,size_t n){
    br_operation op;br_operation_init(&op,&f->discovery);unsigned char wire[8240];size_t written;
    return br_operation_prepare(&op,f->discovery.epoch,f->discovery.now_ms,data,n,wire,sizeof(wire),&written);
}
int session_compete(fixture *f,uint64_t now){
    br_session other;br_session_init(&other);
    return br_session_begin(&other,&f->discovery,99,now,(br_session_io){f,receipt,reaped,closed});
}
void session_option(fixture *f,unsigned key,int value){
    switch(key){case 0:f->receipt=value;break;case 1:f->reaped=value;break;case 2:f->reenter=value;break;
    case 3:br_caps_forget(&f->discovery.caps);break;case 4:f->discovery.describing=value;break;
    case 5:f->proof_fault=value;break;}
}
uint64_t session_get(fixture *f,unsigned key){
    br_session *s=&f->session;br_operation *o=&s->operation;
    switch(key){case 0:return s->live;case 1:return s->count;case 2:return s->owned;case 3:return s->terminal;
    case 4:return s->ended;case 5:return o->pending;case 6:return o->acked;case 7:return o->confirmed_audio;
    case 8:return s->generation;case 9:return o->timeout_ms;case 10:return o->started_ms;
    case 11:return f->discovery.now_ms;case 12:return f->discovery.heartbeat_ms;case 13:return f->discovery.business_used;
    case 14:return f->closes;case 15:return f->receipts;case 16:return f->reaps;case 17:return (uint64_t)f->reentered;
    case 18:return f->proof_run;case 19:return f->proof_epoch;case 20:return f->discovery.epoch;case 21:return o->completed;
    }return 0;
}
const char *session_text(fixture *f,unsigned key){switch(key){case 0:return f->session.error;
    case 1:return (const char *)f->session.operation.response.raw;case 2:return f->proof_command;case 3:return f->proof_task;
    }return NULL;
}
int session_clean(fixture *f){
    const unsigned char *p=(const unsigned char *)&f->discovery.scratch;
    for(size_t i=0;i<sizeof(f->discovery.scratch);i++)if(p[i])return 0;
    p=(const unsigned char *)&f->discovery.packet;for(size_t i=0;i<sizeof(f->discovery.packet);i++)if(p[i])return 0;
    return 1;
}
#ifdef SESSION_SANITIZE_MAIN
#include <assert.h>
#include <stdio.h>
static fixture state;
static unsigned char caps[8192],wire[8240],out[8240];
static const char request[]="{\"action\":\"demo.search\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"script_id\":\"fixture\",\"wake_source\":\"local\",\"params\":{\"query\":\"test\"}}";
static size_t caps_n;
static void empty(void){assert(session_start(&state,7,100,caps,caps_n)==1);assert(session_begin(&state,1,100,0)==1);}
static void prime(void){empty();
    size_t n=0;assert(session_prepare(&state,1,7,5,100,request,sizeof(request)-1,out,sizeof(out),&n)==1);}
static int control_extra(unsigned type,unsigned command,const char *task,const char *status,uint64_t now,unsigned extra){
    char body[512];int count=snprintf(body,sizeof body,
        "{\"command_id\":\"01939000-0000-7000-8000-%012x\",\"task_id\":\"%s\","
        "\"state\":\"%s\",\"kind\":\"result\",\"code\":\"unsupported\",\"extra\":%u}",command,task,status,extra);
    assert(count>0&&(size_t)count<sizeof body);
    size_t n=(size_t)count;memset(wire,0,48);wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;
    wire[6]=(unsigned char)type;wire[8]=(unsigned char)n;wire[9]=(unsigned char)(n>>8);
    wire[16]=7;wire[24]=5;memcpy(wire+48,body,n);
    int rc=session_receive(&state,1,7,now,wire,48+n);assert(session_clean(&state));return rc;
}
static int control_message(unsigned type,unsigned command,const char *task,const char *status,uint64_t now){
    return control_extra(type,command,task,status,now,0);
}
int main(void){
    FILE *file=fopen(SESSION_CAPS,"rb");assert(file);caps_n=fread(caps,1,sizeof(caps),file);fclose(file);
    const char ready[]="{\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"task_id\":\"fixture-task\",\"kind\":\"result\"}";
    size_t n=sizeof(ready)-1;memset(wire,0,48);wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;wire[6]=32;
    wire[8]=(unsigned char)n;wire[9]=(unsigned char)(n>>8);wire[16]=7;wire[24]=5;memcpy(wire+48,ready,n);
    prime();assert(session_receive(&state,1,7,101,wire,48+n)==BR_OP_READY);
    for(size_t i=0;i<48+n;i++){
        prime();(void)session_receive(&state,1,7,101,wire,i);assert(session_clean(&state));
        prime();unsigned char old=wire[i];wire[i]=(unsigned char)(i*79);(void)session_receive(&state,1,7,101,wire,48+n);
        wire[i]=old;assert(session_clean(&state));
    }
    for(size_t i=0;i<sizeof(request)-1;i++){
        empty();size_t written=99;assert(session_prepare(&state,1,7,5,100,request,i,out,sizeof(out),&written)==BR_OP_INVALID);
        assert(written==99);assert(session_clean(&state));
    }
    /* New ACK/task-identity rules with the actual decoder and owner counters:
     * pending, terminal, released, and retired while a second command owns IO. */
    for(unsigned phase=0;phase<4;phase++){
        for(unsigned conflict=0;conflict<9;conflict++){
            prime();assert(control_message(6,1,"fixture-task","started",101)==BR_OP_ACK);
            for(unsigned repeat=0;repeat<32;repeat++){
                assert(control_message(6,1,"fixture-task","started",102)==BR_OP_NONE);
                assert(state.session.owned&&!state.session.terminal&&!state.receipts&&!state.reaps&&!state.closes);
                assert(!state.session.operation.last_event&&state.session.operation.started_ms==100);
            }
            if(phase)assert(control_message(32,1,"fixture-task","started",103)==BR_OP_READY);
            if(phase>=2)assert(session_release(&state,1,7,104)==1);
            if(phase==3){
                char next[sizeof request];memcpy(next,request,sizeof next);
                char *last=strstr(next,"8000-");assert(last);last[16]='2';
                size_t written=0;assert(session_prepare(&state,1,7,5,105,next,sizeof next-1,out,sizeof out,&written)==1);
            }
            unsigned reaps=(unsigned)state.reaps;
            if(!conflict){
                assert(control_message(6,1,"fixture-task","started",106)==BR_OP_NONE);
                assert(!state.closes&&state.session.live);
            }else{
                unsigned types[]={6,32,40,44};unsigned type=types[(conflict-1)%4];
                const char *task=conflict<=4?"other-task":"fixture-task";
                const char *status=conflict<=4?"started":"ready";
                /* Wrong state matters to GRANT only; other late controls
                 * still require exact task, not full content equivalence. */
                if(conflict>4&&type!=6)task="other-task";
                assert(control_message(type,1,task,status,106)==BR_OP_CLOSED);
                assert(state.closes==1&&!state.session.live);
                assert(state.session.owned==(phase!=2));
            }
            assert((unsigned)state.reaps==reaps&&!state.receipts);
        }
    }
    /* Terminal evidence is retained through release and a following OPEN.
     * Same original identity with changed content/type must close, not drop. */
    for(unsigned phase=0;phase<3;phase++)for(unsigned type=32;type<=40;type+=8){
        for(unsigned conflict=0;conflict<3;conflict++){
            prime();assert(control_message(6,1,"fixture-task","started",100)==BR_OP_ACK);
            assert(control_message(type,1,"fixture-task","started",101)==(type==32?BR_OP_READY:BR_OP_ERROR));
            if(phase)assert(session_release(&state,1,7,102)==1);
            if(phase==2){
                char next[sizeof request];memcpy(next,request,sizeof next);strstr(next,"8000-")[16]='2';
                size_t written=0;assert(session_prepare(&state,1,7,5,103,next,sizeof next-1,out,sizeof out,&written)==1);
            }
            int reaps=state.reaps;
            for(unsigned repeat=0;repeat<32;repeat++)
                assert(control_message(type,1,"fixture-task","started",104)==BR_OP_NONE);
            unsigned replay=conflict==2?(type==32?40:32):type;
            int rc=control_message(replay,1,"fixture-task",conflict==1?"changed":"started",105);
            assert(rc==(conflict?BR_OP_CLOSED:BR_OP_NONE));assert(state.closes==(int)!!conflict);
            assert(state.reaps==reaps&&!state.receipts&&state.session.owned==(phase!=1));
        }
    }
    /* Full immutable GRANT payload, mutable STATE, and late first GRANT.
     * Four original ownership phases, observed/late baseline, same/conflict.
     * No new receipt/reap/terminal/audio authority from any duplicate. */
    for(unsigned phase=0;phase<4;phase++)for(unsigned late=0;late<2;late++){
        if(late&&!phase)continue;
        for(unsigned conflict=0;conflict<2;conflict++){
            prime();
            if(!late)assert(control_extra(6,1,"fixture-task","started",101,1)==BR_OP_ACK);
            if(!phase){
                assert(control_extra(44,1,"fixture-task","stage-one",102,2)==BR_OP_PROGRESS);
                assert(control_extra(44,1,"fixture-task","stage-two",103,3)==BR_OP_PROGRESS);
                assert(state.session.operation.pending&&!state.session.terminal&&!state.session.operation.confirmed_audio);
            }else assert(control_message(32,1,"fixture-task","started",103)==BR_OP_READY);
            if(phase>=2)assert(session_release(&state,1,7,104)==1);
            if(phase==3){
                char next[sizeof request];memcpy(next,request,sizeof next);strstr(next,"8000-")[16]='2';
                size_t written=0;assert(session_prepare(&state,1,7,5,105,next,sizeof next-1,out,sizeof out,&written)==1);
            }
            int reaps=state.reaps,acked=state.session.operation.acked;
            for(unsigned repeat=0;repeat<64;repeat++){
                assert(control_extra(6,1,"fixture-task","started",106,1)==BR_OP_NONE);
                assert(!state.closes&&!state.receipts&&state.reaps==reaps);
                assert(state.session.operation.acked==acked&&!state.session.operation.last_event);
                assert(state.session.owned==(phase!=2));
            }
            assert(control_extra(6,1,"fixture-task","started",107,conflict?2:1)==
                (conflict?BR_OP_CLOSED:BR_OP_NONE));
            assert(state.closes==(int)conflict&&state.reaps==reaps&&!state.receipts);
            assert(state.session.owned==(phase!=2));
        }
    }
    /* Full 8192B valid JSON, deepest valid nesting and dense token sets use
     * the same nonrecursive implementation under ASan/UBSan. */
    unsigned char hash[32],other[32];
    memset(out,'x',8192);out[0]='"';out[8191]='"';
    assert(session_fingerprint(&state,out,8192,hash)==1);out[8190]='y';
    assert(session_fingerprint(&state,out,8192,other)==1);assert(memcmp(hash,other,32));
    memset(out,'[',64);out[64]='0';memset(out+65,']',64);
    assert(session_fingerprint(&state,out,129,hash)==1);
    out[0]='[';for(unsigned i=0;i<4095;i++){out[2*i+1]='0';out[2*i+2]=',';}out[8190]=']';
    assert(session_fingerprint(&state,out,8191,hash)==1);
    /* Proof lookup loss with exact original Wire identity: sync success,
     * sync failure and actual oneway+GRANT+receipt, not a synthetic terminal. */
    unsigned char oneway_caps[8192];size_t oneway_n;
    file=fopen(SESSION_ONEWAY_CAPS,"rb");assert(file);
    oneway_n=fread(oneway_caps,1,sizeof oneway_caps,file);fclose(file);
    const int proofs[]={0,1,-1,2};
    for(unsigned mode=0;mode<3;mode++)for(unsigned fault=1;fault<=4;fault++)
        for(unsigned p=0;p<sizeof proofs/sizeof *proofs;p++){
            assert(session_start(&state,7,100,mode==2?oneway_caps:caps,mode==2?oneway_n:caps_n)==1);
            assert(session_begin(&state,1,100,0)==1);
            size_t size=0;
            assert(session_prepare(&state,1,7,5,100,request,sizeof request-1,out,sizeof out,&size)==1);
            assert(control_message(6,1,"fixture-task","started",101)==BR_OP_ACK);
            if(mode<2)assert(control_message(mode?40:32,1,"fixture-task","started",102)==
                (mode?BR_OP_ERROR:BR_OP_READY));
            state.proof_fault=(int)fault;
            if(mode==2){state.receipt=proofs[p];assert(session_ledger(&state,1,7,103)==BR_OP_CLOSED);}
            else{state.reaped=proofs[p];assert(session_release(&state,1,7,103)==BR_OP_CLOSED);}
            assert(!state.session.live&&state.session.owned&&state.closes==1);
            assert(state.session.terminal==(mode<2));
            if(fault==2)assert(state.discovery.epoch==8);
            state.proof_fault=0;
            for(unsigned q=0;q<sizeof proofs/sizeof *proofs;q++)if(proofs[q]!=1){
                state.reaped=proofs[q];
                int rc=br_session_release_closed(&state.session,1,7,0,5);
                assert(rc==(proofs[q]==0?0:-1)&&state.session.owned);
            }
            state.reaped=1;
            assert(br_session_release_closed(&state.session,1,7,0,5)==1&&!state.session.owned);
            if(fault==2)assert(state.discovery.epoch==8);
            assert(session_clean(&state));
        }
    puts("session sanitize: pass");return 0;
}
#endif
