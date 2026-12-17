/* LX06_TEST_FIXTURE_ONLY: real scheduler/operation/disk K6; injected A owner. */
#define _GNU_SOURCE
#include "../../../../runtime/dialogue-core/bridge/schedule_run.h"
#include "../../../../runtime/dialogue-core/bridge/result_delivery.h"
#include <string.h>
static int sync_fail_at,sync_calls;
int __real_fsync(int);
int __wrap_fsync(int fd){if(sync_fail_at&&++sync_calls==sync_fail_at)return -1;return __real_fsync(fd);}
typedef struct { br_schedule s;br_schedule_record records[32];br_store store;int fail; } saved;
typedef struct {
    saved scripts[5];br_schedule_workspace workspace;
    br_schedule_runner runner;br_discovery discovery;br_operation op;
    br_store inbox_store;br_inbox inbox;br_json row;br_result result;
    int acquire,send,reaped,associated,acquires,sends,closes,sync_allowed;
    unsigned char sent[8240];size_t sent_length;
} fixture;
static int read_state(void *p,void *data,size_t cap,size_t *n){return br_store_read(&((saved *)p)->store,data,cap,n);}
static int write_state(void *p,const void *data,size_t n){saved *s=p;return s->fail?-1:br_store_write(&s->store,data,n);}
static int acquire(void *p,uint64_t run){(void)run;fixture *f=p;f->acquires++;return f->acquire;}
static int send_wire(void *p,uint64_t run,uint64_t epoch,const void *data,size_t n){
    (void)run;(void)epoch;fixture *f=p;f->sends++;memcpy(f->sent,data,n);f->sent_length=n;return f->send;
}
static void close_owned(void *p,uint64_t run,uint64_t epoch,uint64_t now){
    (void)run;(void)now;fixture *f=p;f->closes++;
    if(f->op.epoch==epoch)br_operation_abort(&f->op);
}
static int reaped(void *p,uint64_t run,uint64_t epoch){(void)run;(void)epoch;return ((fixture *)p)->reaped;}
static int associate(void *p,const br_result *r){(void)r;return ((fixture *)p)->associated;}
static int sync_associate(void *p,const br_result *r){
    return ((fixture *)p)->sync_allowed&&(r->origin==1||r->origin==2)&&!strcmp(r->local.script,"first")&&
        !strcmp(r->local.revision,"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")&&
        !strcmp(r->local.task,"one");
}
size_t fixture_size(void){return sizeof(fixture);}
size_t fixture_runner_size(void){return sizeof(br_schedule_runner);}
static br_schedule_run_io io(fixture *f){return (br_schedule_run_io){f,acquire,send_wire,close_owned,reaped};}
int fixture_register(fixture *f,int kind){
    br_schedule *ss[5];for(unsigned i=0;i<5;i++)ss[i]=&f->scripts[i].s;
    if(kind==1)ss[1]=ss[0];
    if(kind==2){f->scripts[0].s.count=17;f->scripts[1].s.count=16;}
    return br_schedule_runner_init(&f->runner,io(f),&f->op,ss,kind==3?5:2);
}
int fixture_init(fixture *f,int a,int b,const br_schedule_task *ta,size_t na,const br_schedule_task *tb,size_t nb){
    static const char rev[]="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    memset(f,0,sizeof(*f));f->acquire=f->send=f->reaped=f->associated=f->sync_allowed=1;
    sync_fail_at=sync_calls=0;
    for(unsigned i=0;i<5;i++)f->scripts[i].store.directory=f->scripts[i].store.lock=-1;
    f->inbox_store.directory=f->inbox_store.lock=-1;
    int dirs[2]={a,b};const br_schedule_task *ts[2]={ta,tb};size_t ns[2]={na,nb};
    for(unsigned i=0;i<2;i++){
        saved *s=f->scripts+i;
        if(br_store_open_schedule(&s->store,dirs[i])||
           br_schedule_init(&s->s,(br_schedule_io){s,read_state,write_state},i?"second":"first",rev,ts[i],ns[i],
               s->records,32,&f->workspace)!=1)return -1;
    }
    if(br_store_open(&f->inbox_store,a)||br_inbox_open_sync(&f->inbox,&f->inbox_store,associate,sync_associate,f)!=0)return -1;
    return fixture_register(f,0);
}
void fixture_close(fixture *f){for(unsigned i=0;i<5;i++)br_store_close(&f->scripts[i].store);br_store_close(&f->inbox_store);}
int fixture_reconcile(fixture *f,unsigned i){return i<2?br_schedule_reconciled(&f->scripts[i].s):-1;}
int fixture_caps(fixture *f,uint64_t epoch,uint64_t mono,const void *data,size_t n){
    if(br_discovery_begin(&f->discovery,epoch,mono)!=1||br_discovery_authenticated(&f->discovery,epoch,mono)!=1||
       br_caps_accept(&f->discovery.caps,epoch,32,data,n)!=1)return -1;
    f->discovery.phase=BR_DISC_READY;br_operation_init(&f->op,&f->discovery);return 1;
}
int fixture_poll(fixture *f,int trusted,int64_t wall,uint64_t mono,int idle){
    br_schedule_candidate c={99,99};int rc=br_schedule_runner_poll(&f->runner,trusted,wall,mono,idle,&c);
    return rc==1?(int)(1+c.script*32+c.slot):rc;
}
int fixture_start(fixture *f,uint64_t run,unsigned script,unsigned slot,uint64_t epoch,uint64_t mono,
                  const char *uuid,const char *rev,const char *id,const void *data,size_t n){
    return br_schedule_runner_start(&f->runner,run,(br_schedule_candidate){script,slot},epoch,uuid,mono,
        &(br_schedule_command){rev,id,data,n});
}
int fixture_receive(fixture *f,uint64_t run,uint64_t epoch,uint64_t mono,const void *data,size_t n){
    return br_schedule_runner_receive(&f->runner,run,epoch,mono,data,n);
}
int fixture_result(fixture *f,uint64_t run,int live,uint64_t connection,uint64_t wall,int trusted,const void *data,size_t n){
    if(br_json_parse(&f->row,data,n)!=1)return BR_INVALID;
    if(!br_delivery_decode(&f->row,1,&f->result))return BR_INVALID;
    int rc=br_schedule_runner_result(&f->runner,run,&f->result,&f->inbox,live,connection,wall,trusted);
    memset(&f->row,0,sizeof(f->row));memset(&f->result,0,sizeof(f->result));return rc;
}
int fixture_tick(fixture *f,uint64_t run,uint64_t mono,int preempt){return br_schedule_runner_tick(&f->runner,run,mono,preempt);}
int fixture_notice(fixture *f,uint64_t run,uint64_t mono,uint64_t wall,int trusted){return br_schedule_runner_timeout_notice(&f->runner,run,mono,&f->inbox,wall,trusted);}
int fixture_finish(fixture *f,uint64_t run,int proof){return br_schedule_runner_finish(&f->runner,run,proof);}
int fixture_sync(fixture *f,uint64_t run,uint64_t wall,int trusted){return br_schedule_runner_sync(&f->runner,run,&f->inbox,wall,trusted);}
int fixture_sync_policy(fixture *f,uint64_t run,uint64_t wall,int trusted,int policy){return br_schedule_runner_sync_policy(&f->runner,run,&f->inbox,wall,trusted,(enum br_speech_policy)policy);}
int fixture_result_policy(fixture *f,uint64_t run,int live,uint64_t connection,uint64_t wall,int trusted,const void *data,size_t n,int policy){
    if(br_json_parse(&f->row,data,n)!=1||!br_delivery_decode(&f->row,1,&f->result))return BR_INVALID;
    int rc=br_schedule_runner_result_policy(&f->runner,run,&f->result,&f->inbox,live,connection,wall,trusted,(enum br_speech_policy)policy);
    memset(&f->row,0,sizeof(f->row));memset(&f->result,0,sizeof(f->result));return rc;
}
int fixture_resume(fixture *f,uint64_t run){return br_schedule_runner_resume_receipt(&f->runner,run,&f->inbox);}
int fixture_take(fixture *f,uint64_t wall,int trusted,int idle){return br_inbox_take(&f->inbox,wall,trusted,idle,&f->result);}
int fixture_play_finish(fixture *f,int status){return br_inbox_finish(&f->inbox,&f->result,(enum br_result_state)status);}
const char *fixture_play_text(fixture *f){return f->result.text;}
const char *fixture_play_speech(fixture *f){const char *text=NULL;return br_inbox_speech(&f->inbox,&f->result,&text)==1?text:NULL;}
void fixture_sync_allowed(fixture *f,int allowed){f->sync_allowed=allowed;}
void fixture_sync_fault(fixture *f,int at){(void)f;sync_fail_at=at;sync_calls=0;}
int fixture_legacy_open(fixture *f){return br_inbox_open(&f->inbox,&f->inbox_store,associate,f);}
void fixture_invalidate_response(fixture *f){(void)br_operation_receive(&f->op,99,UINT64_MAX,NULL,0);}
int fixture_local_probe(fixture *f,int change){
    if(!f->inbox.count)return -9;
    br_result *v=&f->result;*v=f->inbox.rows[0].result;
    if(change==1)v->epoch++;
    if(change==2)v->command_id[35]='2';
    if(change==3)strcpy(v->text,"changed");
    if(change==4)strcpy(v->task_id,"fake-remote");
    if(change==5)return br_inbox_receive(&f->inbox,v,1,7,1794362401000,1,1,60);
    if(change==6)v->local.serial++;
    if(change==7)v->local.revision[0]='z';
    if(change==8)v->local.task[0]='.';
    if(change==9)v->command_id[14]='4';
    int rc=br_inbox_sync_receive(&f->inbox,v,1794362401000,1,1,60);
    memset(v,0,sizeof(*v));return rc;
}
size_t fixture_inbox_size(void){return sizeof(br_inbox);}
int fixture_recover(fixture *f,uint64_t run,unsigned script,unsigned slot,uint64_t mono){return br_schedule_runner_recover(&f->runner,run,script,slot,mono);}
void fixture_io(fixture *f,int a,int s,int r,int assoc){f->acquire=a;f->send=s;f->reaped=r;f->associated=assoc;}
void fixture_fail(fixture *f,unsigned script,int flag){f->scripts[script].fail=flag;}
int fixture_clean(fixture *f){for(unsigned i=0;i<sizeof(f->runner.wire);i++)if(f->runner.wire[i])return 0;return 1;}
int64_t fixture_get(fixture *f,unsigned key,unsigned script){
    switch(key){case 0:return f->runner.status;case 1:return f->sends;case 2:return f->closes;case 3:return f->acquires;
    case 4:return f->scripts[script].s.records[0].phase;case 5:return (int64_t)f->scripts[script].s.owned;
    case 6:return f->inbox.count;case 7:return f->inbox.count?f->inbox.rows[0].state:0;
    case 8:return f->scripts[script].s.blocked;case 9:return (int64_t)f->runner.serial;
    case 10:return (int64_t)f->scripts[script].s.records[0].epoch;
    case 11:return f->inbox.count?f->inbox.rows[0].result.origin:0;
    case 12:return f->inbox.count?br_result_valid(&f->inbox.rows[0].result):0;
    case 13:return f->inbox_store.poisoned;default:return -1;}
}
const char *fixture_request(fixture *f){return (const char *)f->sent+48;}
#ifdef SCHEDULE_RUN_SANITIZE_MAIN
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
static const char caps[]={"{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
    "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},"
    "\"ops\":[{\"name\":\"search\",\"params\":{},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}"};
