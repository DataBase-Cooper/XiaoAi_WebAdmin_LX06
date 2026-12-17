/* Private A delivery -> existing selected profile owner. The caller keeps
 * entry/chain/source and this fixed context until successful original retire;
 * cancellation/UNKNOWN retain them for controlled recovery. */
#include "profile_owner_flow.h"
struct rec_flow_profile {
    struct rec_entry *entry;struct eo_saved_source *source;br_profile_flow *flow;
    br_flow_session_log *log;br_flow_owner_store *store;
    br_flow_owner_handoff_current previous;void *previous_context;
    uint64_t now;
};
static int rec_flow_profile_current(void *context,const struct rec_flow_delivery *d) {
    struct rec_flow_profile *p=context;
    return !p||!p->entry||!p->source||!d||d->owner!=p->entry->identity.owner||
        d->epoch!=p->entry->identity.epoch||strcmp(d->script,p->entry->identity.script)||
        !d->retained||d->retained->original!=p->source||
        rec_entry_current(p->entry,d->script,d->owner,d->epoch);
}
static int rec_flow_profile_source_current(void *context,const struct eo_origin *origin) {
    struct rec_flow_profile *p=context;
    return p&&p->entry&&p->source&&p->source->owner&&eo_same(origin,&p->source->owner->origin)&&
        !rec_model_flow_check(&p->entry->model);
}
static int rec_flow_profile_sink(void *context,struct rec_flow_delivery *d) {
    struct rec_flow_profile *p=context;
    if(rec_flow_profile_current(p,d)||!d->ready||!d->consumed||d->canceled||
       !p->flow||p->flow->source!=p->source||&d->object!=&p->entry->model.flow->object)return -1;
    return br_profile_owner_flow_start(p->flow,&d->object,d->name,p->log,p->store,p->now,
        rec_flow_profile_source_current,p,p->previous,p->previous_context)==1?0:-1;
}
static int rec_flow_profile_close(struct rec_flow_profile *p) {
    if(!p||!p->entry||!p->flow||p->flow->run.held)return -1;
    rec_entry_close(p->entry);p->entry=NULL;return 0;
}
