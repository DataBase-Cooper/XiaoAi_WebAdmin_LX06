/* Private composition of the ORIGINAL extension reader, CTL effective object,
 * record transaction and model registry. No production field/key/entry point.
 * Explicit lists and unique defaults retain their original source bindings.
 * Flow uses its explicit original typed owner, never the op carrier. */
struct rm_effective_spec {
    const char *script,*policy_field;
    unsigned scopes;
    int (*validate)(void *,const struct ext_settings_view *,const struct pp_plan *);
    void *context;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    const br_json *caps_snapshot; /* original save-only metadata, never runtime authority */
#endif
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    struct eo_saved_source *flow_source; /* borrowed original owner, same script/settings */
#endif
};
struct rm_effective_source {
    struct ext_settings_view saved;
    struct cfg defaults,effective;
    struct rm_binding bindings[RM_INTENTS];
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    struct rm_flow_source *flows[RM_INTENTS];
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    struct rs_source *rosters[RM_INTENTS];
#endif
    char ids[RM_INTENTS][65],config[2049],policy[2049];
    size_t count;
};
static void rm_effective_source_close(struct rm_effective_source *s) {
    if(!s)return;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    for(size_t i=0;i<RM_INTENTS;i++)rm_flow_close(s->flows[i]);
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    for(size_t i=0;i<RM_INTENTS;i++)if(s->rosters[i]){rs_close(s->rosters[i]);free(s->rosters[i]);}
#endif
    ext_settings_close(&s->saved);memset(s,0,sizeof(*s));free(s);
}
static void rm_effective_close(struct rm_chain *m) {
    for(size_t i=0;i<m->effective_count;i++)rm_effective_source_close(m->effective_sources[i]);
    memset(m->effective_sources,0,sizeof(m->effective_sources));m->effective_count=0;
}
static int rm_effective_live(struct rm_chain *m) {
    if(!m||m->canceled)return 0;
    for(size_t i=0;i<m->effective_count;i++) {
        struct rm_effective_source *s=m->effective_sources[i];
        if(!ext_settings_current(&s->saved))return 0;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
        for(size_t j=0;j<s->count;j++)if(s->flows[j]&&!rm_flow_current(s->flows[j]))return 0;
#endif
    }
    return 1;
}
static int rm_effective_config(struct rm_effective_source *s,const char *record,const char *field) {
    xz_json_doc *d=malloc(sizeof(*d));int rc=-1;
    if(!d||!field||!ext_ident(field)||!strcmp(field,CTL_RECORD_KEY)||
       ext_field_index(s->saved.schema,field)>=0||!flat_record(record)||
       !rm_json(d,record)||!ext_text(d,0,field,s->policy,sizeof(s->policy),1)||
       !rm_json(d,s->policy)||!rm_keys(d,0,"|recognition||channels||model_understanding|"))goto done;
    int t=xz_json_object_get(d,0,"model_understanding");
    if(t<0||d->tokens[t].type!=XZ_JSON_OBJECT)goto done;
    size_t n=d->tokens[t].end-d->tokens[t].start;if(n>=sizeof(s->config))goto done;
    memcpy(s->config,s->policy+d->tokens[t].start,n);s->config[n]=0;rc=0;
done:free(d);return rc;
}
#ifdef LX06_ROSTER_SELECTION_FIXTURE
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
/* Several disjoint scalar settings bindings still share ONE retained source.
 * Original rs selection reads saved/default values and enabled conditions;
 * PP retains user-value priority. No extra settings open, parser or list path. */
#include "parameter-scalar-caps.inc"
/* Validate declared source values for every exact argument reached by this
 * binding. Slot targets may reach several arguments; direct targets reach one. */
