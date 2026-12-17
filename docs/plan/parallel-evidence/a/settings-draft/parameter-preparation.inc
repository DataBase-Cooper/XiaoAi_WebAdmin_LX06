/* HOST ONLY. Include in the existing A owner TU; raw values with scalar tags.
 * Same matched row/B, explicit mappings/defaults, owner caps interface only.
 * Optional roster composition retains the original settings record and keeps
 * local typed arrays separate from the scalar online export boundary. The
 * original WINDOW still owns the single reply budget. */
#include "parameter-preparation.h"
#ifdef LX06_ROSTER_SELECTION_FIXTURE
#include "roster-selection.inc"
static void pp_rows_close(struct pp_request*r) {
    if(r->roster){rs_close(r->roster);free(r->roster);r->roster=NULL;}
    memset(&r->rows,0,sizeof(r->rows));r->row_status=0;
    memset(&r->row_reply,0,sizeof(r->row_reply));r->row_reply_ready=0;
    memset(&r->row_target,0,sizeof(r->row_target));
    r->model_names_present=0;r->model_names_count=0;memset(r->model_names,0,sizeof(r->model_names));
    memset(r->model_names_span,0,sizeof(r->model_names_span));
}
static int pp_rows_build(struct pp_request*r) {
    if(!r->roster)return 0;
    const struct pp_plan*p=&r->plan;struct rs_source*s=r->roster;
    if(strcmp(s->saved.name,p->script))return -1;
    int field=-1;for(size_t i=0;i<p->fields;i++)if(!strcmp(p->field[i].name,s->slot))field=(int)i;
    if(field<0&&s->repeat>=0)return -1;
    const xz_json_doc*d=&s->saved.schema->doc;int map=xz_json_object_get(d,s->binding_token,"map");
    /* Resolve only explicit targets in this SAME plan; no app/op inference. */
    int complete=1;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    int required_missing=0;
#endif
    for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
        int t=xz_json_object_get(d,q,"target");char kind[24],name[81],app[81],op[81];
        ext_text(d,t,"kind",kind,sizeof(kind),1);ext_text(d,t,"name",name,sizeof(name),1);
        if(strcmp(kind,"slot")) {
            if(strcmp(kind,r->row_target.kind))return -1;
            if(!strcmp(kind,"op_param")) {
                ext_text(d,t,"app",app,sizeof(app),1);ext_text(d,t,"op",op,sizeof(op),1);
                if(strcmp(app,p->app)||strcmp(op,p->op)||strcmp(app,r->row_target.app)||strcmp(op,r->row_target.op))return -1;
            } else if(!strcmp(kind,"flow_input")||!strcmp(kind,"step_param")) {
                ext_text(d,t,"flow",app,sizeof(app),1);ext_text(d,t,"step",op,sizeof(op),0);
                if(strcmp(app,r->row_target.flow)||strcmp(op,r->row_target.step))return -1;
            } else return -1;
            size_t i;for(i=0;i<p->args;i++)if(!strcmp(p->arg[i].key,name))break;if(i==p->args)return -1;
            const struct pp_arg*a=&p->arg[i];const char*v=a->field<0?a->constant:r->field_values[a->field];
            if(!*v&&!a->has_default)complete=0;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
            if(!*v&&a->required&&!a->has_default)required_missing=1;
#endif
            /* A list capture is a selector, never an already supplied array. */
            if(xz_json_object_get(d,t,"item_field")>=0)complete=0;
        } else {
            size_t i;for(i=0;i<p->fields;i++)if(!strcmp(p->field[i].name,name))break;if(i==p->fields)return -1;
            if(!r->field_values[i][0])complete=0;
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
            if(!r->field_values[i][0]) {
                if(p->field[i].required)required_missing=1;
                for(size_t a=0;a<p->args;a++)
                    if(p->arg[a].field==(int)i&&p->arg[a].required&&!p->arg[a].has_default)required_missing=1;
            }
#endif
        }
    }
    memset(&r->rows,0,sizeof(r->rows));
    if(complete&&(s->repeat<0||field<0||!r->field_values[field][0])){r->row_status=RS_READY;return 0;}
    if(r->row_reply_ready){r->rows=r->row_reply;r->row_status=RS_READY;}
    else if(r->model_names_present) {
        const char *names[RS_ROWS];
        if(r->model_names_count>RS_ROWS)return -1;
        for(size_t i=0;i<r->model_names_count;i++)names[i]=r->model_names[i];
        r->row_status=rs_select_items(s,r->model_names_span,names,r->model_names_count,&r->rows);
    } else r->row_status=rs_select(s,field<0?NULL:r->field_values[field],&r->rows);
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
    /* A missing/disabled scalar default does not make an otherwise optional
     * target required. Preserve the original selector result and all errors;
     * arrays and list correction still follow their original path below. */
    if(s->repeat<0&&r->row_status==RS_ASK&&!required_missing) {
        r->row_status=RS_READY;return 0;
    }
