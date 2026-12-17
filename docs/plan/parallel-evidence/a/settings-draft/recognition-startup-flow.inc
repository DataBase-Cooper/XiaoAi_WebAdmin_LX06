/* Actual deterministic startup captures into the original typed FLOW owner.
 * No rm_chain/result/proposal is constructed. Original WINDOW owns the budget. */
struct rec_startup_flow {
    struct rec_flow_inputs inputs;
    unsigned missing;
    int reply_used,selection_status;
    pr_play play;
    void *play_context;
    uint64_t now;
    char prompt[257];
};
static void rec_entry_startup_flow_dispose(struct rec_entry *s) {
    if(s&&s->startup_flow){memset(s->startup_flow,0,sizeof(*s->startup_flow));free(s->startup_flow);s->startup_flow=NULL;}
}
static int rec_entry_bind_startup_flow(struct rec_entry *s,const struct rm_effective_spec *spec,
        rec_flow_current current,rec_flow_sink sink,void *ctx) {
    if(!current||!sink||!s||s->model.flow)return -1;
    struct rm_effective_source *source=rec_entry_startup_open(s,spec,2);if(!source)return -1;
    struct rec_startup_flow *flow=calloc(1,sizeof(*flow));
    if(!flow||rec_model_bind_flow(&s->model,current,sink,ctx)) {
        free(flow);rm_effective_source_close(source);return -1;
    }
    s->startup=source;s->startup_flow=flow;s->startup_selected=-1;
    s->model.live=rec_entry_startup_live;s->model.source=s;return 0;
}
static int rec_entry_startup_flow_current(void *ctx) {
    struct rec_entry *s=ctx;
    return !s||!s->startup_flow||rec_entry_startup_live(s)||rec_model_flow_current(&s->model);
}
static int rec_entry_startup_flow_live(void *ctx) {
    return !rec_entry_startup_flow_current(ctx);
}
/* Captures are actual original matcher strings. Preserve strings literally;
 * numeric/bool captures must already be exact JSON scalars admitted by the
 * retained intent. No natural-language or date normalization is invented. */
