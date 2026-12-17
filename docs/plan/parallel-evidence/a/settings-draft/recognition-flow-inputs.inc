/* Shared original FLOW input preparation. Callers own the retained source,
 * exact declared plan, current dispatch identity and one-reply allowance.
 * This core owns no model result, declaration match, session or executor. */
enum rec_flow_selector {
    REC_FLOW_DEFAULTS=0, REC_FLOW_CAPTURE=1, REC_FLOW_MODEL_ITEMS=2
};
struct rec_flow_inputs {
    unsigned present,list_fields,names_present;
    char values[PP_FIELDS][257];
    int scalar_type[PP_FIELDS]; /* explicit same-declaration RS_* types */
    enum rec_flow_selector selector_mode;
    const char *selector; /* actual deterministic capture, never model text */
    const char *names_span;
    const char *const *names;
    size_t names_count;
};
/* Derive scalar tags and array fields from the retained declared intent.
 * The plan must remain the original projection, without match row rewriting. */
static int rec_flow_input_schema(struct rm_flow_source *s,const struct pp_plan *plan,
        int types[PP_FIELDS],unsigned *lists) {
    struct rm_binding binding;
    if(!s||!plan||!types||!lists||rm_flow_binding(s,&binding)||
       memcmp(plan,&binding.plan,sizeof(*plan)))return -1;
    memset(types,0,sizeof(int)*PP_FIELDS);*lists=0;
    const xz_json_doc *d=&s->extension.schema->doc;
    int intents=xz_json_object_get(d,0,"model_intents"),fields=-1;
    for(int t=d->tokens[intents].first_child;t>=0;t=d->tokens[t].next_sibling){char id[65];
        if(!ext_text(d,t,"intent",id,sizeof(id),1))return -1;
        if(!strcmp(id,s->intent))fields=xz_json_object_get(d,t,"fields");
    }
    if(fields<0)return -1;
    for(size_t f=0;f<plan->fields;f++) {
        int field=xz_json_object_get(d,fields,plan->field[f].name);char declared[16];
        if(!ext_text(d,field,"type",declared,sizeof(declared),1))return -1;
        if(!strcmp(declared,"array")){*lists|=1U<<f;continue;}
        types[f]=RS_STRING;
        if(!strcmp(declared,"int"))types[f]=RS_INT;
        else if(!strcmp(declared,"bool"))types[f]=RS_BOOL;
        else if(!strcmp(declared,"enum")){
            int values=xz_json_object_get(d,field,"values");char ignored[257];
            if(values<0)return -1;
            int kind=rm_enum_scalar(d,d->tokens[values].first_child,ignored);
            if(kind!=1&&kind!=2)return -1;
            types[f]=kind==2?RS_INT:RS_STRING;
        }
    }
    return rm_flow_current(s)?0:-1;
}
static int rec_flow_inputs_live(struct rm_flow_source *s,int (*current)(void *),void *ctx){
    return current&&current(ctx)==1&&rm_flow_current(s);
}
/* Return RM_FLOW_READY / RM_FLOW_NEEDS_REPLY / RM_FLOW_INVALID. A successful
 * preparation stays owned by s until its caller transfers responsibility or
 * closes it. All other outcomes discard it. The current callback may cancel
 * the outer owner but must not dispose this caller-retained s or arguments. */