#endif
    if(r->row_status<0) {
        r->row_failure=r->row_status;
        if(r->row_status==RS_UNKNOWN) {
            snprintf(r->row_notice,sizeof(r->row_notice),"%s不在名单里，请先到音箱后台添加信息后再试",r->rows.unknown);
            return -1;
        }
        strcpy(r->row_notice,r->row_status==RS_DUPLICATE?"同一项重复了，请重新选择":
            r->row_status==RS_LIMIT?"选择人数或长度不符合声明，请重新选择":
            r->row_status==RS_AMBIGUOUS?"名字存在歧义，请使用可区分的说法":"名单选择无效，请重新选择");
        if(r->reply_started||r->row_status==RS_STALE)return -1;
        r->row_status=RS_ASK;
    }
    if(r->row_status==RS_ASK) {
        if(!r->plan.prompt[0]) {
            char prompt[257];if(!ext_text(d,s->binding_token,"prompt",prompt,sizeof(prompt),0))return -1;
            strcpy(r->plan.prompt,*prompt?prompt:r->row_notice[0]?r->row_notice:"请选择名单中的项目");
        }
        if(r->rows.choices[0]) {
            size_t used=strlen(r->plan.prompt);
            if(!ext_buf(r->plan.prompt,sizeof(r->plan.prompt),&used,"：",3)||
               !ext_buf(r->plan.prompt,sizeof(r->plan.prompt),&used,r->rows.choices,strlen(r->rows.choices))) {
                r->row_failure=RS_LIMIT;strcpy(r->row_notice,"候选显示名超过本次询问容量，请直接说出所选项目");return -1;
            }
        }
        return 0;
    }
    r->row_failure=0;r->row_notice[0]=0;
    if(!r->rows.array) {
        for(size_t j=0;j<r->rows.rows[0].count;j++) {
            struct rs_cell*c=&r->rows.rows[0].fields[j];
            if(!strcmp(c->kind,"slot")) {
                for(size_t i=0;i<p->fields;i++)if(!strcmp(c->key,p->field[i].name)&&!r->field_values[i][0])strcpy(r->field_values[i],c->value);
            } else for(size_t i=0;i<p->args;i++) {
                const struct pp_arg*a=&p->arg[i];
                if(!strcmp(c->key,a->key)&&a->field>=0&&!r->field_values[a->field][0])strcpy(r->field_values[a->field],c->value);
            }
        }
    }return 0;
}
#endif
static int pp_text(const char *s,size_t cap,int empty) {
    size_t n=strnlen(s,cap);
    return n<cap&&(empty||n)&&cfg_utf8_valid(s,n);
}
static int pp_bool(int n) {return n==0||n==1;}
static int pp_name(const char *s) {
    size_t n=strnlen(s,17);if(!n||n>16)return 0;
    for(size_t i=0;i<n;i++)if((s[i]<'a'||s[i]>'z')&&s[i]!='_')return 0;
    return 1;
}
static int pp_capture_structure_mapped(const struct pp_plan *p,const struct wt1_dispatch *d,int b,
        const char (*captures)[17]) {
    if(!pp_text(p->script,sizeof(p->script),0)||!pp_text(p->prompt,sizeof(p->prompt),1)||
       !pp_text(d->script,sizeof(d->script),0)||strcmp(p->script,d->script)||
       !d->owner||!d->epoch||d->consumed||d->legacy||p->index!=d->match.index||
       p->line!=d->line||p->branch!=b||p->index<0||p->line<0||
       p->fields>PP_FIELDS||p->args>PP_ARGS||d->match.var_count<0||d->match.var_count>4||
       (d->match.kind!=LX06_MATCH_EXACT&&d->match.kind!=LX06_MATCH_TEMPLATE)||
       (d->match.kind==LX06_MATCH_EXACT?(b!=-1||d->match.var_count):b<0))return -1;
    if(captures)for(size_t i=p->fields;i<PP_FIELDS;i++)if(captures[i][0])return -1;
    for(int j=0;j<d->match.var_count;j++) {
        const struct lx06_match_var *v=&d->match.vars[j];
        if(!pp_name(v->name)||!pp_text(v->value,sizeof(v->value),0))return -1;
    }
    for(size_t i=0;i<p->fields;i++) {
        const struct pp_field *f=&p->field[i];
        if(!pp_name(f->name)||!pp_bool(f->captured)||!pp_bool(f->completion)||
           !pp_bool(f->required)||!pp_bool(f->has_default)||f->scalar_type<0||f->scalar_type>PP_SCALAR_BOOL||(!f->captured&&!f->completion)||
           (f->has_default&&!pp_text(f->default_value,sizeof(f->default_value),0)))return -1;
        for(size_t j=0;j<i;j++)if(!strcmp(f->name,p->field[j].name))return -1;
        if(captures&&(f->captured?!pp_name(captures[i]):captures[i][0]!=0))return -1;
        const char *capture=captures?captures[i]:f->name;
        int found=0;
        for(int j=0;j<d->match.var_count;j++)if(!strcmp(capture,d->match.vars[j].name))found++;
        if(found!=f->captured)return -1; /* defaults never repair an absent capture */
    }
    for(int j=0;j<d->match.var_count;j++) {
        const struct lx06_match_var *v=&d->match.vars[j];
        if(!pp_name(v->name)||!pp_text(v->value,sizeof(v->value),0))return -1;
        int found=0;
        for(size_t i=0;i<p->fields;i++)if(!strcmp(v->name,captures?captures[i]:p->field[i].name))found++;
        if(found!=1)return -1;
    }
    return 0;
}
static int pp_structure_mapped(const struct pp_plan *p,const struct wt1_dispatch *d,int b,
        const char (*captures)[17]) {
    if(pp_capture_structure_mapped(p,d,b,captures)||!pp_text(p->app,sizeof(p->app),0)||
       !pp_text(p->op,sizeof(p->op),0))return -1;
    for(size_t i=0;i<p->args;i++) {
        const struct pp_arg *a=&p->arg[i];
        if(!pp_text(a->key,sizeof(a->key),0)||!pp_bool(a->required)||!pp_bool(a->has_default)||a->scalar_type<0||a->scalar_type>PP_SCALAR_BOOL||
           a->field< -1||(a->field>=0&&(size_t)a->field>=p->fields)||
           (a->has_default&&!pp_text(a->default_value,sizeof(a->default_value),0)))return -1;
        for(size_t j=0;j<i;j++)if(!strcmp(a->key,p->arg[j].key))return -1;
        if(a->field==-1) {
            if(a->has_default||!pp_text(a->constant,sizeof(a->constant),0))return -1;
        } else if(a->constant[0]||(a->has_default&&p->field[a->field].has_default)||
                  (a->scalar_type&&p->field[a->field].scalar_type&&a->scalar_type!=p->field[a->field].scalar_type))return -1;
    }
    return 0;
}
static int pp_structure(const struct pp_plan *p,const struct wt1_dispatch *d,int b) {
    return pp_structure_mapped(p,d,b,NULL);
}
static int pp_fail(struct pp_request *r) {
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    pp_rows_close(r);
#endif
    /* Erase copied user fields/defaults even after a callback cancels. */
    memset(&r->plan,0,sizeof(r->plan));memset(&r->hit,0,sizeof(r->hit));
    memset(&r->values,0,sizeof(r->values));r->current=NULL;r->validate=NULL;
    memset(r->field_values,0,sizeof(r->field_values));
    r->context=NULL;r->busy=0;r->state=PP_FAILED;return -1;
}
static int pp_live(struct pp_request *r) {
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(r->roster&&!ext_settings_current(&r->roster->saved)) {
        r->row_failure=RS_STALE;strcpy(r->row_notice,"设置已更改，请重新发起请求");return 1;
    }
#endif
    return r->canceled||!r->current||r->current(r->context,&r->hit,r->plan.branch)||r->canceled;
}
static int pp_review(struct pp_request *r,int complete) {
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(r->roster&&(r->row_status<0||(complete&&r->row_status!=RS_READY)))return -1;
#endif
    if(pp_live(r)||!r->validate||r->validate(r->context,&r->plan,&r->values,complete)||
       pp_live(r))return -1;
    return 0;
}
static void pp_build_values(struct pp_request *r) {
    const struct pp_plan *p=&r->plan;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(pp_rows_build(r))r->row_status=RS_INVALID;
#endif
    memset(&r->values,0,sizeof(r->values));
    /* An op-parameter default never fills a separately required script
     * variable. Its own slot default or the one user reply must supply it. */
    for(size_t i=0;i<p->fields;i++)if(!r->field_values[i][0]&&p->field[i].required)
        r->values.missing_fields|=1u<<i;
    strcpy(r->values.app,p->app);strcpy(r->values.op,p->op);
    for(size_t i=0;i<p->args;i++) {
        const struct pp_arg *a=&p->arg[i];
        const char *v=a->field<0?a->constant:r->field_values[a->field];
        if(!v[0]&&a->has_default)v=a->default_value;
        if(v[0]) {
            size_t at=r->values.count++;
            struct decl_expr_param *out=&r->values.params[at];
            strcpy(out->key,a->key);strcpy(out->value,v);
            r->values.scalar_types[at]=a->scalar_type?a->scalar_type:a->field>=0&&p->field[a->field].scalar_type?
                p->field[a->field].scalar_type:PP_SCALAR_STRING;
        } else if(a->required)r->values.missing_args|=1u<<i;
    }
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(r->roster) {
        /* A captured list is only a selector, including while correction is
         * pending. Never present it to an original scalar validator as the
         * business array's value. The retained typed rows satisfy it later. */
        const xz_json_doc*d=&r->roster->saved.schema->doc;
        int map=xz_json_object_get(d,r->roster->binding_token,"map");
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            int target=xz_json_object_get(d,q,"target");char name[81];
            if(xz_json_object_get(d,target,"item_field")<0)continue;
            if(!ext_text(d,target,"name",name,sizeof(name),1))continue;
            for(size_t i=0;i<r->values.count;)if(!strcmp(r->values.params[i].key,name)) {
                memmove(&r->values.params[i],&r->values.params[i+1],(--r->values.count-i)*sizeof(r->values.params[0]));
                memmove(&r->values.scalar_types[i],&r->values.scalar_types[i+1],(r->values.count-i)*sizeof(r->values.scalar_types[0]));
                r->values.scalar_types[r->values.count]=0;
            }else i++;
            for(size_t i=0;i<p->args;i++)if(!strcmp(p->arg[i].key,name)&&p->arg[i].required)
                r->values.missing_args|=1U<<i;
        }
    }
    if(r->roster&&r->row_status==RS_READY) {
        if(r->model_names_present||r->rows.array)for(size_t i=0;i<p->fields;i++)
            if(!strcmp(p->field[i].name,r->roster->slot))r->values.missing_fields&=~(1U<<i);
        if(r->rows.array) {
            /* An array is never exposed as a scalar capture or JSON string. */
            for(size_t i=0;i<r->values.count;)if(!strcmp(r->values.params[i].key,r->rows.target)) {
                memmove(&r->values.params[i],&r->values.params[i+1],(--r->values.count-i)*sizeof(r->values.params[0]));
                memmove(&r->values.scalar_types[i],&r->values.scalar_types[i+1],(r->values.count-i)*sizeof(r->values.scalar_types[0]));
                r->values.scalar_types[r->values.count]=0;
            }else i++;
            for(size_t i=0;i<p->args;i++)if(!strcmp(p->arg[i].key,r->rows.target))r->values.missing_args&=~(1U<<i);
        } else for(size_t j=0;j<r->rows.rows[0].count;j++) {
            const struct rs_cell*c=&r->rows.rows[0].fields[j];
            for(size_t i=0;i<p->args;i++)if(strcmp(c->kind,"slot")&&!strcmp(p->arg[i].key,c->key)) {
                size_t k;for(k=0;k<r->values.count;k++)if(!strcmp(r->values.params[k].key,c->key))break;
                if(k==r->values.count&&k<PP_ARGS){strcpy(r->values.params[k].key,c->key);strcpy(r->values.params[k].value,c->value);r->values.scalar_types[k]=c->type;r->values.count++;}
                r->values.missing_args&=~(1U<<i);
            }
        }
    }