static int rm_effective_scalar_default_check(const struct ext_settings_view *saved,const struct pp_plan *p,
        const br_json *caps,int field,unsigned arguments,const char *raw) {
    if(!raw||!*raw)return 0;
    struct rs_cell cell={0};if(!rs_cell_value(saved->schema,field,raw,&cell))return -1;
    for(size_t a=0;a<p->args;a++)if(arguments&(1U<<a))
        if(pp_scalar_caps_default(caps,p,a,cell.value,cell.type))return -1;
    return ext_settings_current((struct ext_settings_view *)saved)?0:-1;
}
static int rm_effective_scalar_defaults(struct ext_settings_view *saved,struct pp_plan *p,
        const int *bindings,size_t count,const br_json *caps) {
    const xz_json_doc *d=&saved->schema->doc;unsigned targets=0;
    struct rs_values *values=calloc(1,sizeof(*values));if(!values)return -1;
    int rc=-1;
    for(size_t b=0;b<count;b++) {
        char id[33],source[80];unsigned arguments=0,slots=0,direct=0;
        if(!ext_text(d,bindings[b],"id",id,sizeof(id),1)||
           !ext_text(d,bindings[b],"source",source,sizeof(source),1)||strncmp(source,"settings.",9))goto done;
        int field=ext_field_index(saved->schema,source+9);if(field<0)goto done;
        const char *source_type=saved->schema->fields[field].type;
        int scalar_type=!strcmp(source_type,"text")||!strcmp(source_type,"select")?PP_SCALAR_STRING:
            !strcmp(source_type,"number")?PP_SCALAR_INT:!strcmp(source_type,"checkbox")?PP_SCALAR_BOOL:0;
        if(!scalar_type)goto done;
        int map=xz_json_object_get(d,bindings[b],"map");
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            int target=xz_json_object_get(d,q,"target");char kind[16],name[81];unsigned members=0;
            if(!ext_text(d,target,"kind",kind,sizeof(kind),1)||!ext_text(d,target,"name",name,sizeof(name),1)||
               xz_json_object_get(d,target,"item_field")>=0)goto done;
            if(!strcmp(kind,"slot")) {
                size_t f;for(f=0;f<p->fields;f++)if(!strcmp(p->field[f].name,name))break;
                if(f==p->fields||(slots&(1U<<f))||p->field[f].has_default||
                   (p->field[f].scalar_type&&p->field[f].scalar_type!=scalar_type))goto done;
                for(size_t a=0;a<p->args;a++)if(p->arg[a].field==(int)f)members|=1U<<a;
                if(!members)goto done;
                p->field[f].scalar_type=scalar_type;slots|=1U<<f;
            } else if(!strcmp(kind,"op_param")) {
                char app[81],op[81];
                if(!ext_text(d,target,"app",app,sizeof(app),1)||!ext_text(d,target,"op",op,sizeof(op),1)||
                   strcmp(app,p->app)||strcmp(op,p->op))goto done;
                size_t a;for(a=0;a<p->args;a++)if(!strcmp(p->arg[a].key,name))break;
                if(a==p->args)goto done;
                /* An unused default cannot declare or change a constant's
                 * type. The cell type still validates the default below. */
                if(p->arg[a].field>=0) {
                    if(p->arg[a].scalar_type&&p->arg[a].scalar_type!=scalar_type)goto done;
                    p->arg[a].scalar_type=scalar_type;
                }
                members=1U<<a;direct|=members;
            } else goto done;
            /* Reject overlaps by actual argument, even across slot/direct
             * syntax or when a disabled binding supplies no effective value. */
            if((arguments&members)||(targets&members))goto done;
            for(size_t a=0;a<p->args;a++)if((members&(1U<<a))&&p->arg[a].has_default)goto done;
            arguments|=members;
        }
        if(!arguments)goto done;targets|=arguments;
        char declared[2049];int token=saved->schema->fields[field].token;
        if(xz_json_object_get(d,token,"default")>=0&&
           (!ext_text(d,token,"default",declared,sizeof(declared),0)||
            rm_effective_scalar_default_check(saved,p,caps,field,arguments,declared)))goto done;
        if((saved->schema->saved_mask&(1U<<field))&&
           rm_effective_scalar_default_check(saved,p,caps,field,arguments,saved->schema->saved_values[field]))goto done;
        struct rs_source retained={0};retained.saved.dir=retained.saved.owner_lock=-1;
        if(rs_open_view(&retained,saved,id,""))goto done;
        memset(values,0,sizeof(*values));int selected=rs_select(&retained,NULL,values);rs_close(&retained);
        if(selected==RS_ASK)continue;
        if(selected!=RS_READY||values->array||values->count!=1)goto done;
        unsigned supplied_slots=0,supplied_direct=0;
        for(size_t c=0;c<values->rows[0].count;c++) {
            const struct rs_cell *cell=&values->rows[0].fields[c];
            if(cell->type!=scalar_type||!pp_text(cell->value,sizeof(p->field[0].default_value),0))goto done;
            if(!strcmp(cell->kind,"slot")) {
                size_t f;for(f=0;f<p->fields;f++)if(!strcmp(p->field[f].name,cell->key))break;
                if(f==p->fields||!(slots&(1U<<f))||(supplied_slots&(1U<<f)))goto done;
                supplied_slots|=1U<<f;p->field[f].has_default=1;strcpy(p->field[f].default_value,cell->value);
            } else if(!strcmp(cell->kind,"op_param")) {
                size_t a;for(a=0;a<p->args;a++)if(!strcmp(p->arg[a].key,cell->key))break;
                if(a==p->args||!(direct&(1U<<a))||(supplied_direct&(1U<<a)))goto done;
                supplied_direct|=1U<<a;
                /* Constants still require all default declarations to pass
                 * validation above, but never acquire an effective default. */
                if(p->arg[a].field>=0) {
                    p->arg[a].has_default=1;strcpy(p->arg[a].default_value,cell->value);
                }
            } else goto done;
        }
        if(supplied_slots!=slots||supplied_direct!=direct)goto done;
    }
    rc=ext_settings_current(saved)?0:-1;
