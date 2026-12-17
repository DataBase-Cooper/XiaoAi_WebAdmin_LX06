/* Host-only MODEL -> original typed flow preparation. The existing serial flow
 * source remains exclusively borrowed until this chain is canceled. No session, caps grant, OPEN,
 * new executor, disk key or production registration is provided here. */
struct rm_flow_source {
    struct ext_settings_view extension;
    struct eo_saved_source *original;
    struct eo_origin origin;
    struct rs_source *defaults,*roster;
    char intent[65],name[129];
    unsigned scopes;
    int prepared,pins,closing,invalid;
};
static int rm_flow_current(struct rm_flow_source *s) {
    if(!s||s->closing||s->invalid)return 0;
    if(!s->original||!s->original->owner||!eo_same(&s->origin,&s->original->owner->origin)) {
        s->invalid=1;return 0;
    }
    s->pins++;int ok=0;
    if(eo_saved_current(s->original,&s->origin)!=1||s->closing||
       !ext_settings_current(&s->extension))goto done;
    SETTINGS_STAT script,record;
    if(SETTINGS_FSTAT(s->original->file[0],&script)||SETTINGS_FSTAT(s->original->file[1],&record)||
       !ext_settings_identity(&script,&s->extension.script_stat)||!s->extension.present||
       !ext_settings_identity(&record,&s->extension.record_stat))goto done;
    ok=(!s->defaults||ext_settings_current(&s->defaults->saved))&&
       (!s->roster||ext_settings_current(&s->roster->saved));
done:
    s->pins--;if(s->closing){if(!s->pins)rm_flow_close(s);return 0;}
    if(!ok)s->invalid=1;return ok;
}
static void rm_flow_close(struct rm_flow_source *s) {
    if(!s)return;
    if(s->pins){s->closing=1;return;}
    if(s->prepared&&s->original&&s->original->owner)(void)eo_inputs_discard(s->original->owner);
    if(s->defaults){rs_close(s->defaults);free(s->defaults);}
    if(s->roster){rs_close(s->roster);free(s->roster);}
    ext_settings_close(&s->extension);memset(s,0,sizeof(*s));free(s);
}
/* Conservative inclusion of original local field declarations in the original
 * flow row properties. Actual values still pass A's sole input validator. */