static const char open_body[]={"{\"action\":\"demo.search\",\"params\":{},\"script_id\":\"first\",\"epoch\":7,"
    "\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"wake_source\":\"scheduled\"}"};
static const char uuid[]="01939000-0000-7000-8000-000000000001";
static const char rev[]="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
static const br_schedule_task tasks[]={ {.id="one",.calendar={.kind=BR_CAL_DAILY,.first_minute=600,.last_minute=600},
    .enabled=1,.grace_s=3600,.announce_ttl_s=86400,.seed=123} };
static void prime(fixture *f,int a,int b){
    (void)unlinkat(a,"schedule.v1",0);(void)unlinkat(b,"schedule.v1",0);
    assert(fixture_init(f,a,b,tasks,1,tasks,1)==1);
    assert(fixture_reconcile(f,0)==1&&fixture_reconcile(f,1)==1);
    assert(fixture_caps(f,7,100,caps,strlen(caps))==1);
    assert(fixture_poll(f,1,INT64_C(1794362400000),100,1)==1);
}
int main(void){
    br_schedule_runner *r=calloc(1,sizeof(*r));assert(r);
    br_operation *op=calloc(1,sizeof(*op));assert(op);
    br_schedule *ss[2]={NULL,NULL};br_schedule_run_io empty={0};
    assert(br_schedule_runner_init(r,empty,op,ss,2)==-1);
    br_json *d=calloc(1,sizeof(*d));br_result *result=calloc(1,sizeof(*result));assert(d&&result);
    const char row[]="{\"kind\":\"result\",\"task_id\":\"t\",\"command_id\":\"c\",\"epoch\":7,\"app_version\":\"1\",\"hook_version\":\"1\",\"text\":\"synthetic\"}";
    unsigned char bytes[sizeof(row)];size_t n=strlen(row);
    for(size_t i=0;i<n;i++){
        if(br_json_parse(d,row,i)==1)(void)br_delivery_decode(d,1,result);
        memcpy(bytes,row,n);bytes[i]^=0x80;
        if(br_json_parse(d,bytes,n)==1)(void)br_delivery_decode(d,1,result);
    }
    char dir_a[]="/tmp/lx06-run-a-XXXXXX",dir_b[]="/tmp/lx06-run-b-XXXXXX";
    assert(mkdtemp(dir_a)&&mkdtemp(dir_b));
    int a=open(dir_a,O_RDONLY|O_DIRECTORY),b=open(dir_b,O_RDONLY|O_DIRECTORY);assert(a>=0&&b>=0);
    fixture *f=calloc(1,sizeof(*f));assert(f);unsigned char body[sizeof(open_body)];
    for(size_t i=0;i<strlen(open_body);i++){
        prime(f,a,b);(void)fixture_start(f,1,0,0,7,100,uuid,rev,"one",open_body,i);
        assert(fixture_clean(f));assert(!f->sends);fixture_close(f);
        memcpy(body,open_body,sizeof(open_body));body[i]^=0x80;
        prime(f,a,b);(void)fixture_start(f,1,0,0,7,100,uuid,rev,"one",body,strlen(open_body));
        assert(fixture_clean(f));assert(!f->sends);fixture_close(f);
    }
    prime(f,a,b);assert(fixture_start(f,1,0,0,7,100,uuid,rev,"one",open_body,strlen(open_body))==BR_RUN_WAIT);
    assert(f->sends==1&&fixture_clean(f));
    assert(fixture_notice(f,99,UINT64_MAX,INT64_C(1794362406000),1)==BR_INVALID);
    assert(fixture_notice(f,1,5099,INT64_C(1794362406000),1)==BR_INVALID);
    assert(fixture_notice(f,1,5100,INT64_C(1794362406000),1)==BR_ACCEPTED_SILENT);
    assert(f->runner.status==BR_RUN_UNKNOWN&&f->inbox.rows[0].result.origin==2);
    assert(fixture_resume(f,1)==0);fixture_close(f);free(f);
    const char *names[]={"schedule.v1","schedule.lock","result-inbox.lock","result-inbox.v1"};
    for(unsigned i=0;i<4;i++){(void)unlinkat(a,names[i],0);(void)unlinkat(b,names[i],0);}
    close(a);close(b);assert(!rmdir(dir_a)&&!rmdir(dir_b));
    free(result);free(d);free(op);free(r);puts("schedule runner sanitize: pass");return 0;
}
#endif
