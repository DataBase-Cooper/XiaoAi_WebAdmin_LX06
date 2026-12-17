/* Deterministic startup uses an explicitly named original mapping. This owns
 * no model chain and never produces REC_MODEL_RESULT or a model proposal. */
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
static int rec_flow_same_lock(struct rm_flow_source *,const struct bound_source *);
static int rec_entry_startup_flow_prepare(struct rec_entry *,const struct wt1_dispatch *,
    const struct pp_plan *,const char [PP_FIELDS][17]);
static int rec_entry_startup_flow_reply_begin(struct rec_entry *,pr_play,void *,uint64_t);
#endif
static int rec_entry_startup_live(void *ctx) {
    struct rec_entry *s=ctx;
    return !s||!s->startup||!ext_settings_current(&s->startup->saved)||
        rec_entry_current(s,s->identity.script,s->identity.owner,s->identity.epoch);
}
static struct rm_effective_source *rec_entry_startup_open(struct rec_entry *s,
        const struct rm_effective_spec *spec,int typed) {
    if(!s||s->busy||s->status||s->startup||s->model.observed||!spec||!spec->script||
       s->model.bound||spec->scopes!=(1U<<s->scope)||
       rec_entry_current(s,s->identity.script,s->identity.owner,s->identity.epoch))return NULL;
    struct bound_source *b=s->retained.source;
    struct rm_effective_source *source=calloc(1,sizeof(*source));if(!source)return NULL;
    source->saved.dir=source->saved.owner_lock=-1;
    if(ext_settings_open_impl(&source->saved,spec->script,b->lock))goto bad;
    const char *raw=b->record.present?(const char *)b->record.bytes:"{}";SETTINGS_STAT store;
    if(strcmp(source->saved.name,s->identity.script)||source->saved.present!=b->record.present||
       strcmp(source->saved.raw,raw)||!ext_settings_identity(&source->saved.script_stat,&b->script->stat)||
       SETTINGS_FSTAT(b->store,&store)||store.st_dev!=source->saved.dir_stat.st_dev||
       store.st_ino!=source->saved.dir_stat.st_ino||rec_startup_schema(source->saved.schema,s->record))goto bad;
    source->effective=b->effective;
    const xz_json_doc *d=&source->saved.schema->doc;int list=xz_json_object_get(d,0,"startup_bindings");
    if(list<0)goto bad;
    for(int t=d->tokens[list].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char scope[16],id[65];
        if(!ext_text(d,t,"scope",scope,sizeof(scope),1)||!ext_text(d,t,"intent",id,sizeof(id),1))goto bad;
        if(strcmp(scope,s->identity.source))continue;
        size_t i;for(i=0;i<source->count;i++)if(!strcmp(source->ids[i],id))break;
        if(i<source->count)continue;
        int intent=ext_startup_intent(d,id);if(intent<0)goto bad;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
        if(typed==2) {
            if(rm_effective_flow_binding(source,intent,spec)||
               rec_flow_same_lock(source->flows[source->count-1],b)||
               source->bindings[source->count-1].deferred_date_fields)goto bad;
        } else
#endif
        if(rm_effective_entry_binding(source,intent,spec))goto bad;
        /* Only a caller binding the original typed validation/export consumer
         * can accept a list. The scalar API remains fail-closed for arrays. */
#ifdef LX06_ROSTER_SELECTION_FIXTURE
        if(!typed&&source->rosters[source->count-1]&&source->rosters[source->count-1]->repeat>=0)goto bad;
#else
        (void)typed;
#endif
    }
    if(!source->count||!ext_settings_current(&source->saved))goto bad;
    return source;
bad:rm_effective_source_close(source);return NULL;
}
static int rec_entry_bind_startup(struct rec_entry *s,const struct rm_effective_spec *spec,
        pp_current current,pp_validate validate,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *),void *ctx) {
    if(!current||!validate||!sink)return -1;
    struct rm_effective_source *source=rec_entry_startup_open(s,spec,0);if(!source)return -1;
    if(rec_model_bind(&s->model,current,validate,sink,ctx)){rm_effective_source_close(source);return -1;}
    s->startup=source;s->startup_selected=-1;
    s->model.live=rec_entry_startup_live;s->model.source=s;return 0;
}
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int rec_entry_bind_startup_rows(struct rec_entry *s,const struct rm_effective_spec *spec,
        pp_current current,pp_validate validate,pp_rows_validate validate_rows,
        int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *,const struct rs_values *),void *ctx) {
    if(!current||!validate||!validate_rows||!sink)return -1;
    struct rm_effective_source *source=rec_entry_startup_open(s,spec,1);if(!source)return -1;
    if(rec_model_bind_rows(&s->model,current,validate,validate_rows,sink,ctx)){
        rm_effective_source_close(source);return -1;
    }
    s->startup=source;s->startup_selected=-1;
    s->model.live=rec_entry_startup_live;s->model.source=s;return 0;
}
#endif
static int rec_entry_startup_plan_at(struct rec_entry *s,const struct wt1_dispatch *hit,int branch,
        struct pp_plan *p,char captures[PP_FIELDS][17],int *selected) {
    if(rec_entry_startup_live(s)||hit->match.index<0||hit->line!=hit->match.index)return -1;
    struct rm_effective_source *source=s->startup;
    const xz_json_doc *d=&source->saved.schema->doc;int list=xz_json_object_get(d,0,"startup_bindings"),found=-1;
    for(int t=d->tokens[list].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char scope[16];int row,declared_branch;
        if(!ext_text(d,t,"scope",scope,sizeof(scope),1)||xz_json_get_int(d,t,"row",&row)||
           xz_json_get_int(d,t,"branch",&declared_branch))return -1;
        if(!strcmp(scope,hit->source)&&row==hit->line&&declared_branch==branch) {
            if(found>=0)return -1;found=t;
        }
    }
    if(found<0)return 1; /* unassociated original hit stays unchanged */
    char id[65];if(!ext_text(d,found,"intent",id,sizeof(id),1))return -1;
    size_t i;for(i=0;i<source->count;i++)if(!strcmp(source->ids[i],id))break;
    if(i==source->count)return -1;
    *p=source->bindings[i].plan;p->index=hit->match.index;p->line=hit->line;p->branch=branch;
    memset(captures,0,PP_FIELDS*17);
    int slots=xz_json_object_get(d,found,"slots");
    for(size_t f=0;f<p->fields;f++) {
        int token=xz_json_object_get(d,slots,p->field[f].name);
        if(token<0)continue;
        if(!ext_model_string(d,token,captures[f],17))return -1;
        p->field[f].captured=1;
    }
    /* pp_structure checks exact capture coverage, collisions, original B,
     * owner/epoch and scalar plan structure against this unmodified dispatch. */
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(source->bindings[i].mapping_kind==RM_MAPPING_FLOW) {
        if(pp_capture_structure_mapped(p,hit,branch,captures))return -1;
    } else
#endif
    if(pp_structure_mapped(p,hit,branch,captures))return -1;
    *selected=(int)i;return 0;
}
static int rec_entry_startup_prepare(struct rec_entry *s) {
    struct rec_model_window *w=&s->model;struct wt1_dispatch hit;
    if(w->observed)return 0;
    struct pp_plan *plan=calloc(1,sizeof(*plan));if(!plan)return -1;
    int rc=-1;char captures[PP_FIELDS][17];
    if(bound_channel_preparation(s->channel,&hit))goto done;
    rc=rec_entry_startup_plan_at(s,&hit,s->branch,plan,captures,&s->startup_selected);if(rc)goto done;
    w->live=rec_entry_startup_live;w->source=s;w->delivery=hit;w->observed=1;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(s->startup->bindings[s->startup_selected].mapping_kind==RM_MAPPING_FLOW) {
        rc=rec_entry_startup_flow_prepare(s,&hit,plan,captures);goto done;
    }
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    struct rs_source *roster=s->startup->rosters[s->startup_selected];
    if(roster&&roster->repeat>=0) {
        struct rs_target target={0};strcpy(target.kind,"op_param");
        strcpy(target.app,plan->app);strcpy(target.op,plan->op);
        rc=pp_start_rows_retained_mapped(&w->preparation,plan,&hit,s->branch,
            rec_model_pp_current,rec_model_pp_validate,w,roster,&target,captures);
    } else
#endif
    rc=pp_start_mapped(&w->preparation,plan,&hit,s->branch,rec_model_pp_current,rec_model_pp_validate,w,captures);
    if(rec_entry_startup_live(s)){pp_cancel(&w->preparation);rc=-1;}
done:memset(plan,0,sizeof(*plan));free(plan);return rc;
}
static const struct rec_record *rec_entry_startup_resolve(void *ctx,const struct pp_request *request,int *scope) {
    struct rec_entry *s=ctx;
    if(!s||!s->busy||request!=&s->model.preparation||rec_entry_startup_live(s))return NULL;
    *scope=s->scope;return s->record;
}
static void rec_entry_startup_reply_cancel(void *ctx,uint64_t now) {
    struct rec_entry *s=ctx;pr_cancel(&s->startup_reply,now);
}
struct rec_startup_reply_call {struct rec_entry *entry;pr_play play;void *ctx;uint64_t now;};
static int rec_entry_startup_reply_enter(void *ctx,int *budget) {
    struct rec_startup_reply_call *call=ctx;struct rec_entry *s=call->entry;
    unsigned start,max;struct lx06_listen_asr wrapped;
    if(rec_entry_startup_live(s)||rec_model_asr_wrap(&s->model,&s->model.original,&wrapped))return -1;
    cfg_channel_timing(&s->record->cfg,&start,&max);
    return prp_begin(s->startup_projection,&s->startup_reply,budget,call->play,call->ctx,&wrapped,start,max,call->now);
}
static int rec_entry_startup_reply_begin(struct rec_entry *s,pr_play play,void *ctx,uint64_t now) {
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(s&&s->startup_flow)return rec_entry_startup_flow_reply_begin(s,play,ctx,now);
#endif
    if(!s||s->busy||!play||s->status!=REC_DETERMINISTIC||!s->startup||s->startup_selected<0||
       s->model.preparation.state!=PP_NEEDS_REPLY||s->startup_projection||
       s->startup_reply.state!=PR_EMPTY||s->model.reply_cancel)return -1;
    s->busy=1;int rc=-1;struct prp_rule *rules=calloc(PRP_RULES,sizeof(*rules));size_t count=0;
    if(!rules||rec_entry_startup_live(s))goto done;
    const struct pp_plan *original=&s->startup->bindings[s->startup_selected].plan;
    const xz_json_doc *d=&s->startup->saved.schema->doc;int list=xz_json_object_get(d,0,"startup_bindings");
    for(int t=d->tokens[list].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char scope[16],id[65];
        if(!ext_text(d,t,"scope",scope,sizeof(scope),1)||!ext_text(d,t,"intent",id,sizeof(id),1))goto done;
        if(strcmp(scope,s->identity.source)||strcmp(id,s->startup->ids[s->startup_selected]))continue;
        int slots=xz_json_object_get(d,t,"slots");if(d->tokens[slots].first_child<0)continue;
        if(count==PRP_RULES)goto done;struct prp_rule *rule=&rules[count++];
        if(xz_json_get_int(d,t,"row",&rule->index)||xz_json_get_int(d,t,"branch",&rule->branch))goto done;
        rule->line=rule->index;
        for(int k=d->tokens[slots].first_child;k>=0;) {
            int v=d->tokens[k].next_sibling;char name[17];
            if(rule->count==PP_FIELDS||!ext_model_string(d,k,name,sizeof(name)))goto done;
            size_t f;for(f=0;f<original->fields;f++)if(!strcmp(name,original->field[f].name))break;
            if(f==original->fields)goto done;
            struct prp_binding *binding=&rule->fields[rule->count++];
            strcpy(binding->target,s->model.preparation.plan.field[f].name);
            if(!ext_model_string(d,v,binding->capture,sizeof(binding->capture)))goto done;
            k=d->tokens[v].next_sibling;
        }
    }
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(!count&&s->model.preparation.roster){free(rules);rules=NULL;}
#endif
    s->startup_projection=s->startup_lists?prp_open_common(&s->model.preparation,rules,count,
        rec_entry_startup_resolve,s,s->ready,s->policy_ctx,rec_entry_startup_list_approve,s):
        prp_open(&s->model.preparation,rules,count,rec_entry_startup_resolve,s,s->ready,s->policy_ctx);
    if(!s->startup_projection||rec_entry_startup_live(s))goto done;
    s->model.reply_cancel=rec_entry_startup_reply_cancel;s->model.reply_context=s;
    struct rec_startup_reply_call call={s,play,ctx,now};
    rc=bound_channel_begin_preparation_reply(s->channel,s->identity.owner,s->identity.epoch,rec_entry_startup_reply_enter,&call);
done:free(rules);if(rc)rec_entry_cancel(s,now);s->busy=0;return rc;
}
static int rec_entry_startup_reply_poll(struct rec_entry *s,uint64_t now) {
    if(!s||s->busy||s->startup_reply.state!=PR_LISTENING)return -1;
    s->busy=1;int rc=rec_entry_startup_live(s)?-1:pr_poll(&s->startup_reply,now);
    if(rc<0||rec_entry_startup_live(s)){rec_entry_cancel(s,now);rc=-1;}
    s->busy=0;return rc;
}
static int rec_entry_startup_reply_feed(struct rec_entry *s,const void *pcm,size_t bytes,uint64_t now) {
    if(!s||s->busy||s->startup_reply.state!=PR_LISTENING)return -1;
    s->busy=1;int rc=rec_entry_startup_live(s)?-1:pr_feed(&s->startup_reply,pcm,bytes,now);
    if(rc||rec_entry_startup_live(s)){rec_entry_cancel(s,now);rc=-1;}
    s->busy=0;return rc;
}
