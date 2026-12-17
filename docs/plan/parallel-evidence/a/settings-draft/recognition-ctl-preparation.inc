/* A07 internal producer for existing CTL mappings. No model intent, synthetic
 * model result, new parser, wire field or persistent identity is introduced. */
struct rct_source {
    struct ext_settings_view saved;
    const br_json *caps_snapshot;
    char script[512];
    int extension;
};
static int rec_source_model_current(void *);
static int pp_name(const char *);
static int rec_source_list_approve(void *,const char *,const char *,const struct cfg_row *,unsigned);
static int rm_effective_scalar_defaults(struct ext_settings_view *,struct pp_plan *,const int *,size_t,const br_json *);

static void rct_close(struct rct_source *r) {
    if(!r)return;
    ext_settings_close(&r->saved);memset(r,0,sizeof(*r));free(r);
}
/* The original source has captured both files and its writer-lock description.
 * Parse the extension with its ORIGINAL reader on the revision-checked fd,
 * then decode the ORIGINAL captured record. An absent extension is valid for
 * legacy constants/captures, but cannot approve a missing reference/default. */
static int rct_captured(struct bound_source *b,void *ctx) {
    struct rec_source *s=ctx;struct rct_source *r=s->ctl_preparation;
    if(!r||!r->caps_snapshot||r->saved.schema||!b||!b->script)return -1;
    struct ext_settings_view *v=&r->saved;
    v->schema=calloc(1,sizeof(*v->schema));if(!v->schema)return -1;
    int fd=ctl_revision_open(b->scripts,s->name,b->script);
    if(fd<0)return -1;
    r->extension=ext_read(fd,v->schema);close(fd);
    if(r->extension<0)return -1;
    strcpy(v->name,s->name);strcpy(v->script,r->script);v->script_stat=b->script->stat;
    v->present=b->record.present;
    if(v->present)v->record_stat=b->record.stat;
    const char *raw=b->record.present?(const char *)b->record.bytes:"{}";
    if(strlen(raw)>=sizeof(v->raw)||ext_settings_decode(v->schema,raw))return -1;
    strcpy(v->raw,raw);
    v->dir=fcntl(b->store,F_DUPFD_CLOEXEC,0);v->owner_lock=fcntl(b->lock,F_DUPFD_CLOEXEC,0);
    if(v->dir<0||v->owner_lock<0||SETTINGS_FSTAT(v->dir,&v->dir_stat))return -1;
    if(r->extension) {
        /* Model declarations keep their existing registry/load path. This
         * producer supplies the missing legacy view, never an alternate one. */
        int intents=xz_json_object_get(&v->schema->doc,0,"model_intents");
        if(intents>=0&&v->schema->doc.tokens[intents].first_child>=0)return -1;
        if(!ext_settings_current(v))return -1;
    }
    return bound_source_current(b,s->name,b->owner,b->epoch);
}
static int rct_current(struct rct_source *r) {
    return !r||!r->saved.schema||(r->extension&&!ext_settings_current(&r->saved));
}
static int rct_field(struct pp_plan *p,const char *name,int captured) {
    if(!pp_name(name))return -1;
    for(size_t f=0;f<p->fields;f++)if(!strcmp(name,p->field[f].name)) {
        if(captured)p->field[f].captured=1;
        return (int)f;
    }
    if(p->fields==PP_FIELDS)return -1;
    struct pp_field *field=&p->field[p->fields];strcpy(field->name,name);
    field->captured=captured;field->completion=1;
    return (int)p->fields++;
}
/* Reuse the original scalar settings selector and its multi-binding checks.
 * Missing references already needed original compiler approval. All relevant
 * binding targets must belong to this exact mapping; no partial borrowing. */