#endif
}
static int pp_start_impl(struct pp_request *r,const struct pp_plan *p,
        const struct wt1_dispatch *d,int b,pp_current current,pp_validate validate,void *ctx,
        unsigned proposed,const char (*fields)[257],const char (*captures)[17]) {
    if(!r||r->busy||r->state!=PP_EMPTY)return -1;
    r->busy=1;
    if(!p||!d||!current||!validate)return pp_fail(r);
    r->plan=*p;r->hit=*d;r->current=current;r->validate=validate;r->context=ctx;
    char captured[PP_FIELDS][17];
    if(captures){memcpy(captured,captures,sizeof(captured));captures=captured;}
    if(pp_structure_mapped(&r->plan,&r->hit,b,captures))return pp_fail(r);
    p=&r->plan;d=&r->hit; /* originals may change in owner callbacks */
    /* Model proposals use the same retained field container, before defaults
     * and the original whole-plan/caps review. They are never regex captures.
     * No mixed carrier, out-of-plan bit or undeclared completion is admitted. */
    if((proposed&&!fields)||(proposed&~((1U<<p->fields)-1))||
       (fields&&(d->match.var_count||captures)))return pp_fail(r);
    for(size_t i=0;i<p->fields;i++) {
        const struct pp_field *f=&p->field[i];
        for(int j=0;j<d->match.var_count;j++)
            if(!strcmp(captures?captures[i]:f->name,d->match.vars[j].name))
                strcpy(r->field_values[i],d->match.vars[j].value);
        if(proposed&(1U<<i)) {
            if(f->captured||!f->completion||!pp_text(fields[i],sizeof(r->field_values[i]),0))return pp_fail(r);
            strcpy(r->field_values[i],fields[i]);
        }
        if(!r->field_values[i][0]&&f->has_default)strcpy(r->field_values[i],f->default_value);
    }
    pp_build_values(r);
    int missing=!!(r->values.missing_fields||r->values.missing_args);
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(r->roster&&r->row_status==RS_ASK)missing=1;
#endif
    if(pp_review(r,!missing))return pp_fail(r);
    r->state=missing?PP_NEEDS_REPLY:PP_READY;r->busy=0;return 0;
}
static int pp_start(struct pp_request *r,const struct pp_plan *p,
        const struct wt1_dispatch *d,int b,pp_current current,pp_validate validate,void *ctx) {
    return pp_start_impl(r,p,d,b,current,validate,ctx,0,NULL,NULL);
}
/* Exact original captures mapped by the retained declaration owner. This
 * preserves semantic field/roster names and every byte of the real dispatch.
 * The complete bounded table is snapshotted before owner callbacks. */
