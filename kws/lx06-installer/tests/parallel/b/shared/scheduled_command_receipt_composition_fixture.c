/* LX06_TEST_FIXTURE_ONLY: actual on-disk compact sources, global scheduler,
 * original TLS/fixed-session/owner/K6 and waitpid-backed resource consumer. */
#define _GNU_SOURCE
#include "../../../../runtime/dialogue-core/bridge/object_schedule_compact.h"
#include "../../../../runtime/dialogue-core/bridge/schedule_owner.h"
#include "../../../../runtime/dialogue-core/bridge/profile.h"
#include "../../../../runtime/common/unicode-nfc.h"
#include <assert.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
#include "../../../../runtime/dialogue-core/command_owner.h"
#include "../../../../runtime/dialogue-core/bridge/result_delivery.h"
typedef struct {
    br_compact_schedule set;union eo_compact_schedule_work work;
    struct eo_compact_schedule_root *root;struct eo_compact_schedule_directory *directory;
    struct eo_saved_source saved;struct eo_owner *fo;br_object_flow object;
    br_schedule schedules[2];br_schedule_record records[2];br_schedule_workspace sw;
    br_schedule_runner runner;br_flow flow;br_session session;br_discovery discovery;
    br_flow_session adapter;br_flow_session_log log;br_flow_owner_store owner;
    br_compact_schedule_session execution;
    br_store schedules_store[2],log_store,owner_store,inbox_store;
    br_inbox inbox;br_result scratch;br_profile *profile;struct eo_clock clock;
    unsigned char wire[BR_FLOW_SESSION_WIRE],log_wire[BR_FLOW_SESSION_LOG_BYTES];char inputs[8193];
    int base,flows,states[2],store_dir,acquired,sends,closes,refuse,fail_at,fsyncs,mode,changed;
    pid_t child;int input,reaped,allow_reaped;
    int association_result,delivery_result,association_fault,association_bad,association_changed,association_writes,skip_delivery,association_active;
    br_result received[BR_FLOW_STEPS];br_command_owner command_owner;int inbox_revoke;
} model;
static model *fault_model;
static uint64_t now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static void mutate(model *m,unsigned kind){
    const char *path=kind==1?"flows/b.sh.json":kind==2?"carrier/empty.sh.json":"scripts/added.sh";
    int fd=openat(m->base,path,O_WRONLY|O_APPEND|(kind==3?O_CREAT|O_EXCL:0),0700);assert(fd>=0);
    const char *bytes=kind==3?"#!/bin/sh\n":" ";size_t n=strlen(bytes);
    assert(write(fd,bytes,n)==(ssize_t)n&&close(fd)==0);m->changed=1;
}
int __real_fsync(int);
int __wrap_fsync(int fd){
    model *m=fault_model;
    if(m&&m->mode>=21&&m->mode<=23&&!m->changed){mutate(m,(unsigned)(m->mode-20));}
    if(m&&m->association_active){
        m->fsyncs++;if(m->association_fault&&m->fsyncs==m->association_fault)return -1;
    }
    if(m&&m->association_active&&m->association_bad&&!m->association_changed){
        m->association_changed=1;
        if(m->association_bad==1)m->refuse=1;
        if(m->association_bad==2)m->discovery.caps.ready=0;
        if(m->association_bad==3)m->session.operation.last_event=0;
        if(m->association_bad==4)m->session.tickets[m->adapter.slot].generation++;
        if(m->association_bad==5)m->session.tickets[m->adapter.slot].task[0]='z';
        if(m->association_bad==6)m->records[1].serial++;
        if(m->association_bad==7){br_json *d=&m->session.operation.response;unsigned q=br_json_field(d,1,"json");br_text t=br_json_text(d,br_json_field(d,q,"marker"));assert(t.length);((unsigned char *)t.data)[0]='X';}
        if(m->association_bad==8){br_json *d=&m->discovery.caps.document;br_text t=br_json_text(d,br_json_field(d,1,"bridge_version"));assert(t.length);((unsigned char *)t.data)[t.length-1]='1';}
    }
    if(m&&m->fail_at&&++m->fsyncs==m->fail_at)return -1;
    return __real_fsync(fd);
}
static br_schedule *selected(model *m){return m->schedules+1;}
static int read_state(void *p,void *b,size_t c,size_t *n){return br_store_read(p,b,c,n);}
static int write_state(void *p,const void *b,size_t n){return br_store_write(p,b,n);}
static int seeds(void *p,const char *script,uint64_t out[32]){
    (void)p;uint64_t n=1;for(const char *s=script;*s;s++)n=n*33+(unsigned char)*s;
    for(unsigned i=0;i<32;i++)out[i]=n+i+1;return 1;
}
static int acquire(void *p,uint64_t run){
    model *m=p;assert(run==1);if(m->mode==4)return 0;m->acquired=1;
    if(m->mode>=11&&m->mode<=13)mutate(m,(unsigned)(m->mode-10));return 1;
}
static int no_send(void *p,uint64_t r,uint64_t e,const void *b,size_t n){(void)p;(void)r;(void)e;(void)b;(void)n;assert(0);return -1;}
static void close_global(void *p,uint64_t r,uint64_t e,uint64_t t){model *m=p;(void)r;(void)t;m->closes++;br_profile_close(m->profile,1,e);}
static int actually_reaped(model *m){return !m->child&&m->reaped&&m->allow_reaped;}
static int reaped_global(void *p,uint64_t r,uint64_t e){
    model *m=p;return !(m->mode==50&&!m->set.held)&&r==1&&e==7&&actually_reaped(m)&&!m->session.live&&!m->session.owned;
}
static int receipt(void *p,uint64_t r,uint64_t e,const char *c,const char *t){model *m=p;return br_command_owner_receipt(&m->command_owner,r,e,c,t);}
static int reaped_session(void *p,uint64_t r,uint64_t e,const char *c,const char *t){
    model *m=p;(void)t;return r==1&&e==7&&!strcmp(c,m->flow.command)&&actually_reaped(m);
}
static void session_close(void *p,uint64_t r,uint64_t e){model *m=p;(void)r;(void)e;m->closes++;}
static void event(void *p,uint64_t r,uint64_t t,const br_operation *o,int e){(void)p;(void)r;(void)t;(void)o;(void)e;}
static int ledger(void *p,const br_result *r){
    model *m=p;
    if(m->inbox_revoke==4)m->inbox_store.schedule=3;
    if(m->inbox_revoke==5)m->inbox.store=&m->log_store;
    if(m->inbox_revoke==6)m->inbox_store.poisoned=1;
    /* K6's independent existing association: only the real TASK identities
     * recorded after the completed original durable owner write, held by this
     * sole serial registry. No IO or owner API is called from this callback. */
    if(m->refuse||m->owner.blocked||!m->acquired||!m->set.held||!m->fo->in_flight||r->origin)return -1;
    for(unsigned i=0;i<BR_FLOW_STEPS;i++){
        const br_result *known=m->received+i;
        if(known->epoch==r->epoch&&!strcmp(known->command_id,r->command_id)&&
           !strcmp(known->task_id,r->task_id)&&!strcmp(known->app_version,r->app_version)&&
           !strcmp(known->hook_version,r->hook_version))return 1;
    }
    return -1;
}
static int synchronous(void *p,const br_result *v){
    model *m=p;const br_schedule_record *r=m->records+1;br_schedule *s=selected(m);
    return !m->refuse&&m->acquired&&m->execution.started&&m->fo->in_flight&&v->origin==1&&
        !strcmp(v->local.script,s->script)&&!strcmp(v->local.revision,s->revision)&&
        !strcmp(v->local.task,s->tasks[0].id)&&v->local.serial==r->serial&&v->epoch==r->epoch&&!strcmp(v->command_id,r->command);
}
static int log_current(void *p,const br_flow_session_log_binding *b){
    model *m=p;br_schedule *s=selected(m);br_schedule_record *r=m->records+1;
    return !m->refuse&&m->acquired&&m->set.held&&m->fo->in_flight&&m->execution.started&&
        !memcmp(b,&m->log.binding,sizeof(*b))&&b->run==1&&b->epoch==r->epoch&&b->source==BR_LOG_SCHEDULED&&
        !strcmp(b->revision,s->revision)&&!strcmp(b->flow_sha256,m->execution.origin.flow)&&
        r->serial==m->execution.coordinator.binding.serial&&
        (s->owned==r->serial||r->phase==BR_SCHED_TERMINAL);
}
static int image_current(void *p,const void *bytes,size_t length){
    model *m=p;br_schedule_session *c=&m->execution.coordinator;
    unsigned count=m->log.phase==BR_FLOW_SESSION_LOG_BOUND||!m->log.phase?0:m->log.index+1,published=0;
    return log_current(m,&m->log.binding)&&br_schedule_owner_prefix(bytes,length,&c->binding,&m->log.binding,
        c->command,m->log.steps,count,&published)==1&&published<=count;
}
static int absent(void *p,const void *bytes,size_t length){return log_current(p,&((model *)p)->log.binding)&&!bytes&&!length;}
static int send_step(void *p,uint64_t r,uint64_t sr,uint64_t t,uint64_t e,uint64_t g,const void *b,size_t n){
    model *m=p;(void)r;(void)t;(void)g;unsigned published=0;
    unsigned char image[BR_SCHEDULE_OWNER_BYTES];size_t length=0;br_schedule_session *c=&m->execution.coordinator;
    assert(br_store_read(&m->owner_store,image,sizeof image,&length)==1);
    assert(br_schedule_owner_prefix(image,length,&c->binding,&m->log.binding,c->command,m->log.steps,m->log.index+1,&published)==1&&published==m->log.index+1);
    assert(m->records[1].phase==BR_SCHED_INTENT&&m->log.phase==BR_FLOW_PREPARE&&!m->child);
    int fds[2];assert(pipe(fds)==0);pid_t child=fork();assert(child>=0);
    if(!child){
        if(dup2(fds[0],STDIN_FILENO)<0||syscall(SYS_close_range,3u,~0u,0u)<0)_exit(2);
        char value;ssize_t got;do{got=read(STDIN_FILENO,&value,1);}while(got<0&&errno==EINTR);_exit(got==0?0:1);
    }
    close(fds[0]);m->child=child;m->input=fds[1];m->reaped=0;m->sends++;
    return br_profile_submit(m->profile,sr,e,b,n);
}
void *b30_new(const char *path){
    signal(SIGPIPE,SIG_IGN);model *m=calloc(1,sizeof(*m));assert(m);
    m->input=-1;m->allow_reaped=1;m->base=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(m->base>=0);
    const char *entries[]={"scripts","settings","carrier"};int dirs[3],parents[]={m->base,m->base,m->base};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(m->base,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    assert(eo_compact_schedule_root_open(dirs,parents,entries,&m->root)==1);
    for(unsigned i=0;i<3;i++)close(dirs[i]);eo_compact_schedule_work_init(&m->work);
    assert(br_compact_schedule_load_directory(&m->set,&m->work,m->root,1,seeds,NULL,lx06_unicode_nfc_name,NULL,&m->directory)==1);
    assert(m->set.count==2&&m->set.task_count==2);
    for(unsigned i=0;i<2;i++){
        char relative[32],revision[65];const char *script;const br_schedule_task *tasks;size_t count;
        assert(br_compact_schedule_config(&m->set,i,&script,revision,&tasks,&count)==1&&count==1);
        snprintf(relative,sizeof relative,"state/%u",i);m->states[i]=openat(m->base,relative,O_RDONLY|O_DIRECTORY);assert(m->states[i]>=0);
        assert(!br_store_open_schedule(m->schedules_store+i,m->states[i]));
        assert(br_schedule_init(m->schedules+i,(br_schedule_io){m->schedules_store+i,read_state,write_state},script,revision,tasks,count,m->records+i,1,&m->sw)==1);
    }
    assert(!strcmp(m->schedules[0].script,"a.sh")&&!strcmp(m->schedules[1].script,"b.sh"));
    m->fo=eo_new();m->profile=br_profile_new();assert(m->fo&&m->profile);
    m->flows=openat(m->base,"flows",O_RDONLY|O_DIRECTORY);m->store_dir=openat(m->base,"stores",O_RDONLY|O_DIRECTORY);assert(m->flows>=0&&m->store_dir>=0);
    assert(!br_store_open_flow(&m->log_store,m->store_dir)&&!br_store_open_owner(&m->owner_store,m->store_dir)&&!br_store_open(&m->inbox_store,m->store_dir));
    assert(!br_inbox_open_sync(&m->inbox,&m->inbox_store,ledger,synchronous,m));
    m->command_owner.session=&m->session;m->command_owner.inbox=&m->inbox;
    assert(br_flow_session_init(&m->adapter,&m->flow,&m->session,m->wire,sizeof m->wire,(br_flow_session_io){m,send_step,event})==1);
    assert(br_flow_owner_store_init(&m->owner,&m->owner_store,m->wire,BR_FLOW_OWNER_HANDOFF_BYTES,image_current,m)==1);
    return m;
}
int b30_dial(model *m,unsigned port,const char *ca,const char *token,const unsigned char *pin,const void *data,size_t n){
    br_profile_config c={.host="127.0.0.1",.port=port,.ca_file=ca,.token=token};memcpy(c.spki_sha256,pin,32);
    return br_profile_dial(m->profile,&c,&m->discovery,1,7,data,n);
}
int b30_pump(model *m){
    int rc=br_profile_pump(m->profile,1,7,NULL,NULL);
    if(m->execution.coordinator.attached&&(rc==BR_OP_ACK||rc==BR_OP_READY||rc==BR_OP_ERROR))
        return br_compact_schedule_session_event(&m->execution,now(),rc)<0?-99:rc;return rc;
}
static int task_policy(void *p,const br_result *r,int *audible,unsigned *ttl){
    model *m=p;if(ledger(m,r)!=1)return -1;*audible=0;*ttl=86400;return 1;
}
static void task_event(void *p,const br_session *s,uint64_t t,int event){
    model *m=p;(void)t;assert(s==&m->session);
    if(event!=BR_OP_TASK)return;
    br_result id;int decoded=br_delivery_decode(&s->operation.response,1,&id);
    m->fsyncs=0;m->association_active=1;fault_model=m;
    m->association_result=br_compact_schedule_session_associate_task(&m->execution,&m->scratch);
    fault_model=NULL;m->association_active=0;m->association_writes=m->fsyncs;
    if(m->association_result==1&&decoded){
        m->received[m->log.index]=id;
        if(!m->skip_delivery){br_delivery d;m->delivery_result=br_delivery_accept(&d,&s->operation,&m->inbox,INT64_C(1794362400100),1,task_policy,m);}
    }
    memset(&id,0,sizeof id);
}
int b30_start(model *m,int mode){
    m->mode=mode;uint64_t t=now();assert(br_session_begin(&m->session,&m->discovery,1,t,(br_session_io){m,receipt,reaped_session,session_close})==1);
    assert(br_profile_session(m->profile,1,7,&m->session)==1);assert(br_profile_events(m->profile,1,7,task_event,m)==1);br_schedule *scripts[]={m->schedules,m->schedules+1};
    assert(br_schedule_runner_init(&m->runner,(br_schedule_run_io){m,acquire,no_send,close_global,reaped_global},&m->session.operation,scripts,2)==1);
    assert(br_compact_schedule_bind_directory(&m->set,&m->runner)==1);
    for(unsigned i=0;i<2;i++)assert(br_schedule_reconciled(m->schedules+i)==1);
    m->clock=(struct eo_clock){1,1,INT64_C(1794362400000),t};br_schedule_candidate chosen;
    assert(br_compact_schedule_poll(&m->set,&m->clock,&chosen)==1&&chosen.script==1);
    br_flow_session_log_binding binding;
    int rc=br_compact_schedule_session_prepare(&m->execution,&m->set,&m->clock,&m->saved,m->fo,&m->object,&m->adapter,1,5,m->flows,m->base,"flows",&binding,m->inputs,sizeof m->inputs);
    if(rc!=1)return rc;for(size_t i=0;i<sizeof m->inputs;i++)assert(!m->inputs[i]);
    assert(!m->acquired&&!m->sends&&!m->set.held&&!m->fo->in_flight&&m->execution.selected.script==1);
    assert(br_compact_schedule_poll(&m->set,&m->clock,&chosen)==-1&&br_compact_schedule_unbind(&m->set)==-1);
    assert(br_flow_session_log_open(&m->log,&m->log_store,&binding,m->log_wire,sizeof m->log_wire,log_current,m)==0);
    if(mode==1)mutate(m,1);if(mode==2)mutate(m,2);if(mode==3)mutate(m,3);
    if(mode==30)return 1;
    rc=br_compact_schedule_session_start(&m->execution,&m->clock,&m->log,&m->owner,"01939000-0000-7000-8000-000000000001",absent,m);
    return rc;
}
int b30_dispatch(model *m,unsigned ticket,int mode){
    char uuid[37];snprintf(uuid,sizeof uuid,"01939000-0000-7000-8000-%012u",ticket+1);m->mode=mode;
    if(mode>=41&&mode<=44){m->fail_at=mode-40;m->fsyncs=0;}
    fault_model=m;int rc=br_compact_schedule_session_dispatch(&m->execution,ticket,now(),uuid);fault_model=NULL;return rc;
}
int b30_poll(model *m,int preempt){return br_compact_schedule_session_poll(&m->execution,now(),preempt);}
int b30_sync(model *m){return br_compact_schedule_session_sync(&m->execution,&m->inbox,INT64_C(1794362400100),1,&m->scratch);}
int sf_reap(model *m){
    if(!m->child)return -1;pid_t child=m->child;int status=0;assert(waitpid(child,&status,WNOHANG)==0);
    assert(!close(m->input));m->input=-1;pid_t got;do{got=waitpid(child,&status,0);}while(got<0&&errno==EINTR);
    if(got!=child||!WIFEXITED(status)||WEXITSTATUS(status)!=0)return -1;m->child=0;m->reaped=1;return 1;
}
int sf_retire(model *m,int fail){
    m->mode=0;m->fail_at=fail;m->fsyncs=0;fault_model=m;
    int rc=br_compact_schedule_session_retire(&m->execution,&m->inbox,&m->scratch);fault_model=NULL;return rc;
}
int cf_partial(model *m){m->mode=50;return br_compact_schedule_session_retire(&m->execution,&m->inbox,&m->scratch);}
static int never_visit(void *p,const br_flow_session_log *v){(void)p;(void)v;assert(0);return -1;}
int cf_reopen(model *m){
    br_store_close(&m->log_store);assert(!br_store_open_flow(&m->log_store,m->store_dir));
    br_flow_session_log view;unsigned char buffer[BR_FLOW_SESSION_LOG_BYTES];
    int rc=br_flow_session_log_open(&view,&m->log_store,&m->log.binding,buffer,sizeof buffer,log_current,m);
    if(rc!=1)return rc;const br_flow_session_log *borrowed=NULL;
    assert(br_flow_session_log_recovery(&view,&borrowed)==1&&borrowed==&view&&view.readonly);
    assert(br_flow_session_log_retire_scheduled(&view,never_visit,m)==-1);
    return (int)view.phase;
}
int cf_discard(model *m){return br_compact_schedule_session_discard(&m->execution);}
void cf_mutate(model *m,unsigned kind){mutate(m,kind);}
int cf_old_release(model *m){return br_compact_schedule_release(&m->set,&m->inbox,&m->scratch);}
unsigned b30_get(model *m,unsigned key){
    switch(key){case 0:return m->discovery.phase;case 1:return m->sends;case 2:return m->log.phase;
    case 3:return m->records[1].phase;case 4:return m->inbox.count;case 5:return m->runner.status;
    case 6:return m->flow.status;case 7:return m->session.owned;case 8:return m->session.operation.acked;
    case 9:return (m->set.held?1:0)|(m->fo->in_flight?2:0);case 10:return selected(m)->owned!=0;
    case 11:return m->inbox.count?m->inbox.rows[0].speech_policy:99;case 12:return m->owner.blocked;
    case 13:return m->log.blocked;case 14:return m->records[1].serial;case 15:return m->execution.coordinator.retired;
    case 16:return m->acquired;case 17:return m->set.session!=NULL;case 18:return m->execution.begun;
    case 19:return m->records[0].phase;case 20:return m->execution.released;}
    return 0;
}
void b30_free(model *m){
    if(!m)return;if(m->child)(void)sf_reap(m);br_profile_free(m->profile);
    br_store_close(&m->log_store);br_store_close(&m->owner_store);br_store_close(&m->inbox_store);
    for(unsigned i=0;i<2;i++){br_store_close(m->schedules_store+i);close(m->states[i]);}
    /* Runtime release is tested only above. Unresolved objects stay borrowed
     * until this test process exits; teardown never fabricates release proof. */
    if(!m->set.session&&!m->fo->in_flight){
        if(m->saved.active)assert(eo_saved_close(&m->saved)==0);eo_free(m->fo);
        struct eo_clock off={0,0,INT64_C(1794362400000),now()};br_schedule_candidate candidate;
        if(m->set.ready){(void)br_compact_schedule_poll(&m->set,&off,&candidate);assert(br_compact_schedule_unbind(&m->set)==1);}
        assert(br_compact_schedule_close(&m->set)==1&&eo_compact_schedule_directory_close(&m->directory)==1&&eo_compact_schedule_root_close(&m->root)==1);
        close(m->flows);close(m->store_dir);close(m->base);free(m);
    }
}

int aa_arm(model *m,int fault,int bad,int skip){m->association_fault=fault;m->association_bad=bad;m->skip_delivery=skip;return 1;}
int aa_get(model *m,unsigned k){
    switch(k){case 0:return m->association_result;case 1:return m->delivery_result;case 2:return m->association_writes;
    case 3:return m->session.terminal;case 4:return m->session.tickets[m->adapter.slot].result_type;case 5:return m->flow.index;}
    return -1;
}
int aa_direct(model *m){return br_compact_schedule_session_associate_task(&m->execution,&m->scratch);}
int aa_deliver(model *m){br_delivery d;return br_delivery_accept(&d,&m->session.operation,&m->inbox,INT64_C(1794362400100),1,task_policy,m);}

int aa_observe(model *m,unsigned index,int bad){
    br_flow_session_log view;unsigned char bytes[BR_FLOW_SESSION_LOG_BYTES];
    if(br_flow_session_log_open(&view,&m->log_store,&m->log.binding,bytes,sizeof bytes,log_current,m)!=1)return -99;
    br_result id=m->received[index];memset(id.code,0,sizeof id.code);memset(id.text,0,sizeof id.text);
    if(bad==1)strcpy(id.task_id,"wrong-task");if(bad==2)strcpy(id.app_version,"wrong-app");
    if(bad==3)strcpy(id.hook_version,"wrong-hook");if(bad==4)id.epoch++;
    if(bad==5)id.origin=1;if(bad==6)id.command_id[35]=id.command_id[35]=='a'?'b':'a';
    const br_result *found=NULL;br_schedule_session *owner=&m->execution.coordinator;
    int rc=br_schedule_owner_ledger_result(&m->owner,&owner->binding,&view,owner->command,index,&m->inbox,&id,&found);
    if(rc==1){assert(found&&found->origin==0&&!strcmp(found->task_id,m->received[index].task_id));}
    else assert(!found);
    memset(&id,0,sizeof id);return rc;
}
int aa_reopen_block(model *m){
    br_flow_session_log view;unsigned char bytes[BR_FLOW_SESSION_LOG_BYTES];
    if(br_flow_session_log_open(&view,&m->log_store,&m->log.binding,bytes,sizeof bytes,log_current,m)!=1)return -1;
    br_schedule_session original=m->execution.coordinator;m->execution.coordinator.log=&view;
    int rc=br_compact_schedule_session_associate_task(&m->execution,&m->scratch);m->execution.coordinator=original;
    return rc;
}

int ac_receipt(model *m){return br_session_ledger(&m->session,1,7,now());}
int ac_direct(model *m){return br_command_owner_receipt(&m->command_owner,1,7,m->session.operation.command_id,m->session.operation.task_id);}
int ac_store(model *m,int mode){
    if(mode==1)br_store_close(&m->inbox_store);
    else if(mode==2)m->inbox_store.schedule=3;
    else if(mode==3)m->inbox.store=&m->log_store;
    else m->inbox_revoke=mode;
    return 1;
}
