/* LX06_TEST_FIXTURE_ONLY: actual driver/session/store, injected owner only. */
#define _GNU_SOURCE
#include "ctl_flow_driver_fixture.c"
#include "../../../../runtime/dialogue-core/bridge/flow_session_log.h"
#include "../../../../runtime/dialogue-core/bridge/flow_journal.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
static unsigned fail_sync;
int __real_fsync(int);
int __wrap_fsync(int fd){if(fail_sync&&!--fail_sync)return -1;return __real_fsync(fd);}
typedef struct {
    df_fixture core;br_flow_session_log log;br_store store;
    unsigned char work[BR_FLOW_SESSION_LOG_BYTES];
    int dir,proof,reenter,attempted,recursive;
} sl_fixture;
_Static_assert(sizeof(sl_fixture)<=262144,"actual full driver plus identity log budget");
static sl_fixture t;
static br_flow_session_log loaded;
static unsigned char caps_bytes[8192],wire_bytes[8240],saved_bytes[1536];static size_t caps_size;
static const br_flow_binding query={"query",{BR_FLOW_LITERAL,"\"test\"",NULL,NULL}};
static const br_flow_binding choice={"index",{BR_FLOW_JSON,NULL,"one","index"}};
static const br_flow_step steps[]={ {.id="one",.action="demo.search",.params=&query,.param_count=1},
    {.id="two",.action="demo.choose",.params=&choice,.param_count=1} };