static int pp_start_mapped(struct pp_request *r,const struct pp_plan *p,
        const struct wt1_dispatch *d,int b,pp_current current,pp_validate validate,void *ctx,
        const char captures[PP_FIELDS][17]) {
    if(!captures)return -1;
    return pp_start_impl(r,p,d,b,current,validate,ctx,0,NULL,captures);
}
#ifdef LX06_RECOGNITION_MODEL_FIXTURE
/* Only the validated model owner supplies proposals. The original dispatch
 * identity, source/caps callbacks and once-only export remain authoritative. */
static int pp_start_proposal(struct pp_request *r,const struct pp_plan *p,
        const struct wt1_dispatch *d,int b,pp_current current,pp_validate validate,void *ctx,
        unsigned present,const char fields[PP_FIELDS][257]) {
    if(!fields)return -1;
    return pp_start_impl(r,p,d,b,current,validate,ctx,present,fields,NULL);
}
#endif
static int pp_export_impl(struct pp_request *r,const struct wt1_dispatch *delivery,struct pp_values *out
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    ,struct rs_values *rows,pp_rows_validate validate_rows,void *rows_context
#endif
    ) {
    if(!r||r->busy||r->state!=PP_READY||!delivery||!out)return -1;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    if(r->roster&&r->rows.array&&(!rows||!validate_rows))return pp_fail(r);
#endif
    r->busy=1;
    /* Original take changes consumed only; no replaced capture/route is accepted.
     * Exact byte comparison is internal to the same original dispatch object. */
    struct wt1_dispatch same=*delivery;same.consumed=r->hit.consumed;
    if(delivery->consumed!=1||memcmp(&same,&r->hit,sizeof(same))||pp_review(r,1))return pp_fail(r);
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    /* Typed validation sees the SAME retained rows. It cannot grant source
     * liveness: cancellation or settings changes during the callback revoke
     * the whole result before either output is copied. */
    if(r->roster&&r->rows.array&&
       (validate_rows(rows_context,&r->plan,&r->values,&r->rows)||pp_live(r)))return pp_fail(r);
    if(rows) {memset(rows,0,sizeof(*rows));if(r->roster)*rows=r->rows;}
#endif
    *out=r->values;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    pp_rows_close(r);
#endif
    memset(&r->plan,0,sizeof(r->plan));memset(&r->hit,0,sizeof(r->hit));
    memset(&r->values,0,sizeof(r->values));r->current=NULL;r->validate=NULL;r->context=NULL;
    memset(r->field_values,0,sizeof(r->field_values));
    r->state=PP_CONSUMED;r->busy=0;return 0;
}
static int pp_export(struct pp_request *r,const struct wt1_dispatch *delivery,struct pp_values *out) {
    return pp_export_impl(r,delivery,out
#ifdef LX06_ROSTER_SELECTION_FIXTURE
        ,NULL,NULL,NULL
#endif
    );
}
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int pp_export_typed(struct pp_request *r,const struct wt1_dispatch *delivery,struct pp_values *out,
        struct rs_values *rows,pp_rows_validate validate_rows,void *context) {
    if(!rows)return -1;
    return pp_export_impl(r,delivery,out,rows,validate_rows,context);
}
#endif
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
/* Fixed bridge used by the original guard TU. Export performs original
 * READY/current/caps/identity/once checks before any final scalar sink. */