done:memset(values,0,sizeof(*values));free(values);return rc;
}

#endif
/* Select a single explicit original default/list binding whose whole mapping
 * belongs to this plan. Never infer a role from names or borrow another op. */
static int rm_effective_roster(struct rm_effective_source *s,int fields,struct pp_plan *p,struct rm_binding *b,
        const struct rm_effective_spec *spec) {
    const xz_json_doc *d=&s->saved.schema->doc;
#ifndef LX06_PARAMETER_COMPLETION_FIXTURE
    (void)spec;
#endif
    char slot[17]="";int arrays=0;
    for(int k=d->tokens[fields].first_child;k>=0;) {
        int v=d->tokens[k].next_sibling;char type[16];
        if(!ext_text(d,v,"type",type,sizeof(type),1))return -1;
        if(!strcmp(type,"array")) {
            if(++arrays>1||!rm_string(d,k,slot,sizeof(slot)))return -1;
        }k=d->tokens[v].next_sibling;
    }
    int bindings=xz_json_object_get(d,0,"default_bindings"),chosen=-1;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    int scalar_bindings[PP_FIELDS];size_t scalar_count=0;
#endif
    if(bindings>=0)for(int t=d->tokens[bindings].first_child;t>=0;t=d->tokens[t].next_sibling) {
        int map=xz_json_object_get(d,t,"map"),relevant=0,foreign=0;
        if(map<0)return -1;
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            int target=xz_json_object_get(d,q,"target");char kind[16],name[81],app[81],op[81];int matches=0;
            if(!ext_text(d,target,"kind",kind,sizeof(kind),1)||!ext_text(d,target,"name",name,sizeof(name),1))return -1;
            if(!strcmp(kind,"slot")) {
                for(size_t f=0;f<p->fields;f++)if(!strcmp(p->field[f].name,name))matches=1;
            } else if(!strcmp(kind,"op_param")) {
                if(!ext_text(d,target,"app",app,sizeof(app),1)||!ext_text(d,target,"op",op,sizeof(op),1))return -1;
                if(!strcmp(app,p->app)&&!strcmp(op,p->op))
                    for(size_t a=0;a<p->args;a++)if(!strcmp(p->arg[a].key,name))matches=1;
            }
            if(matches)relevant++;else foreign++;
        }
        if(!relevant)continue;
        if(foreign)return -1;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
        if(scalar_count==PP_FIELDS)return -1;
        scalar_bindings[scalar_count++]=t;
        if(chosen<0)chosen=t;
#else
        if(chosen>=0)return -1;
        chosen=t;
#endif
    }
    if(chosen<0)return arrays?-1:0;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(scalar_count>1&&arrays)return -1;
    if(!arrays&&rm_effective_scalar_defaults(&s->saved,p,scalar_bindings,scalar_count,spec->caps_snapshot))return -1;