static int rct_defaults(struct rct_source *r,struct pp_plan *p) {
    if(!r->extension)return 0;
    const xz_json_doc *d=&r->saved.schema->doc;
    int bindings=xz_json_object_get(d,0,"default_bindings"),selected[PP_FIELDS];size_t count=0;
    for(int b=bindings<0?-1:d->tokens[bindings].first_child;b>=0;b=d->tokens[b].next_sibling) {
        int map=xz_json_object_get(d,b,"map"),relevant=0,foreign=0;
        if(map<0)return -1;
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            int target=xz_json_object_get(d,q,"target");char kind[16],name[81],app[81],op[81];int matches=0;
            if(!ext_text(d,target,"kind",kind,sizeof(kind),1)||!ext_text(d,target,"name",name,sizeof(name),1))return -1;
            if(!strcmp(kind,"slot")) {
                for(size_t f=0;f<p->fields;f++)if(!strcmp(name,p->field[f].name))matches=1;
            } else if(!strcmp(kind,"op_param")) {
                if(!ext_text(d,target,"app",app,sizeof(app),1)||!ext_text(d,target,"op",op,sizeof(op),1))return -1;
                if(!strcmp(app,p->app)&&!strcmp(op,p->op))
                    for(size_t a=0;a<p->args;a++)if(!strcmp(name,p->arg[a].key))matches=1;
            }
            if(matches)relevant++;else foreign++;
        }
        if(!relevant)continue;
        if(foreign||count==PP_FIELDS)return -1;
        selected[count++]=b;
    }
    return count?rm_effective_scalar_defaults(&r->saved,p,selected,count,r->caps_snapshot):0;
}
/* Only original caps metadata selects a type for untyped CTL values. The
 * text stays byte-for-byte intact; the original scalar encoder and live caps
 * still validate it. A prior target's inferred type is not a source declaration
 * that can disambiguate a mixed enum on another argument. */
