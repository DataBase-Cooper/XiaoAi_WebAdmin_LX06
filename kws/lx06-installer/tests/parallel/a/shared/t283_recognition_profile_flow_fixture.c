/* Synthetic ASR/model and loopback TLS peer; ORIGINAL A delivery, selected
 * source, profile/session, FLOW, durable log/owner and K6 consumers. Resource
 * reap observes owned pipe FDs; this does not certify a device/audio registry. */
#include "recognition-flow-profile.inc"
#include "flow_owner_handoff.h"
#include <signal.h>
#include <time.h>
typedef struct {
    br_profile_owner *owner;br_profile_flow flow;struct rec_flow_profile delivery;
    br_flow_session_log log;br_flow_owner_store store;br_flow_session_log_binding binding;
    br_store log_disk,owner_disk,inbox_disk;br_inbox inbox;br_result result;br_result_progress progress;
    unsigned char log_wire[BR_FLOW_SESSION_LOG_BYTES];
    int resource[2],closes,directory,mode;
} pf_fixture;
static pf_fixture *pf;
static uint64_t pf_now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000+(unsigned long)t.tv_nsec/1000000;}
static int pf_log_current(void *p,const br_flow_session_log_binding *b){
    pf_fixture *f=p;return f&&ge_saved.active&&ge_owner&&ge_owner->view&&
        !memcmp(b,&f->binding,sizeof(*b))&&b->run==31&&b->session_run==3&&b->epoch==4&&b->generation==5&&
        !strcmp(b->flow_sha256,ge_owner->origin.flow)&&!strcmp(b->revision,ge_owner->origin.settings);
}
static int pf_image(pf_fixture *f,const void *raw,size_t n,int proposed){
    br_flow_session_log *j=&f->log;if(!pf_log_current(f,&j->binding))return 0;
    unsigned count=j->phase==BR_FLOW_SESSION_LOG_BOUND?0:j->index+1;
    if(!raw&&!n)return !proposed&&j->phase==BR_FLOW_SESSION_LOG_BOUND;
    unsigned char expected[BR_FLOW_OWNER_HANDOFF_BYTES];size_t z=0;const br_result *ids[BR_FLOW_STEPS]={0};
    for(unsigned i=proposed?count:0;i<=count;i++)if(br_flow_owner_handoff_encode(&j->binding,j->steps,ids,i,expected,sizeof expected,&z)==1&&
        z==n&&!memcmp(expected,raw,n))return 1;
    return 0;
}
static int pf_image_current(void *p,const void *raw,size_t n){return pf_image(p,raw,n,1);}
static int pf_previous(void *p,const void *raw,size_t n){return pf_image(p,raw,n,0);}
static int pf_ledger(void *p,const br_result *r){(void)p;(void)r;return 0;}
static int pf_sync(void *p,const br_result *r){
    pf_fixture *f=p;br_flow_session_log_binding *b=&f->binding;
    return pf_log_current(f,b)&&r->origin==1&&r->epoch==b->epoch&&r->local.serial==b->run&&
        !strcmp(r->command_id,f->log.steps[0].command)&&!strcmp(r->local.script,b->script)&&
        !strcmp(r->local.revision,b->revision)&&!strncmp(r->local.task,b->flow_sha256,32)&&!r->local.task[32]&&
        f->flow.flow.status==BR_FLOW_DONE&&f->log.phase>=BR_FLOW_REAPED;
}
static int pf_receipt(void *p,uint64_t r,uint64_t e,const char *c,const char *t){(void)p;(void)r;(void)e;(void)c;(void)t;return 0;}
static int pf_reaped(void *p,uint64_t r,uint64_t e,const char *c,const char *t){
    pf_fixture *f=p;const br_session *s=br_profile_owner_session(f->owner);
    if(!s||r!=s->run||e!=s->epoch||!s->count||strcmp(c,s->tickets[s->count-1].command)||strcmp(t,s->tickets[s->count-1].task))return 0;
    return f->resource[0]<0&&f->resource[1]<0;
}
static void pf_closed(void *p,uint64_t r,uint64_t e){pf_fixture *f=p;assert(r==3&&e==4);f->closes++;}
static int pf_full_closed(void *p,const br_flow_session_log_binding *b,const br_flow_session_log_step *steps,unsigned n){
    pf_fixture *f=p;const br_session *s=br_profile_owner_session(f->owner);
    if(!pf_log_current(f,b)||!f->closes||s->live||s->owned||n!=2||s->count!=n||
       f->resource[0]>=0||f->resource[1]>=0||es_active||es_opens!=es_closes||
       !f->flow.run.result_handed_off||f->inbox.count!=1||f->inbox.rows[0].state!=BR_SILENT||
       !pf_sync(f,&f->result))return 0;
    for(unsigned i=0;i<n;i++)if(steps[i].ticket!=i+1||strcmp(steps[i].command,s->tickets[i].command)||
       s->tickets[i].generation!=b->generation||s->tickets[i].result_type!=BR_WIRE_READY)return 0;
    return 1;
}
static void pf_release_pipe(void){
    for(unsigned i=0;i<2;i++){assert(pf->resource[i]>=0);int fd=pf->resource[i];assert(!close(fd));pf->resource[i]=-1;errno=0;assert(fcntl(fd,F_GETFD)==-1&&errno==EBADF);}
}
static int pf_capture(void *scope,void *ctx){
    (void)ctx;struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    ge_entry=rec_entry_open_script(scope,ge_saved.directory[0],APPPERSIST,"demo.sh","local","wake",3,4,
        es_review,NULL,es_current,NULL,rm_effective_prompt,rm_ready,ge_chain,"fixture_rec",&asr,0);
    pf->delivery.entry=ge_entry;
    return !ge_entry?-1:rec_entry_bind_flow(ge_entry,rec_flow_profile_current,rec_flow_profile_sink,&pf->delivery);
}
static void pf_wait_caps(void){
    uint64_t end=pf_now()+3000;const br_session *s=br_profile_owner_session(pf->owner);
    while(!s->live&&pf_now()<end){int rc=br_profile_owner_pump(pf->owner,3,4);assert(rc>=0);usleep(1000);}
    assert(s->live&&!s->owned);
}
static void pf_wait_event(int ack_only){
    uint64_t end=pf_now()+3000;const br_session *s=br_profile_owner_session(pf->owner);
    while(pf_now()<end){
        (void)br_profile_owner_pump(pf->owner,3,4);
        if(ack_only?s->operation.acked:pf->flow.flow.status!=BR_FLOW_WAIT)return;
        usleep(1000);
    }assert(!"profile event timeout");
}
#ifdef RPF_RUNNER
int main(int argc,char **argv){
    assert(argc==2);signal(SIGPIPE,SIG_IGN);pf=calloc(1,sizeof(*pf));assert(pf);pf->mode=atoi(argv[1]);pf->resource[0]=pf->resource[1]=-1;
    ge_flow=1;ge_expected="spoken";uh_first_init();ge_load_flow();
    pf->delivery.source=&ge_saved;pf->delivery.flow=&pf->flow;pf->delivery.log=&pf->log;pf->delivery.store=&pf->store;
    pf->delivery.previous=pf_previous;pf->delivery.previous_context=pf;
    assert(br_caps_validate(&ac_snapshot,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    ge_chain=calloc(1,sizeof(*ge_chain));assert(ge_chain);
    struct rm_io io={ac_now,ac_io_current,ge_available,ge_invoke,ac_cancel_io,NULL,NULL,NULL};
    struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_LOCAL,
        .validate=ac_plan,.caps_snapshot=&ac_snapshot,.flow_source=&ge_saved};
    assert(!rm_effective_load(ge_chain,&spec,1,&io,4,9));ge_chain->text_id=1;
    int captured=-1;assert(!rec_flow_source_run(&ge_saved,pf_capture,NULL,NULL,NULL,&captured)&&!captured);
    es_text="spoken";struct lx06_listen_outcome outcome;assert(rec_entry_poll(ge_entry,10,&outcome)==1);
    assert(!es_active&&ge_calls==1&&ge_entry->status==REC_MODEL_FLOW_RESULT&&ge_owner->prepared&&!ge_owner->in_flight);
    if(pf->mode==3){es_write(LX06_SETTINGS_DIR "/demo.sh.json"," ",O_APPEND);
        assert(selected_script_match(&ge_saved,"local_wake","saved fixed","demo",3,4)<0);
        assert(!ge_owner->in_flight);puts("PASS changed record between prepare and selection refused");return 0;}
    assert(selected_script_match(&ge_saved,"local_wake","saved fixed","demo",3,4)==1&&ge_owner->in_flight);
    pf->owner=br_profile_owner_new((br_session_io){pf,pf_receipt,pf_reaped,pf_closed});assert(pf->owner);
    dc_mode_request q={0};strcpy(q.script,"demo.sh");strcpy(q.source,"local_wake");strcpy(q.wake,"saved fixed");strcpy(q.target,"demo");strcpy(q.action,"call.start");
    const char caps_open[]={"{\"action\":\"caps.request\",\"epoch\":4,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"script_id\":\"demo.sh\",\"wake_source\":\"local\"}"};
    assert(br_profile_owner_start(pf->owner,&ge_saved,&q,3,4,caps_open,sizeof caps_open-1)==1);pf_wait_caps();
    assert(br_profile_owner_flow_init(&pf->flow,pf->owner,&ge_saved)==1);
    if(pf->mode==7){
        assert(!br_profile_owner_free(pf->owner));pf->owner=NULL;
        assert(!pf->flow.owner&&!ge_owner->in_flight);
        assert(br_profile_owner_flow_dispatch(&pf->flow,31,1,pf_now(),"old")<0);
        assert(br_profile_owner_flow_poll(&pf->flow,31,pf_now(),0)<0);
        assert(!rec_flow_profile_close(&pf->delivery));ge_entry=NULL;rm_cancel(ge_chain);free(ge_chain);ge_chain=NULL;
        assert(!eo_saved_close(&ge_saved));eo_free(ge_owner);ge_owner=NULL;free(pf);pf=NULL;
        puts("PASS owner freed before handoff detaches adapter; old calls refused without use-after-free");return 0;
    }
    pf->directory=open(GE_WORK "/state",O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(pf->directory>=0);
    assert(!br_store_open_flow(&pf->log_disk,pf->directory));assert(!br_store_open_owner(&pf->owner_disk,pf->directory));assert(!br_store_open(&pf->inbox_disk,pf->directory));
    assert(!br_inbox_open_sync(&pf->inbox,&pf->inbox_disk,pf_ledger,pf_sync,pf));
    assert(br_flow_owner_store_init(&pf->store,&pf->owner_disk,pf->flow.wire,BR_FLOW_OWNER_HANDOFF_BYTES,pf_image_current,pf)==1);
    struct rec_flow_delivery *d=ge_entry->model.flow;
    pf->binding=(br_flow_session_log_binding){.run=31,.session_run=3,.epoch=4,.generation=5,.count=2,.source=BR_LOG_LOCAL};
    strcpy(pf->binding.script,"demo.sh");strcpy(pf->binding.flow_sha256,ge_owner->origin.flow);strcpy(pf->binding.revision,ge_owner->origin.settings);
    char definition[193];snprintf(definition,sizeof definition,"%ssample",ge_owner->origin.flow);assert(ge_digest(definition,strlen(definition),pf->binding.definition_sha256));
    strcpy(pf->binding.inputs_sha256,d->object.inputs_sha256);
    assert(br_flow_session_log_open(&pf->log,&pf->log_disk,&pf->binding,pf->log_wire,sizeof pf->log_wire,pf_log_current,pf)==0);
    /* Real old-API red: original selected source already owns the EO hold. */
    br_object_flow_run old={0};br_object_flow *copy=calloc(1,sizeof(*copy));assert(copy);
    int oldrc=br_object_flow_start_prepared(&old,copy,ge_owner,&ge_owner->origin,"sample",&pf->flow.adapter,&pf->log,&pf->store,
        pf_now(),eo_saved_current,&ge_saved,pf_previous,pf);free(copy);
    assert(oldrc==BR_OBJECT_UNVERIFIED&&!old.held&&!pf->log.phase&&ge_owner->in_flight);printf("EXPECTED_OLD_REFUSAL double_hold=%d\n",oldrc);
    struct eo_owner *foreign=eo_new();assert(foreign);
    assert(selected_script_flow_handoff(ge_saved.selected,foreign,&ge_owner->origin,3,4,31,&pf->flow.run)<0);eo_free(foreign);
    assert(selected_script_flow_handoff(ge_saved.selected,ge_owner,&ge_owner->origin,3,3,31,&pf->flow.run)<0);
    assert(!eo_same(&ge_owner->origin,&(struct eo_origin){0}));
    if(pf->mode==4||pf->mode==5){
        if(pf->mode==4)es_write(APPPERSIST "/demo.sh","# invalidated after selection\n",O_APPEND);
        else es_write(GE_WORK "/flows/saved.json"," ",O_APPEND);
        assert(rec_entry_take_flow(ge_entry,3,4)<0&&!pf->flow.run.held&&!pf->log.phase);
        puts("PASS changed source between selection and handoff refused");return 0;}
    pf->delivery.now=pf_now();assert(rec_entry_take_flow(ge_entry,3,4)==0);
    assert(pf->flow.run.object==&d->object&&pf->flow.run.held&&ge_owner->in_flight);
    assert(selected_script_flow_handoff(ge_saved.selected,ge_owner,&ge_owner->origin,3,4,31,&pf->flow.run)<0);
    assert(rec_entry_take_flow(ge_entry,3,4)<0&&eo_saved_close(&ge_saved)<0&&rec_flow_profile_close(&pf->delivery)<0);
    assert(br_profile_owner_release(pf->owner,3,4)<0);
    assert(br_profile_owner_send(pf->owner,3,4,5,caps_open,sizeof caps_open-1)<0);
    for(unsigned i=0;i<2;i++){
        assert(!pipe(pf->resource));char command[37];snprintf(command,sizeof command,"01939000-0000-7000-8000-%012u",i+2);
        assert(br_profile_owner_flow_dispatch(&pf->flow,31,i+1,pf_now(),command)==BR_FLOW_WAIT);
        pf_wait_event(1);assert(pf->flow.flow.status==BR_FLOW_WAIT);
        assert(br_profile_owner_flow_result(&pf->flow,&pf->inbox,UINT64_C(1794822000000),1,&pf->result,&pf->progress)<0);
        if(pf->mode==1){
            rec_entry_cancel(ge_entry,11);(void)br_profile_owner_flow_poll(&pf->flow,31,pf_now(),1);
        }else pf_wait_event(0);
        if(pf->mode==6)es_write(GE_WORK "/flows/saved.json"," ",O_APPEND);
        assert(pf->flow.flow.status==BR_FLOW_DRAINING);
        (void)br_profile_owner_flow_poll(&pf->flow,31,pf_now(),0);assert(pf->flow.flow.status==BR_FLOW_DRAINING);
        unsigned tickets=br_profile_owner_session(pf->owner)->count;
        int refused=br_profile_owner_flow_dispatch(&pf->flow,31,i+2,pf_now(),command);
        assert(pf->mode?refused<0:refused==BR_FLOW_DRAINING);
        assert(br_profile_owner_session(pf->owner)->count==tickets&&pf->flow.flow.status==BR_FLOW_DRAINING);
        pf_release_pipe();(void)br_profile_owner_flow_poll(&pf->flow,31,pf_now(),0);
        if(pf->mode==1||pf->mode==2||pf->mode==6){
            assert(pf->flow.flow.status!=BR_FLOW_DONE&&pf->flow.flow.status!=BR_FLOW_NEXT);
            assert(!pf->flow.adapter.active&&!br_profile_owner_session(pf->owner)->owned&&ge_owner->in_flight&&pf->flow.run.held);
            assert(br_profile_owner_flow_retire(&pf->flow,pf_full_closed,pf)<0&&rec_flow_profile_close(&pf->delivery)<0);
            assert(br_profile_owner_free(pf->owner)<0);
            printf("PASS %s original pipe reaped; original source obligation retained; no next OPEN\n",pf->mode==1?"cancel":pf->mode==2?"wrong-result":"source-revoked");return 0;
        }
        assert(pf->flow.flow.status==(i?BR_FLOW_DONE:BR_FLOW_NEXT));
    }
    assert(br_profile_owner_flow_result(&pf->flow,&pf->inbox,UINT64_C(1794822000000),1,&pf->result,&pf->progress)>=0);
    assert(pf->inbox.count==1&&!strcmp(pf->inbox.rows[0].result.text,"done:step-one:spoken"));
    assert(br_profile_owner_flow_result(&pf->flow,&pf->inbox,UINT64_C(1794822000000),1,&pf->result,&pf->progress)<0);
    assert(br_profile_owner_flow_retire(&pf->flow,pf_full_closed,pf)<0&&ge_owner->in_flight);
    br_profile_owner_close(pf->owner,3,4);assert(ge_owner->in_flight&&pf->flow.run.held);
    assert(br_profile_owner_flow_retire(&pf->flow,pf_full_closed,pf)==1&&!ge_owner->in_flight&&!pf->flow.run.held);
    assert(br_profile_owner_flow_retire(&pf->flow,pf_full_closed,pf)<0);
    assert(rec_flow_profile_close(&pf->delivery)==0);ge_entry=NULL;rm_cancel(ge_chain);free(ge_chain);ge_chain=NULL;
    assert(!eo_saved_close(&ge_saved));eo_free(ge_owner);ge_owner=NULL;
    br_profile_owner *completed_owner=pf->owner;pf->owner=NULL;
    br_store_close(&pf->log_disk);br_store_close(&pf->owner_disk);br_store_close(&pf->inbox_disk);close(pf->directory);
    assert(br_flow_session_clear(&pf->flow.adapter)==1);free(pf);pf=NULL;
    /* The retired FLOW context is already gone. Original profile teardown
     * must not retain callbacks into it or into its released selected source. */
    assert(br_profile_owner_free(completed_owner)==0);
    puts("PASS original A delivery -> selected source hold transfer -> TLS/session -> two typed results -> next step -> K6 -> closed retirement");return 0;
}
#endif
