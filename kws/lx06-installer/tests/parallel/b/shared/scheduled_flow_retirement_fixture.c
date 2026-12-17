/* LX06_TEST_FIXTURE_ONLY: original B30 actual TLS/stores/K6 model, extended
 * with waitpid-backed owned resources. Not device/source-manager acceptance. */
#include "t268d_schedule_fixture.c"
#include <sys/wait.h>
#include <sys/syscall.h>
#include <errno.h>
static struct {model *owner;pid_t child;int input,reaped;} resource;
static int owned_reaped(model *m){
    return resource.owner==m&&resource.child==0&&resource.reaped&&m->reap;
}
static int actual_global(void *p,uint64_t run,uint64_t epoch){
    model *m=p;return run==m->coordinator.binding.run&&epoch==m->log.binding.epoch&&
        owned_reaped(m)&&!m->session.live&&!m->session.owned;
}
static int actual_session(void *p,uint64_t run,uint64_t epoch,const char *command,const char *task){
    model *m=p;(void)task;
    return run==m->log.binding.session_run&&epoch==m->log.binding.epoch&&
        !strcmp(command,m->flow.command)&&owned_reaped(m);
}
static int actual_send(void *p,uint64_t r,uint64_t sr,uint64_t t,uint64_t e,uint64_t g,const void *b,size_t n){
    model *m=p;assert(resource.owner==m&&!resource.child);
    int fds[2];assert(pipe(fds)==0);pid_t child=fork();assert(child>=0);
    if(!child){
        /* Retain only our owned pipe, never a parent TLS/socket descriptor. */
        if(dup2(fds[0],STDIN_FILENO)<0||syscall(SYS_close_range,3u,~0u,0u)<0)_exit(2);
        char value;ssize_t got;
        do{got=read(STDIN_FILENO,&value,1);}while(got<0&&errno==EINTR);
        close(STDIN_FILENO);_exit(got==0?0:1);
    }
    close(fds[0]);resource.child=child;resource.input=fds[1];resource.reaped=0;
    return send_step(p,r,sr,t,e,g,b,n);
}
void sf_bind(model *m){
    assert(!resource.child);resource.owner=m;resource.input=-1;resource.reaped=0;
    m->runner.io.reaped=actual_global;m->session.io.reaped=actual_session;m->adapter.io.send=actual_send;
}
int sf_reap(model *m){
    if(resource.owner!=m||!resource.child)return -1;
    int status=0;pid_t child=resource.child;
    assert(waitpid(child,&status,WNOHANG)==0); /* real owned child is still live */
    assert(close(resource.input)==0);resource.input=-1;
    pid_t got;do{got=waitpid(child,&status,0);}while(got<0&&errno==EINTR);
    if(got!=child||!WIFEXITED(status)||WEXITSTATUS(status)!=0)return -1;
    resource.child=0;resource.reaped=1;return 1;
}
void sf_cleanup(model *m){
    if(resource.owner==m){if(resource.child)(void)sf_reap(m);memset(&resource,0,sizeof(resource));}
}
int sf_retire(model *m,int fail){
    if(fail){fault_model=m;m->fail_at=fail;m->fsyncs=0;}
    int rc=br_schedule_session_retire(&m->coordinator,1,&m->inbox,&m->scratch);
    fault_model=NULL;return rc;
}
int sf_retired(model *m){return m->coordinator.retired;}
int sf_held(model *m){return (m->so->in_flight?1:0)|(m->fo->in_flight?2:0);}
int sf_current_terminal(model *m){
    return br_schedule_terminal_current(&m->schedule,m->records[0].serial,m->records[0].epoch,m->records[0].command);
}
static int observed_current(void *p,const br_flow_session_log_binding *b){
    model *m=p;return m->acquired&&m->so->in_flight&&m->fo->in_flight&&
        !memcmp(b,&m->log.binding,sizeof(*b))&&b->run==m->coordinator.binding.run&&
        b->epoch==m->records[0].epoch&&m->records[0].serial==m->coordinator.binding.serial&&
        !strcmp(m->records[0].command,m->coordinator.command)&&
        (m->records[0].phase==BR_SCHED_TERMINAL||m->records[0].phase==BR_SCHED_UNKNOWN);
}
static int never_visit(void *p,const br_flow_session_log *j){(void)p;(void)j;assert(0);return -1;}
int sf_reopen(model *m){
    br_store_close(&m->log_store);assert(br_store_open_flow(&m->log_store,m->directory)==0);
    br_flow_session_log view;unsigned char scratch[BR_FLOW_SESSION_LOG_BYTES];
    int rc=br_flow_session_log_open(&view,&m->log_store,&m->log.binding,scratch,sizeof(scratch),observed_current,m);
    if(rc!=1)return rc;
    const br_flow_session_log *borrowed=NULL;
    assert(br_flow_session_log_recovery(&view,&borrowed)==1&&borrowed==&view);
    assert(br_flow_session_log_retire_scheduled(&view,never_visit,m)==-1);
    assert(br_flow_session_log_retire(&view,observed_current,m)==-1);
    return (int)view.phase;
}
void sf_break(model *m,unsigned kind){
    if(kind==0)m->inbox.count=0;
    if(kind==1)m->inbox.rows[0].result.epoch++;
    if(kind==2)m->records[0].phase=BR_SCHED_UNKNOWN;
    if(kind==6)m->session.tickets[m->session.count-1].command[35]='f';
    if(kind==7)m->refuse=1;
    if(kind==8)m->inbox.blocked=1;
    if(kind==3||kind==4||kind==5){
        unsigned char image[BR_SCHEDULE_BYTES];size_t n=0;
        br_store *store=kind==3?&m->owner_store:kind==4?&m->log_store:&m->schedule_store;
        assert(br_store_read(store,image,sizeof(image),&n)==1&&n>20);
        image[20]^=1;assert(br_store_write(store,image,n)==0);
    }
}
int sf_codec_mutation(model *m,unsigned schema,unsigned phase){
    unsigned char image[BR_FLOW_SESSION_LOG_BYTES];size_t n=0;
    assert(br_store_read(&m->log_store,image,sizeof(image),&n)==1&&n>453);
    image[0]=(unsigned char)schema;image[1]=image[2]=image[3]=0;image[451]=(unsigned char)phase;
    assert(br_store_write(&m->log_store,image,n)==0);
    br_flow_session_log view;
    return br_flow_session_log_open(&view,&m->log_store,&m->log.binding,image,sizeof(image),observed_current,m);
}
