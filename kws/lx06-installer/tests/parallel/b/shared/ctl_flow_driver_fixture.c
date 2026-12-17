/* LX06_TEST_FIXTURE_ONLY: actual serial driver over original joint fixture. */
#include "ctl_flow_fixture.c"
#include "../../../../runtime/dialogue-core/bridge/ctl_flow_driver.h"
typedef struct {
    cf_fixture core;br_ctl_flow_driver driver;
    int reenter,reentered,attempts;
} df_fixture;
_Static_assert(sizeof(df_fixture)<=262144,"actual driver combination budget");
static void df_attempt(df_fixture *j,int key){
    if(j->reenter!=key)return;
    br_ctl_flow_event e={.kind=BR_DRIVER_OFFICIAL,.run=j->driver.run,.epoch=j->driver.epoch,
        .cycle=j->core.ctl.cycle,.job=j->core.ctl.job,.generation=j->core.fence.generation,
        .now_ms=UINT64_MAX,.enabled=1};
    j->attempts++;j->reentered=br_ctl_flow_driver_apply(&j->driver,&e);
}
static int df_send(void *p,uint64_t run,uint64_t sr,uint64_t ticket,uint64_t ep,uint64_t gen,const void *data,size_t n){
    df_fixture *j=p;
    df_attempt(j,1);
    return cf_send(&j->core,run,sr,ticket,ep,gen,data,n);
}
static void df_event(void *p,uint64_t run,uint64_t ticket,const br_operation *op,int ev){
    df_fixture *j=p;df_attempt(j,2);cf_event(&j->core,run,ticket,op,ev);
}
static int df_reaped(void *p,uint64_t run,uint64_t ep,const char *cmd,const char *task){
    df_fixture *j=p;df_attempt(j,3);return cf_command_reaped(&j->core,run,ep,cmd,task);
}
static int df_control(void *p,unsigned type,uint64_t ep){
    df_fixture *j=p;df_attempt(j,4);return cf_control(&j->core,type,ep);
}
size_t df_size(void){return sizeof(df_fixture);}
int df_init(df_fixture *j,const void *data,size_t n){
    memset(j,0,sizeof(*j));if(cf_init(&j->core,data,n)!=1)return -1;
    j->core.core.adapter.io=(br_flow_session_io){j,df_send,df_event};
    j->core.core.transport.session.io.reaped=df_reaped;
    j->core.ctl.io.control=df_control;
    return br_ctl_flow_driver_init(&j->driver,&j->core.adapter,100);
}
int df_apply(df_fixture *j,const br_ctl_flow_event *e){return br_ctl_flow_driver_apply(&j->driver,e);}
int df_reinit(df_fixture *j,uint64_t now){
    br_ctl_flow_driver tmp;return br_ctl_flow_driver_init(&tmp,&j->core.adapter,now);
}
void df_option(df_fixture *j,unsigned key,int value){
    if(key==99)j->reenter=value;else cf_option(&j->core,key,value);
}
uint64_t df_get(df_fixture *j,unsigned key){
    if(key==99)return (uint64_t)j->reentered;
    if(key==98)return (uint64_t)j->attempts;
    if(key==97)return j->driver.now_ms;
    if(key==96)return sizeof(br_ctl_flow_event);
    if(key==95)return sizeof(br_ctl_route);
    if(key==94)return sizeof(br_ctl_flow_driver);
    return cf_get(&j->core,key);
}
int df_envelope(df_fixture *j,br_ctl_flow_event *e){
    e->run=j->driver.run;e->epoch=j->driver.epoch;e->cycle=j->core.ctl.cycle;
    e->job=j->core.ctl.job;e->generation=j->core.fence.generation;return 1;
}
#ifdef CTL_FLOW_DRIVER_SANITIZE_MAIN
#include <assert.h>
#include <stdio.h>
static df_fixture ds,snapshot;
static unsigned char driver_caps[8192],driver_wire[8240];static size_t driver_caps_n;
static const br_flow_binding driver_query={"query",{BR_FLOW_LITERAL,"\"test\"",NULL,NULL}};
static const br_flow_step driver_steps[]={{.id="one",.action="demo.search",.params=&driver_query,.param_count=1}};
static const br_flow_definition driver_definition={driver_steps,1,NULL};
static br_ctl_flow_event make_event(int kind,uint64_t now){
    br_ctl_flow_event e={.kind=kind,.now_ms=now};df_envelope(&ds,&e);return e;
}
static int driver_tick(uint64_t now){br_ctl_flow_event e=make_event(BR_DRIVER_TICK,now);return df_apply(&ds,&e);}
static void driver_prime(void){
    assert(df_init(&ds,driver_caps,driver_caps_n)==1);
    br_ctl_flow_event e=make_event(BR_DRIVER_BARGE,101);e.next_cycle=1;assert(df_apply(&ds,&e)==BR_CTL_QUIET);
    assert(driver_tick(102)==BR_CTL_WINDOW);
    unsigned char ack[48]={'D','C','G','1',1,0,39,0};ack[16]=7;ack[24]=5;ack[32]=1;
    e=make_event(BR_DRIVER_FENCE,102);e.data=ack;e.length=sizeof(ack);assert(df_apply(&ds,&e)==3);
    br_ctl_route r={.kind=BR_CTL_FLOW,.flow=&driver_definition};
    e=make_event(BR_DRIVER_ROUTE,103);e.route=&r;assert(df_apply(&ds,&e)==BR_CTL_RELEASE);
    assert(driver_tick(104)==BR_CTL_WORK);ds.reenter=1;
    e=make_event(BR_DRIVER_DISPATCH,104);e.ticket=1;e.command="01939000-0000-7000-8000-000000000001";
    assert(df_apply(&ds,&e)==BR_FLOW_WAIT);assert(ds.attempts==1&&ds.reentered==-1&&ds.driver.now_ms==104);
}
int main(void){
    FILE *f=fopen(CTL_FLOW_DRIVER_CAPS,"rb");assert(f);
    driver_caps_n=fread(driver_caps,1,sizeof(driver_caps),f);fclose(f);
    const char ready[]="{\"kind\":\"result\",\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"task_id\":\"one\",\"text\":\"ok\"}";
    size_t n=sizeof(ready)-1;memset(driver_wire,0,48);
    driver_wire[0]='D';driver_wire[1]='C';driver_wire[2]='G';driver_wire[3]='1';driver_wire[4]=1;driver_wire[6]=32;
    driver_wire[8]=(unsigned char)n;driver_wire[9]=(unsigned char)(n>>8);driver_wire[16]=7;driver_wire[24]=5;
    memcpy(driver_wire+48,ready,n);driver_prime();
    br_ctl_flow_event e=make_event(BR_DRIVER_RECEIVE,105);e.ticket=1;e.data=driver_wire;e.length=48+n;
    assert(df_apply(&ds,&e)==BR_FLOW_DRAINING);assert(driver_tick(106)==BR_CTL_WORK);
    e=make_event(BR_DRIVER_FINISH,107);assert(df_apply(&ds,&e)==BR_CTL_WORK_DRAIN);
    assert(driver_tick(108)==BR_CTL_RESUMING);
    for(size_t i=0;i<48+n;i++){
        driver_prime();e=make_event(BR_DRIVER_RECEIVE,105);e.ticket=1;e.data=driver_wire;e.length=i;
        (void)df_apply(&ds,&e);assert(cf_clean(&ds.core));(void)driver_tick(106);
        driver_prime();e=make_event(BR_DRIVER_RECEIVE,105);e.ticket=1;e.data=driver_wire;e.length=48+n;
        unsigned char old=driver_wire[i];driver_wire[i]^=128;(void)df_apply(&ds,&e);
        driver_wire[i]=old;assert(cf_clean(&ds.core));(void)driver_tick(106);
    }
    for(int proof=-1;proof<=2;proof++)if(proof!=1){
        driver_prime();df_option(&ds,10,proof);e=make_event(BR_DRIVER_OFFICIAL,105);e.enabled=1;
        assert(df_apply(&ds,&e)==BR_CTL_DRAINING);assert(driver_tick(106)==BR_CTL_DRAINING);
        assert(ds.core.core.transport.session.owned);df_option(&ds,10,1);assert(driver_tick(107)==BR_CTL_CLOSED);
        e=make_event(BR_DRIVER_CLEAR,108);assert(df_apply(&ds,&e)==1);assert(cf_clean(&ds.core));
    }
    driver_prime();memcpy(&snapshot,&ds,sizeof(ds));
    for(unsigned i=1;i<=11;i++){
        e=make_event((int)i,UINT64_MAX);e.run++;e.enabled=1;e.ticket=1;
        assert(df_apply(&ds,&e)==-1);assert(!memcmp(&ds,&snapshot,sizeof(ds)));
    }
    puts("ctl flow driver sanitize: pass");return 0;
}
#endif
