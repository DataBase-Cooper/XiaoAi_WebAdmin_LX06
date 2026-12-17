/* LX06_TEST_FIXTURE_ONLY. Real A saved files/parser, B profile/FLOW/stores/K6.
 * Resource/CTL certificates are explicit HOST models, NOT real device proof.
 * Strict provenance compares the actual original session/log identities and
 * canonical owner bytes; no unconditional strict1 owner callback is supplied. */
#define _GNU_SOURCE
#include "../../../../runtime/dialogue-core/bridge/object_flow.h"
#include "../../../../runtime/dialogue-core/bridge/profile.h"
#include <assert.h>
#include <fcntl.h>
#include <openssl/sha.h>
#include <signal.h>
#include <time.h>
#include <unistd.h>
typedef struct {
    struct eo_owner *source;struct eo_saved_source saved;
    br_object_flow object;br_object_flow_run run;
    br_discovery discovery;br_session session;br_flow flow;br_flow_session adapter;
    br_flow_session_log log,recovered;br_flow_owner_store owner,recovered_owner;
    br_flow_session_log_binding binding,old_binding;
    br_flow_session_log_step old_steps[16];br_session old_session;
    unsigned old_count;int old_completed;
    br_store log_disk,owner_disk,inbox_disk;br_inbox inbox;
    br_result result;br_result_progress progress;
    unsigned char wire[8240],log_wire[1536],recovery_wire[1536];
    br_profile *profile;int directory,source_directory,settings_directory;
    int sends,events,closed,resources,ctl,provenance,transport_closed,fail_at,fsyncs;
    uint64_t session_run,epoch,flow_run,generation;
} unified;
_Static_assert(sizeof(unified)<=1024u*1024u,"bounded HOST chain state; parse/source scratch and TLS separate");
static unified *fault_model;
int __real_fsync(int);
int __wrap_fsync(int fd){
    if(fault_model&&fault_model->fail_at&&++fault_model->fsyncs==fault_model->fail_at)return -1;
    return __real_fsync(fd);
}
static uint64_t now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static int digest(const void *bytes,size_t n,char out[65]){
    static const char h[]="0123456789abcdef";unsigned char b[32];if(!SHA256(bytes,n,b))return -1;
    for(unsigned i=0;i<32;i++){out[2*i]=h[b[i]>>4];out[2*i+1]=h[b[i]&15];}out[64]=0;return 1;
}
static int nfc(void *p,const char *s){(void)p;/* Tests use only the ASCII subset. */
    size_t n=strlen(s);if(!n||n>32)return 0;for(size_t i=0;i<n;i++)if((unsigned char)s[i]>=128)return 0;return 1;}
static br_flow_session_log *active_log(unified *m){return m->run.log?m->run.log:&m->log;}
static int log_current(void *p,const br_flow_session_log_binding *b){
    unified *m=p;
    return m->provenance==1&&m->saved.active&&m->source&&m->source->view&&
        ((!memcmp(b,&m->binding,sizeof(*b))&&b->run==m->flow_run&&
        b->session_run==m->session_run&&b->epoch==m->epoch&&b->generation==m->generation)||
        (m->old_completed&&!memcmp(b,&m->old_binding,sizeof(*b))&&
        m->old_session.run==b->session_run&&m->old_session.epoch==b->epoch&&!m->old_session.live&&!m->old_session.owned))&&
        !b->ctl_run&&!b->cycle&&!b->job&&
        !strcmp(b->flow_sha256,m->source->origin.flow)&&!strcmp(b->revision,m->source->origin.settings);
}
/* The codec compares the whole image, not merely count or a header hash.
 * UNKNOWN associations remain NULL: no phone TASK is invented for a sync step. */
