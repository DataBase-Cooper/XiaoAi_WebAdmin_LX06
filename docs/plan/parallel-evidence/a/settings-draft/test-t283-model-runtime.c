/* Reuse the original source/prepare fixture. These accessors observe retained
 * connection data; they do not attest login, transport or service readiness. */
#ifndef T283_RUNTIME_APPEND
#include "test-t283-model-chain.c"
#endif
const char *tm_runtime_target(int connection,int field) {
    if(!tm||connection<0||connection>=tm->connections_count)return NULL;
    const struct rm_connection *c=&tm->connections[connection];
    return field==0?c->url:field==1?c->model:field==2?c->credential_ref:NULL;
}
int tm_runtime_null_credential(int connection) {
    return tm&&connection>=0&&connection<tm->connections_count?
        tm->connections[connection].credential_null:-1;
}
int tm_runtime_registry_init(const char *config,const char *first,const char *second,const char *path) {
    int rc=tm_init(config,first,4,path,1,0);if(rc)return rc;
    struct rm_binding bindings[2]={0};
    bindings[0].intent="demo.perform";bindings[1].intent="demo.other";
    for(int i=0;i<2;i++) {
        bindings[i].scopes=(1u<<DECL_CTL)|(1u<<DECL_LOCAL)|(1u<<DECL_OFFICIAL);
        bindings[i].plan=tm->model_intents[0].plan;bindings[i].prompt_override="intent override";
    }
    strcpy(bindings[1].plan.script,"other.sh");
    struct rm_registry_input inputs[2]={
        {"demo.sh",first,&bindings[0],1},{"other.sh",second,&bindings[1],1}};
    struct rm_chain *next=calloc(1,sizeof(*next));if(!next)return -1;
    rc=rm_load_registry(next,config,inputs,2,&tm->io,tm->epoch,tm->revision);
    if(!rc) {rm_cancel(tm);memset(tm,0,sizeof(*tm));free(tm);tm=next;tm->text_id=1;}
    else {memset(next,0,sizeof(*next));free(next);}return rc;
}
int tm_runtime_registry_count(void){return tm?tm->intents_count:0;}
#ifdef T283_WITH_ROUTER
static int tm_runtime_route_capture(void *scope,void *ctx) {
    struct rr_request *q=ctx;
    struct rec_route_input inputs[2]={{"demo.sh",tm},{"other.sh",tm}};
    rr=rec_router_open(scope,q->fd,q->path,inputs,2,3,4,es_review,NULL,
        rr_gate,rr_script_current,NULL,rw_resolve_prompt,rm_ready,"fixture_rec");
    return !rr?-1:rec_router_bind_model(rr,tm_pp_current,tm_pp_validate,tm_route_typed_sink,NULL);
}
int tm_runtime_route_many(const char *path) {
    if(rr)return -1;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;if(fd<0)return -1;
    struct rr_request q={fd,path,NULL,2};
    int rc=ctl_writer_run(tm_runtime_route_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
int tm_runtime_selected_target(void){return rr?rr->target:-1;}
/* Explicit official-owner reader gate plus deterministic status IO. This
 * exercises the original FINAL/parser/preparation path, not real audio/login. */
static int tm_rf_fresh,tm_rf_calls,tm_rf_closed,tm_rf_action;
static unsigned tm_rf_delay,tm_rf_gate_delay,tm_rf_timeout;
static int tm_runtime_fresh_available(void *ctx,const struct rm_connection *c) {
    return tm_rf_fresh&&tm_available(ctx,c);
}
static int tm_runtime_reader_gate(void *ctx) {
    (void)ctx;
    if(!tm_rf_closed){tm_rf_closed=1;tm_now+=tm_rf_gate_delay;}
    return tm_rf_action==5?-1:0;
}
static int tm_runtime_refresh(void *ctx,const struct rm_connection *c,const char *id,
        unsigned timeout,uint64_t deadline) {
    (void)ctx;(void)c;
    assert(tm_rf_closed&&id&&*id&&timeout&&deadline==tm_now+timeout);
    tm_rf_calls++;tm_rf_timeout=timeout;tm_now+=tm_rf_delay;
    if(tm_rf_action==2)rec_router_cancel(rr);
    if(tm_rf_action==3)es_write(APPPERSIST "/demo.sh","# changed during status\n",O_APPEND);
    tm_rf_fresh=tm_rf_action!=1;
    return tm_rf_action==1?-1:0;
}
int tm_runtime_arm_refresh(unsigned gate_delay,unsigned delay,int action,int bind) {
    tm_rf_fresh=tm_rf_calls=tm_rf_closed=0;tm_rf_action=action;
    tm_rf_delay=delay;tm_rf_gate_delay=gate_delay;tm_rf_timeout=0;
    tm->io.available=tm_runtime_fresh_available;tm->io.refresh=tm_runtime_refresh;
    tm->connections[0].timeout=10000;tm_now+=12000;
    return bind?rec_router_bind_model_before(rr,tm_runtime_reader_gate,NULL):0;
}
int tm_runtime_refresh_stat(int key) {
    return key==0?tm_rf_calls:key==1?tm_rf_closed:key==2?(int)tm_rf_timeout:-1;
}
static rec_route_current tm_rf_original_current;
static int tm_rf_reenter,tm_rf_nested_bind,tm_rf_nested_final;
static int tm_runtime_binding_current(void *ctx,uint64_t owner,uint64_t epoch) {
    if(tm_rf_reenter) {
        tm_rf_reenter=0;struct rec_result out;
        tm_rf_nested_bind=rec_router_bind_model_before(rr,tm_runtime_reader_gate,(void *)1);
        tm_rf_nested_final=rec_router_final(rr,"reentrant final",&out);
    }
    return tm_rf_original_current(ctx,owner,epoch);
}
int tm_runtime_bind_reentrant(void) {
    tm_rf_original_current=rr->current;rr->current=tm_runtime_binding_current;
    tm_rf_reenter=1;tm_rf_nested_bind=tm_rf_nested_final=99;
    int rc=rec_router_bind_model_before(rr,tm_runtime_reader_gate,NULL);
    rr->current=tm_rf_original_current;return rc;
}
int tm_runtime_binding_stat(int key){return key?tm_rf_nested_final:tm_rf_nested_bind;}
#endif