#endif
    char id[33],source[80];
    if(!ext_text(d,chosen,"id",id,sizeof(id),1)||!ext_text(d,chosen,"source",source,sizeof(source),1))return -1;
    if(arrays) {
        int slots=xz_json_object_get(d,0,"list_slots"),entry=xz_json_object_get(d,slots,slot);char linked[33];
        if(strncmp(source,"repeat_inputs.",14)||entry<0||
           !ext_text(d,entry,"binding",linked,sizeof(linked),1)||strcmp(linked,id))return -1;
        /* Model names feed only the explicitly mapped object-array argument. */
        int map=xz_json_object_get(d,chosen,"map");
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            int target=xz_json_object_get(d,q,"target");char kind[16],name[81],item[33];
            if(!ext_text(d,target,"kind",kind,sizeof(kind),1)||strcmp(kind,"op_param")||
               !ext_text(d,target,"name",name,sizeof(name),1)||
               !ext_text(d,target,"item_field",item,sizeof(item),1))return -1;
            size_t a;for(a=0;a<p->args;a++)if(!strcmp(name,p->arg[a].key))break;
            if(a==p->args||p->arg[a].field<0||strcmp(p->field[p->arg[a].field].name,slot))return -1;
        }
    } else if(strncmp(source,"settings.",9))return -1;
    struct rs_source *roster=calloc(1,sizeof(*roster));if(!roster)return -1;roster->saved.dir=-1;
    if(rs_open_view(roster,&s->saved,id,slot)){free(roster);return -1;}
    s->rosters[s->count]=roster;b->roster=roster;return 0;
}
#else
static int rm_effective_roster(struct rm_effective_source *s,int fields,struct pp_plan *p,struct rm_binding *b,
        const struct rm_effective_spec *spec) {
    (void)fields;(void)p;(void)b;(void)spec;
    const xz_json_doc *d=&s->saved.schema->doc;
    int defaults=xz_json_object_get(d,0,"default_bindings");
    return defaults>=0&&d->tokens[defaults].first_child>=0?-1:0;
}
#endif

#ifdef LX06_ROSTER_SELECTION_FIXTURE
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
/* Original declaration registry proves each absent RHS reference. No model
 * readiness, provider permission, inferred variable or caller allow-list. */
#include "ctl-completion-proof.inc"
static int rm_effective_completion_approve(struct ext_settings_view *view,const char *app,const struct cfg_row *row) {
    if(!view||!view->schema||!ext_settings_current(view))return -1;
    if(ctl_completion_schema_approve(view->schema,app,row))return -1;
    return ext_settings_current(view)?0:-1;
}
#endif
/* Called only after the ORIGINAL compiler/RHS parser produced this row. The
 * retained extension is the sole authority for every explicit list slot and
 * every member of its complete local row mapping. No caller allow-lists. */
static int rm_effective_list_approve(void *ctx,const char *key,const char *raw,
        const struct cfg_row *row,unsigned lists) {
    (void)raw;struct ext_settings_view *view=ctx;char app[33];
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    int completion=!!(lists&CFG_ROW_COMPLETION);lists&=~CFG_ROW_COMPLETION;
    if(completion) {
        if(!key||ctl_key(key,app)!=2||strlen(key)<4||strcmp(key+strlen(key)-4,"-CTL")||
           rm_effective_completion_approve(view,app,row))return -1;
        if(!lists)return 0;
    }
#endif
    if(!view||!view->schema||!ext_settings_current(view)||!key||ctl_key(key,app)!=2||
       strlen(key)<4||strcmp(key+strlen(key)-4,"-CTL")||
       !lists||(lists&~((1U<<row->ref_count)-1)))return -1;
    const xz_json_doc *d=&view->schema->doc;
    for(size_t r=0;r<row->ref_count;r++)if(lists&(1U<<r)) {
        int slots=xz_json_object_get(d,0,"list_slots"),slot=xz_json_object_get(d,slots,row->refs[r]);
        char id[33],source[80];
        if(slot<0||!ext_text(d,slot,"binding",id,sizeof(id),1))return -1;
        int binding=ext_registry_find(view->schema,"default_bindings",id);
        if(binding<0||!ext_text(d,binding,"source",source,sizeof(source),1)||strncmp(source,"repeat_inputs.",14)||
           ext_registry_find(view->schema,"repeat_inputs",source+14)<0)return -1;
        int map=xz_json_object_get(d,binding,"map"),mapped=0;
        if(map<0)return -1;
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            int target=xz_json_object_get(d,q,"target");char kind[16],target_app[81],op[81],name[81],item[33];
            if(!ext_text(d,target,"kind",kind,sizeof(kind),1)||strcmp(kind,"op_param")||
               !ext_text(d,target,"app",target_app,sizeof(target_app),1)||strcmp(target_app,app)||
               !ext_text(d,target,"op",op,sizeof(op),1)||strcmp(op,row->op)||
               !ext_text(d,target,"name",name,sizeof(name),1)||
               !ext_text(d,target,"item_field",item,sizeof(item),1))return -1;
            size_t a;for(a=0;a<row->arg_count;a++)if(!strcmp(name,row->args[a].key))break;
            if(a==row->arg_count||strcmp(row->args[a].ref,row->refs[r]))return -1;
            mapped++;
        }
        if(!mapped)return -1;
    }
    return ext_settings_current(view)?0:-1;
}
#else
static int rm_effective_list_approve(void *ctx,const char *key,const char *raw,
        const struct cfg_row *row,unsigned lists) {
    (void)ctx;(void)key;(void)raw;(void)row;(void)lists;return -1;
}
#endif