static int rm_flow_row_subset(const xz_json_doc *d,int from,const struct eo_view *v,int to){
    char kind[16];if(to<0||!ext_text(d,from,"type",kind,sizeof(kind),1))return 0;
    int type=eo_get(v,to,"type"),opt=eo_get(v,to,"optional");
    if((opt<0||!eo_number(v,opt))&&!ext_raw_eq(d,xz_json_object_get(d,from,"required"),"true"))return 0;
    int lo=eo_get(v,to,"min"),hi=eo_get(v,to,"max"),en=eo_get(v,to,"enum");
    if(!strcmp(kind,"checkbox"))return eo_eq(v,type,"bool")&&en<0;
    if(!strcmp(kind,"number")){
        double min,max;if(!eo_eq(v,type,"int")||en>=0||
            !rm_num(d,xz_json_object_get(d,from,"min"),&min,1)||
            !rm_num(d,xz_json_object_get(d,from,"max"),&max,1))return 0;
        return (lo<0||min>=eo_number(v,lo))&&(hi<0||max<=eo_number(v,hi));
    }
    if(strcmp(kind,"text")&&strcmp(kind,"textarea")&&strcmp(kind,"select"))return 0;
    if(eo_eq(v,type,"enum"))en=eo_get(v,to,"values");else if(!eo_eq(v,type,"string"))return 0;
    if(en>=0){
        int options=xz_json_object_get(d,from,"options");if(strcmp(kind,"select")||options<0)return 0;
        for(int q=d->tokens[options].first_child;q>=0;q=d->tokens[q].next_sibling){
            char value[257];int found=0;if(!rm_string(d,q,value,sizeof(value)))return 0;
            for(int a=v->nodes[en].child;a>=0;a=v->nodes[a].next)
                if(eo_eq(v,a,value)){found=1;break;}if(!found)return 0;
        }
    }
    int bytes=2048;(void)xz_json_get_int(d,from,"maxBytes",&bytes);
    return (lo<0||eo_number(v,lo)<=1)&&(hi<0||bytes<=eo_number(v,hi));
}
static int rm_flow_rows_binding(struct rm_flow_source *s,const char *slot,const char *key,
        const struct eo_view *v,int target){
    const xz_json_doc *d=&s->extension.schema->doc;
    int slots=xz_json_object_get(d,0,"list_slots"),decl=xz_json_object_get(d,slots,slot);char id[33];
    if(!ext_text(d,decl,"binding",id,sizeof(id),1))return 0;
    if(s->roster){if(strcmp(s->roster->slot,slot)||strcmp(s->roster->binding,id))return 0;}
    else {
        s->roster=calloc(1,sizeof(*s->roster));if(!s->roster)return 0;s->roster->saved.dir=-1;
        if(rs_open_view(s->roster,&s->extension,id,slot))return 0;
    }
    if(s->roster->repeat<0||!eo_eq(v,eo_get(v,target,"type"),"array"))return 0;
    int select=xz_json_object_get(d,s->roster->binding_token,"selection"),lo=0,hi=0;
    if(xz_json_get_int(d,select,"minSelected",&lo)||xz_json_get_int(d,select,"maxSelected",&hi)||
       lo<eo_number(v,eo_get(v,target,"minItems"))||hi>eo_number(v,eo_get(v,target,"maxItems")))return 0;
    char rowtype[33];if(!ext_text(d,s->roster->repeat,"row_type",rowtype,sizeof(rowtype),1))return 0;
    int rt=ext_registry_find(s->extension.schema,"row_types",rowtype),fields=xz_json_object_get(d,rt,"fields");
    int map=xz_json_object_get(d,s->roster->binding_token,"map"),props=eo_get(v,eo_get(v,target,"items"),"properties");
    for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling){
        int dst=xz_json_object_get(d,q,"target");char kind[16],flow[129],name[81],item[33],field[33];
        if(!ext_text(d,dst,"kind",kind,sizeof(kind),1)||strcmp(kind,"flow_input")||
           !ext_text(d,dst,"flow",flow,sizeof(flow),1)||strcmp(flow,s->name)||
           !ext_text(d,dst,"name",name,sizeof(name),1)||strcmp(name,key)||
           !ext_text(d,dst,"item_field",item,sizeof(item),1)||!ext_text(d,q,"field",field,sizeof(field),1))return 0;
        int from=-1;for(int f=d->tokens[fields].first_child;f>=0;f=d->tokens[f].next_sibling){char n[33];
            if(ext_text(d,f,"name",n,sizeof(n),1)&&!strcmp(n,field))from=f;}
        if(from<0||!rm_flow_row_subset(d,from,v,eo_get(v,props,item)))return 0;
    }
    for(int k=v->nodes[props].child;k>=0;){int property=v->nodes[k].next,opt=eo_get(v,property,"optional"),found=0;
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling){char item[33];
            if(ext_text(d,xz_json_object_get(d,q,"target"),"item_field",item,sizeof(item),1)&&!strcmp(item,eo_str(v,k)))found=1;}
        if(!found&&(opt<0||!eo_number(v,opt)))return 0;k=v->nodes[property].next;
    }
    return 1;
}
static int rm_flow_roster_same(const struct rs_source *a,const struct rs_source *b){
    return (!a&&!b)||(a&&b&&!strcmp(a->slot,b->slot)&&!strcmp(a->binding,b->binding)&&
        a->binding_token==b->binding_token&&a->slot_token==b->slot_token&&a->repeat==b->repeat&&
        !strcmp(a->saved.script,b->saved.script)&&!strcmp(a->saved.raw,b->saved.raw)&&
        !strcmp(a->saved.schema->json,b->saved.schema->json)&&
        a->saved.schema->saved_mask==b->saved.schema->saved_mask&&
        !memcmp(a->saved.schema->saved_values,b->saved.schema->saved_values,sizeof(a->saved.schema->saved_values))&&
        ext_settings_identity(&a->saved.script_stat,&b->saved.script_stat)&&
        ext_settings_identity(&a->saved.record_stat,&b->saved.record_stat));
}
/* Re-derive the complete pointer-free projection from the SAME retained
 * extension and original typed flow. app/op stay empty; row identity is unused. */