static int rec_flow_inputs_prepare(struct rm_flow_source *s,const struct pp_plan *plan,
        const struct rec_flow_inputs *input,int allow_reply,int (*current)(void *),void *ctx,
        br_object_flow *out,unsigned *pending_out,int *selection_status_out) {
    if(!s||!plan||!input||!out||!pending_out||!current||
       (allow_reply!=0&&allow_reply!=1))return RM_FLOW_INVALID;
    struct rm_writer writer={0};struct rs_values defaults={0},rows={0};
    char row_json[RS_BYTES+1]={0};int types[PP_FIELDS]={0},rc=RM_FLOW_INVALID;
    unsigned lists=0,pending=0,missing=0,unresolved_lists=0;
    memset(out,0,sizeof(*out));*pending_out=0;
    if(selection_status_out)*selection_status_out=RS_READY;
    if(!rec_flow_inputs_live(s,current,ctx)||rec_flow_input_schema(s,plan,types,&lists)||
       lists!=input->list_fields||(input->present&~((1U<<plan->fields)-1)))goto done;
    for(size_t f=0;f<plan->fields;f++)if((input->present&(1U<<f))&&!(lists&(1U<<f))) {
        if(input->scalar_type[f]!=types[f]||!memchr(input->values[f],0,sizeof(input->values[f])))goto done;
    }
    if(input->selector_mode==REC_FLOW_MODEL_ITEMS) {
        if(input->selector||!lists||!s->roster||input->names_present!=lists||
           (input->present&lists)!=lists||!input->names_span||!input->names||
           rs_select_items(s->roster,input->names_span,input->names,input->names_count,&rows)!=RS_READY||
           !rows.array||!rs_json(&rows,row_json))goto done;
    }else if(input->selector_mode==REC_FLOW_CAPTURE) {
        if(!lists||!s->roster||!input->selector||!*input->selector||input->names_present||
           input->names_span||input->names||input->names_count||(input->present&lists)!=lists)goto done;
        int choice=rs_select(s->roster,input->selector,&rows);
        if(selection_status_out)*selection_status_out=choice;
        if(choice==RS_READY){if(!rows.array||!rs_json(&rows,row_json))goto done;}
        else if(allow_reply&&(choice==RS_ASK||choice==RS_AMBIGUOUS||choice==RS_DUPLICATE||choice==RS_LIMIT)) {
            /* The original capture is present but unresolved. Preserve that
             * distinction and return its actual selector classification. */
            unresolved_lists=lists;pending|=lists;
        }else goto done;
    }else if(input->selector_mode==REC_FLOW_DEFAULTS) {
        if(input->selector||input->names_present||input->names_span||input->names||input->names_count||
           (input->present&lists))goto done;
        if(lists&&s->roster){
            int choice=rs_select(s->roster,NULL,&rows);
            if(selection_status_out)*selection_status_out=choice;
            if(choice==RS_READY){if(!rows.array||!rs_json(&rows,row_json))goto done;}
            else if(choice!=RS_ASK)goto done;
        }
    }else goto done;
    int need_defaults=0;
    for(size_t a=0;a<plan->args;a++)if(plan->arg[a].field>=0&&
        !(lists&(1U<<plan->arg[a].field))&&!(input->present&(1U<<plan->arg[a].field)))need_defaults=1;
    if(need_defaults&&s->defaults&&rs_select(s->defaults,NULL,&defaults)!=RS_READY)goto done;
    if(defaults.array)goto done;
    rm_lit(&writer,"{");size_t emitted=0;
    unsigned complete=(input->present&~unresolved_lists)|(row_json[0]?lists:0),mapped=0;
    for(size_t a=0;a<plan->args;a++) {
        const struct pp_arg *arg=&plan->arg[a];const char *value=NULL;int type=RS_STRING;
        if(arg->field>=0)mapped|=1U<<arg->field;
        if(arg->field>=0&&(lists&(1U<<arg->field))){
            if(!row_json[0])continue;
            if(!rows.array||strcmp(rows.target,arg->key))goto done;
            if(emitted++)rm_lit(&writer,",");
            rm_quote(&writer,arg->key);rm_lit(&writer,":");rm_lit(&writer,row_json);continue;
        }
        if(arg->field<0)value=arg->constant;
        else if(input->present&(1U<<arg->field)) {
            value=input->values[arg->field];type=input->scalar_type[arg->field];
        }
        if(!value&&defaults.count==1)for(size_t f=0;f<defaults.rows[0].count;f++) {
            const struct rs_cell *cell=&defaults.rows[0].fields[f];
            if((!strcmp(cell->kind,"flow_input")&&!strcmp(cell->key,arg->key))||
               (!strcmp(cell->kind,"slot")&&arg->field>=0&&!strcmp(cell->key,plan->field[arg->field].name))) {
                if(value)goto done;
                value=cell->value;type=cell->type;
            }
        }
        if(!value)continue;
        if(arg->field>=0)complete|=1U<<arg->field;
        if(emitted++)rm_lit(&writer,",");
        rm_quote(&writer,arg->key);rm_lit(&writer,":");
        if(type==RS_STRING)rm_quote(&writer,value);else rm_lit(&writer,value);
    }
    rm_lit(&writer,"}");
    for(size_t f=0;f<plan->fields;f++)if(plan->field[f].required&&!(complete&(1U<<f)))pending|=1U<<f;
    if((pending&~mapped)||writer.bad||!rec_flow_inputs_live(s,current,ctx))goto done;
    int prepared=eo_inputs_prepare_missing(s->original,s->name,writer.text,writer.used,&missing);
    if(prepared!=1&&prepared!=2)goto done;
    if(prepared==1)s->prepared=1;
    const struct eo_view *v=s->original->owner->view;int flow=-1;
    for(int t=v->nodes[v->flows].child;t>=0;t=v->nodes[t].next)
        if(eo_eq(v,eo_get(v,t,"name"),s->name))flow=t;
    int declarations=eo_get(v,flow,"inputs");unsigned index=0;
    for(int k=declarations<0?-1:v->nodes[declarations].child;k>=0;index++){
        int declaration=v->nodes[k].next;
        if(missing&(1U<<index)){
            int field=-1;for(size_t a=0;a<plan->args;a++)if(eo_eq(v,k,plan->arg[a].key))field=plan->arg[a].field;
            if(field<0||!plan->field[field].completion||(complete&(1U<<field)))goto done;
            pending|=1U<<field;
        }k=v->nodes[declaration].next;
    }
    if(!rec_flow_inputs_live(s,current,ctx))goto done;
    if(pending){if(!allow_reply)goto done;*pending_out=pending;rc=RM_FLOW_NEEDS_REPLY;goto done;}
    if(!rec_flow_inputs_live(s,current,ctx)||
       br_object_flow_copy_prepared(out,s->original->owner,&s->origin,s->name)!=1||
       !rec_flow_inputs_live(s,current,ctx))goto done;
    s->prepared=1;rc=RM_FLOW_READY;
done:
    if(rc!=RM_FLOW_READY){(void)eo_inputs_discard(s->original->owner);s->prepared=0;memset(out,0,sizeof(*out));}
    memset(&writer,0,sizeof(writer));memset(&defaults,0,sizeof(defaults));
    memset(&rows,0,sizeof(rows));memset(row_json,0,sizeof(row_json));return rc;
}