static int rm_effective_plan_fields(struct rm_effective_source *s,int fields,
        struct pp_plan *p,struct rm_binding *b) {
    const xz_json_doc *d=&s->saved.schema->doc;
    for(int k=d->tokens[fields].first_child;k>=0;) {
        int v=d->tokens[k].next_sibling;char type[16],norm[32];
        if(p->fields==PP_FIELDS||!rm_string(d,k,p->field[p->fields].name,17)||
           !ext_text(d,v,"type",type,sizeof(type),1)||
           !ext_text(d,v,"normalization",norm,sizeof(norm),0)||
           !rm_bool(d,v,"required",&p->field[p->fields].required))return -1;
        p->field[p->fields].completion=1;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
        int scalar_type=!strcmp(type,"string")?PP_SCALAR_STRING:!strcmp(type,"int")?PP_SCALAR_INT:
            !strcmp(type,"bool")?PP_SCALAR_BOOL:0;
        if(!strcmp(type,"enum")) {
            int values=xz_json_object_get(d,v,"values");char value[257];
            int kind=values<0?0:rm_enum_scalar(d,d->tokens[values].first_child,value);
            if(kind!=1&&kind!=2)return -1;
            scalar_type=kind==1?PP_SCALAR_STRING:PP_SCALAR_INT;
        }
        p->field[p->fields].scalar_type=scalar_type;
#endif
        if(!strcmp(norm,"date_iso8601"))b->deferred_date_fields|=1U<<p->fields;
        p->fields++;k=d->tokens[v].next_sibling;
    }
    return 0;
}
/* Project requirements only for the already-proven original mapping. The
 * declaration's field.required remains exact script metadata; only argument
 * requirements union the original caps. Complete schema/value validation is
 * still mandatory below, so an unmapped required target cannot invent a field. */
static int rm_effective_required(const struct rm_effective_spec *spec,struct pp_plan *p) {
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    if(!spec->caps_snapshot)return -1;
    for(size_t a=0;a<p->args;a++) {
        int required;
        if(br_caps_save_required(spec->caps_snapshot,p->app,p->op,p->arg[a].key,&required)!=BR_CAPS_OK)return -1;
        p->arg[a].required|=required;
    }
#else
    (void)spec;(void)p;
#endif
    return 0;
}
/* Build a plan only after matching a complete original effective CTL mapping.
 * No caller supplies an independent pp_plan or declaration JSON. */
