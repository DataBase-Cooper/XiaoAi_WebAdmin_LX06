/* Included in the original helper TU after app-extension.h and preparation.
 * The shipped xz tokenizer remains the ONLY JSON parser. The loops below
 * validate its tokens; no matcher, script runner or business executor here. */
#include "recognition-model.h"
#include <time.h>
#ifdef EXT_MODEL_FIELDS
_Static_assert(EXT_MODEL_FIELDS==PP_FIELDS,"saved model fields must fit original preparation");
#endif
static int rm_id(const char *s) {
    size_t n=strnlen(s,65);
    if(!n||n>64||s[0]<'a'||s[0]>'z'||!strcmp(s,"other"))return 0;
    return strspn(s,"abcdefghijklmnopqrstuvwxyz0123456789_.-")==n;
}
static int rm_num(const xz_json_doc *d,int t,double *out,int integer) {
    if(t<0||d->tokens[t].type!=XZ_JSON_PRIMITIVE)return 0;
    char b[65];size_t n=d->tokens[t].end-d->tokens[t].start;
    if(!n||n>=sizeof(b))return 0;
    memcpy(b,d->source+d->tokens[t].start,n);b[n]=0;
    const char *p=b;if(*p=='-')p++;
    if(*p=='0')p++;else {if(*p<'1'||*p>'9')return 0;while(isdigit((unsigned char)*p))p++;}
    if(!integer&&*p=='.') {p++;if(!isdigit((unsigned char)*p))return 0;while(isdigit((unsigned char)*p))p++;}
    if(!integer&&(*p=='e'||*p=='E')) {p++;if(*p=='+'||*p=='-')p++;
        if(!isdigit((unsigned char)*p))return 0;
        while(isdigit((unsigned char)*p))p++;}
    return !*p&&ext_decimal(b,out);
}
static int rm_string(const xz_json_doc *d,int t,char *out,size_t cap) {
    if(t<0||decode_string(d,t,out,cap))return 0;
    const xz_json_token *v=&d->tokens[t];
    for(size_t i=v->start;i<v->end;i++)if(d->source[i]=='\\') {
        if(d->source[i+1]=='u') {unsigned cp;
            if(hex4(d->source+i+2,&cp)||!cp||(cp>=0xd800&&cp<=0xdfff))return 0;
            i+=5;
        } else i++;
    }
    return cfg_utf8_valid(out,strlen(out));
}
/* JSON names may contain escaped controls, including NUL. Keep their decoded
 * length so comparisons never alias a prefix before NUL. The original decoder
 * still supplies the bytes; this token walk only measures escape contraction
 * and preserves the scalar component's existing surrogate refusal. */
static int rm_key(const xz_json_doc *d,int t,char *out,size_t cap,size_t *length) {
    if(t<0||decode_string(d,t,out,cap))return 0;
    const xz_json_token *v=&d->tokens[t];size_t n=v->end-v->start;
    for(size_t i=v->start;i<v->end;i++)if(d->source[i]=='\\') {
        if(d->source[i+1]=='u') {unsigned cp;
            if(hex4(d->source+i+2,&cp)||(cp>=0xd800&&cp<=0xdfff))return 0;
            n-=cp<0x80?5:cp<0x800?4:3;i+=5;
        } else {n--;i++;}
    }
    *length=n;return 1;
}
/* Keep the shared literal-key policy, but do not let its delimiter-based
 * membership check treat an empty or pipe-composite name as a schema key. */
static int rm_keys(const xz_json_doc *d,int t,const char *allowed) {
    if(t<0||d->tokens[t].type!=XZ_JSON_OBJECT)return 0;
    for(int k=d->tokens[t].first_child;k>=0;) {
        int v=d->tokens[k].next_sibling;char key[64];
        if(v<0||!rm_string(d,k,key,sizeof(key))||!key[0]||strchr(key,'|'))return 0;
        k=d->tokens[v].next_sibling;
    }
    return ext_keys(d,t,allowed);
}
static int rm_json(xz_json_doc *d,const char *s) {
    size_t n=s?strnlen(s,RM_BYTES+1):0;
    if(!n||n>RM_BYTES||!cfg_utf8_valid(s,n)||xz_json_parse(d,s,n))return 0;
    /* The old tokenizer accepts non-JSON C whitespace and arbitrary primitives.
     * Validate all tokens, including the values of later-discarded fields. */
    for(size_t i=0;i<n;i++)if((unsigned char)s[i]<32&&s[i]!='\t'&&s[i]!='\n'&&s[i]!='\r')return 0;
    char decoded[RM_BYTES+1];unsigned char keys[XZ_JSON_MAX_TOKENS]={0};
    for(int t=0;t<d->token_count;t++) {
        if(d->tokens[t].type==XZ_JSON_STRING) {if(!keys[t]&&!rm_string(d,t,decoded,sizeof(decoded)))return 0;}
        else if(d->tokens[t].type==XZ_JSON_PRIMITIVE) {double v;
            if(!ext_raw_eq(d,t,"true")&&!ext_raw_eq(d,t,"false")&&!ext_raw_eq(d,t,"null")&&!rm_num(d,t,&v,0))return 0;
        } else if(d->tokens[t].type==XZ_JSON_OBJECT) {
            /* Schema key allowlists apply only at their declared boundary.
             * Unknown fields may have any valid JSON name; still reject
             * decoded duplicates, including inside a discarded value. Walk
             * the original tokens and use the original string decoder. */
            char key[RM_BYTES+1],previous[RM_BYTES+1];
            for(int k=d->tokens[t].first_child;k>=0;) {
                int v=d->tokens[k].next_sibling;size_t length,prior_length;
                if(v<0||!rm_key(d,k,key,sizeof(key),&length))return 0;
                keys[k]=1;
                for(int p=d->tokens[t].first_child;p!=k;) {
                    int value=d->tokens[p].next_sibling;
                    if(value<0||!rm_key(d,p,previous,sizeof(previous),&prior_length)||
                       (length==prior_length&&!memcmp(key,previous,length)))return 0;
                    p=d->tokens[value].next_sibling;
                }
                k=d->tokens[v].next_sibling;
            }
        }
    }
    return 1;
}
static int rm_bool(const xz_json_doc *d,int o,const char *key,int *out) {
    int t=xz_json_object_get(d,o,key);if(t<0)return 1;
    if(ext_raw_eq(d,t,"true"))*out=1;
    else if(ext_raw_eq(d,t,"false"))*out=0;else return 0;
    return d->tokens[t].type==XZ_JSON_PRIMITIVE;
}
static int rm_number(const xz_json_doc *d,int o,const char *key,double *out,int integer) {
    int t=xz_json_object_get(d,o,key);return t<0||rm_num(d,t,out,integer);
}
static int rm_refs(struct rm_chain *m,const xz_json_doc *d,int t,int *order,int *count,unsigned *bits) {
    if(t<0||d->tokens[t].type!=XZ_JSON_ARRAY)return 0;
    *count=0;*bits=0;
    for(int v=d->tokens[t].first_child;v>=0;v=d->tokens[v].next_sibling) {
        char id[65];if(!rm_string(d,v,id,sizeof(id)))return 0;
        int i;for(i=0;i<m->connections_count;i++)if(!strcmp(id,m->connections[i].id))break;
        if(i==m->connections_count||(*bits&(1u<<i)))return 0;
        *bits|=1u<<i;order[(*count)++]=i;
    }
    return 1;
}
static void rm_sort(const struct rm_chain *m,int *order,int n) {
    for(int i=1;i<n;i++) {int v=order[i],j=i;
        while(j&&m->connections[order[j-1]].priority>m->connections[v].priority) {
            order[j]=order[j-1];j--;
        }order[j]=v;
    }
}
/* One bounded scalar representation for enum declaration and response checks.
 * Return its JSON type, never coerce a quoted number or a bool into an int. */