static int exact_image(unified *m,const void *bytes,size_t n,int proposed){
    br_flow_session_log *j=active_log(m);
    if(!log_current(m,&j->binding))return 0;
    unsigned count=j->phase==BR_FLOW_SESSION_LOG_BOUND?0:j->index+1;
    if(!bytes&&!n)return !proposed&&j->phase==BR_FLOW_SESSION_LOG_BOUND;
    unsigned char expected[BR_FLOW_OWNER_HANDOFF_BYTES];size_t z=0;
    const br_result *ids[BR_FLOW_STEPS]={0};
    if(m->old_completed&&log_current(m,&m->old_binding)&&
       br_flow_owner_handoff_encode(&m->old_binding,m->old_steps,ids,m->old_count,expected,sizeof expected,&z)==1&&
       z==n&&!memcmp(expected,bytes,n)){memset(expected,0,sizeof expected);return 1;}
    for(unsigned i=proposed?count:0;i<=count;i++){
        if(br_flow_owner_handoff_encode(&j->binding,j->steps,ids,i,expected,sizeof expected,&z)==1&&
           z==n&&!memcmp(expected,bytes,n)){memset(expected,0,sizeof expected);return 1;}
    }
    memset(expected,0,sizeof expected);return 0;
}
static int image_current(void *p,const void *b,size_t n){return exact_image(p,b,n,1);}
static int previous(void *p,const void *b,size_t n){return exact_image(p,b,n,0);}
static int ledger(void *p,const br_result *r){(void)p;(void)r;return 0;}
static int synchronous(void *p,const br_result *r){
    unified *m=p;br_flow_session_log_binding *b=&m->binding;br_flow_session_log *j=active_log(m);
    if(m->old_completed&&r->origin==1&&r->epoch==m->old_binding.epoch&&r->local.serial==m->old_binding.run&&
       !strcmp(r->command_id,m->old_steps[0].command)&&!strcmp(r->local.script,m->old_binding.script)&&
       !strcmp(r->local.revision,m->old_binding.revision)&&!strncmp(r->local.task,m->old_binding.flow_sha256,32)&&!r->local.task[32])
        return log_current(m,&m->old_binding);
    return log_current(m,b)&&r->origin==1&&r->epoch==b->epoch&&r->local.serial==b->run&&
        !strcmp(r->command_id,j->steps[0].command)&&!strcmp(r->local.script,b->script)&&
        !strcmp(r->local.revision,b->revision)&&!strncmp(r->local.task,b->flow_sha256,32)&&!r->local.task[32]&&
        m->flow.status==BR_FLOW_DONE&&j->phase>=BR_FLOW_REAPED;
}
static int receipt(void *p,uint64_t run,uint64_t epoch,const char *c,const char *t){
    (void)p;(void)run;(void)epoch;(void)c;(void)t;return 0;
}
static int reaped(void *p,uint64_t run,uint64_t epoch,const char *command,const char *task){
    unified *m=p;const br_session *s=&m->session;
    return m->resources==1&&m->ctl==1&&run==s->run&&epoch==s->epoch&&s->count&&s->terminal&&
        s->tickets[s->count-1].result_type==BR_WIRE_READY&&
        !strcmp(command,s->tickets[s->count-1].command)&&!strcmp(task,s->tickets[s->count-1].task)&&
        !s->operation.confirmed_audio&&s->operation.completed;
}
static void close_session(void *p,uint64_t run,uint64_t epoch){
    unified *m=p;if(run==m->session_run&&epoch==m->epoch)m->closed++;
}
static void event(void *p,uint64_t run,uint64_t ticket,const br_operation *op,int e){
    unified *m=p;assert(run==m->flow_run&&ticket==m->adapter.ticket&&op==&m->session.operation&&(e<0||op->last_event==e));m->events++;
}
static void profile_event(void *p,const br_session *s,uint64_t time,int event){
    unified *m=p;assert(s==&m->session);
    if(m->run.held&&m->adapter.active&&(event==BR_OP_ACK||event==BR_OP_READY||event==BR_OP_ERROR||event==BR_OP_TIMEOUT||event==BR_OP_CLOSED))
        (void)br_object_flow_event(&m->run,m->flow_run,m->adapter.ticket,time,event);
}
static int send_step(void *p,uint64_t run,uint64_t session_run,uint64_t ticket,uint64_t epoch,uint64_t generation,const void *bytes,size_t n){
    unified *m=p;br_flow_session_log *j=active_log(m);unsigned char image[BR_FLOW_OWNER_HANDOFF_BYTES];size_t z=0;unsigned count=0;
    assert(run==m->flow_run&&session_run==m->session_run&&epoch==m->epoch&&generation==m->generation&&ticket==m->adapter.ticket);
    /* Actual locked readback of BOTH original files before TLS submission. */
    assert(j->phase==BR_FLOW_PREPARE&&br_store_read(&m->owner_disk,image,sizeof image,&z)==1);
    assert(br_flow_owner_handoff_prefix(image,z,&m->binding,j->steps,j->index+1,&count)==1&&count==j->index+1);
    br_flow_session_log observed;unsigned char work[1536];
    assert(br_flow_session_log_open(&observed,&m->log_disk,&m->binding,work,sizeof work,log_current,m)==1&&observed.phase==BR_FLOW_PREPARE);
    assert(observed.steps[observed.index].ticket==ticket);m->sends++;
    return br_profile_submit(m->profile,session_run,epoch,bytes,n);
}
void *u40_new(const char *state,const char *scripts,const char *settings,const char *record){
    signal(SIGPIPE,SIG_IGN);unified *m=calloc(1,sizeof(*m));assert(m);
    m->directory=open(state,O_RDONLY|O_DIRECTORY);m->source_directory=open(scripts,O_RDONLY|O_DIRECTORY);
    m->settings_directory=open(settings,O_RDONLY|O_DIRECTORY);assert(m->directory>=0&&m->source_directory>=0&&m->settings_directory>=0);
    m->source=eo_new();m->profile=br_profile_new();m->provenance=m->resources=m->ctl=1;
    int dirs[]={m->source_directory,m->settings_directory,m->directory};
    int parents[3];char parent_path[3][1024];const char *entries[3];const char *paths[]={scripts,settings,state};
    for(unsigned i=0;i<3;i++){
        assert(strlen(paths[i])<sizeof parent_path[i]);strcpy(parent_path[i],paths[i]);
        char *end=strrchr(parent_path[i],'/');assert(end&&end!=parent_path[i]&&end[1]);
        entries[i]=end+1;*end=0;parents[i]=open(parent_path[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parents[i]>=0);
    }
    const char *names[]={"target.sh",record,"bridge_flows.json"};
    int loaded=eo_saved_load(&m->saved,m->source,dirs,parents,entries,names,1,digest,nfc,NULL);
    for(unsigned i=0;i<3;i++)close(parents[i]);
    if(loaded){
        br_profile_free(m->profile);eo_free(m->source);close(m->directory);close(m->source_directory);close(m->settings_directory);free(m);return NULL;
    }
    assert(!br_store_open_flow(&m->log_disk,m->directory));assert(!br_store_open_owner(&m->owner_disk,m->directory));
    assert(!br_store_open(&m->inbox_disk,m->directory));
    assert(!br_inbox_open_sync(&m->inbox,&m->inbox_disk,ledger,synchronous,m));
    assert(br_flow_session_init(&m->adapter,&m->flow,&m->session,m->wire,sizeof m->wire,(br_flow_session_io){m,send_step,event})==1);
    assert(br_flow_owner_store_init(&m->owner,&m->owner_disk,m->wire,BR_FLOW_OWNER_HANDOFF_BYTES,image_current,m)==1);
    m->flow_run=m->session_run=1;m->epoch=7;m->generation=5;
    return m;
}
int u40_dial(unified *m,unsigned port,const char *ca,const char *token,const unsigned char *pin,const void *open,size_t n){
    br_profile_config c={.host="127.0.0.1",.port=port,.ca_file=ca,.token=token};memcpy(c.spki_sha256,pin,32);
    return br_profile_dial(m->profile,&c,&m->discovery,m->session_run,m->epoch,open,n);
}
int u40_start(unified *m,const char *name,int scheduled){
    if(m->run.held||m->adapter.bound)return -1;
    if(br_object_flow_copy(&m->object,m->source,&m->source->origin,name)!=1)return -1;
    if(br_session_begin(&m->session,&m->discovery,m->session_run,now(),(br_session_io){m,receipt,reaped,close_session})!=1)return -1;
    if(br_profile_session(m->profile,m->session_run,m->epoch,&m->session)!=1)return -1;
    m->binding=(br_flow_session_log_binding){.run=m->flow_run,.session_run=m->session_run,.epoch=m->epoch,.generation=m->generation,
        .count=(unsigned)m->object.definition.count,.source=scheduled?BR_LOG_SCHEDULED:BR_LOG_LOCAL};
    strcpy(m->binding.script,"target.sh");strcpy(m->binding.flow_sha256,m->source->origin.flow);
    strcpy(m->binding.revision,m->source->origin.settings);char input[97];memcpy(input,m->source->origin.flow,64);
    size_t namesize=strlen(name);memcpy(input+64,name,namesize);digest(input,64+namesize,m->binding.definition_sha256);
    digest("{}",2,m->binding.inputs_sha256);
    if(br_flow_session_log_open(&m->log,&m->log_disk,&m->binding,m->log_wire,sizeof m->log_wire,log_current,m)!=0)return -1;
    int rc=br_object_flow_start(&m->run,&m->object,m->source,&m->source->origin,name,&m->adapter,&m->log,&m->owner,
        now(),eo_saved_current,&m->saved,previous,m);
    if(rc==1)assert(br_profile_events(m->profile,m->session_run,m->epoch,profile_event,m)==1);
    return rc;
}
int u40_pump(unified *m){
    return br_profile_pump(m->profile,m->session_run,m->epoch,NULL,NULL);
}
int u40_dispatch(unified *m,unsigned ticket,int fail){
    char uuid[37];snprintf(uuid,sizeof uuid,"01939000-0000-7000-8000-%012u",ticket+1);
    fault_model=m;m->fail_at=fail;m->fsyncs=0;
    int rc=br_object_flow_dispatch(&m->run,m->flow_run,ticket,now(),uuid);fault_model=NULL;return rc;
}
int u40_poll(unified *m,int preempt){return br_object_flow_poll(&m->run,m->flow_run,now(),preempt);}
int u40_timeout(unified *m){
    return br_object_flow_poll(&m->run,m->flow_run,now()+900001,0);
}
int u40_result(unified *m){return br_object_flow_result(&m->run,&m->inbox,UINT64_C(1794721200000),1,&m->result,&m->progress);}
static int full_closed(void *p,const br_flow_session_log_binding *b,const br_flow_session_log_step *steps,unsigned n){
    unified *m=p;
    if(m->old_completed&&!memcmp(b,&m->old_binding,sizeof(*b))){
        if(!log_current(m,b)||m->resources!=1||m->ctl!=1||n!=m->old_count||m->old_session.live||m->old_session.owned||
           m->old_session.count!=n||m->inbox.count!=1||m->inbox.rows[0].state!=BR_SILENT||
           m->inbox.rows[0].result.epoch!=b->epoch)return 0;
        for(unsigned i=0;i<n;i++)if(steps[i].ticket!=m->old_steps[i].ticket||
            strcmp(steps[i].command,m->old_session.tickets[i].command)||
            m->old_session.tickets[i].result_type!=BR_WIRE_READY)return 0;
        return 1;
    }
    if(!log_current(m,b)||!m->transport_closed||m->session.live||m->session.owned||m->resources!=1||m->ctl!=1||
       m->flow.status!=BR_FLOW_DONE||n!=b->count||m->session.count!=n||m->inbox.count!=1||
       !m->run.result_handed_off||m->inbox.rows[0].state!=BR_SILENT||!synchronous(m,&m->result))return 0;
    for(unsigned i=0;i<n;i++)if(steps[i].ticket!=i+1||strcmp(steps[i].command,m->session.tickets[i].command)||
        m->session.tickets[i].generation!=b->generation||m->session.tickets[i].result_type!=BR_WIRE_READY)return 0;
    return 1;
}
int u40_close(unified *m){br_profile_close(m->profile,m->session_run,m->epoch);m->transport_closed=1;return !m->session.live&&!m->session.owned;}
int u40_retire(unified *m){return br_object_flow_retire(&m->run,full_closed,m);}
int u40_reopen(unified *m){
    br_store_close(&m->log_disk);br_store_close(&m->owner_disk);br_store_close(&m->inbox_disk);
    assert(!br_store_open_flow(&m->log_disk,m->directory));assert(!br_store_open_owner(&m->owner_disk,m->directory));
    assert(!br_store_open(&m->inbox_disk,m->directory));
    int rc=br_flow_session_log_open(&m->recovered,&m->log_disk,&m->binding,m->recovery_wire,sizeof m->recovery_wire,log_current,m);
    if(rc!=1)return -1;
    const br_flow_session_log *v=NULL;if(br_flow_session_log_recovery(&m->recovered,&v)!=1)return -1;
    assert(v==&m->recovered&&v->readonly&&!v->adapter);
    assert(br_flow_owner_store_init(&m->recovered_owner,&m->owner_disk,m->wire,BR_FLOW_OWNER_HANDOFF_BYTES,image_current,m)==1);
    int audit=br_flow_owner_store_audit(&m->recovered_owner,&m->recovered);
    if(audit!=BR_OWNER_ALIGNED)return -10-audit;
    assert(!br_inbox_open_sync(&m->inbox,&m->inbox_disk,ledger,synchronous,m));
    return (int)m->recovered.phase;
}
int u40_prepare_new_intent(unified *m){
    if(m->run.held||m->recovered.phase!=BR_FLOW_SESSION_LOG_RETIRED||!m->recovered.readonly||
       full_closed(m,&m->binding,m->log.steps,m->binding.count)!=1)return -1;
    m->old_binding=m->binding;m->old_session=m->session;m->old_count=m->binding.count;
    memcpy(m->old_steps,m->log.steps,sizeof m->old_steps);m->old_completed=1;
    if(br_flow_session_clear(&m->adapter)!=1)return -1;
    m->flow_run++;m->session_run++;m->epoch++;m->generation++;m->transport_closed=0;return 1;
}
int u40_new_intent(unified *m,const char *name){
    if(!m->old_completed||m->run.held)return -1;
    if(br_session_begin(&m->session,&m->discovery,m->session_run,now(),(br_session_io){m,receipt,reaped,close_session})!=1)return -1;
    if(br_profile_session(m->profile,m->session_run,m->epoch,&m->session)!=1)return -1;
    m->binding=m->old_binding;m->binding.run=m->flow_run;m->binding.session_run=m->session_run;
    m->binding.epoch=m->epoch;m->binding.generation=m->generation;
    int rc=br_object_flow_new_intent(&m->run,&m->object,m->source,&m->source->origin,name,
        &m->adapter,&m->recovered,&m->recovered_owner,&m->binding,now(),eo_saved_current,&m->saved,
        previous,m,full_closed,m);
    if(rc==1)assert(br_profile_events(m->profile,m->session_run,m->epoch,profile_event,m)==1);
    return rc;
}
int u40_old_callback(unified *m){
    unsigned char before[sizeof m->adapter];memcpy(before,&m->adapter,sizeof before);
    int rc=br_object_flow_event(&m->run,1,1,UINT64_MAX,BR_OP_READY);
    br_profile_close(m->profile,1,7);
    return rc<0&&!memcmp(before,&m->adapter,sizeof before)&&m->session.live;
}
int u40_stale(unified *m){
    unsigned char before[sizeof(m->adapter)];memcpy(before,&m->adapter,sizeof before);
    int a=br_object_flow_dispatch(&m->run,m->flow_run+1,99,UINT64_MAX,"01939000-0000-7000-8000-000000000099");
    int b=br_object_flow_event(&m->run,m->flow_run+1,1,UINT64_MAX,BR_OP_READY);
    return a<0&&b<0&&!memcmp(before,&m->adapter,sizeof before);
}
int u40_edit(unified *m){return eo_revoke(m->source);}
int u40_source_close(unified *m){return eo_saved_close(&m->saved);}
int u40_current(unified *m){return eo_saved_current(&m->saved,&m->source->origin);}
void u40_proof(unified *m,unsigned key,int value){if(key==0)m->resources=value;if(key==1)m->ctl=value;if(key==2)m->provenance=value;}
unsigned u40_get(unified *m,unsigned key){
    switch(key){case 0:return m->discovery.phase;case 1:return m->sends;case 2:return m->flow.status;
    case 3:return active_log(m)->phase;case 4:return m->session.count;case 5:return m->session.owned;
    case 6:return m->session.operation.acked;case 7:return m->source->in_flight;case 8:return m->inbox.count;
    case 9:return m->log.blocked;case 10:return m->owner.blocked;case 11:return m->saved.active;
    case 12:return m->progress.terminal;case 13:return m->progress.origin;case 14:return m->run.held;
    case 15:return m->inbox.count?(unsigned)(m->inbox.rows[0].expires_ms-m->inbox.rows[0].received_ms):0;}
    return 0;
}
const char *u40_text(unified *m){return m->progress.text;}
const char *u40_status(unified *m){
    return br_object_flow_outcome(&m->run);
}
void u40_free(unified *m){
    if(!m)return;br_profile_free(m->profile);br_store_close(&m->log_disk);br_store_close(&m->owner_disk);br_store_close(&m->inbox_disk);
    /* Process teardown destroys private host memory; it is never a runtime
     * release API or retirement proof. Unresolved disk files remain intact. */
    if(m->saved.active){for(unsigned i=0;i<3;i++){close(m->saved.file[i]);close(m->saved.directory[i]);close(m->saved.parent[i]);}close(m->saved.lock);}
    close(m->directory);close(m->source_directory);close(m->settings_directory);
    free(m->source->view);free(m->source);memset(m,0,sizeof(*m));free(m);
}
#ifdef U40_NATIVE_MAIN
int main(int argc,char **argv){
    assert(argc==9);unified *m=u40_new(argv[1],argv[2],argv[3],argv[4]);assert(m);
    unsigned char pin[32];for(unsigned i=0;i<32;i++){unsigned x;assert(sscanf(argv[8]+2*i,"%2x",&x)==1);pin[i]=(unsigned char)x;}
    static const char open[]={"{\"action\":\"caps.request\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"script_id\":\"target.sh\",\"wake_source\":\"local\"}"};
    assert(u40_dial(m,(unsigned)strtoul(argv[5],NULL,10),argv[6],argv[7],pin,open,strlen(open))==1);
    uint64_t limit=now()+3000;
    while(m->discovery.phase!=BR_DISC_READY&&now()<limit){assert(u40_pump(m)>=0);usleep(1000);}
    assert(m->discovery.phase==BR_DISC_READY&&u40_start(m,"sample",0)==1);
    for(unsigned i=1;i<=2;i++){
        assert(u40_dispatch(m,i,0)==BR_FLOW_WAIT);limit=now()+3000;
        while(m->flow.status==BR_FLOW_WAIT&&now()<limit){
            assert(u40_pump(m)>=0);
            if(m->session.operation.last_event==BR_OP_ACK)assert(m->flow.status==BR_FLOW_WAIT);
            usleep(1000);
        }
        assert(m->flow.status==BR_FLOW_DRAINING);assert(u40_poll(m,0)==(i==2?BR_FLOW_DONE:BR_FLOW_NEXT));
    }
    assert(u40_result(m)==1&&m->inbox.count==1&&u40_close(m)==1&&u40_retire(m)==1);
    assert(u40_reopen(m)==BR_FLOW_SESSION_LOG_RETIRED&&m->sends==2);
    assert(u40_source_close(m)==0&&u40_edit(m)==0);u40_free(m);
    puts("actual A saved source/TLS/FLOW/owner/K6/reopen: pass");return 0;
}
#endif