static int rec_entry_startup_flow_value(struct rm_flow_source *source,const struct pp_plan *plan,
        size_t field,const char *value,char out[257]) {
    if(!pp_text(value,257,0)||field>=plan->fields)return -1;
    const xz_json_doc *d=&source->extension.schema->doc;
    int intent=ext_startup_intent(d,source->intent);
    int fields=xz_json_object_get(d,intent,"fields"),decl=xz_json_object_get(d,fields,plan->field[field].name);
    char type[16];if(!ext_text(d,decl,"type",type,sizeof(type),1))return -1;
    if(!strcmp(type,"string")) {
        double max;if(!rm_num(d,xz_json_object_get(d,decl,"max"),&max,1)||strlen(value)>max)return -1;
    } else if(!strcmp(type,"bool")) {
        if(strcmp(value,"true")&&strcmp(value,"false"))return -1;
    } else if(!strcmp(type,"int")) {
        char raw[280],canonical[257];xz_json_doc parsed;double number,min,max;
        int n=snprintf(raw,sizeof(raw),"{\"value\":%s}",value);
        if(n<0||(size_t)n>=sizeof(raw)||!rm_json(&parsed,raw)||
           !rm_num(&parsed,xz_json_object_get(&parsed,0,"value"),&number,1)||
           !rm_num(d,xz_json_object_get(d,decl,"min"),&min,1)||
           !rm_num(d,xz_json_object_get(d,decl,"max"),&max,1)||number<min||number>max)return -1;
        snprintf(canonical,sizeof(canonical),"%.0f",number);if(strcmp(value,canonical))return -1;
    } else if(!strcmp(type,"enum")) {
        int values=xz_json_object_get(d,decl,"values"),found=0;
        for(int t=values<0?-1:d->tokens[values].first_child;t>=0;t=d->tokens[t].next_sibling) {
            char allowed[257];if(rm_enum_scalar(d,t,allowed)&&!strcmp(value,allowed))found=1;
        }
        if(!found)return -1;
    } else if(strcmp(type,"array"))return -1;
    strcpy(out,value);return 0;
}
static int rec_entry_startup_flow_capture(struct rec_entry *s,const struct wt1_dispatch *hit,
        const struct pp_plan *matched,const char captures[PP_FIELDS][17],int reply) {
    struct rec_startup_flow *state=s->startup_flow;struct rec_flow_delivery *flow=s->model.flow;
    const struct pp_plan *original=&s->startup->bindings[s->startup_selected].plan;
    if(!state||!flow||!flow->retained||rec_entry_startup_flow_current(s))return -1;
    struct rec_flow_inputs *input=&state->inputs;
    if(rec_flow_input_schema(flow->retained,original,input->scalar_type,&input->list_fields))return -1;
    unsigned supplied=0;
    for(size_t f=0;f<matched->fields;f++)if(matched->field[f].captured) {
        if(reply&&!(state->missing&(1U<<f)))return -1;
        int j;for(j=0;j<hit->match.var_count;j++)if(!strcmp(captures[f],hit->match.vars[j].name))break;
        if(j==hit->match.var_count||rec_entry_startup_flow_value(flow->retained,original,f,
            hit->match.vars[j].value,input->values[f]))return -1;
        supplied|=1U<<f;
    }
    if(reply&&!supplied)return -1;
    input->present|=supplied;input->selector_mode=REC_FLOW_DEFAULTS;input->selector=NULL;
    for(size_t f=0;f<original->fields;f++)if((input->present&input->list_fields)&(1U<<f)) {
        if(input->selector)return -1;
        input->selector_mode=REC_FLOW_CAPTURE;input->selector=input->values[f];
    }
    return rec_entry_startup_flow_current(s)?-1:0;
}
static int rec_entry_startup_flow_assemble(struct rec_entry *s,int reply) {
    struct rec_startup_flow *state=s->startup_flow;struct rec_flow_delivery *flow=s->model.flow;
    const struct pp_plan *plan=&s->startup->bindings[s->startup_selected].plan;
    int rc=rec_flow_inputs_prepare(flow->retained,plan,&state->inputs,!reply,
        rec_entry_startup_flow_live,s,&flow->object,&state->missing,&state->selection_status);
    if(rc<0||rec_entry_startup_flow_current(s))return -1;
    if(rc==RM_FLOW_NEEDS_REPLY) {
        flow->waiting=1;flow->ready=0;
        strcpy(state->prompt,plan->prompt[0]?plan->prompt:
            (state->missing&state->inputs.list_fields)?"请选择名单中的项目":"请补充所需信息");
    } else {flow->waiting=0;flow->ready=1;}
    return rec_entry_startup_flow_current(s)?-1:0;
}
static int rec_entry_startup_flow_prepare(struct rec_entry *s,const struct wt1_dispatch *hit,
        const struct pp_plan *plan,const char captures[PP_FIELDS][17]) {
    struct rec_flow_delivery *f=s->model.flow;
    struct rm_flow_source *source=s->startup->flows[s->startup_selected];
    if(!s->startup_flow||!f||f->retained||f->ready||f->waiting||f->consumed||f->canceled||
       !source||rec_flow_same_lock(source,s->retained.source))return -1;
    f->owner=hit->owner;f->epoch=hit->epoch;strcpy(f->script,hit->script);
    strcpy(f->source,hit->source);strcpy(f->text,hit->text);strcpy(f->intent,source->intent);strcpy(f->name,source->name);
    f->retained=rm_flow_retain(source);if(!f->retained||rec_entry_startup_flow_current(s))return -1;
    if(rec_entry_startup_flow_capture(s,hit,plan,captures,0)||rec_entry_startup_flow_assemble(s,0))return -1;
    return 0;
}
static int rec_entry_startup_flow_sink(void *ctx,const struct wt1_dispatch *delivery) {
    struct rec_entry *s=ctx;struct wt1_dispatch original=s->model.delivery;original.consumed=1;
    if(!delivery||memcmp(&original,delivery,sizeof(original))||rec_entry_startup_flow_current(s))return -1;
    return rec_model_flow_take(&s->model,delivery->owner,delivery->epoch);
}
static int rec_entry_startup_flow_ready(void *ctx) {
    struct rec_entry *s=ctx;return rec_entry_startup_flow_current(s)||!s->model.flow->ready||s->model.flow->waiting;
}
static int rec_entry_startup_flow_consume(void *ctx,int *budget) {
    struct rec_entry *s=ctx;
    if(!budget||*budget||rec_entry_startup_flow_current(s)||!s->model.flow->waiting||
       !s->startup_flow->missing||s->startup_flow->reply_used)return -1;
    *budget=1;s->startup_flow->reply_used=1;return 0;
}
static void rec_entry_startup_flow_abort(void *ctx) {rec_entry_cancel(ctx,0);}
static int rec_entry_startup_flow_play(void *ctx,const char *prompt,uint64_t *at) {
    struct rec_entry *s=ctx;struct rec_startup_flow *f=s->startup_flow;
    return rec_entry_startup_flow_current(s)||!f->play||f->play(f->play_context,prompt,at)||rec_entry_startup_flow_current(s);
}
/* Reuse the original result consumer with the SAME declared candidate table.
 * This consumes the genuine reply match; it does not rerun the matcher. */