static int rct_scalar_types(const struct rct_source *r,struct pp_plan *p) {
    int source_types[PP_FIELDS],argument_types[PP_ARGS];unsigned argument_sources=0;
    if(!r||!p||p->fields>PP_FIELDS||p->args>PP_ARGS)return -1;
    for(size_t f=0;f<p->fields;f++)source_types[f]=p->field[f].scalar_type;
    for(size_t a=0;a<p->args;a++) {
        argument_types[a]=p->arg[a].scalar_type;
        if(argument_types[a]&&p->arg[a].field>=0&&(size_t)p->arg[a].field<p->fields)
            argument_sources|=1U<<p->arg[a].field;
    }
    for(size_t a=0;a<p->args;a++) {
        struct pp_arg *arg=&p->arg[a];unsigned mask=0;
        if(arg->field< -1||(arg->field>=0&&(size_t)arg->field>=p->fields)||
           br_caps_save_type_mask(r->caps_snapshot,p->app,p->op,arg->key,&mask)!=BR_CAPS_OK)return -1;
        int field_type=arg->field>=0?source_types[arg->field]:0;
        if(field_type&&argument_types[a]&&field_type!=argument_types[a])return -1;
        int type=argument_types[a]?argument_types[a]:field_type;
        if(!type) {
            if(mask==BR_CAPS_PARAM_STRING)type=PP_SCALAR_STRING;
            else if(mask==BR_CAPS_PARAM_INT)type=PP_SCALAR_INT;
            else if(mask==BR_CAPS_PARAM_BOOL)type=PP_SCALAR_BOOL;
            else return -1; /* mixed enum or unsupported scalar cannot guess */
        }
        unsigned member=type==PP_SCALAR_STRING?BR_CAPS_PARAM_STRING:
            type==PP_SCALAR_INT?BR_CAPS_PARAM_INT:type==PP_SCALAR_BOOL?BR_CAPS_PARAM_BOOL:0;
        if(!member||!(mask&member))return -1;
        if(arg->field>=0&&!(argument_sources&(1U<<arg->field))) {
            struct pp_field *field=&p->field[arg->field];
            if(field->scalar_type&&field->scalar_type!=type)return -1;
            field->scalar_type=type;
        }
        arg->scalar_type=type;
    }
    return 0;
}
static int rct_plan(struct rec_source *s,const struct wt1_dispatch *hit,
        const struct decl_expr_control *control,struct pp_plan *p) {
    struct rct_source *r=s->ctl_preparation;
    if(rct_current(r)||!s->record||s->record->table.source!=&s->record->cfg||
       strcmp(s->record->table.app,s->typed_app)||strcmp(hit->script,s->name)||hit->match.index<0)return -1;
    const struct decl_table *table=&s->record->table;
    const char *raw=decl_ctl_row(table,(size_t)hit->match.index);struct cfg_row row;
    char key[81];int n=snprintf(key,sizeof(key),"LX06-%s-CTL",s->typed_app);
    if(n<0||(size_t)n>=sizeof(key))return -1;
    for(char *q=key;*q;q++)if(*q>='a'&&*q<='z')*q=(char)(*q-'a'+'A');
    if(!raw||cfg_parse_row_scoped(key,raw,&row,rec_source_list_approve,s)||strcmp(row.op,control->op))return -1;
    struct lx06_match_candidate selected;struct expr_program *program=malloc(sizeof(*program));
    if(!program)return -1;
    int rc=-1;struct expr_branch branch;
    if(decl_candidate(table,DECL_CTL,(size_t)hit->match.index,s->name,&selected)||selected.line!=hit->line||
       lx06_expr_compile(selected.phrase,strlen(selected.phrase),program))goto done;
    int fixed=!program->syntax&&!program->slots;
    if(fixed?control->branch!=-1:control->branch<0||(unsigned)control->branch>=program->branches)goto done;
    if(lx06_expr_branch(program,fixed?0:(unsigned)control->branch,&branch)||branch.list_mask)goto done;
    memset(p,0,sizeof(*p));strcpy(p->script,s->name);strcpy(p->app,s->typed_app);strcpy(p->op,row.op);
    p->index=hit->match.index;p->line=hit->line;p->branch=control->branch;
    size_t captures=0;
    for(unsigned i=0;i<program->slots;i++)if(branch.slot_mask&(1U<<i)) {
        if(rct_field(p,program->names[i],1)<0)goto done;
        captures++;
    }
    if(hit->match.var_count<0||captures!=(size_t)hit->match.var_count)goto done;
    for(size_t a=0;a<row.arg_count;a++) {
        if(p->args==PP_ARGS)goto done;
        struct pp_arg *arg=&p->arg[p->args++];strcpy(arg->key,row.args[a].key);arg->field=-1;
        if(row.args[a].ref[0]) {
            arg->field=rct_field(p,row.args[a].ref,0);if(arg->field<0)goto done;
        } else {
            if(row.args[a].length>=sizeof(arg->constant))goto done;
            memcpy(arg->constant,raw+row.args[a].offset,row.args[a].length);arg->constant[row.args[a].length]=0;
        }
        if(br_caps_save_required(r->caps_snapshot,p->app,p->op,arg->key,&arg->required)!=BR_CAPS_OK)goto done;
    }
    if(rct_defaults(r,p)||rct_scalar_types(r,p)||rct_current(r))goto done;
    rc=0;
done:memset(program,0,sizeof(*program));free(program);return rc;
}
static int rct_prepare_selected(struct rec_source *s) {
    struct rec_model_window *w=&s->model;struct wt1_dispatch hit;struct decl_expr_control control;
    struct pp_plan *plan=calloc(1,sizeof(*plan));if(!plan)return -1;
    int rc=-1;
    if(!s->prepare_deterministic||!w->bound||w->observed||rec_source_model_current(s)||
       decl_expr_guard_preparation(s->retained.window,&hit,&control)||rct_plan(s,&hit,&control,plan))goto done;
    w->live=rec_source_model_current;w->source=s;w->delivery=hit;w->observed=1;
    rc=pp_start(&w->preparation,plan,&hit,control.branch,rec_model_pp_current,rec_model_pp_validate,w);
    if(rec_source_model_current(s)){pp_cancel(&w->preparation);rc=-1;}
done:memset(plan,0,sizeof(*plan));free(plan);return rc;
}