static int rm_flow_binding(struct rm_flow_source *s,struct rm_binding *b) {
    if(!b||!rm_flow_current(s))return -1;
    const xz_json_doc *d=&s->extension.schema->doc;
    int list=xz_json_object_get(d,0,"model_intents"),intent=-1;
    if(list<0)return -1;
    for(int t=d->tokens[list].first_child;t>=0;t=d->tokens[t].next_sibling){char id[65];
        if(!ext_text(d,t,"intent",id,sizeof(id),1))return -1;
        if(!strcmp(id,s->intent)){if(intent>=0)return -1;intent=t;}}
    if(intent<0)return -1;
    int mapping=xz_json_object_get(d,intent,"mapping"),fields=xz_json_object_get(d,intent,"fields");
    char kind[16],name[129];
    if(!rm_keys(d,mapping,"|kind||name||inputs|")||!ext_text(d,mapping,"kind",kind,sizeof(kind),1)||
       strcmp(kind,"flow")||!ext_text(d,mapping,"name",name,sizeof(name),1)||strcmp(name,s->name)||fields<0)return -1;
    const struct eo_view *v=s->original->owner->view;int flow=-1;
    if(v->flows<0)return -1;
    for(int t=v->nodes[v->flows].child;t>=0;t=v->nodes[t].next)
        if(eo_eq(v,eo_get(v,t,"name"),s->name))flow=t;
    if(flow<0)return -1;
    memset(b,0,sizeof(*b));b->intent=s->intent;b->scopes=s->scopes;b->mapping_kind=RM_MAPPING_FLOW;b->flow=s;
    struct pp_plan *p=&b->plan;strcpy(p->script,s->extension.name);p->index=p->line=p->branch=-1;
    for(int k=d->tokens[fields].first_child;k>=0;){
        int t=d->tokens[k].next_sibling;char type[16],norm[32];
        if(p->fields==PP_FIELDS||!rm_string(d,k,p->field[p->fields].name,17)||
           !ext_text(d,t,"type",type,sizeof(type),1)||
           !ext_text(d,t,"normalization",norm,sizeof(norm),0)||
           !rm_bool(d,t,"required",&p->field[p->fields].required))return -1;
        p->field[p->fields].completion=1;
        if(!strcmp(norm,"date_iso8601"))b->deferred_date_fields|=1U<<p->fields;
        p->fields++;k=d->tokens[t].next_sibling;
    }
    int inputs=xz_json_object_get(d,mapping,"inputs"),declarations=eo_get(v,flow,"inputs");
    if(inputs<0||d->tokens[inputs].type!=XZ_JSON_OBJECT)return -1;
    for(int k=d->tokens[inputs].first_child;k>=0;){
        int t=d->tokens[k].next_sibling;struct pp_arg *a=&p->arg[p->args];char slot[17];
        if(p->args==PP_ARGS||!rm_string(d,k,a->key,sizeof(a->key)))return -1;
        int target=eo_get(v,declarations,a->key);if(target<0)return -1;
        char type[16]="string";
        a->field=-1;
        if(d->tokens[t].type==XZ_JSON_STRING){if(!rm_string(d,t,a->constant,sizeof(a->constant)))return -1;}
        else {
            if(!rm_keys(d,t,"|slot|")||!ext_text(d,t,"slot",slot,sizeof(slot),1))return -1;
            size_t f;for(f=0;f<p->fields;f++)if(!strcmp(slot,p->field[f].name))break;
            if(f==p->fields)return -1;a->field=(int)f;a->required=p->field[f].required;
            int field=xz_json_object_get(d,fields,slot);
            if(!ext_text(d,field,"type",type,sizeof(type),1))return -1;
            if(!strcmp(type,"enum")) {
                int values=xz_json_object_get(d,field,"values");char ignored[257];
                if(values<0)return -1;
                int scalar=rm_enum_scalar(d,d->tokens[values].first_child,ignored);
                if(scalar!=1&&scalar!=2)return -1;
                strcpy(type,scalar==1?"string":"int");
            }
        }
        /* Reject incompatible declared types during load/save, before model
         * invocation. Original A preparation still checks actual bounds. */
        if(!eo_eq(v,eo_get(v,target,"type"),type))return -1;
        if(!strcmp(type,"array")&&!rm_flow_rows_binding(s,slot,a->key,v,target))return -1;
        p->args++;k=d->tokens[t].next_sibling;
    }
    b->roster=s->roster;return rm_flow_current(s)?0:-1;
}
static int rm_flow_defaults(struct rm_flow_source *s,const struct pp_plan *p) {
    const xz_json_doc *d=&s->extension.schema->doc;
    int bindings=xz_json_object_get(d,0,"default_bindings"),chosen=-1;
    if(bindings>=0)for(int t=d->tokens[bindings].first_child;t>=0;t=d->tokens[t].next_sibling) {
        if(s->roster&&t==s->roster->binding_token)continue;
        int map=xz_json_object_get(d,t,"map"),relevant=0,foreign=0;if(map<0)return -1;
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling){
            int target=xz_json_object_get(d,q,"target");char kind[16],name[81],flow[129];int matches=0;
            if(!ext_text(d,target,"kind",kind,sizeof(kind),1)||!ext_text(d,target,"name",name,sizeof(name),1))return -1;
            if(!strcmp(kind,"slot"))for(size_t f=0;f<p->fields;f++)if(!strcmp(name,p->field[f].name))matches=1;
            if(!strcmp(kind,"flow_input")&&ext_text(d,target,"flow",flow,sizeof(flow),1)&&!strcmp(flow,s->name))
                for(size_t a=0;a<p->args;a++)if(!strcmp(name,p->arg[a].key))matches=1;
            if(matches)relevant++;else foreign++;
        }
        if(!relevant)continue;
        if(foreign||chosen>=0)return -1;chosen=t;
    }
    if(chosen<0)return 0;
    char id[33],source[80];
    if(!ext_text(d,chosen,"id",id,sizeof(id),1)||!ext_text(d,chosen,"source",source,sizeof(source),1)||
       strncmp(source,"settings.",9))return -1;
    s->defaults=calloc(1,sizeof(*s->defaults));if(!s->defaults)return -1;s->defaults->saved.dir=-1;
    return rs_open_view(s->defaults,&s->extension,id,"");
}
static struct rm_flow_source *rm_flow_open(struct eo_saved_source *original,const char *script,
        const char *intent,const char *name,unsigned scopes) {
    if(!original||!original->owner||!script||!intent||!name||strlen(intent)>64||strlen(name)>128||
       !scopes||(scopes&~((1U<<DECL_CTL)|(1U<<DECL_LOCAL)|(1U<<DECL_OFFICIAL))))return NULL;
    struct rm_flow_source *s=calloc(1,sizeof(*s));if(!s)return NULL;
    s->extension.dir=s->extension.owner_lock=-1;s->original=original;s->scopes=scopes;
    s->origin=original->owner->origin;
    strcpy(s->intent,intent);strcpy(s->name,name);
    struct rm_binding b;
    if(ext_settings_open_impl(&s->extension,script,original->lock)||rm_flow_binding(s,&b)||
       rm_flow_defaults(s,&b.plan)||!rm_flow_current(s)){rm_flow_close(s);return NULL;}
    return s;
}
static struct rm_flow_source *rm_flow_retain(const struct rm_flow_source *s) {
    if(!s||!rm_flow_current((struct rm_flow_source *)s))return NULL;
    return rm_flow_open(s->original,s->extension.script,s->intent,s->name,s->scopes);
}
static int rm_flow_mapping(const xz_json_doc *d,int intent,const struct rm_flow_source *s,const struct pp_plan *p) {
    struct rm_binding b;if(!s||rm_flow_binding((struct rm_flow_source *)s,&b)||memcmp(p,&b.plan,sizeof(*p)))return 0;
    /* Registry may concatenate declarations, but must preserve the exact SAME
     * original intent bytes. No second mapping or result-supplied target. */
    const xz_json_doc *original=&s->extension.schema->doc;int list=xz_json_object_get(original,0,"model_intents");
    for(int t=original->tokens[list].first_child;t>=0;t=original->tokens[t].next_sibling){char id[65];
        if(!ext_text(original,t,"intent",id,sizeof(id),1))return 0;
        if(!strcmp(id,s->intent)){
            size_t n=original->tokens[t].end-original->tokens[t].start;
            return n==(size_t)(d->tokens[intent].end-d->tokens[intent].start)&&
                !memcmp(original->source+original->tokens[t].start,d->source+d->tokens[intent].start,n);
        }}return 0;
}
#include "recognition-flow-inputs.inc"
static int rm_flow_prepare_current(void *ctx){return rm_live(ctx);}
/* Model ownership, result/schema binding and one-reply semantics remain here.
 * Input/default/roster validation is shared with deterministic declarations. */