static int rec_entry_startup_flow_reply_result(struct rec_entry *s,const char *text,
        const struct rec_result *result,struct wt1_dispatch *out) {
    size_t count=s->record->table.count[s->scope];if(!count||count>WT1_DISPATCH_CANDIDATES)return -1;
    struct lx06_match_candidate *candidates=calloc(count,sizeof(*candidates));if(!candidates)return -1;
    int rc=-1;
    for(size_t i=0;i<count;i++)if(decl_candidate(&s->record->table,(enum decl_scope)s->scope,i,s->identity.script,&candidates[i]))goto done;
    rc=wt1_dispatch_result(out,text,candidates,(int)count,&result->match,s->identity.source,s->identity.owner,s->identity.epoch);
done:free(candidates);return rc;
}
static int rec_entry_startup_flow_final(void *ctx,const char *text,struct pp_request *unused) {
    struct rec_entry *s=ctx;struct rec_result result;struct wt1_dispatch hit;
    if(unused||!s->busy||rec_entry_startup_flow_current(s)||!s->model.flow->waiting||
       !s->startup_flow->reply_used)return -1;
    if(rec_entry_startup_match(s,text,&result)||result.status!=REC_DETERMINISTIC||
       rec_entry_startup_flow_current(s)||rec_entry_startup_flow_reply_result(s,text,&result,&hit))return -1;
    struct pp_plan *plan=calloc(1,sizeof(*plan));if(!plan)return -1;
    char captures[PP_FIELDS][17];int selected=-1;
    int rc=rec_entry_startup_plan_at(s,&hit,result.branch,plan,captures,&selected);
    if(!rc&&selected==s->startup_selected&&!rec_entry_startup_flow_capture(s,&hit,plan,captures,1))
        rc=rec_entry_startup_flow_assemble(s,1);
    else rc=-1;
    memset(plan,0,sizeof(*plan));free(plan);
    return rc||rec_entry_startup_flow_ready(s)?-1:0;
}
static int rec_entry_startup_flow_reply_enter(void *ctx,int *budget) {
    struct rec_entry *s=ctx;struct rec_startup_flow *f=s->startup_flow;struct lx06_listen_asr wrapped;
    if(rec_entry_startup_flow_current(s)||rec_model_asr_wrap(&s->model,&s->model.original,&wrapped))return -1;
    struct pr_typed_owner owner={rec_entry_startup_flow_current,rec_entry_startup_flow_consume,
        rec_entry_startup_flow_ready,f->prompt};
    unsigned start,max;cfg_channel_timing(&s->record->cfg,&start,&max);
    return pr_begin_typed(&s->startup_reply,&owner,budget,rec_entry_startup_flow_play,
        rec_entry_startup_flow_final,rec_entry_startup_flow_abort,s,&wrapped,start,max,f->now);
}
static int rec_entry_startup_flow_reply_begin(struct rec_entry *s,pr_play play,void *ctx,uint64_t now) {
    if(!s||s->busy||!play||s->status!=REC_DETERMINISTIC||!s->startup_flow||
       !s->model.flow||!s->model.flow->waiting||s->startup_reply.state!=PR_EMPTY||
       s->model.reply_cancel||s->startup_flow->reply_used||rec_entry_startup_flow_current(s))return -1;
    s->busy=1;s->startup_flow->play=play;s->startup_flow->play_context=ctx;s->startup_flow->now=now;
    s->model.reply_cancel=rec_entry_startup_reply_cancel;s->model.reply_context=s;
    int rc=bound_channel_begin_preparation_reply(s->channel,s->identity.owner,s->identity.epoch,
        rec_entry_startup_flow_reply_enter,s);
    s->startup_flow->play=NULL;s->startup_flow->play_context=NULL;
    if(rc)rec_entry_cancel(s,now);s->busy=0;return rc;
}