int pp_guard_export_consume(struct pp_request *r,const struct wt1_dispatch *delivery,
    int (*guard_current)(void *),void *guard_context,
    int (*sink)(void *,const struct wt1_dispatch *,const struct pp_values *),void *context) {
    struct pp_values values;
    if(!guard_current||!sink||pp_export(r,delivery,&values)||guard_current(guard_context))return -1;
    return sink(context,delivery,&values);
}
#endif
static void pp_cancel(struct pp_request *r) {
    if(!r)return;
    r->canceled=1;if(!r->busy)(void)pp_fail(r);
}
static int pp_dispose(struct pp_request *r) {
    if(!r||r->busy)return -1;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    pp_rows_close(r);
#endif
    memset(r,0,sizeof(*r));return 0;
}
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int pp_start_rows(struct pp_request*r,const struct pp_plan*p,const struct wt1_dispatch*d,int b,
    pp_current current,pp_validate validate,void*ctx,const char*script,const char*binding,const char*slot) {
    if(!p)return -1;
    struct rs_target target={0};strcpy(target.kind,"op_param");
    if(!pp_text(p->app,sizeof(p->app),0)||!pp_text(p->op,sizeof(p->op),0))return -1;
    strcpy(target.app,p->app);strcpy(target.op,p->op);
    return pp_start_rows_target(r,p,d,b,current,validate,ctx,script,binding,slot,&target);
}
static int pp_start_rows_target(struct pp_request*r,const struct pp_plan*p,const struct wt1_dispatch*d,int b,
    pp_current current,pp_validate validate,void*ctx,const char*script,const char*binding,const char*slot,const struct rs_target*target) {
    if(!r||r->busy||r->state!=PP_EMPTY||r->roster)return -1;
    if(!target||!pp_text(target->kind,sizeof(target->kind),0)||!pp_text(target->app,sizeof(target->app),1)||
       !pp_text(target->op,sizeof(target->op),1)||!pp_text(target->flow,sizeof(target->flow),1)||!pp_text(target->step,sizeof(target->step),1))return -1;
    r->row_target=*target;
    r->roster=calloc(1,sizeof(*r->roster));
    if(!r->roster||rs_open(r->roster,script,binding,slot))return pp_fail(r);
    return pp_start(r,p,d,b,current,validate,ctx);
}
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
static int pp_start_rows_retained_impl(struct pp_request*r,const struct pp_plan*p,const struct wt1_dispatch*d,int b,
    pp_current current,pp_validate validate,void*ctx,const struct rs_source*source,const struct rs_target*target,
    const char (*captures)[17]) {
    if(!r||r->busy||r->state!=PP_EMPTY||r->roster||!source||!p||!d||!target)return -1;
    if(!pp_text(target->kind,sizeof(target->kind),0)||!pp_text(target->app,sizeof(target->app),1)||
       !pp_text(target->op,sizeof(target->op),1)||!pp_text(target->flow,sizeof(target->flow),1)||
       !pp_text(target->step,sizeof(target->step),1))return -1;
    r->row_target=*target;r->roster=calloc(1,sizeof(*r->roster));
    if(!r->roster)return pp_fail(r);
    r->roster->saved.dir=r->roster->saved.owner_lock=-1;
    if(rs_retain(r->roster,source))return pp_fail(r);
    return pp_start_impl(r,p,d,b,current,validate,ctx,0,NULL,captures);
}
static int pp_start_rows_retained(struct pp_request*r,const struct pp_plan*p,const struct wt1_dispatch*d,int b,
    pp_current current,pp_validate validate,void*ctx,const struct rs_source*source,const struct rs_target*target) {
    return pp_start_rows_retained_impl(r,p,d,b,current,validate,ctx,source,target,NULL);
}
static int pp_start_rows_retained_mapped(struct pp_request*r,const struct pp_plan*p,const struct wt1_dispatch*d,int b,
    pp_current current,pp_validate validate,void*ctx,const struct rs_source*source,const struct rs_target*target,
    const char captures[PP_FIELDS][17]) {
    if(!captures)return -1;
    return pp_start_rows_retained_impl(r,p,d,b,current,validate,ctx,source,target,captures);
}
#endif
static int pp_rows_view(struct pp_request*r,struct rs_values*out) {
    if(!r||!out||r->busy||r->state!=PP_READY||!r->roster)return -1;
    r->busy=1;
    if(pp_review(r,1))return pp_fail(r);
    *out=r->rows;r->busy=0;return 0;
}
#endif