static int rm_flow_prepare_impl(struct rm_chain *m,br_object_flow *out,int reply) {
    if(!m||!out||m->busy||(!reply&&m->prepared)||
       (reply&&(!m->prepared||!m->reply_used||!m->flow_reply_started))||
       m->result.intent<0||m->result.intent>=m->intents_count)return RM_FLOW_INVALID;
    int selected=m->result.intent;struct rm_flow_source *source=m->model_intents[selected].flow;
    if(m->model_intents[selected].mapping_kind!=RM_MAPPING_FLOW||!source)return -1;
    /* Private retained view survives synchronous cancellation of the chain. */
    struct rm_flow_source *s=rm_flow_retain(source);if(!s)return -1;
    struct pp_plan plan=m->model_intents[selected].plan;struct rm_result result=m->result;
    struct rec_flow_inputs input={0};const char *names[RS_ROWS];int rc=-1;
    input.present=result.present;input.list_fields=m->model_intents[selected].list_fields;
    memcpy(input.values,result.values,sizeof(input.values));
    m->busy=1;m->prepared=1;memset(out,0,sizeof(*out));
    if(!reply){m->prepared_plan=plan;m->flow_selected=selected;m->flow_missing=0;}
    else if(selected!=m->flow_selected||memcmp(&plan,&m->prepared_plan,sizeof(plan)))goto done;
    if(!rm_live(m)||!rm_flow_current(s))goto done;
    if(result.names_present){
        for(size_t i=0;i<result.names_count;i++)names[i]=result.names[i];
        input.selector_mode=REC_FLOW_MODEL_ITEMS;input.names_present=result.names_present;
        input.names_span=result.names_span;input.names=names;input.names_count=result.names_count;
    }
    /* Preserve model-schema checks independently of the shared same-source
     * declaration validation. No inferred type from captured/model bytes. */
    for(size_t field=0;field<plan.fields;field++) {
        if((input.list_fields&(1U<<field))||!(result.present&(1U<<field)))continue;
        char declared[16];int type=RS_STRING;
        int schema=xz_json_object_get(&m->doc,m->model_intents[selected].fields,plan.field[field].name);
        if(!ext_text(&m->doc,schema,"type",declared,sizeof(declared),1))goto done;
        if(!strcmp(declared,"int"))type=RS_INT;else if(!strcmp(declared,"bool"))type=RS_BOOL;
        else if(!strcmp(declared,"enum")) {
            int enums=xz_json_object_get(&m->doc,schema,"values");char ignored[257];
            type=rm_enum_scalar(&m->doc,m->doc.tokens[enums].first_child,ignored)==2?RS_INT:RS_STRING;
        }
        input.scalar_type[field]=type;
    }
    unsigned pending=0;
    rc=rec_flow_inputs_prepare(s,&plan,&input,!reply&&!m->reply_used,
        rm_flow_prepare_current,m,out,&pending,NULL);
    if(rc==RM_FLOW_NEEDS_REPLY){m->flow_missing=pending;goto done;}
    if(rc!=RM_FLOW_READY)goto done;
    m->flow_missing=0;
    source=m->model_intents[selected].flow;if(!source){rc=-1;goto done;}
    source->prepared=1;s->prepared=0;
done:
    if(rc){(void)eo_inputs_discard(s->original->owner);s->prepared=0;memset(out,0,sizeof(*out));}
    rm_flow_close(s);memset(&result,0,sizeof(result));memset(&input,0,sizeof(input));m->busy=0;return rc;
}