static const br_flow_definition def={steps,2,NULL};
static const br_flow_definition *active_def=&def;
static char cmds[16][37],step_ids[16][8];static br_flow_step max_steps[16];
static br_ctl_flow_event envelope(unsigned kind,uint64_t now){
    br_ctl_flow_event e={.kind=kind,.now_ms=now};df_envelope(&t.core,&e);return e;
}
static int tick(uint64_t now){br_ctl_flow_event e=envelope(BR_DRIVER_TICK,now);return df_apply(&t.core,&e);}
static int log_owner(void *p,const br_flow_session_log_binding *b){
    sl_fixture *s=p;
    if(s->reenter){
        s->attempted++;const br_flow_session_log *v=(void *)1;
        s->recursive=br_flow_session_log_recovery(&s->log,&v);assert(!v);
        assert(br_flow_session_log_attach(&s->log,&s->core.core.core.adapter)==-1);
        assert(br_flow_session_log_checkpoint(&s->log,&s->core.core.core.flow,BR_FLOW_PREPARE)==-1);
        assert(br_flow_session_poll(&s->core.core.core.adapter,1,UINT64_MAX,1)==-1);
        br_ctl_flow_event e={.kind=BR_DRIVER_OFFICIAL,.now_ms=UINT64_MAX,.enabled=1};
        df_envelope(&s->core,&e);assert(df_apply(&s->core,&e)==-1);
    }
    if(b->ctl_run!=91||b->cycle!=1||b->job!=1)return 0;
    return s->proof;
}
static br_flow_session_log_binding original(void){
    br_flow_session_log_binding b={.run=1,.session_run=91,.epoch=7,.generation=5,
        .ctl_run=91,.cycle=1,.job=1,.count=(unsigned)active_def->count,.source=BR_LOG_LOCAL};
    strcpy(b.script,"fixture");memset(b.flow_sha256,'d',64);memset(b.revision,'a',64);
    memset(b.definition_sha256,'b',64);memset(b.inputs_sha256,'c',64);return b;
}
static void erased(void){
    for(unsigned i=0;i<sizeof(t.work);i++)assert(!t.work[i]);
    assert(cf_clean(&t.core.core));
}
static int load_binding(br_flow_session_log_binding *b){
    return br_flow_session_log_open(&loaded,&t.store,b,t.work,sizeof(t.work),log_owner,&t);
}
static int load(void){br_flow_session_log_binding b=original();int rc=load_binding(&b);erased();return rc;}
static void reopen(void){br_store_close(&t.store);assert(!br_store_open_flow(&t.store,t.dir));}
static void prime(const char *directory,int attach){
    memset(&t,0,sizeof(t));t.proof=1;t.dir=open(directory,O_RDONLY|O_DIRECTORY);assert(t.dir>=0);
    assert(!br_store_open_flow(&t.store,t.dir));assert(df_init(&t.core,caps_bytes,caps_size)==1);
    br_ctl_flow_event e=envelope(BR_DRIVER_BARGE,101);e.next_cycle=1;assert(df_apply(&t.core,&e)==BR_CTL_QUIET);
    assert(tick(102)==BR_CTL_WINDOW);
    unsigned char ack[48]={'D','C','G','1',1,0,39,0};ack[16]=7;ack[24]=5;ack[32]=1;
    e=envelope(BR_DRIVER_FENCE,102);e.data=ack;e.length=48;assert(df_apply(&t.core,&e)==3);
    br_ctl_route r={.kind=BR_CTL_FLOW,.flow=active_def};
    e=envelope(BR_DRIVER_ROUTE,103);e.route=&r;assert(df_apply(&t.core,&e)==BR_CTL_RELEASE);
    assert(tick(104)==BR_CTL_WORK);
    br_flow_session_log_binding b=original();
    assert(!br_flow_session_log_open(&t.log,&t.store,&b,t.work,sizeof(t.work),log_owner,&t));
    if(attach)assert(br_flow_session_log_attach(&t.log,&t.core.core.core.adapter)==1);
    erased();
}
static int dispatch(unsigned i){
    br_ctl_flow_event e=envelope(BR_DRIVER_DISPATCH,104+i*3);e.ticket=i+1;e.command=cmds[i];
    int rc=df_apply(&t.core,&e);erased();return rc;
}
static int ready(unsigned i){
    char json[256];int n=snprintf(json,sizeof(json),"{\"kind\":\"result\",\"command_id\":\"%s\","
        "\"task_id\":\"task-%u\",\"text\":\"synthetic\",\"json\":{\"index\":1}}",cmds[i],i+1);
    memset(wire_bytes,0,48);wire_bytes[0]='D';wire_bytes[1]='C';wire_bytes[2]='G';wire_bytes[3]='1';
    wire_bytes[4]=1;wire_bytes[6]=32;wire_bytes[8]=(unsigned char)n;wire_bytes[9]=(unsigned char)((unsigned)n>>8);
    wire_bytes[16]=7;wire_bytes[24]=5;memcpy(wire_bytes+48,json,(size_t)n);
    br_ctl_flow_event e=envelope(BR_DRIVER_RECEIVE,105+i*3);e.ticket=i+1;e.data=wire_bytes;e.length=48+(size_t)n;
    int rc=df_apply(&t.core,&e);erased();return rc;
}
static void first(void){
    assert(dispatch(0)==BR_FLOW_WAIT);assert(t.log.phase==BR_FLOW_PREPARE);
    assert(ready(0)==BR_FLOW_DRAINING);assert(t.log.phase==BR_FLOW_SUCCESS);
    assert(tick(106)==BR_CTL_WORK);assert(t.log.phase==BR_FLOW_REAPED);
}
static void behavior(void){
    first();assert(dispatch(1)==BR_FLOW_WAIT);
    assert(t.log.index==1&&t.log.steps[0].ticket==1&&t.log.steps[1].ticket==2);
    assert(strstr((char *)t.core.core.core.flow.request,"\"index\":1"));
    assert(ready(1)==BR_FLOW_DRAINING);assert(tick(109)==BR_CTL_WORK);
    assert(t.core.core.core.flow.status==BR_FLOW_DONE&&t.log.phase==BR_FLOW_REAPED);
    assert(t.core.core.core.transport.session.count==2);assert(!t.core.core.core.dirty);
    reopen();assert(load()==1);assert(loaded.readonly&&loaded.index==1);
    const br_flow_session_log *out=NULL;assert(br_flow_session_log_recovery(&loaded,&out)==1&&out==&loaded);
    assert(br_flow_session_log_attach(&loaded,&t.core.core.core.adapter)==-1);
    assert(br_flow_session_log_checkpoint(&loaded,&t.core.core.core.flow,BR_FLOW_REAPED)==-1);
}
static void fault(unsigned event,unsigned which){
    if(event!=BR_FLOW_SESSION_LOG_BOUND)assert(dispatch(0)==BR_FLOW_WAIT);
    if(event==BR_FLOW_REAPED)assert(ready(0)==BR_FLOW_DRAINING);
    fail_sync=which;
    if(event==BR_FLOW_SESSION_LOG_BOUND)assert(br_flow_session_log_attach(&t.log,&t.core.core.core.adapter)==-1);
    else if(event==BR_FLOW_SUCCESS){assert(ready(0)==BR_FLOW_DRAINING);assert(tick(106)==BR_CTL_CLOSED);
        assert(t.core.core.core.flow.status==BR_FLOW_FAILED&&!t.core.core.core.transport.session.live);}
    else assert(tick(106)==BR_CTL_WORK);
    assert(t.log.blocked&&t.store.poisoned==(which==2));erased();reopen();
    assert(load()==(event==BR_FLOW_SESSION_LOG_BOUND&&which==1?0:1));
    if(event!=BR_FLOW_SESSION_LOG_BOUND)assert(loaded.phase==
        (event==BR_FLOW_SUCCESS?(which==1?BR_FLOW_PREPARE:BR_FLOW_SUCCESS):
                               (which==1?BR_FLOW_SUCCESS:BR_FLOW_REAPED)));
}
static void mismatch(unsigned key){
    assert(dispatch(0)==BR_FLOW_WAIT);br_flow_session_log_binding b=original();
    switch(key){case 0:b.script[0]='x';break;case 1:b.flow_sha256[0]='e';break;case 2:b.revision[0]='d';break;
    case 3:b.definition_sha256[0]='d';break;case 4:b.inputs_sha256[0]='d';break;case 5:b.run++;break;
    case 6:b.session_run++;break;case 7:b.epoch++;break;case 8:b.generation++;break;case 9:b.ctl_run++;break;
    case 10:b.cycle++;break;case 11:b.job++;break;case 12:b.count++;break;default:b.source=BR_LOG_OFFICIAL;break;}
    assert(load_binding(&b)==-1&&loaded.blocked);erased();
}
static void corrupt(void){
    first();assert(dispatch(1)==BR_FLOW_WAIT);size_t n=0;
    assert(br_store_read(&t.store,saved_bytes,sizeof(saved_bytes),&n)==1&&n==543);
    /* Outer store recomputes its checksum: exercise the schema, not only CRC. */
    for(size_t i=0;i<n;i++){
        assert(!br_store_write(&t.store,saved_bytes,i));assert(load()==-1);
        unsigned char old=saved_bytes[i];saved_bytes[i]^=128;
        assert(!br_store_write(&t.store,saved_bytes,n));(void)load();saved_bytes[i]=old;
    }
    /* Validly encoded but semantically forbidden duplicate ticket/UUID. */
    memcpy(saved_bytes+453+45,saved_bytes+453,45);assert(!br_store_write(&t.store,saved_bytes,n));assert(load()==-1);
}
static void cases(unsigned mode){
    if(mode==0)behavior();
    else if(mode==1){assert(load()==1);assert(loaded.phase==BR_FLOW_SESSION_LOG_BOUND&&loaded.readonly);}
    else if(mode>=2&&mode<=7)fault(mode<4?BR_FLOW_SESSION_LOG_BOUND:mode<6?BR_FLOW_SUCCESS:BR_FLOW_REAPED,mode%2?2:1);
    else if(mode==8||mode==9){
        fail_sync=mode==8?1:2;assert(dispatch(0)==BR_FLOW_FAILED);assert(!t.core.core.core.sends);
        assert(t.log.blocked&&t.store.poisoned==(mode==9));reopen();assert(load()==1);
        assert(loaded.phase==(mode==8?BR_FLOW_SESSION_LOG_BOUND:BR_FLOW_PREPARE));
    }else if(mode>=10&&mode<24)mismatch(mode-10);
    else if(mode==24){
        assert(dispatch(0)==BR_FLOW_WAIT);t.core.core.core.transport.reaped=0;assert(ready(0)==BR_FLOW_DRAINING);
        (void)tick(106);assert(t.log.phase==BR_FLOW_SUCCESS);reopen();assert(load()==1);
        assert(loaded.phase==BR_FLOW_SUCCESS&&loaded.readonly);assert(t.core.core.core.sends==1);
    }else if(mode==25){
        assert(dispatch(0)==BR_FLOW_WAIT);br_ctl_flow_event e=envelope(BR_DRIVER_OFFICIAL,105);e.enabled=1;
        (void)df_apply(&t.core,&e);assert(t.log.phase==BR_FLOW_PREPARE);reopen();assert(load()==1);
    }else if(mode==26)corrupt();
    else if(mode==27){t.reenter=1;assert(dispatch(0)==BR_FLOW_WAIT);assert(t.attempted&&t.recursive==-1&&!t.log.blocked);}
    else if(mode>=28&&mode<=30){t.proof=mode==28?0:mode==29?2:-1;assert(dispatch(0)==BR_FLOW_FAILED);assert(!t.core.core.core.sends);}
    else if(mode==31){
        assert(dispatch(0)==BR_FLOW_WAIT);t.core.core.core.send_rc=0;
        assert(ready(0)==BR_FLOW_DRAINING);assert(tick(106)==BR_CTL_WORK);
        assert(dispatch(1)==BR_FLOW_DRAINING);assert(t.log.phase==BR_FLOW_PREPARE&&t.log.index==1);
        (void)tick(108);assert(t.core.core.core.sends==2);reopen();assert(load()==1);
    }else if(mode==32){
        first();t.core.core.core.transport.session.generation=6;
        assert(dispatch(1)==BR_FLOW_FAILED);assert(t.core.core.core.sends==1&&t.log.blocked);
    }else if(mode==33){
        br_flow *f=&t.core.core.core.flow;
        assert(br_flow_set_checkpoint(f,1,br_flow_session_log_checkpoint,&t.log)==-1);
        assert(br_flow_set_session_checkpoint(f,1,br_flow_session_log_checkpoint,&t.log)==-1);
        assert(br_flow_session_log_checkpoint(&t.log,f,BR_FLOW_NOT_SENT)==-1&&t.log.blocked);
    }else if(mode==34){
        assert(dispatch(0)==BR_FLOW_WAIT);br_flow *f=&t.core.core.core.flow;
        f->status=BR_FLOW_NEXT;assert(br_flow_session_log_checkpoint(&t.log,f,BR_FLOW_PREPARE)==1);f->status=BR_FLOW_WAIT;
        assert(t.core.core.core.sends==1);assert(ready(0)==BR_FLOW_DRAINING);
    }else if(mode==35){
        assert(dispatch(0)==BR_FLOW_WAIT);assert(load()==1);const br_flow_session_log *out=(void *)1;
        t.proof=2;assert(br_flow_session_log_recovery(&loaded,&out)==-1&&!out);assert(loaded.readonly);
    }else if(mode==36){
        unsigned char old[4]={1,0,0,0};assert(!br_store_write(&t.store,old,4));assert(load()==-1);
        assert(br_flow_session_log_attach(&loaded,&t.core.core.core.adapter)==-1);
        size_t n=0;assert(br_store_read(&t.store,saved_bytes,sizeof(saved_bytes),&n)==1&&n==4&&!memcmp(old,saved_bytes,4));
    }else if(mode==37){
        br_store duplicate;assert(br_store_open_flow(&duplicate,t.dir)==-1);
    }else if(mode==38){
        br_flow_session_log_binding b=original();b.cycle=0;assert(load_binding(&b)==-1);
        b=original();b.source=0;assert(load_binding(&b)==-1);b=original();b.count=17;assert(load_binding(&b)==-1);
    }else if(mode==39){
        t.core.core.core.flow.session_generation++;assert(dispatch(0)==-1);assert(!t.core.core.core.sends);
    }else if(mode==40){
        for(unsigned i=0;i<16;i++){
            assert(dispatch(i)==BR_FLOW_WAIT);assert(ready(i)==BR_FLOW_DRAINING);
            assert(tick(106+i*3)==BR_CTL_WORK);assert(t.log.phase==BR_FLOW_REAPED&&t.log.index==i);
        }
        assert(t.core.core.core.flow.status==BR_FLOW_DONE&&t.core.core.core.sends==16);
        reopen();assert(load()==1);assert(loaded.index==15&&loaded.readonly);
        size_t n=0;assert(br_store_read(&t.store,saved_bytes,sizeof(saved_bytes),&n)==1&&n==1173);
    }else if(mode==41){
        first();size_t n=0;assert(br_store_read(&t.store,saved_bytes,sizeof(saved_bytes),&n)==1);
        assert(!memmem(saved_bytes,n,"synthetic",9)&&!memmem(saved_bytes,n,"json",4)&&!memmem(saved_bytes,n,"index",5));
    }else if(mode==42){
        assert(dispatch(0)==BR_FLOW_WAIT);br_flow *f=&t.core.core.core.flow;
        assert(br_flow_session_log_checkpoint(&t.log,f,BR_FLOW_REAPED)==-1&&t.log.blocked);
        assert(t.core.core.core.sends==1);assert(load()==1&&loaded.phase==BR_FLOW_PREPARE);
    }else if(mode==43){
        first();br_ctl_flow_event e=envelope(BR_DRIVER_DISPATCH,107);e.ticket=1;e.command=cmds[0];
        br_flow_session_log before=t.log;assert(df_apply(&t.core,&e)==-1);assert(!memcmp(&before,&t.log,sizeof(before)));
    }else if(mode==44){
        const br_flow_session_log *out=(void *)1;
        assert(br_flow_session_log_recovery(&t.log,&out)==-1&&!out);
        assert(br_flow_set_session_checkpoint(&t.core.core.core.flow,2,br_flow_session_log_checkpoint,&t.log)==-1);
    }else if(mode==45){
        unsigned char existing[4]={1,0,0,0};assert(!br_store_write(&t.store,existing,4));
        assert(br_flow_session_log_attach(&t.log,&t.core.core.core.adapter)==-1&&t.log.blocked);
        size_t n=0;assert(br_store_read(&t.store,saved_bytes,sizeof(saved_bytes),&n)==1&&n==4);
        assert(!memcmp(saved_bytes,existing,4)&&!t.core.core.core.flow.checkpoint&&!t.core.core.core.sends);
    }else if(mode==46){
        t.reenter=1;assert(br_flow_session_log_attach(&t.log,&t.core.core.core.adapter)==1);
        assert(t.attempted&&t.recursive==-1&&!t.log.blocked);assert(dispatch(0)==BR_FLOW_WAIT);
    }else if(mode>=47&&mode<79){
        unsigned m=mode-47,index=m/16,fault=(m%16)/4+1;
        const int proofs[]={0,1,-1,2};
        if(index)first();
        assert(dispatch(index)==BR_FLOW_WAIT);assert(ready(index)==BR_FLOW_DRAINING);
        t.core.core.core.transport.proof_fault=(int)fault;
        t.core.core.core.transport.reaped=proofs[m%4];
        (void)tick(106+index*3);
        assert(!t.core.core.core.transport.session.live);
        assert(t.core.core.core.flow.status!=BR_FLOW_NEXT&&t.core.core.core.flow.status!=BR_FLOW_DONE);
        assert(t.log.phase==BR_FLOW_SUCCESS&&t.log.index==index);
        assert(t.core.core.core.sends==(int)index+1&&!t.core.core.counts[5]);
        /* Crash/reopen preserves the last actual success, never inventing a
         * reaped checkpoint or resending the still-original command. */
        reopen();assert(load()==1&&loaded.readonly&&loaded.phase==BR_FLOW_SUCCESS);
        assert(loaded.index==index&&loaded.binding.epoch==7&&loaded.binding.generation==5);
        assert(!strcmp(loaded.steps[index].command,cmds[index]));
        const br_flow_session_log *out=NULL;
        assert(br_flow_session_log_recovery(&loaded,&out)==1&&out==&loaded);
        assert(br_flow_session_log_attach(&loaded,&t.core.core.core.adapter)==-1);
        assert(t.core.core.core.sends==(int)index+1);
        if(fault==2)assert(t.core.core.core.transport.discovery.epoch==8);
    }else assert(0);
}
int main(int argc,char **argv){
    assert(argc==4);FILE *f=fopen(argv[3],"rb");assert(f);caps_size=fread(caps_bytes,1,sizeof(caps_bytes),f);fclose(f);
    unsigned mode=(unsigned)strtoul(argv[2],NULL,10);
    for(unsigned i=0;i<16;i++){
        (void)snprintf(cmds[i],sizeof(cmds[i]),"01939000-0000-7000-8000-%012u",i+1);
        (void)snprintf(step_ids[i],sizeof(step_ids[i]),"step%u",i+1);
        max_steps[i]=(br_flow_step){.id=step_ids[i],.action="demo.search",.params=&query,.param_count=1};
    }
    br_flow_definition max_def={max_steps,16,NULL};if(mode==40)active_def=&max_def;
    prime(argv[1],mode!=2&&mode!=3&&mode!=45&&mode!=46);cases(mode);
    br_store_close(&t.store);close(t.dir);puts("fixed session identity log: pass");return 0;
}