static int rm_enum_scalar(const xz_json_doc *d,int t,char out[257]) {
    if(t<0)return 0;
    if(d->tokens[t].type==XZ_JSON_STRING)
        return rm_string(d,t,out,257)&&out[0]?1:0;
    double value;
    if(!rm_num(d,t,&value,1)||value<INT32_MIN||value>INT32_MAX)return 0;
    snprintf(out,257,"%.0f",value==0?0:value);return 2;
}
static int rm_enum_schema(const xz_json_doc *d,int t) {
    if(t<0||d->tokens[t].type!=XZ_JSON_ARRAY||d->tokens[t].first_child<0)return 0;
    int kind=0;
    for(int v=d->tokens[t].first_child;v>=0;v=d->tokens[v].next_sibling) {
        char value[257];int type=rm_enum_scalar(d,v,value);
        if(!type||(kind&&kind!=type))return 0;
        kind=type;
        for(int p=d->tokens[t].first_child;p!=v;p=d->tokens[p].next_sibling) {
            char previous[257];if(rm_enum_scalar(d,p,previous)!=kind||!strcmp(previous,value))return 0;
        }
    }return kind;
}
static int rm_fields(struct rm_chain *m,struct rm_intent *in) {
    const xz_json_doc *d=&m->doc;int t=in->fields;
    if(t<0||d->tokens[t].type!=XZ_JSON_OBJECT||in->plan.fields>PP_FIELDS)return 0;
    unsigned seen=0;
    for(int k=d->tokens[t].first_child;k>=0;) {
        int v=d->tokens[k].next_sibling;char name[17],type[16],norm[32];double lo=0,hi=0;
        if(!rm_string(d,k,name,sizeof(name))||!pp_name(name)||
           !rm_keys(d,v,"|type||min||max||required||normalization||values||minItems||maxItems||items|")||
           !ext_text(d,v,"type",type,sizeof(type),1)||
           !ext_text(d,v,"normalization",norm,sizeof(norm),0)||
           (*norm&&strcmp(norm,"none")&&strcmp(norm,"date_iso8601")))return 0;
        size_t f;for(f=0;f<in->plan.fields;f++)if(!strcmp(name,in->plan.field[f].name))break;
        if(f==in->plan.fields)return 0;
        int date=!strcmp(norm,"date_iso8601");
        if(date&&(strcmp(type,"string")||!(in->deferred_date_fields&(1U<<f))))return 0;
        if(!date&&(in->deferred_date_fields&(1U<<f)))return 0;
        if(strcmp(type,"array")&&(xz_json_object_get(d,v,"minItems")>=0||
            xz_json_object_get(d,v,"maxItems")>=0||xz_json_object_get(d,v,"items")>=0))return 0;
        int required=0;if(!rm_bool(d,v,"required",&required)||required!=in->plan.field[f].required)return 0;
        int values=xz_json_object_get(d,v,"values");
        if(strcmp(type,"enum")&&values>=0)return 0;
        if(!strcmp(type,"string")) {
            if(xz_json_object_get(d,v,"min")>=0||!rm_num(d,xz_json_object_get(d,v,"max"),&hi,1)||hi<1||hi>256)return 0;
            if(date&&hi!=10)return 0;
        } else if(!strcmp(type,"int")) {
            if(!rm_num(d,xz_json_object_get(d,v,"min"),&lo,1)||
               !rm_num(d,xz_json_object_get(d,v,"max"),&hi,1)||lo>hi||lo<INT32_MIN||hi>INT32_MAX)return 0;
        } else if(!strcmp(type,"bool")||!strcmp(type,"enum")) {
            if(xz_json_object_get(d,v,"min")>=0||xz_json_object_get(d,v,"max")>=0)return 0;
            if(!strcmp(type,"enum")&&!rm_enum_schema(d,values))return 0;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
        } else if(!strcmp(type,"array")) {
            if(!in->roster||strcmp(name,in->roster->slot)||in->roster->slot_token<0||
               in->roster->repeat<0||in->list_fields||in->plan.field[f].has_default||
               xz_json_object_get(d,v,"min")>=0||xz_json_object_get(d,v,"max")>=0)return 0;
            int items=xz_json_object_get(d,v,"items");char item_type[16];double min,max,item_max;
            if(!rm_keys(d,items,"|type||max|")||!ext_text(d,items,"type",item_type,sizeof(item_type),1)||
               strcmp(item_type,"string")||!rm_num(d,xz_json_object_get(d,items,"max"),&item_max,1)||
               item_max<1||item_max>256||!rm_num(d,xz_json_object_get(d,v,"minItems"),&min,1)||
               !rm_num(d,xz_json_object_get(d,v,"maxItems"),&max,1)||min<1||max<min||max>RS_ROWS)return 0;
            const xz_json_doc *rd=&in->roster->saved.schema->doc;
            int sel=xz_json_object_get(rd,in->roster->binding_token,"selection"),lo=1,hi=1;
            if(sel<0||xz_json_get_int(rd,sel,"minSelected",&lo)||xz_json_get_int(rd,sel,"maxSelected",&hi)||min<lo||max>hi)return 0;
            in->list_fields|=1U<<f;
#endif
        } else return 0; /* unsupported typed source remains fail closed */
        seen|=1u<<f;k=d->tokens[v].next_sibling;
    }
    return seen==((1u<<in->plan.fields)-1);
}
static int rm_mapping(const xz_json_doc *d,int t,const struct pp_plan *p) {
    char kind[16],app[81],op[81];
    if(!rm_keys(d,t,"|kind||app||op||params|")||!ext_text(d,t,"kind",kind,sizeof(kind),1)||strcmp(kind,"op")||
       !ext_text(d,t,"app",app,sizeof(app),1)||strcmp(app,p->app)||
       !ext_text(d,t,"op",op,sizeof(op),1)||strcmp(op,p->op))return 0;
    int params=xz_json_object_get(d,t,"params");if(params<0||d->tokens[params].type!=XZ_JSON_OBJECT)return 0;
    unsigned count=0;
    for(int k=d->tokens[params].first_child;k>=0;) {
        int v=d->tokens[k].next_sibling;char key[81],value[257];
        if(!rm_string(d,k,key,sizeof(key)))return 0;
        size_t i;for(i=0;i<p->args;i++)if(!strcmp(p->arg[i].key,key))break;
        if(i==p->args)return 0;
        const struct pp_arg *a=&p->arg[i];
        if(a->field<0) {if(!rm_string(d,v,value,sizeof(value))||strcmp(value,a->constant))return 0;}
        else if((size_t)a->field>=p->fields||!rm_keys(d,v,"|slot|")||
                !ext_text(d,v,"slot",value,sizeof(value),1)||strcmp(value,p->field[a->field].name))return 0;
        count++;k=d->tokens[v].next_sibling;
    }
    return count==p->args;
}
static void rm_sources_close(struct rm_chain *m) {
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    for(int i=0;i<RM_INTENTS;i++)if(m->model_intents[i].flow) {
        struct rm_flow_source *s=m->model_intents[i].flow;m->model_intents[i].flow=NULL;rm_flow_close(s);
    }
#endif
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
    rm_effective_close(m);
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    for(int i=0;i<RM_INTENTS;i++)if(m->model_intents[i].roster) {
        struct rs_source *source=m->model_intents[i].roster;m->model_intents[i].roster=NULL;
        rs_close(source);free(source);
    }
#else
    (void)m;
#endif
}
static int rm_load(struct rm_chain *m,const char *config,const char *declaration,
        const struct rm_binding *bindings,size_t count,const struct rm_io *io,uint64_t epoch,uint64_t revision) {
    if(!m||m->busy||m->connections_count||!bindings||!count||count>RM_INTENTS||!io||
       !io->now||!io->current||!io->available||!io->invoke||!io->cancel||!epoch||!revision)return -1;
    struct rm_chain *n=calloc(1,sizeof(*n));xz_json_doc *config_doc=malloc(sizeof(*config_doc));
    xz_json_doc *d=config_doc;int rc=-1;
    if(!n||!d)goto done;
    if(!rm_json(d,config)||!rm_keys(d,0,"|enabled||connections||intent_connections||extract_connections|")||
       !rm_bool(d,0,"enabled",&n->enabled))goto done;
    int connections=xz_json_object_get(d,0,"connections");
    if(connections<0||d->tokens[connections].type!=XZ_JSON_ARRAY)goto done;
    for(int t=d->tokens[connections].first_child;t>=0;t=d->tokens[t].next_sibling) {
        if(n->connections_count==RM_CONNECTIONS)goto done;
        struct rm_connection *c=&n->connections[n->connections_count];char type[24],name[129];
        if(!rm_keys(d,t,"|id||name||type||url||model||credential_ref||script_id||prompt||enabled||priority||timeout_ms||capabilities||confidence_threshold||min_margin|")||
           !ext_text(d,t,"id",c->id,sizeof(c->id),1)||!rm_id(c->id)||
           !ext_text(d,t,"name",name,sizeof(name),1)||!ext_text(d,t,"type",type,sizeof(type),1)||
           !ext_text(d,t,"prompt",c->prompt,sizeof(c->prompt),0)||!rm_bool(d,t,"enabled",&c->enabled))goto done;
        for(int j=0;j<n->connections_count;j++)if(!strcmp(c->id,n->connections[j].id))goto done;
        c->type=!strcmp(type,"embedding")?RM_EMBEDDING:!strcmp(type,"chat")?RM_CHAT:!strcmp(type,"local_script")?RM_LOCAL:0;
        if(!c->type)goto done;
        if(c->type==RM_LOCAL) {
            if(!ext_text(d,t,"script_id",c->script,sizeof(c->script),1)||
               strspn(c->script,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")!=strlen(c->script)||c->script[0]=='.'||
               rec_content(c->prompt)!=1||xz_json_object_get(d,t,"url")>=0||xz_json_object_get(d,t,"model")>=0||xz_json_object_get(d,t,"credential_ref")>=0)goto done;
        } else {
            if(xz_json_object_get(d,t,"script_id")>=0||!ext_text(d,t,"url",c->url,sizeof(c->url),1)||
               (strncmp(c->url,"https://",8)&&strncmp(c->url,"http://",7))||
               !ext_text(d,t,"model",c->model,sizeof(c->model),1))goto done;
            int ref=xz_json_object_get(d,t,"credential_ref");
            if(ref<0)goto done;
            c->credential_null=d->tokens[ref].type==XZ_JSON_PRIMITIVE&&ext_raw_eq(d,ref,"null");
            if(!c->credential_null&&!rm_string(d,ref,c->credential_ref,sizeof(c->credential_ref)))goto done;
        }
        double priority=0,timeout=3000;c->threshold=.8;c->margin=.1;
        if(!rm_number(d,t,"priority",&priority,1)||priority<0||priority>INT32_MAX||
           !rm_number(d,t,"timeout_ms",&timeout,1)||timeout<500||timeout>10000||
           !rm_number(d,t,"confidence_threshold",&c->threshold,0)||c->threshold<0||c->threshold>1||
           !rm_number(d,t,"min_margin",&c->margin,0)||c->margin<0||c->margin>1)goto done;
        c->priority=(int)priority;c->timeout=(int)timeout;
        int caps=xz_json_object_get(d,t,"capabilities");if(caps<0||d->tokens[caps].type!=XZ_JSON_ARRAY)goto done;
        for(int a=d->tokens[caps].first_child;a>=0;a=d->tokens[a].next_sibling) {
            char cap[16];if(!rm_string(d,a,cap,sizeof(cap)))goto done;
            int bit=!strcmp(cap,"intent")?1:!strcmp(cap,"extract")?2:0;
            if(!bit||(c->capabilities&bit))goto done;
            c->capabilities|=bit;
        }
        if(!c->capabilities||(c->type==RM_EMBEDDING&&c->capabilities!=1))goto done;
        n->connections_count++;
    }
    unsigned intents=0,extracts=0;
    if(!rm_refs(n,d,xz_json_object_get(d,0,"intent_connections"),n->intent_order,&n->ni,&intents)||
       !rm_refs(n,d,xz_json_object_get(d,0,"extract_connections"),n->extract_order,&n->ne,&extracts))goto done;
    rm_sort(n,n->intent_order,n->ni);rm_sort(n,n->extract_order,n->ne);
    if(!declaration||strnlen(declaration,RM_BYTES+1)>RM_BYTES)goto done;
    strcpy(n->declaration,declaration);d=&n->doc;
    if(!rm_json(d,n->declaration))goto done;
    int list=xz_json_object_get(d,0,"model_intents");if(list<0||d->tokens[list].type!=XZ_JSON_ARRAY)goto done;
    for(int t=d->tokens[list].first_child;t>=0;t=d->tokens[t].next_sibling) {
        if(n->intents_count==RM_INTENTS)goto done;
        struct rm_intent *in=&n->model_intents[n->intents_count];
        if(!rm_keys(d,t,"|intent||examples||fields||allow_model||delegate_model||intent_connections||extract_connections||mapping|")||
           !ext_text(d,t,"intent",in->id,sizeof(in->id),1)||!rm_id(in->id)||!rm_bool(d,t,"allow_model",&in->allow))goto done;
        int delegate=0;if(!rm_bool(d,t,"delegate_model",&delegate))goto done;
        for(int j=0;j<n->intents_count;j++)if(!strcmp(in->id,n->model_intents[j].id))goto done;
        size_t b;for(b=0;b<count;b++)if(bindings[b].intent&&!strcmp(in->id,bindings[b].intent))break;
        if(b==count||!bindings[b].scopes||(bindings[b].scopes&~((1u<<DECL_OFFICIAL)|(1u<<DECL_LOCAL)|(1u<<DECL_CTL))))goto done;
        in->plan=bindings[b].plan;in->scopes=bindings[b].scopes;in->token=t;
        in->deferred_date_fields=bindings[b].deferred_date_fields;
        if(in->plan.fields>PP_FIELDS||in->deferred_date_fields&~((1U<<in->plan.fields)-1))goto done;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
        if(bindings[b].roster) {
            if(strcmp(bindings[b].roster->saved.name,in->plan.script))goto done;
            in->roster=calloc(1,sizeof(*in->roster));if(!in->roster)goto done;
            in->roster->saved.dir=-1;
            if(rs_retain(in->roster,bindings[b].roster))goto done;
        }
#endif
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
        in->mapping_kind=bindings[b].mapping_kind;
        if((in->mapping_kind!=RM_MAPPING_OP&&in->mapping_kind!=RM_MAPPING_FLOW)||
           !!bindings[b].flow!=(in->mapping_kind==RM_MAPPING_FLOW))goto done;
        if(bindings[b].flow) {
            struct rm_binding original={0};
            in->flow=rm_flow_retain(bindings[b].flow);
            if(!in->flow||rm_flow_binding(in->flow,&original)||
               strcmp(in->id,original.intent)||in->scopes!=original.scopes||
               in->deferred_date_fields!=original.deferred_date_fields||
               memcmp(&in->plan,&original.plan,sizeof(in->plan))||!rm_flow_roster_same(in->roster,original.roster))goto done;
            /* Reconstructed original owner is authoritative; caller metadata
             * must not survive into names validation or local row selection. */
            if(in->roster){rs_close(in->roster);if(rs_retain(in->roster,original.roster))goto done;}
        } else
#endif
        {
        struct pp_plan checked=in->plan;struct wt1_dispatch hit={0};
        if(checked.fields>PP_FIELDS||checked.args>PP_ARGS||!pp_text(checked.script,sizeof(checked.script),0))goto done;
        strcpy(hit.script,checked.script);hit.owner=hit.epoch=1;hit.line=checked.line;
        hit.match.kind=LX06_MATCH_TEMPLATE;hit.match.index=checked.index;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
        if(checked.branch==-1)hit.match.kind=LX06_MATCH_EXACT;
#endif
        for(size_t f=0;f<checked.fields;f++){checked.field[f].captured=0;checked.field[f].completion=1;}
        if(pp_structure(&checked,&hit,checked.branch))goto done;
        }
        const char *prompt=bindings[b].prompt_override;
        if(prompt) {if(strnlen(prompt,sizeof(in->prompt))>=sizeof(in->prompt)||rec_content(prompt)<0)goto done;
            strcpy(in->prompt,prompt);}
        in->examples=xz_json_object_get(d,t,"examples");in->fields=xz_json_object_get(d,t,"fields");
        if(in->examples<0||d->tokens[in->examples].type!=XZ_JSON_ARRAY||d->tokens[in->examples].first_child<0)goto done;
        for(int e=d->tokens[in->examples].first_child;e>=0;e=d->tokens[e].next_sibling) {
            char example[513];if(!rm_string(d,e,example,sizeof(example))||rec_content(example)!=1)goto done;
        }
        if(!rm_fields(n,in))goto done;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
        if(in->flow) {
            if(!rm_flow_mapping(d,t,in->flow,&in->plan))goto done;
        } else
#endif
        if(!rm_mapping(d,xz_json_object_get(d,t,"mapping"),&in->plan))goto done;
        in->intents=intents;in->extracts=extracts;
        const char *keys[]={"intent_connections","extract_connections"};unsigned *sets[]={&in->intents,&in->extracts};
        for(int k=0;k<2;k++) {int a=xz_json_object_get(d,t,keys[k]);if(a<0)continue;
            int order[RM_CONNECTIONS],nr;unsigned bits;
            if(!rm_refs(n,d,a,order,&nr,&bits)||(bits&~*sets[k]))goto done;
            *sets[k]=bits;
        }
        n->intents_count++;
    }
    if(n->intents_count!=(int)count)goto done;
    n->epoch=epoch;n->revision=revision;n->io=*io;n->selected=-1;n->result.intent=-1;
    *m=*n;m->doc.source=m->declaration;rc=0;
done:
    /* d may point inside n after the declaration is parsed. */
    if(n){if(rc)rm_sources_close(n);memset(n,0,sizeof(*n));free(n);}
    if(config_doc){memset(config_doc,0,sizeof(*config_doc));free(config_doc);}
    return rc;
}
static int rm_live(struct rm_chain *m) {
    if(m->canceled)return 0;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    for(int i=0;i<m->intents_count;i++)if(m->model_intents[i].flow&&
        !rm_flow_current(m->model_intents[i].flow)){rm_cancel(m);return 0;}
#endif
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
    if(!rm_effective_live(m)){rm_cancel(m);return 0;}
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    for(int i=0;i<m->intents_count;i++)if(m->model_intents[i].roster&&
        !ext_settings_current(&m->model_intents[i].roster->saved)){rm_cancel(m);return 0;}
#endif
    if(m->io.current(m->io.context,m->epoch,m->revision)||m->canceled||
       (m->source_current&&m->source_current(m->source_context))||m->canceled){rm_cancel(m);return 0;}
    uint64_t now=m->io.now(m->io.context);
    if(now<m->last_clock){rm_cancel(m);return 0;}
    m->last_clock=now;return !m->running||!m->deadline||now<m->deadline;
}
static void rm_cancel(struct rm_chain *m) {
    if(!m)return;
    m->canceled=1;
    if(m->active) {m->active=0;m->io.cancel(m->io.context,m->request_id);}
    memset(&m->result,0,sizeof(m->result));m->result.intent=-1;
    memset(m->final_text,0,sizeof(m->final_text));m->selected=-1;
    memset(&m->prepared_plan,0,sizeof(m->prepared_plan));rm_sources_close(m);
}
static int rm_available(struct rm_chain *m,int i,int caps) {
    struct rm_connection *c=&m->connections[i];
    return c->enabled&&(c->capabilities&caps)==caps&&
        m->io.available(m->io.context,c)==1&&!m->canceled;
}
static int rm_scope(const struct rm_intent *in,int scope,const char *script) {
    return in->allow&&(scope<0||(in->scopes&(1u<<scope)))&&
        (!script||!strcmp(in->plan.script,script));
}
static int rm_complete(struct rm_chain *m,const struct rm_intent *in,int c) {
    if(!(in->intents&(1u<<c))||!rm_available(m,c,1))return 0;
    if(m->connections[c].type!=RM_EMBEDDING)
        return (m->connections[c].capabilities&2)!=0&&(in->extracts&(1u<<c));
    for(int j=0;j<m->ne;j++) {int e=m->extract_order[j];
        if((in->extracts&(1u<<e))&&rm_available(m,e,2))return 1;
    }return 0;
}
static int rm_ready_for(void *ctx,int scope,const char *script,const struct rec_channel *ch) {
    struct rm_chain *m=ctx;
    if(!m||m->busy||!m->enabled||m->canceled||!m->connections_count)return 0;
    m->busy=1;int ready=0;
    if(!rm_live(m)||(ch&&(!ch->connection_id||rec_content(ch->prompt)!=1)))goto done;
    for(int i=0;i<m->intents_count;i++)if(rm_scope(&m->model_intents[i],scope,script))
        for(int j=0;j<m->ni;j++) {int c=m->intent_order[j];
            if(ch&&strcmp(ch->connection_id,m->connections[c].id))continue;
            if(rm_complete(m,&m->model_intents[i],c)){ready=rm_live(m);goto done;}
        }
done:
    m->busy=0;return ready;
}
static int rm_ready(void *ctx,int scope,const struct rec_channel *ch) {
    return rm_ready_for(ctx,scope,NULL,ch);
}
/* Source-owned FINAL configuration validation only. This checks enabled
 * connection/capability/permission topology under the retained source guard;
 * it is not provider readiness and cannot be used while acquiring a source. */
static int rm_final_declared(void *ctx,int scope,const struct rec_channel *ch) {
    struct rm_chain *m=ctx;
    if(!m||m->busy||!m->enabled||m->canceled||!m->source_current||!m->before_invoke)return 0;
    m->busy=1;int declared=0;
    if(!rm_live(m)||(ch&&(!ch->connection_id||rec_content(ch->prompt)!=1)))goto done;
    for(int i=0;i<m->intents_count;i++)if(rm_scope(&m->model_intents[i],scope,NULL)) {
        const struct rm_intent *in=&m->model_intents[i];
        for(int j=0;j<m->ni;j++) {
            int c=m->intent_order[j];const struct rm_connection *connection=&m->connections[c];
            if(!(in->intents&(1U<<c))||!connection->enabled||!(connection->capabilities&1)||
               (ch&&strcmp(ch->connection_id,connection->id)))continue;
            if(connection->type!=RM_EMBEDDING) {
                if((connection->capabilities&2)&&(in->extracts&(1U<<c))){declared=1;goto done;}
            } else for(int k=0;k<m->ne;k++) {
                int e=m->extract_order[k];const struct rm_connection *extract=&m->connections[e];
                if((in->extracts&(1U<<e))&&extract->enabled&&(extract->capabilities&2)){declared=1;goto done;}
            }
        }
    }
done:
    if(declared&&!rm_live(m))declared=0;
    m->busy=0;return declared;
}
/* Explicit status recheck is part of a FINAL's sequential call budget. The
 * declaration path never executes this; available stays a read-only query. */
static int rm_final_available(struct rm_chain *m,int c,int caps) {
    struct rm_connection *connection=&m->connections[c];unsigned bit=1U<<c;
    if(!connection->enabled||(connection->capabilities&caps)!=caps)return 0;
    if(!m->io.refresh)return rm_available(m,c,caps);
    if(!(m->refreshed&bit)) {
        m->refreshed|=bit;
        if(!rm_live(m))return 0;
        uint64_t start=m->last_clock;
        if(!m->deadline){if(start>UINT64_MAX-10000)return 0;m->deadline=start+10000;}
        /* Establish the deadline BEFORE reader shutdown, which spends it. */
        if(!m->before_invoke||m->before_invoke(m->before_context)||!rm_live(m))return 0;
        start=m->last_clock;if(start>=m->deadline||m->serial==UINT64_MAX)return 0;
        uint64_t left=m->deadline-start;
        unsigned timeout=(unsigned)(left<(unsigned)connection->timeout?left:(unsigned)connection->timeout);
        if(!timeout)return 0;
        snprintf(m->request_id,sizeof(m->request_id),"%llu-%llu-%llu-%llu",(unsigned long long)m->epoch,
            (unsigned long long)m->revision,(unsigned long long)m->text_id,(unsigned long long)++m->serial);
        m->active=1;
        int rc=m->io.refresh(m->io.context,connection,m->request_id,timeout,start+timeout);
        int live=rm_live(m);uint64_t ended=m->last_clock;
        if(!live||ended>=start+timeout||rc) {
            if(m->active){m->active=0;m->io.cancel(m->io.context,m->request_id);}return 0;
        }
        m->active=0;m->refresh_ok|=bit;
    }
    return (m->refresh_ok&bit)&&rm_live(m)&&rm_available(m,c,caps)&&rm_live(m);
}
static int rm_final_complete(struct rm_chain *m,const struct rm_intent *in,int c) {
    if(!(in->intents&(1U<<c)))return 0;
    if(m->connections[c].type!=RM_EMBEDDING) {
        if(!(in->extracts&(1U<<c)))return 0;
        return rm_final_available(m,c,3);
    }
    if(!rm_final_available(m,c,1))return 0;
    for(int j=0;j<m->ne;j++) {int e=m->extract_order[j];
        if((in->extracts&(1U<<e))&&rm_final_available(m,e,2))return 1;
    }return 0;
}
/* Bounded serializer only. Values remain JSON data; no shell interpolation. */
struct rm_writer {char text[RM_BYTES+1];size_t used;int bad;};
static void rm_put(struct rm_writer *w,const char *s,size_t n) {
    if(w->bad||n>RM_BYTES-w->used){w->bad=1;return;}
    memcpy(w->text+w->used,s,n);w->used+=n;w->text[w->used]=0;
}
static void rm_lit(struct rm_writer *w,const char *s) {rm_put(w,s,strlen(s));}
static void rm_quote(struct rm_writer *w,const char *s) {
    rm_lit(w,"\"");
    for(const unsigned char *p=(const unsigned char *)s;*p;p++) {
        if(*p=='"'||*p=='\\') {char b[2]={'\\',(char)*p};rm_put(w,b,2);}
        else if(*p<32) {char b[7];snprintf(b,sizeof(b),"\\u%04x",*p);rm_put(w,b,6);}
        else rm_put(w,(const char *)p,1);
    }rm_lit(w,"\"");
}
static void rm_slice(struct rm_writer *w,const xz_json_doc *d,int t) {
    if(t<0){w->bad=1;return;}
    rm_put(w,d->source+d->tokens[t].start,d->tokens[t].end-d->tokens[t].start);
}
static void rm_schema(struct rm_writer *w,const struct rm_chain *m,int i,unsigned fields) {
    const struct rm_intent *in=&m->model_intents[i];int count=0;
    rm_lit(w,"{");
    for(size_t f=0;f<in->plan.fields;f++)if(fields&(1u<<f)) {
        if(count++)rm_lit(w,",");
        rm_quote(w,in->plan.field[f].name);rm_lit(w,":");
        rm_slice(w,&m->doc,xz_json_object_get(&m->doc,in->fields,in->plan.field[f].name));
    }rm_lit(w,"}");
}
/* The synchronized provider owns trust and continuity. Formatting this
 * metadata never grants date-field inference or execution permission. */
static void rm_reference_time(struct rm_chain *m,char value[26]) {
    int64_t wall=0;uint64_t mono=0;value[0]=0;
    if(!m->io.reference_clock||
       lx06_system_clock_read(m->io.reference_clock,&wall,&mono)!=1||wall<0)return;
    int64_t seconds=wall/1000+8*60*60;
    time_t stamp=(time_t)seconds;struct tm date;
    if((int64_t)stamp!=seconds||!gmtime_r(&stamp,&date)||date.tm_year< -1899||date.tm_year>8099)return;
    if(snprintf(value,26,"%04d-%02d-%02dT%02d:%02d:%02d+08:00",date.tm_year+1900,
                date.tm_mon+1,date.tm_mday,date.tm_hour,date.tm_min,date.tm_sec)!=25)value[0]=0;
}
static int rm_request(struct rm_chain *m,int stage,const char *text,unsigned candidates,
                      int selected,unsigned fields,const char *reference,struct rm_writer *w) {
    memset(w,0,sizeof(*w));rm_lit(w,"{\"version\":1,\"request_id\":");rm_quote(w,m->request_id);
    rm_lit(w,",\"task\":");rm_quote(w,stage==RM_INTENT?"intent":stage==RM_EXTRACT?"extract":"understand");
    rm_lit(w,",\"text\":");rm_quote(w,text);
    if(stage==RM_EXTRACT) {
        rm_lit(w,",\"intent\":");rm_quote(w,m->model_intents[selected].id);
        rm_lit(w,",\"fields_schema\":");rm_schema(w,m,selected,fields);
    } else {
        int count=0;rm_lit(w,",\"candidates\":[");
        for(int i=0;i<m->intents_count;i++)if(candidates&(1u<<i)) {
            if(count++)rm_lit(w,",");
            rm_lit(w,"{\"intent\":");rm_quote(w,m->model_intents[i].id);
            rm_lit(w,",\"examples\":");rm_slice(w,&m->doc,m->model_intents[i].examples);
            if(stage==RM_UNDERSTAND) {rm_lit(w,",\"fields_schema\":");rm_schema(w,m,i,~0u);}
            rm_lit(w,"}");
        }rm_lit(w,"]");
    }
    if(stage!=RM_INTENT) {
        rm_lit(w,",\"reference_time\":");
        if(reference&&*reference)rm_quote(w,reference);else rm_lit(w,"null");
        rm_lit(w,",\"timezone\":\"Asia/Shanghai\"");
    }
    rm_lit(w,"}");return !w->bad;
}
static int rm_scores(const struct rm_chain *m,const xz_json_doc *d,int t,unsigned candidates,
                     const struct rm_connection *c,int *selected) {
    if(t<0||d->tokens[t].type!=XZ_JSON_ARRAY)return 0;
    unsigned seen=0;double first=-1,second=-1;int best=-1;
    for(int v=d->tokens[t].first_child;v>=0;v=d->tokens[v].next_sibling) {
        char id[65];double score;
        if(!rm_keys(d,v,"|intent||score|")||!ext_text(d,v,"intent",id,sizeof(id),1)||
           !rm_num(d,xz_json_object_get(d,v,"score"),&score,0)||score<0||score>1)return 0;
        int i;for(i=0;i<m->intents_count;i++)if(!strcmp(id,m->model_intents[i].id))break;
        if(i==m->intents_count||!(candidates&(1u<<i))||(seen&(1u<<i)))return 0;
        seen|=1u<<i;
        if(score>first) {second=first;first=score;best=i;}else if(score>second)second=score;
    }
    if(!candidates||seen!=candidates)return 0;
    *selected=(first>=c->threshold&&(second<0||(first>second&&first>=second+c->margin)))?best:-1;
    return 1;
}
/* Evidence boundary only: e/E joins a numeric token when a mantissa ends
 * immediately before it and exponent digits follow an optional sign. A
 * mantissa can end in a digit or digit+dot (5.e12). Word letters and incomplete
 * exponents keep the original literal rules; no numeric conversion occurs.
 * e is within the bounded NUL-terminated input, including its terminator. */
static int rm_exponent_at(const char *text,const char *e) {
    if((*e!='e'&&*e!='E')||e==text)return 0;
    const char *p=e;if(p[-1]=='.')p--;
    if(p==text||!isdigit((unsigned char)p[-1]))return 0;
    p=e+1;if(*p=='+'||*p=='-')p++;
    return isdigit((unsigned char)*p);
}
static int rm_integer_evidence(const char *text,const char *value) {
    const char *p=text;size_t z=strlen(value);
    while((p=strstr(p,value))) {
        if((p==text||(!isdigit((unsigned char)p[-1])&&p[-1]!='.'&&p[-1]!='-'))&&
           (p==text||!rm_exponent_at(text,p-1))&&
           !(p-text>=2&&p[-1]=='+'&&rm_exponent_at(text,p-2))&&
           !isdigit((unsigned char)p[z])&&p[z]!='.'&&!rm_exponent_at(text,p+z))return 1;
        p++;
    }return 0;
}
static int rm_boolean_evidence(const char *text,const char *value) {
    const char *p=text;size_t n=strlen(value);
    while((p=strstr(p,value))) {
        if((p==text||(!isalnum((unsigned char)p[-1])&&p[-1]!='_'))&&
           !isalnum((unsigned char)p[n])&&p[n]!='_')return 1;
        p++;
    }return 0;
}
/* Evidence checking for the existing date_iso8601 field normalization only.
 * This does not recognize an intent, a business command or a field role. The
 * model still chooses the declared field; the original matcher is unchanged.
 * Without a unique supported date expression and a frozen trusted reference,
 * retain the original missing-field/reply behavior instead of inventing one. */
static int rm_date_valid(unsigned year,unsigned month,unsigned day) {
    const unsigned days[]={31,28,31,30,31,30,31,31,30,31,30,31};
    return year&&year<=9999&&month&&month<=12&&day&&
        day<=days[month-1]+(month==2&&(!(year%400)||(!(year%4)&&year%100)));
}
static unsigned rm_date_digits(const char *p,unsigned count) {
    unsigned value=0;for(unsigned i=0;i<count;i++)value=value*10+(unsigned)(p[i]-'0');return value;
}
static int rm_date_iso(const char *p) {
    if(strlen(p)!=10||p[4]!='-'||p[7]!='-')return 0;
    for(unsigned i=0;i<10;i++)if(i!=4&&i!=7&&(p[i]<'0'||p[i]>'9'))return 0;
    return rm_date_valid(rm_date_digits(p,4),rm_date_digits(p+5,2),rm_date_digits(p+8,2));
}
static int rm_date_boundary(unsigned char c) {
    return !((c>='0'&&c<='9')||(c>='a'&&c<='z')||(c>='A'&&c<='Z')||c=='_'||c=='-');
}
/* 1 supported absolute expression, -1 malformed/unsupported numeric date-like
 * expression, 0 unrelated number. The caller checks the left text boundary. */
static int rm_date_absolute(const char *p,size_t remaining,char date[11],size_t *used) {
    unsigned run=0;while(run<remaining&&p[run]>='0'&&p[run]<='9')run++;
    if(run==4&&remaining>=10&&p[4]=='-'&&p[7]=='-') {
        memcpy(date,p,10);date[10]=0;
        if(!rm_date_iso(date)||!rm_date_boundary((unsigned char)p[10]))return -1;
        *used=10;return 1;
    }
    if(run==4&&remaining>=7&&!memcmp(p+4,"年",3)) {
        unsigned at=7,month_start=at;
        while(at<remaining&&at-month_start<2&&p[at]>='0'&&p[at]<='9')at++;
        unsigned month_digits=at-month_start;
        if(!month_digits||remaining-at<3||memcmp(p+at,"月",3))return -1;
        at+=3;unsigned day_start=at;
        while(at<remaining&&at-day_start<2&&p[at]>='0'&&p[at]<='9')at++;
        unsigned day_digits=at-day_start;
        if(!day_digits||remaining-at<3||(memcmp(p+at,"日",3)&&memcmp(p+at,"号",3)))return -1;
        unsigned year=rm_date_digits(p,4),month=rm_date_digits(p+month_start,month_digits),day=rm_date_digits(p+day_start,day_digits);
        at+=3;
        if(!rm_date_valid(year,month,day)||!rm_date_boundary((unsigned char)p[at]))return -1;
        if(snprintf(date,11,"%04u-%02u-%02u",year,month,day)!=10)return -1;
        *used=at;return 1;
    }
    if(run<remaining&&(p[run]=='-'||(remaining-run>=3&&
       (!memcmp(p+run,"年",3)||!memcmp(p+run,"月",3)||!memcmp(p+run,"日",3)||!memcmp(p+run,"号",3)))))return -1;
    *used=run;return 0;
}
static int rm_date_relative(const char *reference,unsigned add,char value[11]) {
    if(!reference||strlen(reference)!=25||strcmp(reference+19,"+08:00"))return 0;
    char date[11];memcpy(date,reference,10);date[10]=0;if(!rm_date_iso(date))return 0;
    unsigned year=rm_date_digits(date,4),month=rm_date_digits(date+5,2),day=rm_date_digits(date+8,2);
    while(add--) {
        day++;
        if(!rm_date_valid(year,month,day)) {
            day=1;if(++month==13){month=1;if(++year>9999)return 0;}
        }
    }
    return snprintf(value,11,"%04u-%02u-%02u",year,month,day)==10;
}
static int rm_date_evidence(const char *text,const char *reference,const char *date,unsigned requested_dates) {
    /* Only the COMPLETE answer to a single missing date field is evidence.
     * Trim ASCII SP/HT/CR/LF only. No command text, punctuation, role inference
     * or extraction of a supported substring from an ambiguous sentence. */
    if(!requested_dates||(requested_dates&(requested_dates-1))||!text)return 0;
    char point[11];if(!rm_date_relative(reference,0,point))return 0;
    const char *first=text,*last=text+strlen(text);
    while(first<last&&(*first==' '||*first=='\t'||*first=='\r'||*first=='\n'))first++;
    while(last>first&&(last[-1]==' '||last[-1]=='\t'||last[-1]=='\r'||last[-1]=='\n'))last--;
    size_t length=(size_t)(last-first);if(!length||length>32)return 0;
    char answer[33],value[11];memcpy(answer,first,length);answer[length]=0;size_t used=0;
    if(!strcmp(answer,"今天")||!strcmp(answer,"明天")||!strcmp(answer,"后天")) {
        unsigned add=!strcmp(answer,"今天")?0:!strcmp(answer,"明天")?1:2;
        return rm_date_relative(reference,add,value)&&!strcmp(value,date);
    }
    return answer[0]>='0'&&answer[0]<='9'&&rm_date_absolute(answer,length,value,&used)==1&&
        used==length&&!strcmp(value,date);
}

static int rm_response_fields(struct rm_chain *m,const xz_json_doc *d,int t,int i,
                              unsigned fields,const char *text,const char *reference,struct rm_result *out) {
    if(t<0||d->tokens[t].type!=XZ_JSON_OBJECT)return 0;
    const struct rm_intent *in=&m->model_intents[i];
    struct rm_writer discarded={0};int count=0;rm_lit(&discarded,"[");
    for(int k=d->tokens[t].first_child;k>=0;) {
        char key[RM_BYTES+1];int v=d->tokens[k].next_sibling;size_t length;
        if(!rm_key(d,k,key,sizeof(key),&length))return 0;
        size_t f;for(f=0;f<in->plan.fields;f++)
            if(length==strlen(in->plan.field[f].name)&&!memcmp(key,in->plan.field[f].name,length))break;
        if(f==in->plan.fields||!(fields&(1u<<f))) {
            if(count++)rm_lit(&discarded,",");
            /* Copy only the already-validated JSON name token, including its
             * original escapes. Re-encoding short controls as six-byte escapes
             * could exceed RM_BYTES even for a legal bounded response. */
            rm_lit(&discarded,"\"");rm_slice(&discarded,d,k);rm_lit(&discarded,"\"");
        } else {
            int schema=xz_json_object_get(&m->doc,in->fields,key);char type[16];
            if(!ext_text(&m->doc,schema,"type",type,sizeof(type),1))return 0;
            if(!strcmp(type,"string")) {
                double max;
                if(in->deferred_date_fields&(1U<<f)) {
                    char date[11];
                    if(!rm_string(d,v,date,sizeof date)||!rm_date_iso(date))return 0;
                    if(!m->prepared||!m->reply_used||!rm_date_evidence(text,reference,date,in->deferred_date_fields&fields)) {
                        out->deferred_dates|=1U<<f;k=d->tokens[v].next_sibling;continue;
                    }
                    strcpy(out->values[f],date);out->present|=1U<<f;
                    k=d->tokens[v].next_sibling;continue;
                }
                if(!rm_string(d,v,out->values[f],sizeof(out->values[f]))||!out->values[f][0]||
                   !rm_num(&m->doc,xz_json_object_get(&m->doc,schema,"max"),&max,1)||
                   strlen(out->values[f])>max||!strstr(text,out->values[f]))return 0;
            } else if(!strcmp(type,"int")) {
                double value,lo,hi;
                if(!rm_num(d,v,&value,1)||!rm_num(&m->doc,xz_json_object_get(&m->doc,schema,"min"),&lo,1)||
                   !rm_num(&m->doc,xz_json_object_get(&m->doc,schema,"max"),&hi,1)||value<lo||value>hi)return 0;
                snprintf(out->values[f],sizeof(out->values[f]),"%.0f",value);
                if(!rm_integer_evidence(text,out->values[f]))return 0;
            } else if(!strcmp(type,"bool")) {
                if(d->tokens[v].type!=XZ_JSON_PRIMITIVE||
                   (!ext_raw_eq(d,v,"true")&&!ext_raw_eq(d,v,"false")))return 0;
                strcpy(out->values[f],ext_raw_eq(d,v,"true")?"true":"false");
                if(!rm_boolean_evidence(text,out->values[f]))return 0;
            } else if(!strcmp(type,"enum")) {
                int kind=rm_enum_scalar(d,v,out->values[f]),found=0;
                int values=xz_json_object_get(&m->doc,schema,"values");
                if(!kind)return 0;
                for(int a=m->doc.tokens[values].first_child;a>=0;a=m->doc.tokens[a].next_sibling) {
                    char allowed[257];
                    if(rm_enum_scalar(&m->doc,a,allowed)==kind&&!strcmp(out->values[f],allowed)){found=1;break;}
                }
                if(!found||(kind==1?!strstr(text,out->values[f]):!rm_integer_evidence(text,out->values[f])))return 0;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
            } else if(!strcmp(type,"array")) {
                double min,max,item_max;int items=xz_json_object_get(&m->doc,schema,"items");
                if(!(in->list_fields&(1U<<f))||d->tokens[v].type!=XZ_JSON_ARRAY||out->names_present||
                   !rm_num(&m->doc,xz_json_object_get(&m->doc,schema,"minItems"),&min,1)||
                   !rm_num(&m->doc,xz_json_object_get(&m->doc,schema,"maxItems"),&max,1)||
                   !rm_num(&m->doc,xz_json_object_get(&m->doc,items,"max"),&item_max,1))return 0;
                const char *cursor=text,*first=NULL;
                for(int a=d->tokens[v].first_child;a>=0;a=d->tokens[a].next_sibling) {
                    if(out->names_count>=RS_ROWS)return 0;
                    char *name=out->names[out->names_count];
                    if(!rm_string(d,a,name,257)||!name[0]||strlen(name)>item_max)return 0;
                    const char *spoken=strstr(cursor,name);if(!spoken)return 0;if(!first)first=spoken;
                    cursor=spoken+strlen(name);out->names_count++;
                }
                if(out->names_count<min||out->names_count>max)return 0;
                size_t span=(size_t)(cursor-first);if(span>512)return 0;
                memcpy(out->names_span,first,span);out->names_span[span]=0;
                out->names_present=1U<<f;
#endif
            } else return 0;
            out->present|=1u<<f;
        }
        k=d->tokens[v].next_sibling;
    }
    rm_lit(&discarded,"]");if(discarded.bad)return 0;
    strcpy(out->discarded,discarded.text);return 1;
}
static int rm_response(struct rm_chain *m,int c,int stage,const char *raw,const char *text,
                       unsigned candidates,int selected,unsigned fields,const char *reference,struct rm_result *out) {
    xz_json_doc *d=malloc(sizeof(*d));if(!d)return 0;int ok=0,best=-1;char id[96];
    *out=(struct rm_result){.intent=-1,.connection=c};
    const char *keys=stage==RM_INTENT?"|version||request_id||scores|":stage==RM_EXTRACT?
        "|version||request_id||intent||confidence||fields|":"|version||request_id||scores||intent||confidence||fields|";
    double version;
    if(!rm_json(d,raw)||!rm_keys(d,0,keys)||!rm_num(d,xz_json_object_get(d,0,"version"),&version,1)||
       !ext_raw_eq(d,xz_json_object_get(d,0,"version"),"1")||
       !ext_text(d,0,"request_id",id,sizeof(id),1)||strcmp(id,m->request_id))goto done;
    if(stage!=RM_EXTRACT&&!rm_scores(m,d,xz_json_object_get(d,0,"scores"),candidates,&m->connections[c],&best))goto done;
    if(stage==RM_INTENT) {if(best<0)goto done;out->intent=best;ok=1;goto done;}
    double confidence;
    if(!ext_text(d,0,"intent",id,sizeof(id),1)||!rm_num(d,xz_json_object_get(d,0,"confidence"),&confidence,0)||
       confidence<0||confidence>1)goto done;
    int f=xz_json_object_get(d,0,"fields");
    if(stage==RM_UNDERSTAND&&!strcmp(id,"other")) {
        if(f<0||d->tokens[f].type!=XZ_JSON_OBJECT||d->tokens[f].first_child>=0)goto done;
        out->other=1;ok=1;goto done;
    }
    int i=stage==RM_EXTRACT?selected:best;
    if(i<0||strcmp(id,m->model_intents[i].id)||confidence<m->connections[c].threshold||
       !rm_response_fields(m,d,f,i,fields,text,reference,out))goto done;
    out->intent=i;ok=1;
done:
    memset(d,0,sizeof(*d));free(d);return ok;
}
static int rm_call(struct rm_chain *m,int c,int stage,const char *text,unsigned candidates,
                   int selected,unsigned fields,const struct rec_channel *ch,struct rm_result *out) {
    if((m->tried[stage]&(1u<<c))||!rm_live(m)||!rm_final_available(m,c,stage==RM_INTENT?1:stage==RM_EXTRACT?2:3)||!rm_live(m))return 0;
    m->tried[stage]|=1u<<c;
    if(m->serial==UINT64_MAX)return 0;
    snprintf(m->request_id,sizeof(m->request_id),"%llu-%llu-%llu-%llu",(unsigned long long)m->epoch,
        (unsigned long long)m->revision,(unsigned long long)m->text_id,(unsigned long long)++m->serial);
    struct rm_writer request;
    if(!rm_request(m,stage,text,candidates,selected,fields,NULL,&request))return 0;
    const char *prompt=m->connections[c].prompt;
    if(stage==RM_EXTRACT&&rec_content(m->model_intents[selected].prompt)==1)prompt=m->model_intents[selected].prompt;
    if(ch&&rec_content(ch->prompt)==1)prompt=ch->prompt;
    if(request.used+strlen(prompt)>RM_BYTES)return 0;
    if(!rm_live(m))return 0;
    uint64_t start=m->last_clock;
    if(!m->deadline) {if(start>UINT64_MAX-10000)return 0;m->deadline=start+10000;}
    /* Reader shutdown/preflight spends the SAME absolute operation budget. */
    if(m->before_invoke&&(m->before_invoke(m->before_context)||!rm_live(m)))return 0;
    /* Freeze a point-of-use sample only after reader close/preflight. The
     * provider's acquisition also spends this operation's original budget.
     * Startup/loss stays null until its next valid continuous sample. */
    char reference[26];rm_reference_time(m,reference);
    if(!rm_live(m))return 0;
    if(stage!=RM_INTENT&&reference[0]&&
       (!rm_request(m,stage,text,candidates,selected,fields,reference,&request)||
        request.used+strlen(prompt)>RM_BYTES))return 0;
    start=m->last_clock;if(start>=m->deadline)return 0;
    uint64_t left=m->deadline-start;
    unsigned timeout=(unsigned)(left<(unsigned)m->connections[c].timeout?left:(unsigned)m->connections[c].timeout);
    if(!timeout)return 0;
    char response[RM_BYTES+1];memset(response,0xff,sizeof(response));size_t size=0;
    m->active=1;
    int rc=m->io.invoke(m->io.context,&m->connections[c],request.text,prompt,timeout,start+timeout,response,&size);
    int live=rm_live(m);uint64_t ended=m->last_clock;
    if(!live||ended>=start+timeout||rc) {
        if(m->active){m->active=0;m->io.cancel(m->io.context,m->request_id);}
        memset(response,0,sizeof(response));return 0;
    }
    m->active=0;
    int ok=size<=RM_BYTES&&response[size]==0&&!memchr(response,0,size)&&
        rm_response(m,c,stage,response,text,candidates,selected,fields,reference,out)&&rm_live(m);
    memset(response,0,sizeof(response));return ok;
}
static int rm_run(struct rm_chain *m,int scope,const char *script,const char *text,
                  const struct rec_channel *ch,int selected,unsigned fields,unsigned allowed) {
    if(!m||m->busy||m->canceled||!m->enabled||!text||!m->text_id||m->text_id<=m->last_text||
       strnlen(text,RM_BYTES+1)>RM_BYTES||!cfg_utf8_valid(text,strlen(text)))return -1;
    m->busy=m->running=1;m->last_text=m->text_id;m->deadline=0;m->refreshed=m->refresh_ok=0;
    if(selected<0)m->prepared=0;
    m->selected=-1;
    strcpy(m->final_text,text);text=m->final_text;
    memset(m->tried,0,sizeof(m->tried));memset(&m->result,0,sizeof(m->result));m->result.intent=-1;
    struct rm_result *out=calloc(1,sizeof(*out));int rc=0;
    if(!out||!rm_live(m)){rc=-1;goto done;}
    if(selected>=0) {
        if(selected>=m->intents_count||!rm_scope(&m->model_intents[selected],scope,script)||!fields||
           (fields&~((1u<<m->model_intents[selected].plan.fields)-1))) {rc=-1;goto done;}
        for(int j=0;j<m->ne;j++) {int c=m->extract_order[j];
            if((m->model_intents[selected].extracts&(1u<<c))&&
               rm_call(m,c,RM_EXTRACT,text,0,selected,fields,ch,out)){m->result=*out;rc=1;break;}
            if(!rm_live(m))break;
        }
    } else for(int j=0;j<m->ni;j++) {
        int c=m->intent_order[j];unsigned candidates=0;
        if(ch&&ch->connection_id&&strcmp(ch->connection_id,m->connections[c].id))continue;
        for(int i=0;i<m->intents_count;i++)if((allowed&(1u<<i))&&rm_scope(&m->model_intents[i],scope,script)&&
            rm_final_complete(m,&m->model_intents[i],c))candidates|=1u<<i;
        if(!candidates)continue;
        int stage=m->connections[c].type==RM_EMBEDDING?RM_INTENT:RM_UNDERSTAND;
        if(!rm_call(m,c,stage,text,candidates,-1,~0u,ch,out)) {if(!rm_live(m))break;continue;}
        if(out->other){m->result=*out;break;}
        if(stage==RM_UNDERSTAND){m->result=*out;rc=1;break;}
        int chosen=out->intent;
        for(int k=0;k<m->ne;k++) {int e=m->extract_order[k];
            if((m->model_intents[chosen].extracts&(1u<<e))&&
               rm_call(m,e,RM_EXTRACT,text,0,chosen,~0u,ch,out)){m->result=*out;rc=1;break;}
            if(!rm_live(m))break;
        }
        if(rc||!rm_live(m))break; /* never splice fields from failed attempts */
    }
done:
    if(out){memset(out,0,sizeof(*out));free(out);}
    if(!rm_live(m))rc=m->canceled?-1:0;
    if(rc!=1&&!m->result.other){memset(&m->result,0,sizeof(m->result));m->result.intent=-1;}
    m->busy=m->running=0;if(rc==1)m->selected=m->result.intent;return rc;
}
static int rm_recognize(struct rm_chain *m,int scope,const char *script,const char *text,const struct rec_channel *ch) {
    if(!m||m->last_text)return -1; /* one original FINAL plus its one reply */
    return rm_run(m,scope,script,text,ch,-1,~0u,~0u);
}
static int rm_recognize_subset(struct rm_chain *m,int scope,const char *script,const char *text,
                              const struct rec_channel *ch,unsigned allowed) {
    if(!m||m->last_text||!allowed)return -1;
    return rm_run(m,scope,script,text,ch,-1,~0u,allowed);
}
static int rm_delivery(struct rm_chain *m,const char *text,const char *source,uint64_t owner,
                       struct wt1_dispatch *out,int *branch) {
    if(!m||m->result.intent<0||m->result.intent>=m->intents_count||!out||!branch||!text||strlen(text)>512||
       strcmp(text,m->final_text)||
       !owner||!source||(strcmp(source,"official")&&strcmp(source,"local")))return -1;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    if(m->model_intents[m->result.intent].mapping_kind==RM_MAPPING_FLOW)return -1;
#endif
    const struct pp_plan *p=&m->model_intents[m->result.intent].plan;
    struct wt1_dispatch d={0};d.owner=owner;d.epoch=m->epoch;d.line=p->line;
    strcpy(d.script,p->script);strcpy(d.source,source);strcpy(d.text,text);
    d.match.kind=LX06_MATCH_TEMPLATE;d.match.index=p->index;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    /* Private PP carrier follows the selected declaration shape. The router
     * still reports REC_MODEL_RESULT; no matcher hit is manufactured. */
    if(p->branch==-1)d.match.kind=LX06_MATCH_EXACT;
#endif
    /* Retain the original delivery identity only. Model values belong to
     * PP's bounded proposal container, not the four-variable regex carrier. */
    *out=d;*branch=p->branch;return 0;
}
/* Adapt a validated model proposal to the EXISTING scalar preparation object.
 * This is an internal mapping projection, not a claim the regex matcher hit.
 * No model-supplied op/flow is copied. Original pp_start/review/export owns all
 * defaults, missing fields, caps validation and one-shot consumption. */
static int rm_prepare(struct rm_chain *m,struct pp_request *r,const char *text,const char *source,
        uint64_t owner,pp_current current,pp_validate validate,void *ctx) {
    if(!m||m->busy||m->prepared||!r||m->result.intent<0||!owner||!text||strlen(text)>512||
       !source||(strcmp(source,"official")&&strcmp(source,"local")))return -1;
    m->busy=1;if(!rm_live(m)){m->busy=0;return -1;}
    struct pp_plan p=m->model_intents[m->result.intent].plan;
    struct wt1_dispatch d;int branch;
    if(rm_delivery(m,text,source,owner,&d,&branch)){m->busy=0;return -1;}
    for(size_t f=0;f<p.fields;f++) {p.field[f].captured=0;p.field[f].completion=1;}
    unsigned proposed=m->result.present;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    proposed&=~m->result.names_present; /* names keep the original typed carrier */
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    struct rm_intent *in=&m->model_intents[m->result.intent];
    if(in->roster) {
        if(r->busy||r->state!=PP_EMPTY||r->roster){m->busy=0;return -1;}
        r->roster=calloc(1,sizeof(*r->roster));
        if(!r->roster){m->busy=0;return -1;}r->roster->saved.dir=-1;
        if(rs_retain(r->roster,in->roster)){pp_cancel(r);m->busy=0;return -1;}
        strcpy(r->row_target.kind,"op_param");strcpy(r->row_target.app,p.app);strcpy(r->row_target.op,p.op);
        r->model_names_present=!!m->result.names_present;r->model_names_count=m->result.names_count;
        memcpy(r->model_names,m->result.names,sizeof(r->model_names));
        strcpy(r->model_names_span,m->result.names_span);
    }
#endif
    m->busy=1;m->prepared=1;
    int rc=pp_start_proposal(r,&p,&d,p.branch,current,validate,ctx,proposed,m->result.values);
    if(!rc)m->prepared_plan=r->plan;
    if(!rm_live(m)){pp_cancel(r);rc=-1;}m->busy=0;return rc;
}
/* Consume only an allowance already granted by the ORIGINAL reply owner.
 * No new prompt/window/allowance here. Locked fields are omitted from schema. */
static int rm_reply(struct rm_chain *m,struct pp_request *r,int scope,const char *text,
                    const struct rec_channel *ch,unsigned fields) {
    if(!m||m->busy||!m->prepared||m->reply_used||!r||r->busy||r->state!=PP_NEEDS_REPLY||!r->reply_started||
       m->selected<0||r->hit.epoch!=m->epoch)return -1;
    if(memcmp(&r->plan,&m->prepared_plan,sizeof(r->plan)))return pp_fail(r);
    for(size_t i=0;i<r->plan.fields;i++)if((fields&(1u<<i))&&!r->plan.field[i].completion)return -1;
    m->reply_used=1;int selected=m->selected;
    r->busy=1;
    int rc=rm_run(m,scope,r->plan.script,text,ch,selected,fields,~0u);
    if(rc==1&&!pp_live(r)) {
        for(size_t i=0;i<r->plan.fields;i++)if(m->result.present&(1u<<i)) {
#ifdef LX06_ROSTER_SELECTION_FIXTURE
            if(m->result.names_present&(1U<<i))continue;
#endif
            strcpy(r->field_values[i],m->result.values[i]);
        }
#ifdef LX06_ROSTER_SELECTION_FIXTURE
        if(m->result.names_present) {
            r->model_names_present=1;r->model_names_count=m->result.names_count;
            memcpy(r->model_names,m->result.names,sizeof(r->model_names));
            strcpy(r->model_names_span,m->result.names_span);
            r->row_reply_ready=0;
        }
#endif
        pp_build_values(r);
        if(!r->values.missing_fields&&!r->values.missing_args&&!pp_review(r,1)) {
            r->state=PP_READY;r->busy=0;return 0;
        }
    }
    return pp_fail(r);
}
#include "recognition-model-registry.inc"

#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
#include "recognition-model-effective.inc"
#endif

#ifdef LX06_RECOGNITION_FLOW_FIXTURE
#include "recognition-model-flow.inc"
#endif