static int rm_flow_prepare(struct rm_chain *m,br_object_flow *out){return rm_flow_prepare_impl(m,out,0);}
static unsigned rm_flow_reply_fields(struct rm_chain *m){
    if(!m||m->busy||m->canceled||!m->prepared||m->reply_used||!m->flow_missing||
       m->selected!=m->flow_selected||m->selected<0||m->selected>=m->intents_count||
       m->result.intent!=m->selected||!rm_live(m))return 0;
    struct rm_intent *in=&m->model_intents[m->selected];
    if(in->mapping_kind!=RM_MAPPING_FLOW||!in->flow||memcmp(&in->plan,&m->prepared_plan,sizeof(in->plan)))return 0;
    return m->flow_missing;
}
/* Called by the ORIGINAL reply owner before its prompt. This consumes that
 * owner's shared allowance; it creates no WINDOW, prompt or second allowance. */
static int rm_flow_reply_begin(struct rm_chain *m,int *budget){
    if(!budget||*budget||!rm_flow_reply_fields(m)||m->flow_reply_started)return -1;
    *budget=1;m->flow_reply_started=1;return 0;
}
/* The owner's second FINAL has a fresh identity and the original per-FINAL
 * 10000ms budget. Only extract runs, for the fixed intent and missing fields.
 * First-FINAL fields and its actual names span remain locked locally. */
