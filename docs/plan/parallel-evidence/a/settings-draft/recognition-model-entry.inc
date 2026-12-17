/* Original extension model mapping -> entry preparation plan. Entry permission
 * is explicitly supplied by the original owner and checked against the same
 * saved policy; no CTL row or regex phrase is invented to enable an entry. */
static int rm_effective_entry_binding(struct rm_effective_source *s,int token,
        const struct rm_effective_spec *spec) {
    const xz_json_doc *d=&s->saved.schema->doc;
    if(s->count==RM_INTENTS||!spec->scopes||
       (spec->scopes&~((1U<<DECL_OFFICIAL)|(1U<<DECL_LOCAL))))return -1;
    struct rm_binding *b=&s->bindings[s->count];struct pp_plan *p=&b->plan;
    int mapping=xz_json_object_get(d,token,"mapping"),fields=xz_json_object_get(d,token,"fields");
    char kind[16];
    if(!ext_text(d,token,"intent",s->ids[s->count],65,1)||
       !ext_text(d,mapping,"kind",kind,sizeof(kind),1)||strcmp(kind,"op")||
       !ext_text(d,mapping,"app",p->app,sizeof(p->app),1)||
       !ext_text(d,mapping,"op",p->op,sizeof(p->op),1)||fields<0)return -1;
    b->intent=s->ids[s->count];b->scopes=spec->scopes;strcpy(p->script,s->saved.name);
    if(rm_effective_plan_fields(s,fields,p,b))return -1;
    int params=xz_json_object_get(d,mapping,"params");
    if(params<0||d->tokens[params].type!=XZ_JSON_OBJECT)return -1;
    for(int k=d->tokens[params].first_child;k>=0;) {
        int v=d->tokens[k].next_sibling;
        if(p->args==PP_ARGS)return -1;
        struct pp_arg *a=&p->arg[p->args];a->field=-1;
        if(!rm_string(d,k,a->key,sizeof(a->key)))return -1;
        if(d->tokens[v].type==XZ_JSON_STRING) {
            if(!rm_string(d,v,a->constant,sizeof(a->constant)))return -1;
        } else {
            char slot[17];
            if(!rm_keys(d,v,"|slot|")||!ext_text(d,v,"slot",slot,sizeof(slot),1))return -1;
            size_t f;for(f=0;f<p->fields;f++)if(!strcmp(slot,p->field[f].name))break;
            if(f==p->fields)return -1;
            a->field=(int)f;a->required=p->field[f].required;
        }
        p->args++;k=d->tokens[v].next_sibling;
    }
    /* Private original-PP projection identity, never a regex match/line. The
     * source/router exposes REC_MODEL_RESULT and MATCH_NONE to its caller. */
    p->index=(int)s->count;p->line=(int)s->count;p->branch=0;
    if(!rm_mapping(d,mapping,p)||rm_effective_required(spec,p)||rm_effective_roster(s,fields,p,b,spec)||
       !spec->validate||spec->validate(spec->context,&s->saved,p)||!ext_settings_current(&s->saved))return -1;
    s->count++;return 0;
}
