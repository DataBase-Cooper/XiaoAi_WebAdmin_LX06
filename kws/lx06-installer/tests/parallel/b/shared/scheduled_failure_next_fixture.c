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
typedef struct {
    br_compact_schedule set;union eo_compact_schedule_work work;
    struct eo_compact_schedule_root *root;struct eo_compact_schedule_directory *directory;
    struct eo_saved_source saved;struct eo_owner *fo;br_object_flow object;
    br_schedule schedules[2];br_schedule_record records[2];br_schedule_workspace sw;
    br_schedule_runner runner;br_flow flow;br_session session;br_discovery discovery;
    br_flow_session adapter;br_flow_session_log log;br_flow_owner_store owner;
    br_compact_schedule_session execution,next_execution;
    unsigned round,first_count;int reaped_runs[2],closed_runs[2];
    br_flow_session_log_binding first_binding,next_binding;br_flow_session_log_step first_steps[BR_FLOW_STEPS];
    br_store schedules_store[2],log_store,owner_store,inbox_store;
    br_inbox inbox;br_result scratch;br_profile *profile;struct eo_clock clock;
    unsigned char wire[BR_FLOW_SESSION_WIRE],log_wire[BR_FLOW_SESSION_LOG_BYTES];char inputs[8193];
    int base,flows,states[2],store_dir,acquired,sends,closes,refuse,fail_at,fsyncs,mode,changed;
    pid_t child;int input,reaped,allow_reaped;int unsent_closed;int failure_result,failure_callbacks,failure_fault,failure_bad;
} model;
static br_compact_schedule_session *current(model *m){return m->round==2?&m->next_execution:&m->execution;}
static uint64_t connection(model *m){return m->round==2?8:7;}
static model *fault_model;
static uint64_t now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static void mutate(model *m,unsigned kind){
    const char *path=kind==1?"flows/b.sh.json":kind==2?"carrier/empty.sh.json":"scripts/added.sh";
    int fd=openat(m->base,path,O_WRONLY|O_APPEND|(kind==3?O_CREAT|O_EXCL:0),0700);assert(fd>=0);
    const char *bytes=kind==3?"#!/bin/sh\n":" ";size_t n=strlen(bytes);
    assert(write(fd,bytes,n)==(ssize_t)n&&close(fd)==0);m->changed=1;
}
int __real_fsync(int);
static void change_valid_old_owner(model *m){
    unsigned char bytes[BR_SCHEDULE_OWNER_BYTES];size_t length=0;br_result id={.epoch=7};
    strcpy(id.command_id,m->first_steps[0].command);strcpy(id.task_id,"changed-association");
    strcpy(id.app_version,"actual-app");strcpy(id.hook_version,"actual-hook");
    const br_result *ids[BR_FLOW_STEPS]={&id};
    assert(br_schedule_owner_encode(&m->execution.coordinator.binding,&m->first_binding,m->execution.coordinator.command,
        m->first_steps,ids,m->first_count,bytes,sizeof bytes,&length)==1);
    assert(!br_store_write(&m->owner_store,bytes,length));
}
int __wrap_fsync(int fd){
    model *m=fault_model;
    if(m&&m->mode>=21&&m->mode<=23&&!m->changed){mutate(m,(unsigned)(m->mode-20));}
    if(m){
        m->fsyncs++;
        if(!m->changed&&m->mode>=401&&m->mode<=403&&m->fsyncs==5){
            m->changed=1;
            if(m->mode==403)m->session.tickets[m->adapter.slot].result_hash[0]^=1;
            else{
                br_store *store=m->mode==401?&m->owner_store:m->schedules_store+1;
                unsigned char bytes[BR_SCHEDULE_BYTES];size_t length=0;assert(br_store_read(store,bytes,sizeof bytes,&length)==1&&length>20);
                bytes[20]^=1;assert(!br_store_write(store,bytes,length));
            }
        }
        if(!m->changed&&m->mode>=301&&m->mode<=305&&m->fsyncs==(m->mode>=304?3:1)){
            m->changed=1;
            if(m->mode==301||m->mode==304)m->allow_reaped=0;
            else{
                br_store *store=m->mode==302?&m->owner_store:m->mode==303?m->schedules_store+1:&m->log_store;
                unsigned char bytes[BR_SCHEDULE_BYTES];size_t length=0;
                assert(br_store_read(store,bytes,sizeof bytes,&length)==1&&length>20);
                bytes[20]^=1;assert(!br_store_write(store,bytes,length));
            }
        }
        if(m->fsyncs==3&&!m->changed&&m->mode>=201&&m->mode<=204){
            m->changed=1;
            if(m->mode==201)change_valid_old_owner(m);
            if(m->mode==202)m->reaped_runs[0]=0;
            if(m->mode==203)br_caps_forget(&m->discovery.caps);
            if(m->mode==204)m->inbox.count=0;
        }
        if(m->fail_at&&m->fsyncs==m->fail_at)return -1;
    }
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
    model *m=p;assert(run==m->round);if(m->mode==4)return 0;m->acquired=1;
    if(m->mode>=11&&m->mode<=13)mutate(m,(unsigned)(m->mode-10));return 1;
}
static int no_send(void *p,uint64_t r,uint64_t e,const void *b,size_t n){(void)p;(void)r;(void)e;(void)b;(void)n;assert(0);return -1;}
static void close_global(void *p,uint64_t r,uint64_t e,uint64_t t){
    model *m=p;(void)t;m->closes++;br_profile_close(m->profile,r,e);
    if(r>=1&&r<=2&&e==r+6&&!m->session.live&&!m->session.owned)m->closed_runs[r-1]=1;
    if(!m->session.count&&!m->child&&m->input==-1&&!m->sends&&br_profile_pump(m->profile,r,e,NULL,NULL)==BR_PROFILE_CLOSED)m->unsent_closed=1;
}
static int actually_reaped(model *m){return !m->child&&m->reaped&&m->allow_reaped;}
static int reaped_global(void *p,uint64_t r,uint64_t e){
    model *m=p;
    if(r==1&&e==7&&m->round==2)return m->reaped_runs[0]&&m->closed_runs[0]&&m->allow_reaped;
    return r==m->round&&e==connection(m)&&m->allow_reaped&&(actually_reaped(m)||m->unsent_closed)&&!m->session.live&&!m->session.owned;
}
static int receipt(void *p,uint64_t r,uint64_t e,const char *c,const char *t){(void)p;(void)r;(void)e;(void)c;(void)t;return 0;}
static int reaped_session(void *p,uint64_t r,uint64_t e,const char *c,const char *t){
    model *m=p;(void)t;return r==m->round&&e==connection(m)&&!strcmp(c,m->flow.command)&&actually_reaped(m);
}
static void session_close(void *p,uint64_t r,uint64_t e){model *m=p;(void)r;(void)e;m->closes++;}
static void event(void *p,uint64_t r,uint64_t t,const br_operation *o,int e){(void)p;(void)r;(void)t;(void)o;(void)e;}
static int ledger(void *p,const br_result *r){(void)p;(void)r;return 0;}
static int synchronous(void *p,const br_result *v){
    model *m=p;const br_schedule_record *r=m->records+1;br_schedule *s=selected(m);
    br_schedule_session *old=&m->execution.coordinator;
    if(m->round==2&&v->origin==1&&v->epoch==m->first_binding.epoch&&v->local.serial==old->binding.serial&&
       !strcmp(v->command_id,old->command)&&!strcmp(v->local.script,old->binding.script)&&
       !strcmp(v->local.revision,old->binding.revision)&&!strcmp(v->local.task,old->binding.task))
        return !m->refuse&&m->execution.released&&m->reaped_runs[0]&&m->closed_runs[0];
    return !m->refuse&&m->acquired&&(*current(m)).started&&m->fo->in_flight&&v->origin==1&&
        !strcmp(v->local.script,s->script)&&!strcmp(v->local.revision,s->revision)&&
        !strcmp(v->local.task,s->tasks[0].id)&&v->local.serial==r->serial&&v->epoch==r->epoch&&!strcmp(v->command_id,r->command);
}
static int log_current(void *p,const br_flow_session_log_binding *b){
    model *m=p;br_schedule *s=selected(m);br_schedule_record *r=m->records+1;
    if(m->round==2&&b->run==1)return !m->refuse&&m->execution.released&&m->execution.coordinator.retired&&
        m->reaped_runs[0]&&m->closed_runs[0]&&!memcmp(b,&m->first_binding,sizeof(*b));
    const br_flow_session_log_binding *expected=m->round==2?&m->next_binding:&m->log.binding;
    return !m->refuse&&m->acquired&&m->set.held&&m->fo->in_flight&&(*current(m)).started&&
        !memcmp(b,expected,sizeof(*b))&&b->run==m->round&&b->epoch==r->epoch&&b->source==BR_LOG_SCHEDULED&&
        !strcmp(b->revision,s->revision)&&!strcmp(b->flow_sha256,(*current(m)).origin.flow)&&
        r->serial==(*current(m)).coordinator.binding.serial&&
        (s->owned==r->serial||r->phase==BR_SCHED_TERMINAL);
}
static int image_current(void *p,const void *bytes,size_t length){
    model *m=p;br_schedule_session *c=&(*current(m)).coordinator;
    unsigned count=m->log.phase==BR_FLOW_SESSION_LOG_BOUND||m->log.phase==BR_FLOW_SESSION_LOG_SCHEDULED_UNSENT||!m->log.phase?0:m->log.index+1,published=0;
    if(m->round==2&&log_current(m,&m->first_binding)&&br_schedule_owner_prefix(bytes,length,&m->execution.coordinator.binding,
       &m->first_binding,m->execution.coordinator.command,m->first_steps,m->first_count,&published)==1&&published==m->first_count)return 1;
    return log_current(m,&m->log.binding)&&br_schedule_owner_prefix(bytes,length,&c->binding,&m->log.binding,
        c->command,m->log.steps,count,&published)==1&&published<=count;
}
static int absent(void *p,const void *bytes,size_t length){return log_current(p,&((model *)p)->log.binding)&&!bytes&&!length;}
static int send_step(void *p,uint64_t r,uint64_t sr,uint64_t t,uint64_t e,uint64_t g,const void *b,size_t n){
    model *m=p;(void)r;(void)t;(void)g;unsigned published=0;
    unsigned char image[BR_SCHEDULE_OWNER_BYTES];size_t length=0;br_schedule_session *c=&(*current(m)).coordinator;
    assert(br_store_read(&m->owner_store,image,sizeof image,&length)==1);
    assert(br_schedule_owner_prefix(image,length,&c->binding,&m->log.binding,c->command,m->log.steps,m->log.index+1,&published)==1&&published==m->log.index+1);
    assert(m->records[1].phase==BR_SCHED_INTENT&&m->log.phase==BR_FLOW_PREPARE&&!m->child);
    int fds[2];assert(pipe(fds)==0);pid_t child=fork();assert(child>=0);
    if(!child){
        if(dup2(fds[0],STDIN_FILENO)<0||syscall(SYS_close_range,3u,~0u,0u)<0)_exit(2);
        char value;ssize_t got;do{got=read(STDIN_FILENO,&value,1);}while(got<0&&errno==EINTR);_exit(got==0?0:1);
    }
    close(fds[0]);m->child=child;m->input=fds[1];m->reaped=0;m->reaped_runs[m->round-1]=0;m->sends++;
    return br_profile_submit(m->profile,sr,e,b,n);
}
void *b30_new(const char *path){
    signal(SIGPIPE,SIG_IGN);model *m=calloc(1,sizeof(*m));assert(m);
    m->round=1;m->input=-1;m->allow_reaped=1;m->base=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(m->base>=0);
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
    assert(br_flow_session_init(&m->adapter,&m->flow,&m->session,m->wire,sizeof m->wire,(br_flow_session_io){m,send_step,event})==1);
    assert(br_flow_owner_store_init(&m->owner,&m->owner_store,m->wire,BR_FLOW_OWNER_HANDOFF_BYTES,image_current,m)==1);
    return m;
}
int b30_dial(model *m,unsigned port,const char *ca,const char *token,const unsigned char *pin,const void *data,size_t n){
    br_profile_config c={.host="127.0.0.1",.port=port,.ca_file=ca,.token=token};memcpy(c.spki_sha256,pin,32);
    return br_profile_dial(m->profile,&c,&m->discovery,m->round,connection(m),data,n);
}
int b30_pump(model *m){
    int rc=br_profile_pump(m->profile,m->round,connection(m),NULL,NULL);
    if((*current(m)).coordinator.attached&&(rc==BR_OP_ACK||rc==BR_OP_READY||rc==BR_OP_ERROR))
        return br_compact_schedule_session_event(&(*current(m)),now(),rc)<0?-99:rc;return rc;
}
int b30_start(model *m,int mode){
    m->mode=mode;uint64_t t=now();assert(br_session_begin(&m->session,&m->discovery,1,t,(br_session_io){m,receipt,reaped_session,session_close})==1);
    assert(br_profile_session(m->profile,1,7,&m->session)==1);br_schedule *scripts[]={m->schedules,m->schedules+1};
    assert(br_schedule_runner_init(&m->runner,(br_schedule_run_io){m,acquire,no_send,close_global,reaped_global},&m->session.operation,scripts,2)==1);
    assert(br_compact_schedule_bind_directory(&m->set,&m->runner)==1);
    for(unsigned i=0;i<2;i++)assert(br_schedule_reconciled(m->schedules+i)==1);
    m->clock=(struct eo_clock){1,1,INT64_C(1794362400000),t};br_schedule_candidate chosen;
    assert(br_compact_schedule_poll(&m->set,&m->clock,&chosen)==1&&chosen.script==1);
    br_flow_session_log_binding binding;
    int rc=br_compact_schedule_session_prepare(&(*current(m)),&m->set,&m->clock,&m->saved,m->fo,&m->object,&m->adapter,1,5,m->flows,m->base,"flows",&binding,m->inputs,sizeof m->inputs);
    if(rc!=1)return rc;for(size_t i=0;i<sizeof m->inputs;i++)assert(!m->inputs[i]);
    assert(!m->acquired&&!m->sends&&!m->set.held&&!m->fo->in_flight&&(*current(m)).selected.script==1);
    assert(br_compact_schedule_poll(&m->set,&m->clock,&chosen)==-1&&br_compact_schedule_unbind(&m->set)==-1);
    assert(br_flow_session_log_open(&m->log,&m->log_store,&binding,m->log_wire,sizeof m->log_wire,log_current,m)==0);
    if(mode==1)mutate(m,1);if(mode==2)mutate(m,2);if(mode==3)mutate(m,3);
    if(mode==30)return 1;
    rc=br_compact_schedule_session_start(&(*current(m)),&m->clock,&m->log,&m->owner,"01939000-0000-7000-8000-000000000001",absent,m);
    return rc;
}
int b30_dispatch(model *m,unsigned ticket,int mode){
    char uuid[37];snprintf(uuid,sizeof uuid,"01939000-0000-7000-8000-%012u",ticket+1+1000*(m->round-1));m->mode=mode;
    if(mode>=41&&mode<=44){m->fail_at=mode-40;m->fsyncs=0;}
    fault_model=m;int rc=br_compact_schedule_session_dispatch(&(*current(m)),ticket,now(),uuid);fault_model=NULL;return rc;
}
int b30_poll(model *m,int preempt){return br_compact_schedule_session_poll(&(*current(m)),now(),preempt);}
int b30_sync(model *m){return br_compact_schedule_session_sync(&(*current(m)),&m->inbox,INT64_C(1794362400100)+(m->round-1)*INT64_C(86400000),1,&m->scratch);}
int sf_reap(model *m){
    if(!m->child)return -1;pid_t child=m->child;int status=0;assert(waitpid(child,&status,WNOHANG)==0);
    assert(!close(m->input));m->input=-1;pid_t got;do{got=waitpid(child,&status,0);}while(got<0&&errno==EINTR);
    if(got!=child||!WIFEXITED(status)||WEXITSTATUS(status)!=0)return -1;m->child=0;m->reaped=1;m->reaped_runs[m->round-1]=1;return 1;
}
int sf_retire(model *m,int fail){
    m->mode=0;m->fail_at=fail;m->fsyncs=0;fault_model=m;
    int rc=br_compact_schedule_session_retire(&(*current(m)),&m->inbox,&m->scratch);fault_model=NULL;return rc;
}
int cf_partial(model *m){m->mode=50;return br_compact_schedule_session_retire(&(*current(m)),&m->inbox,&m->scratch);}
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
int cf_discard(model *m){return br_compact_schedule_session_discard(&(*current(m)));}
void cf_mutate(model *m,unsigned kind){mutate(m,kind);}
int cf_old_release(model *m){return br_compact_schedule_release(&m->set,&m->inbox,&m->scratch);}
unsigned b30_get(model *m,unsigned key){
    switch(key){case 0:return m->discovery.phase;case 1:return m->sends;case 2:return m->log.phase;
    case 3:return m->records[1].phase;case 4:return m->inbox.count;case 5:return m->runner.status;
    case 6:return m->flow.status;case 7:return m->session.owned;case 8:return m->session.operation.acked;
    case 9:return (m->set.held?1:0)|(m->fo->in_flight?2:0);case 10:return selected(m)->owned!=0;
    case 11:return m->inbox.count?m->inbox.rows[0].speech_policy:99;case 12:return m->owner.blocked;
    case 13:return m->log.blocked;case 14:return m->records[1].serial;case 15:return (*current(m)).coordinator.retired;
    case 16:return m->acquired;case 17:return m->set.session!=NULL;case 18:return (*current(m)).begun;
    case 19:return m->records[0].phase;case 20:return (*current(m)).released;
    case 21:return m->execution.calendar_advanced;case 22:return m->execution.successor_run;
    case 23:return m->round;case 24:return m->runner.last_run;case 25:return m->records[1].retry_delay;case 26:return m->records[1].attempts;case 27:return m->unsent_closed;case 28:return m->records[1].auth_blocked;case 29:return m->execution.coordinator.deferred;}
    return 0;
}
static int first_closed(void *p,const br_flow_session_log_binding *binding,const br_flow_session_log_step *steps,unsigned count){
    model *m=p;return m->execution.released&&m->execution.coordinator.retired&&m->execution.coordinator.receipt&&
        m->reaped_runs[0]&&m->closed_runs[0]&&m->allow_reaped&&count==m->first_count&&
        !memcmp(binding,&m->first_binding,sizeof(*binding))&&!memcmp(steps,m->first_steps,count*sizeof(*steps));
}
static int first_owner(void *p,const void *bytes,size_t length){
    model *m=p;unsigned count=0;
    return first_closed(m,&m->first_binding,m->first_steps,m->first_count)&&
        br_schedule_owner_prefix(bytes,length,&m->execution.coordinator.binding,&m->first_binding,m->execution.coordinator.command,
            m->first_steps,m->first_count,&count)==1&&count==m->first_count;
}
int cf_next_connection(model *m){
    /* ERROR closes transport before the original ticket drain releases its
     * ownership. Reobserve the CURRENT closed profile after actual waitpid;
     * the earlier close-request callback is not a closure proof. */
    if(m->round==1&&m->execution.released&&m->reaped_runs[0]&&!m->child&&!m->session.live&&!m->session.owned&&
       br_profile_pump(m->profile,1,7,NULL,NULL)==BR_PROFILE_CLOSED)m->closed_runs[0]=1;
    if(m->round!=1||!m->execution.released||!m->reaped_runs[0]||!m->closed_runs[0]||m->child||m->session.live||m->session.owned)return -1;
    m->first_count=m->log.index+1;m->first_binding=m->log.binding;memcpy(m->first_steps,m->log.steps,sizeof m->first_steps);
    if(br_flow_session_clear(&m->adapter)!=1||eo_saved_close(&m->saved))return -1;
    eo_free(m->fo);m->fo=eo_new();assert(m->fo);m->round=2;m->acquired=0;m->reaped=0;return 1;
}
void cf_break_old(model *m,unsigned kind){
    if(kind==1)m->inbox.count=0;
    if(kind==9)m->inbox.rows[0].result.code[0]^=1;
    if(kind==10)m->log.readonly=1;
    if(kind==11)m->execution.coordinator.failed=0;
    if(kind==4)m->reaped_runs[0]=0;
    if(kind==5)m->closed_runs[0]=0;
    if(kind==6)m->first_steps[0].ticket++;
    if(kind==2||kind==3||kind==7){
        unsigned char bytes[BR_SCHEDULE_BYTES];size_t n=0;br_store *store=kind==2?&m->owner_store:kind==3?m->schedules_store+1:&m->log_store;
        assert(br_store_read(store,bytes,sizeof bytes,&n)==1&&n>20);bytes[kind==7?0:20]^=1;assert(!br_store_write(store,bytes,n));
    }
}
int cf_prepare_next(model *m,int fail){
    assert(m->round==2);uint64_t t=now();
    if(!m->session.live){
        assert(br_session_begin(&m->session,&m->discovery,2,t,(br_session_io){m,receipt,reaped_session,session_close})==1);
        assert(br_profile_session(m->profile,2,8,&m->session)==1);
    }
    m->clock=(struct eo_clock){1,1,INT64_C(1794362400000)+INT64_C(86400000),t};
    if(fail>=1&&fail<=11&&fail!=8)cf_break_old(m,(unsigned)fail);
    if(fail==8){br_schedule_candidate chosen;assert(br_compact_schedule_poll(&m->set,&m->clock,&chosen)==1);}
    if(fail>=101){m->mode=0;m->fail_at=fail-100;m->fsyncs=0;fault_model=m;}
    int rc=br_compact_schedule_session_prepare_after_failure(&m->next_execution,&m->execution,&m->clock,&m->saved,m->fo,&m->object,
        &m->adapter,2,6,m->flows,m->base,"flows",&m->next_binding,m->inputs,sizeof m->inputs,&m->inbox,&m->scratch,first_closed,m);
    fault_model=NULL;return rc;
}
void cf_identity(model *m,unsigned kind){
    if(kind==0)m->next_execution.run=1;if(kind==1)m->next_execution.session_run=1;
    if(kind==2)m->next_execution.epoch=7;if(kind==3)m->next_execution.generation=5;
}
int cf_start_next(model *m,int fail){
    m->mode=fail<0?4:fail>=201?fail:0;m->fail_at=fail>0&&fail<201?fail:0;m->fsyncs=0;fault_model=m;
    int rc=br_compact_schedule_session_start_after_failure(&m->next_execution,&m->clock,"01939000-0000-7000-8000-000000001001",
        &m->inbox,&m->scratch,first_owner,m,first_closed,m);fault_model=NULL;return rc;
}
int cf_legacy(model *m){
    return br_flow_session_log_rebind_closed(&m->log,&m->next_binding,&m->adapter,first_closed,m);
}
int cf_reopen_second(model *m){
    br_store_close(&m->log_store);br_store_close(&m->owner_store);br_store_close(m->schedules_store+1);
    assert(!br_store_open_flow(&m->log_store,m->store_dir)&&!br_store_open_owner(&m->owner_store,m->store_dir));
    assert(!br_store_open_schedule(m->schedules_store+1,m->states[1]));
    br_schedule *s=selected(m);char revision[65],script[65];strcpy(revision,s->revision);strcpy(script,s->script);
    const br_schedule_task *tasks=s->tasks;size_t count=s->count;
    assert(br_schedule_init(s,(br_schedule_io){m->schedules_store+1,read_state,write_state},script,revision,tasks,count,m->records+1,1,&m->sw)==1);
    br_flow_session_log view;unsigned char buffer[BR_FLOW_SESSION_LOG_BYTES];int which=2;
    int rc=br_flow_session_log_open(&view,&m->log_store,&m->next_binding,buffer,sizeof buffer,log_current,m);
    if(rc!=1){which=1;rc=br_flow_session_log_open(&view,&m->log_store,&m->first_binding,buffer,sizeof buffer,log_current,m);}
    assert(rc==1&&view.readonly&&!view.adapter);
    const br_flow_session_log *borrowed=NULL;assert(br_flow_session_log_recovery(&view,&borrowed)==1&&borrowed==&view);
    assert(br_flow_session_log_rebind_closed(&view,&m->next_binding,&m->adapter,first_closed,m)==-1);
    unsigned char bytes[BR_SCHEDULE_OWNER_BYTES];size_t length=0;unsigned published=0;int owner_round=0;
    assert(br_store_read(&m->owner_store,bytes,sizeof bytes,&length)==1);
    if(br_schedule_owner_prefix(bytes,length,&m->execution.coordinator.binding,&m->first_binding,m->execution.coordinator.command,
        m->first_steps,m->first_count,&published)==1&&published==m->first_count)owner_round=1;
    else if(br_schedule_owner_prefix(bytes,length,&m->next_execution.coordinator.binding,&m->next_binding,m->next_execution.coordinator.command,
        NULL,0,&published)==1&&!published)owner_round=2;
    assert(owner_round);return which*1000+(int)view.phase*100+owner_round*10+(int)m->records[1].phase;
}
void b30_free(model *m){
    if(!m)return;if(m->child)(void)sf_reap(m);br_profile_free(m->profile);
    br_store_close(&m->log_store);br_store_close(&m->owner_store);br_store_close(&m->inbox_store);
    for(unsigned i=0;i<2;i++){br_store_close(m->schedules_store+i);close(m->states[i]);}
    /* Runtime release is tested only above. Unresolved objects stay borrowed
     * until this test process exits; teardown never fabricates release proof. */
    if(!m->execution.coordinator.deferred&&!m->set.session&&!m->fo->in_flight&&m->runner.status==BR_RUN_IDLE&&
       !m->schedules[0].blocked&&!m->schedules[1].blocked&&
       br_schedule_storage_valid(m->schedules)&&br_schedule_storage_valid(m->schedules+1)){
        if(m->saved.active)assert(eo_saved_close(&m->saved)==0);eo_free(m->fo);
        struct eo_clock off={0,0,INT64_C(1794362400000),now()};br_schedule_candidate candidate;
        if(m->set.ready){(void)br_compact_schedule_poll(&m->set,&off,&candidate);assert(br_compact_schedule_unbind(&m->set)==1);}
        assert(br_compact_schedule_close(&m->set)==1&&eo_compact_schedule_directory_close(&m->directory)==1&&eo_compact_schedule_root_close(&m->root)==1);
        close(m->flows);close(m->store_dir);close(m->base);free(m);
    }
}
int su_defer(model *m,int fault,int auth){
    m->mode=fault<0?-fault:0;m->fail_at=fault>0?fault:0;m->fsyncs=0;fault_model=m;
    int rc=br_compact_schedule_session_defer_unsent(&m->execution,now(),auth);fault_model=NULL;return rc;
}
void su_allow(model *m,int value){m->allow_reaped=value;}
void su_damage(model *m,unsigned kind){
    if(kind==1)m->session.count=1;
    if(kind==2)m->log.readonly=1;
    if(kind==3)m->log.blocked=1;
    if(kind==4)m->refuse=1;
    if(kind==5||kind==6||kind==7){
        br_store *store=kind==5?&m->log_store:kind==6?&m->owner_store:m->schedules_store+1;
        unsigned char data[BR_SCHEDULE_BYTES];size_t n=0;assert(br_store_read(store,data,sizeof data,&n)==1&&n>20);
        data[20]^=1;assert(!br_store_write(store,data,n));
    }
}
static int su_observed(void *p,const br_flow_session_log_binding *b){
    model *m=p;return !memcmp(b,&m->log.binding,sizeof(*b))&&!m->sends&&!m->child&&
        m->input==-1&&m->unsent_closed&&!m->session.live&&!m->session.owned;
}
int su_reopen(model *m){
    br_store_close(&m->log_store);br_store_close(m->schedules_store+1);
    assert(!br_store_open_flow(&m->log_store,m->store_dir)&&!br_store_open_schedule(m->schedules_store+1,m->states[1]));
    br_flow_session_log view;unsigned char buffer[BR_FLOW_SESSION_LOG_BYTES];
    assert(br_flow_session_log_open(&view,&m->log_store,&m->log.binding,buffer,sizeof buffer,su_observed,m)==1);
    const br_flow_session_log *out=NULL;assert(br_flow_session_log_recovery(&view,&out)==1&&out==&view&&view.readonly&&!view.adapter);
    assert(br_flow_session_log_cancel_unsent(&view,now(),never_visit,m)==-1&&br_flow_session_log_retire_unsent(&view,never_visit,m)==-1);
    assert(br_flow_session_log_retire_scheduled(&view,never_visit,m)==-1);
    br_schedule *s=selected(m);char script[129],revision[65];strcpy(script,s->script);strcpy(revision,s->revision);
    const br_schedule_task *tasks=s->tasks;size_t count=s->count;
    assert(br_schedule_init(s,(br_schedule_io){m->schedules_store+1,read_state,write_state},script,revision,tasks,count,m->records+1,1,&m->sw)==1);
    return view.phase*10+m->records[1].phase;
}
int su_pending(model *m){
    uint64_t mono=m->records[1].retry_since;br_schedule_candidate chosen;
    struct eo_clock early={1,1,m->clock.wall_ms+29999,mono+29999};
    int before=br_compact_schedule_poll(&m->set,&early,&chosen);
    struct eo_clock due={1,1,m->clock.wall_ms+30000,mono+30000};
    int after=br_compact_schedule_poll(&m->set,&due,&chosen);
    return before*10+after;
}
int su_backoff(model *m){return br_schedule_auth_reset(selected(m),0);}
int su_codec(model *m){
    unsigned char original[BR_FLOW_SESSION_LOG_BYTES],data[BR_FLOW_SESSION_LOG_BYTES],work[BR_FLOW_SESSION_LOG_BYTES];
    size_t n=0;assert(br_store_read(&m->log_store,original,sizeof original,&n)==1&&n==453&&original[0]==11);
    for(unsigned mode=0;mode<6;mode++){
        memcpy(data,original,n);size_t length=n;
        if(mode==0)data[0]=9;if(mode==1)data[0]=10;if(mode==2)data[451]=5;
        if(mode==3)data[450]=BR_LOG_LOCAL;if(mode==4)data[452]=1;if(mode==5){memset(data+n,0,45);length+=45;}
        assert(!br_store_write(&m->log_store,data,length));br_flow_session_log view;
        br_flow_session_log_binding expected=m->log.binding;if(mode==3)expected.source=BR_LOG_LOCAL;
        assert(br_flow_session_log_open(&view,&m->log_store,&expected,work,sizeof work,su_observed,m)==-1&&view.blocked);
    }
    assert(!br_store_write(&m->log_store,original,n));return 1;
}
static void failure_event(void *p,const br_session *s,uint64_t t,int event){
    model *m=p;if(event!=BR_OP_ERROR)return;
    assert(s==&m->session&&s->operation.last_event==BR_OP_ERROR);m->failure_callbacks++;
    if(m->failure_bad==1)m->refuse=1;
    if(m->failure_bad==2)m->session.tickets[m->adapter.slot].result_hash[0]^=1;
    if(m->failure_bad==3)m->inbox.blocked=1;
    if(m->failure_bad==4)su_damage(m,7);
    m->mode=m->failure_fault<0?-m->failure_fault:0;m->fail_at=m->failure_fault>0?m->failure_fault:0;m->fsyncs=0;fault_model=m;
    m->failure_result=br_compact_schedule_session_failure(&m->execution,t,&m->inbox,INT64_C(1794362400100),1,&m->scratch);
    fault_model=NULL;
}
int ff_arm(model *m,int fault,int bad){
    m->failure_fault=fault;m->failure_bad=bad;
    return br_profile_events(m->profile,1,7,failure_event,m);
}
int ff_get(model *m,unsigned key){
    switch(key){case 0:return m->failure_result;case 1:return m->failure_callbacks;case 2:return m->execution.coordinator.failed;
    case 3:return m->session.live;case 4:return m->closes;case 5:return m->inbox.count?(int)m->inbox.rows[0].result.origin:-1;
    case 6:return m->inbox.count?(int)m->inbox.rows[0].audible:-1;case 7:return m->inbox.count?(int)m->inbox.rows[0].state:-1;
    case 8:return m->log.index;case 9:return m->log.binding.count;}return 0;
}
const char *ff_text(model *m){return m->inbox.count?m->inbox.rows[0].result.text:NULL;}
const char *ff_code(model *m){return m->inbox.count?m->inbox.rows[0].result.code:NULL;}
int ff_poll(model *m){return br_compact_schedule_session_failure_poll(&m->execution,now());}
int ff_retire(model *m,int fault){
    m->mode=fault<0?-fault:0;m->fail_at=fault>0?fault:0;m->fsyncs=0;fault_model=m;
    int rc=br_compact_schedule_session_retire_failure(&m->execution,&m->inbox,&m->scratch);fault_model=NULL;return rc;
}
int ff_direct(model *m){return br_compact_schedule_session_failure(&m->execution,now(),&m->inbox,INT64_C(1794362400100),1,&m->scratch);}
static int failure_observed(void *p,const br_flow_session_log_binding *b){
    model *m=p;return !memcmp(b,&m->log.binding,sizeof *b)&&m->sends&&m->acquired&&m->execution.started&&
        !strcmp(b->script,m->execution.coordinator.binding.script)&&b->run==m->execution.run;
}
int ff_reopen(model *m){
    br_store_close(&m->log_store);br_store_close(m->schedules_store+1);br_store_close(&m->inbox_store);
    assert(!br_store_open_flow(&m->log_store,m->store_dir)&&!br_store_open_schedule(m->schedules_store+1,m->states[1])&&
        !br_store_open(&m->inbox_store,m->store_dir));
    br_flow_session_log view;unsigned char work[BR_FLOW_SESSION_LOG_BYTES];
    assert(br_flow_session_log_open(&view,&m->log_store,&m->log.binding,work,sizeof work,failure_observed,m)==1);
    for(unsigned i=0;i<sizeof view.failure_hash;i++)assert(!view.failure_hash[i]);
    const br_flow_session_log *out=NULL;assert(br_flow_session_log_recovery(&view,&out)==1&&out==&view&&view.readonly&&!view.adapter);
    assert(br_flow_session_log_record_failure(&view,never_visit,m)==-1&&br_flow_session_log_retire_failure(&view,never_visit,m)==-1&&
        br_flow_session_log_retire_scheduled(&view,never_visit,m)==-1);
    br_schedule *s=selected(m);char script[129],revision[65];strcpy(script,s->script);strcpy(revision,s->revision);
    const br_schedule_task *tasks=s->tasks;size_t count=s->count;
    assert(br_schedule_init(s,(br_schedule_io){m->schedules_store+1,read_state,write_state},script,revision,tasks,count,m->records+1,1,&m->sw)==1);
    assert(!br_inbox_open_sync(&m->inbox,&m->inbox_store,ledger,synchronous,m));
    return view.phase*10+m->records[1].phase;
}

int fn_old_entries(model *m){
    assert(m->round==2);
    if(br_compact_schedule_session_prepare_next(&m->next_execution,&m->execution,&m->clock,&m->saved,m->fo,&m->object,
        &m->adapter,2,6,m->flows,m->base,"flows",&m->next_binding,m->inputs,sizeof m->inputs,&m->inbox,&m->scratch,first_closed,m)!=-1)return 0;
    if(br_compact_schedule_session_prepare_retry(&m->next_execution,&m->execution,&m->clock,&m->saved,m->fo,&m->object,
        &m->adapter,2,6,m->flows,m->base,"flows",&m->next_binding,m->inputs,sizeof m->inputs,first_closed,m)!=-1)return 0;
    if(br_compact_schedule_session_start_next(&m->next_execution,&m->clock,"01939000-0000-7000-8000-000000001001",
        &m->inbox,&m->scratch,first_owner,m,first_closed,m)!=-1)return 0;
    return br_compact_schedule_session_start_retry(&m->next_execution,&m->clock,"01939000-0000-7000-8000-000000001001",
        first_owner,m,first_closed,m)==-1;
}