static int rm_flow_reply(struct rm_chain *m,br_object_flow *out,int scope,const char *text,const struct rec_channel *ch){
    unsigned fields=rm_flow_reply_fields(m);
    if(!fields||!out||!text||!m->flow_reply_started)return -1;
    int selected=m->flow_selected;struct rm_result first=m->result;
    struct rm_flow_source *retained=rm_flow_retain(m->model_intents[selected].flow);
    if(!retained||!rm_live(m)){rm_flow_close(retained);rm_cancel(m);memset(out,0,sizeof(*out));return -1;}
    m->reply_used=1;memset(out,0,sizeof(*out));
    int rc=rm_run(m,scope,m->prepared_plan.script,text,ch,selected,fields,~0u);
    if(rc!=1||m->selected!=selected||!rm_live(m)||!rm_flow_current(retained))goto fail;
    struct rm_result answer=m->result;
    if(answer.present&~fields)goto fail;
    for(size_t f=0;f<m->prepared_plan.fields;f++)if(answer.present&(1U<<f)){
        if(first.present&(1U<<f))goto fail;
        if(!(answer.names_present&(1U<<f)))strcpy(first.values[f],answer.values[f]);
    }
    if(answer.names_present){
        if(first.names_present)goto fail;
        first.names_present=answer.names_present;first.names_count=answer.names_count;
        memcpy(first.names,answer.names,sizeof(first.names));strcpy(first.names_span,answer.names_span);
    }
    first.present|=answer.present;first.deferred_dates=(first.deferred_dates&~answer.present)|answer.deferred_dates;
    strcpy(first.discarded,answer.discarded);m->result=first;
    rc=rm_flow_prepare_impl(m,out,1);
    if(rc!=RM_FLOW_READY)goto fail;
    rm_flow_close(retained);return RM_FLOW_READY;
fail:
    rm_flow_close(retained);rm_cancel(m);memset(out,0,sizeof(*out));return RM_FLOW_INVALID;
}