static int rm_effective_binding(struct rm_effective_source *s,int token,
                                const struct rm_effective_spec *spec) {
    const xz_json_doc *d=&s->saved.schema->doc;
    if(s->count==RM_INTENTS)return -1;
    struct rm_binding *b=&s->bindings[s->count];struct pp_plan *p=&b->plan;
    int mapping=xz_json_object_get(d,token,"mapping"),fields=xz_json_object_get(d,token,"fields");
    char kind[16];
    if(!ext_text(d,token,"intent",s->ids[s->count],65,1)||
       !ext_text(d,mapping,"kind",kind,sizeof(kind),1)||strcmp(kind,"op")||
       !ext_text(d,mapping,"app",p->app,sizeof(p->app),1)||
       !ext_text(d,mapping,"op",p->op,sizeof(p->op),1)||fields<0)return -1;
    b->intent=s->ids[s->count];b->scopes=spec->scopes;strcpy(p->script,s->saved.name);
    if(rm_effective_plan_fields(s,fields,p,b))return -1;
    struct decl_table *table=malloc(sizeof(*table));struct expr_program *program=malloc(sizeof(*program));
    if(!table||!program){free(table);free(program);return -1;}
    int rc=-1;
    if(decl_compile_rows(&s->effective,p->app,table,rm_effective_list_approve,&s->saved)||table->source!=&s->effective)goto done;
    char row_key[81];int key_length=snprintf(row_key,sizeof(row_key),"LX06-%s-CTL",p->app);
    if(key_length<0||(size_t)key_length>=sizeof(row_key))goto done;
    for(char *q=row_key;*q;q++)if(*q>='a'&&*q<='z')*q=(char)(*q-'a'+'A');
    for(size_t candidate=0;candidate<table->count[DECL_CTL];candidate++) {
        const char *raw=decl_ctl_row(table,candidate);struct cfg_row row;
        struct lx06_match_candidate selected;
        if(!raw||cfg_parse_row_scoped(row_key,raw,&row,rm_effective_list_approve,&s->saved))goto done;
        if(strcmp(row.op,p->op))continue;
        memset(p->arg,0,sizeof(p->arg));p->args=row.arg_count;
        for(size_t f=0;f<p->fields;f++)p->field[f].captured=0;
        int match=1;
        for(size_t a=0;a<row.arg_count;a++) {
            struct pp_arg *arg=&p->arg[a];strcpy(arg->key,row.args[a].key);arg->field=-1;
            if(row.args[a].ref[0]) {
                size_t f;for(f=0;f<p->fields;f++)if(!strcmp(row.args[a].ref,p->field[f].name))break;
                if(f==p->fields){match=0;break;}
                arg->field=(int)f;arg->required=p->field[f].required;p->field[f].captured=1;
            } else {
                if(row.args[a].length>=sizeof(arg->constant)){match=0;break;}
                memcpy(arg->constant,raw+row.args[a].offset,row.args[a].length);arg->constant[row.args[a].length]=0;
            }
        }
        if(!match||!rm_mapping(d,mapping,p))continue;
        if(decl_candidate(table,DECL_CTL,candidate,s->saved.name,&selected)||
           lx06_expr_compile(selected.phrase,strlen(selected.phrase),program)||program->branches!=1)goto done;
        /* The same source must explicitly declare the same scalar/list shape.
         * An array model field cannot turn an old scalar capture into a list. */
        for(unsigned slot=0;slot<program->slots;slot++) {
            int field=xz_json_object_get(d,fields,program->names[slot]);char type[16];
            if(field<0||!ext_text(d,field,"type",type,sizeof(type),1)||
               !!program->lists[slot]!=!strcmp(type,"array"))goto done;
        }
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
        for(size_t f=0;f<p->fields;f++) {
            p->field[f].captured=0;
            for(unsigned q=0;q<program->slots;q++)if(!strcmp(p->field[f].name,program->names[q]))p->field[f].captured=1;
        }
#endif
        p->index=(int)candidate;p->line=selected.line;p->branch=program->syntax||program->slots?0:-1;
        /* The original mapping is exact, but online authority still belongs to
         * the owner. Callback receives this retained source/schema too. */
        if(rm_effective_required(spec,p)||rm_effective_roster(s,fields,p,b,spec))goto done;
        if(!spec->validate||spec->validate(spec->context,&s->saved,p)||!ext_settings_current(&s->saved))goto done;
        rc=0;break;
    }
done:free(table);free(program);if(!rc)s->count++;return rc;
}
#include "recognition-model-entry.inc"
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
static int rm_effective_flow_binding(struct rm_effective_source *s,int token,
        const struct rm_effective_spec *spec) {
    if(!spec->flow_source||s->count==RM_INTENTS)return -1;
    const xz_json_doc *d=&s->saved.schema->doc;
    int mapping=xz_json_object_get(d,token,"mapping");char name[129];
    if(!ext_text(d,token,"intent",s->ids[s->count],65,1)||
       !ext_text(d,mapping,"name",name,sizeof(name),1))return -1;
    struct rm_flow_source *flow=rm_flow_open(spec->flow_source,s->saved.script,
        s->ids[s->count],name,spec->scopes);
    if(!flow)return -1;
    s->flows[s->count]=flow;
    if(rm_flow_binding(flow,&s->bindings[s->count])||!ext_settings_current(&s->saved))return -1;
    s->count++;return 0;
}
#endif
static struct rm_effective_source *rm_effective_source_open(const struct rm_effective_spec *spec,
                                                            int owner_lock,const char *proposed) {
    if(!spec||!spec->script||!spec->scopes)return NULL;
    int entry=!(spec->scopes&~((1U<<DECL_OFFICIAL)|(1U<<DECL_LOCAL)));
    if(!entry&&spec->scopes!=(1U<<DECL_CTL))return NULL;
    struct rm_effective_source *s=calloc(1,sizeof(*s));if(!s)return NULL;s->saved.dir=-1;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    /* The original flow source already owns EX. Borrow that exact lock; do
     * not open a conflicting second lock or weaken source identity checks. */
    if(spec->flow_source) {
        if(!spec->flow_source->active||!spec->flow_source->owner)goto fail;
        if(owner_lock<0)owner_lock=spec->flow_source->lock;
    }
#endif
    if(ext_settings_open_impl(&s->saved,spec->script,owner_lock))goto fail;
    int fd=open(spec->script,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);SETTINGS_STAT st;
    int ok=fd>=0&&!SETTINGS_FSTAT(fd,&st)&&ext_settings_identity(&st,&s->saved.script_stat)&&
        !decl_read_fd_rows(fd,&s->defaults,rm_effective_list_approve,&s->saved);if(fd>=0)close(fd);if(!ok||!ext_settings_current(&s->saved))goto fail;
    struct ctl_map *map=calloc(1,sizeof(*map));if(!map)goto fail;
    const char *record=proposed?proposed:s->saved.raw;
    ok=!ctl_stored_map(record,map)&&!ctl_effective_rows(&s->defaults,map,&s->effective,rm_effective_list_approve,&s->saved);
    memset(map,0,sizeof(*map));free(map);if(!ok||rm_effective_config(s,record,spec->policy_field))goto fail;
    const xz_json_doc *d=&s->saved.schema->doc;
    int list=xz_json_object_get(d,0,"model_intents");if(list<0)goto fail;
    for(int t=d->tokens[list].first_child;t>=0;t=d->tokens[t].next_sibling) {
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
        int mapping=xz_json_object_get(d,t,"mapping");char kind[16];
        if(!ext_text(d,mapping,"kind",kind,sizeof(kind),1))goto fail;
        if(!strcmp(kind,"flow")) {
            if(rm_effective_flow_binding(s,t,spec))goto fail;
            continue;
        }
#endif
        if(entry?rm_effective_entry_binding(s,t,spec):rm_effective_binding(s,t,spec))goto fail;
    }
    if(!s->count||!ext_settings_current(&s->saved))goto fail;
    return s;
fail:rm_effective_source_close(s);return NULL;
}
static int rm_effective_prompt(void *ctx,int scope,const char *id,const char *override,char out[CFG_BYTES+1]) {
    struct rm_chain *m=ctx;(void)scope;
    for(int i=0;i<m->connections_count;i++)if(!strcmp(id,m->connections[i].id)) {
        const char *text=override&&*override?override:m->connections[i].prompt;
        if(rec_content(text)!=1)return -1;
        strcpy(out,text);return 0;
    }return -1;
}
static int rm_effective_load_impl(struct rm_chain *m,const struct rm_effective_spec *specs,size_t count,
        const struct rm_io *io,uint64_t epoch,uint64_t revision,int owner_lock,size_t target,const char *proposed) {
    if(!m||m->busy||m->connections_count||!specs||!count||count>RM_INTENTS)return -1;
    struct rm_effective_source *sources[RM_INTENTS]={0};struct rm_registry_input inputs[RM_INTENTS]={0};int rc=-1;
    for(size_t i=0;i<count;i++) {
        sources[i]=rm_effective_source_open(&specs[i],owner_lock,i==target?proposed:NULL);
        if(!sources[i]||(i&&strcmp(sources[0]->config,sources[i]->config)))goto done;
        inputs[i]=(struct rm_registry_input){.script=sources[i]->saved.name,.bindings=sources[i]->bindings,
            .count=sources[i]->count,.source=&sources[i]->saved};
    }
    if(rm_load_registry(m,sources[0]->config,inputs,count,io,epoch,revision))goto done;
    /* Connection order references must support their declared stage. */
    for(int i=0;i<m->ni;i++)if(!(m->connections[m->intent_order[i]].capabilities&1))goto loaded_fail;
    for(int i=0;i<m->ne;i++)if(!(m->connections[m->extract_order[i]].capabilities&2))goto loaded_fail;
    for(size_t i=0;i<count;i++) {m->effective_sources[m->effective_count++]=sources[i];sources[i]=NULL;}
    for(size_t i=0;i<count;i++) {
        struct rm_effective_source *s=m->effective_sources[i];
        for(size_t b=0;b<s->count;b++) {
            struct rec_record *r=NULL;
            const char *app=specs[i].scopes==(1U<<DECL_CTL)?s->bindings[b].plan.app:NULL;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
            /* A flow has no App/CTL-row identity. Its explicit owner consumes
             * rm_flow_prepare; legacy op-only callers remain unavailable. */
            if(s->bindings[b].mapping_kind==RM_MAPPING_FLOW)app=NULL;
#endif
            int invalid=rec_record_open_schema_rows_impl(s->saved.schema,&s->defaults,i==target&&proposed?proposed:s->saved.raw,
                specs[i].policy_field,app,
                rm_effective_prompt,rm_ready,m,&r,rm_effective_list_approve,&s->saved);
            rec_record_close(r);if(invalid||!rm_effective_live(m))goto loaded_fail;
        }
    }
    rc=0;goto done;
loaded_fail:rm_cancel(m);memset(m,0,sizeof(*m));
done:for(size_t i=0;i<count;i++)rm_effective_source_close(sources[i]);return rc;
}
static int rm_effective_load(struct rm_chain *m,const struct rm_effective_spec *specs,size_t count,
        const struct rm_io *io,uint64_t epoch,uint64_t revision) {
    return rm_effective_load_impl(m,specs,count,io,epoch,revision,-1,count,NULL);
}
/* Source/entry owner calls before its readiness check while holding its
 * original retained writer lock. All registry sources use the same original
 * store; every source still receives its own full current/identity check. */
