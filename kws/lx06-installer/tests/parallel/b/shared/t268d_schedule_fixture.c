/* LX06_TEST_FIXTURE_ONLY: actual fixed A objects, TLS profile, original three
 * stores/K6. All provenance/activity/reap facts below are explicit HOST models.
 * No production retained recovery, NFC or resource arbitration is claimed. */
#define _GNU_SOURCE
#include "../../../../runtime/dialogue-core/bridge/object_schedule.h"
#include "../../../../runtime/dialogue-core/bridge/schedule_owner.h"
#include "../../../../runtime/dialogue-core/bridge/profile.h"
#include <assert.h>
#include <fcntl.h>
#include <openssl/sha.h>
#include <signal.h>
#include <time.h>
#include <unistd.h>
typedef struct {
    struct eo_owner *so,*fo;struct eo_origin ss,fs;
    br_object_schedule config;br_object_flow definition;
    br_schedule schedule;br_schedule_record records[32];br_schedule_workspace sw;
    br_schedule_runner runner;br_flow flow;br_session session;br_discovery discovery;
    br_flow_session adapter;br_flow_session_log log;br_flow_owner_store owner;
    br_schedule_session coordinator;
    br_store schedule_store,log_store,owner_store,inbox_store;
    br_inbox inbox;br_result scratch;
    unsigned char wire[BR_FLOW_SESSION_WIRE],log_wire[BR_FLOW_SESSION_LOG_BYTES];
    br_profile *profile;struct eo_clock clock;
    int directory,acquired,reap,sends,closes,refuse,fail_at,fsyncs,acquire_ok;
} model;
static model *fault_model;
int __real_fsync(int);
int __wrap_fsync(int fd){
    if(fault_model&&fault_model->fail_at&&++fault_model->fsyncs==fault_model->fail_at)return -1;
    return __real_fsync(fd);
}
static uint64_t now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static void sha(char out[65],const void *p,size_t n){
    static const char h[]="0123456789abcdef";unsigned char d[32];assert(SHA256(p,n,d));
    for(unsigned i=0;i<32;i++){out[i*2]=h[d[i]>>4];out[i*2+1]=h[d[i]&15];}out[64]=0;
}
static int nfc(void *p,const char *s){(void)p;(void)s;return 1;}
static int read_schedule(void *p,void *b,size_t c,size_t *n){return br_store_read(&((model *)p)->schedule_store,b,c,n);}
static int write_schedule(void *p,const void *b,size_t n){return br_store_write(&((model *)p)->schedule_store,b,n);}
static int acquire(void *p,uint64_t run){model *m=p;(void)run;if(!m->acquire_ok)return 0;m->acquired=1;return 1;}
static int no_send(void *p,uint64_t r,uint64_t e,const void *b,size_t n){(void)p;(void)r;(void)e;(void)b;(void)n;assert(0);return -1;}
static void close_global(void *p,uint64_t r,uint64_t e,uint64_t t){
    model *m=p;(void)r;(void)t;m->closes++;br_profile_close(m->profile,1,e);
}
static int reaped_global(void *p,uint64_t r,uint64_t e){model *m=p;(void)r;(void)e;return m->reap&&!m->session.live&&!m->session.owned;}
static int ledger(void *p,const br_result *r){(void)p;(void)r;return 0;}
static int synchronous(void *p,const br_result *v){
    model *m=p;const br_schedule_record *r=m->records;
    return !m->refuse&&m->acquired&&m->so->in_flight&&m->fo->in_flight&&v->origin==1&&
        !strcmp(v->local.script,m->schedule.script)&&!strcmp(v->local.revision,m->config.revision)&&
        !strcmp(v->local.task,m->config.tasks[0].id)&&v->local.serial==r->serial&&
        v->epoch==r->epoch&&!strcmp(v->command_id,r->command);
}
static int log_current(void *p,const br_flow_session_log_binding *b){
    model *m=p;
    return !m->refuse&&m->acquired&&m->so->in_flight&&m->fo->in_flight&&
        !memcmp(b,&m->log.binding,sizeof(*b))&&b->run==m->runner.run&&b->epoch==m->records[0].epoch&&
        b->source==BR_LOG_SCHEDULED&&!strcmp(b->revision,m->config.revision)&&
        !strcmp(b->flow_sha256,m->fs.flow)&&!strcmp(m->config.origin.flow,m->ss.flow)&&
        strcmp(m->ss.flow,m->fs.flow)&&m->records[0].serial==m->runner.serial&&
        (m->schedule.owned==m->runner.serial||m->records[0].phase==BR_SCHED_TERMINAL);
}
static int image_current(void *p,const void *bytes,size_t length){
    model *m=p;unsigned count=m->log.phase==BR_FLOW_SESSION_LOG_BOUND||!m->log.phase?0:m->log.index+1,published=0;
    return log_current(m,&m->log.binding)&&br_schedule_owner_prefix(bytes,length,&m->coordinator.binding,
        &m->log.binding,m->runner.command,m->log.steps,count,&published)==1&&published<=count;
}
static int absent(void *p,const void *bytes,size_t length){model *m=p;return log_current(m,&m->log.binding)&&!bytes&&!length;}
static int receipt(void *p,uint64_t r,uint64_t e,const char *c,const char *t){(void)p;(void)r;(void)e;(void)c;(void)t;return 0;}
static int reaped_session(void *p,uint64_t r,uint64_t e,const char *c,const char *t){
    model *m=p;(void)r;(void)e;(void)c;(void)t;return m->reap;
}
static void session_close(void *p,uint64_t r,uint64_t e){model *m=p;(void)r;(void)e;m->closes++;}
static void event(void *p,uint64_t r,uint64_t t,const br_operation *o,int e){(void)p;(void)r;(void)t;(void)o;(void)e;}
static int send_step(void *p,uint64_t r,uint64_t sr,uint64_t t,uint64_t e,uint64_t g,const void *b,size_t n){
    model *m=p;(void)r;(void)t;(void)g;unsigned published=0;
    /* Assert actual locked owner readback before any transport submit. The
     * wire is currently borrowed by session_send, use disjoint fixture scratch. */
    unsigned char image[BR_SCHEDULE_OWNER_BYTES];size_t length=0;
    assert(br_store_read(&m->owner_store,image,sizeof(image),&length)==1);
    assert(br_schedule_owner_prefix(image,length,&m->coordinator.binding,&m->log.binding,
        m->runner.command,m->log.steps,m->log.index+1,&published)==1&&published==m->log.index+1);
    assert(m->records[0].phase==BR_SCHED_INTENT&&m->log.phase==BR_FLOW_PREPARE);
    m->sends++;return br_profile_submit(m->profile,sr,e,b,n);
}
void *b30_new(const char *path,const char *schedule,size_t sn,const char *flow,size_t fn){
    signal(SIGPIPE,SIG_IGN);model *m=calloc(1,sizeof(*m));assert(m);
    m->directory=open(path,O_RDONLY|O_DIRECTORY);assert(m->directory>=0);
    m->so=eo_new();m->fo=eo_new();m->profile=br_profile_new();m->reap=1;m->acquire_ok=1;
    sha(m->ss.script,"synthetic script",16);sha(m->ss.settings,"{}",2);m->ss.revision=1;
    m->fs=m->ss;sha(m->ss.flow,schedule,sn);sha(m->fs.flow,flow,fn);
    assert(!eo_load(m->so,schedule,sn,2,&m->ss,nfc,NULL));
    assert(!eo_load(m->fo,flow,fn,1,&m->fs,nfc,NULL));
    uint64_t seeds[32];for(unsigned i=0;i<32;i++)seeds[i]=123+i;
    assert(br_object_schedule_copy(&m->config,m->so,&m->ss,seeds)==1);
    assert(!br_store_open_schedule(&m->schedule_store,m->directory));
    assert(br_schedule_init(&m->schedule,(br_schedule_io){m,read_schedule,write_schedule},"fixture.sh",
        m->config.revision,m->config.tasks,m->config.count,m->records,32,&m->sw)==1);
    assert(!br_store_open_flow(&m->log_store,m->directory));
    assert(!br_store_open_owner(&m->owner_store,m->directory));
    assert(!br_store_open(&m->inbox_store,m->directory));
    assert(!br_inbox_open_sync(&m->inbox,&m->inbox_store,ledger,synchronous,m));
    assert(br_flow_session_init(&m->adapter,&m->flow,&m->session,m->wire,sizeof(m->wire),(br_flow_session_io){m,send_step,event})==1);
    assert(br_flow_owner_store_init(&m->owner,&m->owner_store,m->wire,BR_FLOW_OWNER_HANDOFF_BYTES,image_current,m)==1);
    return m;
}
int b30_dial(model *m,unsigned port,const char *ca,const char *token,const unsigned char *pin,const void *data,size_t n){
    br_profile_config c={.host="127.0.0.1",.port=port,.ca_file=ca,.token=token};memcpy(c.spki_sha256,pin,32);
    return br_profile_dial(m->profile,&c,&m->discovery,1,7,data,n);
}
int b30_pump(model *m){
    int rc=br_profile_pump(m->profile,1,7,NULL,NULL);
    if(m->coordinator.attached&&(rc==BR_OP_ACK||rc==BR_OP_READY||rc==BR_OP_ERROR))
        return br_schedule_session_event(&m->coordinator,1,now(),rc)<0?-99:rc;
    return rc;
}
int b30_start(model *m,int fault){
    uint64_t t=now();
    assert(br_session_begin(&m->session,&m->discovery,1,t,(br_session_io){m,receipt,reaped_session,session_close})==1);
    assert(br_profile_session(m->profile,1,7,&m->session)==1);
    br_schedule *scripts[]={&m->schedule};assert(br_schedule_runner_init(&m->runner,
        (br_schedule_run_io){m,acquire,no_send,close_global,reaped_global},&m->session.operation,scripts,1)==1);
    assert(br_schedule_reconciled(&m->schedule)==1);
    m->clock=(struct eo_clock){1,1,INT64_C(1794362400000),t};
    br_schedule_candidate c;assert(br_object_schedule_poll(&m->config,m->so,&m->runner,&m->clock,&c)==1);
    const char *name=m->config.run[0].flow;
    br_flow_session_log_binding b={.run=1,.session_run=1,.epoch=7,.generation=5,.count=1,.source=BR_LOG_SCHEDULED};
    strcpy(b.script,"fixture.sh");strcpy(b.revision,m->config.revision);strcpy(b.flow_sha256,m->fs.flow);
    char src[192];memcpy(src,m->fs.flow,64);memcpy(src+64,name,strlen(name));
    sha(b.definition_sha256,src,64+strlen(name));sha(b.inputs_sha256,"{}",2);
    /* Fixture count is supplied from the real copied definition, no parser. */
    int copied=br_object_flow_copy(&m->definition,m->fo,&m->fs,name);
    if(copied!=1)return copied;
    b.count=(unsigned)m->definition.definition.count;
    assert(br_flow_session_log_open(&m->log,&m->log_store,&b,m->log_wire,sizeof(m->log_wire),log_current,m)==0);
    if(fault==1)m->clock.trusted=0;
    if(fault==2)m->clock.idle=0;
    if(fault==3)m->fs.settings[0]='f';
    if(fault==4)m->acquire_ok=0;
    if(fault==5)m->fs.revision++;
    if(fault>=10&&fault<=19){fault_model=m;m->fail_at=fault-9;m->fsyncs=0;}
    int rc=br_object_schedule_start_session(&m->config,m->so,m->fo,&m->fs,&m->definition,
        &m->runner,&m->clock,&m->coordinator,&m->adapter,&m->log,&m->owner,1,5,
        "01939000-0000-7000-8000-000000000001",absent,m);
    fault_model=NULL;return rc;
}
int b30_dispatch(model *m,unsigned ticket,int fail){
    char uuid[37];snprintf(uuid,sizeof(uuid),"01939000-0000-7000-8000-%012u",ticket+1);
    if(fail){fault_model=m;m->fail_at=fail;m->fsyncs=0;}
    int rc=br_schedule_session_dispatch(&m->coordinator,1,ticket,now(),uuid);fault_model=NULL;return rc;
}
int b30_stale(model *m){return br_schedule_session_dispatch(&m->coordinator,2,1,now(),"01939000-0000-7000-8000-000000000002");}
int b30_poll(model *m,int preempt){return br_schedule_session_poll(&m->coordinator,1,now(),preempt);}
int b30_sync(model *m){return br_schedule_session_sync(&m->coordinator,1,&m->inbox,INT64_C(1794362400100),1,&m->scratch);}
int b30_sync_fault(model *m,int at){
    fault_model=m;m->fail_at=at;m->fsyncs=0;int rc=b30_sync(m);fault_model=NULL;return rc;
}
int b30_drained(model *m){return br_schedule_session_drained(&m->coordinator,1,&m->inbox,&m->scratch);}
void b30_set(model *m,unsigned key,int v){if(key==0)m->reap=v;if(key==1)m->refuse=v;if(key==2)br_profile_close(m->profile,1,7);if(key==3)br_caps_forget(&m->discovery.caps);}
int b30_edit(model *m){return eo_revoke(m->so)==-1&&eo_revoke(m->fo)==-1;}
int b30_retire(model *m){return br_flow_session_log_retire(&m->log,log_current,m);}
int b30_release(model *m){return br_object_schedule_release(&m->config,m->so,&m->runner,&m->inbox,&m->scratch);}
unsigned b30_get(model *m,unsigned key){
    switch(key){case 0:return m->discovery.phase;case 1:return m->sends;case 2:return m->log.phase;
    case 3:return m->records[0].phase;case 4:return m->inbox.count;case 5:return m->runner.status;
    case 6:return m->flow.status;case 7:return m->session.owned;case 8:return m->session.operation.acked;
    case 9:return m->so->in_flight&&m->fo->in_flight;case 10:return m->schedule.owned!=0;
    case 11:return m->inbox.count?m->inbox.rows[0].speech_policy:99;
    case 12:return m->owner.blocked;case 13:return m->log.blocked;case 14:return m->records[0].serial;}
    return 0;
}
/* Genuine close/reopen of every original storage handle, no cached disk view.
 * Reads original fixed log/owner, reloads schedule converting INTENT->UNKNOWN.
 * No continuation, send, repair, receipt creation or fabricated retired state. */