static int rm_effective_bind_owner(struct rm_chain *m,int dir,int lock) {
    if(!m||m->busy||m->canceled)return -1;
    for(size_t i=0;i<m->effective_count;i++) {
        struct ext_settings_view *v=&m->effective_sources[i]->saved;
        if(ext_settings_bind_owner(v,dir,lock)){rm_cancel(m);return -1;}
    }
    return rm_effective_live(m)?0:-1;
}
struct rm_effective_edit {
    const struct rm_effective_spec *specs;size_t count,target;
    const struct rm_io *io;uint64_t epoch,revision;
    int lock;const char *policy;cfg_record_guard guard;void *context;
    struct rm_chain *validated;
};
static int rm_effective_edit_record(const char *current,char next[CFG_BYTES+1],void *opaque) {
    struct rm_effective_edit *e=opaque;
    if(!e->policy||strnlen(e->policy,2049)>2048||!cfg_utf8_valid(e->policy,strlen(e->policy)))return -1;
    if(rec_record_replace(current,e->specs[e->target].policy_field,e->policy,next))return -1;
    e->validated=calloc(1,sizeof(*e->validated));if(!e->validated)return -1;
    return rm_effective_load_impl(e->validated,e->specs,e->count,e->io,e->epoch,e->revision,
        e->lock,e->target,next);
}
static int rm_effective_edit_guard(void *opaque) {
    struct rm_effective_edit *e=opaque;
    return !e->validated||!rm_effective_live(e->validated)||!e->guard||e->guard(e->context)||
        !rm_effective_live(e->validated)?-1:0;
}
/* Caller already owns ORIGINAL checked directory/.lock. No nested lock, new
 * record, namespace, automatic model enabling or unapproved A14 disk key. */
static int rm_effective_save_locked(int dir,int lock,const struct rm_effective_spec *specs,size_t count,size_t target,
        const char *policy,const struct rm_io *io,uint64_t epoch,uint64_t revision,cfg_record_guard guard,void *ctx) {
    if(!specs||!count||count>RM_INTENTS||target>=count||!guard||!specs[target].script||
       !specs[target].policy_field||!ext_ident(specs[target].policy_field)||
       !strcmp(specs[target].policy_field,CTL_RECORD_KEY))return -1;
    const char *name=strrchr(specs[target].script,'/');name=name?name+1:specs[target].script;
    struct rm_effective_edit e={.specs=specs,.count=count,.target=target,.io=io,.epoch=epoch,.revision=revision,
        .lock=lock,.policy=policy,.guard=guard,.context=ctx};
    int rc=cfg_store_guarded_locked(dir,lock,name,rm_effective_edit_record,rm_effective_edit_guard,&e);
    if(e.validated){rm_cancel(e.validated);free(e.validated);}return rc;
}