int b30_reopen(model *m){
    br_store_close(&m->schedule_store);br_store_close(&m->log_store);br_store_close(&m->owner_store);
    assert(!br_store_open_schedule(&m->schedule_store,m->directory));
    assert(!br_store_open_flow(&m->log_store,m->directory));assert(!br_store_open_owner(&m->owner_store,m->directory));
    br_store_close(&m->inbox_store);assert(!br_store_open(&m->inbox_store,m->directory));
    assert(!br_inbox_open_sync(&m->inbox,&m->inbox_store,ledger,synchronous,m));
    uint64_t serial=m->records[0].serial;char id[37];memcpy(id,m->records[0].command,37);
    assert(br_schedule_init(&m->schedule,(br_schedule_io){m,read_schedule,write_schedule},"fixture.sh",
        m->config.revision,m->config.tasks,m->config.count,m->records,32,&m->sw)==1);
    assert(m->records[0].serial==0||(m->records[0].serial==serial&&!memcmp(id,m->records[0].command,37)));
    br_flow_session_log *j=calloc(1,sizeof(*j));assert(j);
    int rc=br_flow_session_log_open(j,&m->log_store,&m->log.binding,m->log_wire,sizeof(m->log_wire),log_current,m);
    if(rc==1){const br_flow_session_log *view;assert(br_flow_session_log_recovery(j,&view)==1&&view==j);}
    br_flow_owner_store o;assert(br_flow_owner_store_init(&o,&m->owner_store,m->wire,BR_FLOW_OWNER_HANDOFF_BYTES,image_current,m)==1);
    unsigned published=0;int found=br_schedule_owner_inspect(&o,BR_SCHEDULE_OWNER_BYTES,
        &m->coordinator.binding,&m->log.binding,m->runner.command,j->steps,
        rc==1&&j->phase!=BR_FLOW_SESSION_LOG_BOUND?j->index+1:0,&published);
    /* inspect accepts count mismatch as diagnostic only. No send is exposed. */
    unsigned result=(rc==1?j->phase:0)*100+(found==1?published:0);free(j);return (int)result;
}
void b30_free(model *m){
    if(!m)return;
    br_profile_free(m->profile);br_store_close(&m->schedule_store);br_store_close(&m->log_store);
    br_store_close(&m->owner_store);br_store_close(&m->inbox_store);close(m->directory);
    /* Process-lifetime unresolved holds cannot be released with invented proof.
     * Test teardown releases heap only, not an exposed runtime action. */
    free(m->so->view);free(m->so);free(m->fo->view);free(m->fo);free(m);
}
