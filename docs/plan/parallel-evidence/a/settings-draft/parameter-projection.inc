/* Include in the existing A owner TU after recognition-record and reply.
 * One rec_match call; compiler inspection is declaration validation only. */
#include "parameter-projection.h"
struct prp_selected {
    struct prp_rule rule;
    size_t captures;
    char names[EXPR_SLOTS][17];
};
struct prp_projection {
    struct pp_request *request;
    struct pp_plan plan;
    struct wt1_dispatch hit;
    const struct rec_record *record;
    prp_resolve resolve;
    void *context;
    rec_model_ready ready;
    void *policy_context;
    cfg_startup_approve startup;
    void *startup_context;
    pr_play play;
    void *play_context;
    struct prp_selected *selected;
    size_t count;
    int scope,busy;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    unsigned roster_paths;
#endif
};
static int prp_live(struct prp_projection *p) {
    struct pp_request *r=p->request;int scope=-1;
    if(!r||r->state!=PP_NEEDS_REPLY||memcmp(&r->plan,&p->plan,sizeof(p->plan))||
       memcmp(&r->hit,&p->hit,sizeof(p->hit))||pp_live(r))return -1;
    const struct rec_record *record=p->resolve(p->context,r,&scope);
    return pp_live(r)||record!=p->record||scope!=p->scope||
        !record||record->table.source!=&record->cfg;
}
static void prp_free(struct prp_projection *p) {
    if(!p)return;
    if(p->selected) {
        memset(p->selected,0,p->count*sizeof(*p->selected));free(p->selected);
    }
    memset(p,0,sizeof(*p));free(p);
}
static int prp_close(struct prp_projection *p) {
    if(!p)return 0;
    if(p->busy||(p->request&&p->request->busy))return -1;
    prp_free(p);return 0;
}
static int prp_rule_check(struct prp_projection *p,size_t index,
                          struct expr_program *program) {
    struct prp_selected *s=&p->selected[index];const struct prp_rule *rule=&s->rule;
    struct lx06_match_candidate candidate;
    if(rule->index<0||(size_t)rule->index>=p->record->table.count[p->scope]||
       !rule->count||rule->count>PP_FIELDS||
       decl_candidate(&p->record->table,(enum decl_scope)p->scope,(size_t)rule->index,
                      p->hit.script,&candidate)||candidate.line!=rule->line||
       lx06_expr_compile(candidate.phrase,strlen(candidate.phrase),program))return -1;
    int fixed=!program->syntax&&!program->slots;
    struct expr_branch branch;
    if(fixed?rule->branch!=-1:rule->branch<0||(unsigned)rule->branch>=program->branches)return -1;
    if(lx06_expr_branch(program,fixed?0:(unsigned)rule->branch,&branch))return -1;
    if(branch.list_mask) {
#ifdef LX06_ROSTER_SELECTION_FIXTURE
        if(!p->request->roster)return -1;
        for(unsigned i=0;i<program->slots;i++)if(branch.list_mask&(1U<<i)) {
            if(!p->startup){if(strcmp(program->names[i],p->request->roster->slot))return -1;}
            else {
                size_t k;for(k=0;k<rule->count;k++)if(!strcmp(rule->fields[k].capture,program->names[i])&&
                    !strcmp(rule->fields[k].target,p->request->roster->slot))break;
                if(k==rule->count)return -1;
            }
        }
#else
        return -1;
#endif
    }
    for(unsigned i=0;i<program->slots;i++)if(branch.slot_mask&(1u<<i))
        strcpy(s->names[s->captures++],program->names[i]);
    for(size_t i=0;i<rule->count;i++) {
        const struct prp_binding *b=&rule->fields[i];size_t j;
        if(!pp_name(b->target))return -1;
        for(j=0;j<p->plan.fields;j++)if(!strcmp(b->target,p->plan.field[j].name))break;
        if(j==p->plan.fields||!p->plan.field[j].completion)return -1;
        for(size_t k=0;k<i;k++)if(!strcmp(b->target,rule->fields[k].target))return -1;
        if(b->capture[0]) {
            if(!pp_name(b->capture)||b->constant[0])return -1;
            for(j=0;j<s->captures;j++)if(!strcmp(b->capture,s->names[j]))break;
            if(j==s->captures)return -1;
        } else if(!pp_text(b->constant,sizeof(b->constant),0))return -1;
    }
    /* Each bound candidate has exactly one rule per complete alternative.
     * Never repair a missing B using another branch's capture or constant. */
    size_t expected=fixed?1:program->branches,found=0;
    for(size_t i=0;i<p->count;i++)if(p->selected[i].rule.index==rule->index) {
        if(i!=index&&p->selected[i].rule.branch==rule->branch)return -1;
        found++;
    }
    return found==expected?0:-1;
}
static struct prp_projection *prp_open_common(struct pp_request *r,const struct prp_rule *rules,
    size_t count,prp_resolve resolve,void *ctx,rec_model_ready ready,void *policy_ctx,cfg_startup_approve startup,void *startup_context) {
    int roster=0;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    roster=r&&r->roster&&!rules&&!count;
#endif
    if(!r||r->busy||r->state!=PP_NEEDS_REPLY||r->reply_started||!rules||!count||
       count>PRP_RULES||!resolve) {
        if(!roster||!r||r->busy||r->state!=PP_NEEDS_REPLY||r->reply_started||!resolve)return NULL;
    }
    r->busy=1;
    struct prp_projection *p=calloc(1,sizeof(*p));struct expr_program *program=NULL;
    if(!p)goto fail;
    p->request=r;p->plan=r->plan;p->hit=r->hit;p->resolve=resolve;p->context=ctx;
    p->ready=ready;p->policy_context=policy_ctx;p->count=count;p->scope=-1;p->busy=1;
    p->startup=startup;p->startup_context=startup_context;
    p->selected=calloc(count?count:1,sizeof(*p->selected));program=malloc(sizeof(*program));
    if(!p->selected||!program)goto fail;
    /* Snapshot mapping bytes before any owner callback can run. */
    for(size_t i=0;i<count;i++)p->selected[i].rule=rules[i];
    if(pp_live(r))goto fail;
    p->record=resolve(ctx,r,&p->scope);
    if(!p->record||(p->scope!=DECL_OFFICIAL&&p->scope!=DECL_LOCAL&&p->scope!=DECL_CTL)||
       prp_live(p))goto fail;
    struct rec_effective effective;
    if((startup?rec_validate_startup(&p->record->table,&p->record->settings,ready,policy_ctx,&effective,NULL,startup_context,startup):
       rec_validate(&p->record->table,&p->record->settings,ready,policy_ctx,&effective))||
       prp_live(p)||!(effective.paths[p->scope]&(REC_FIXED_PATH|REC_REGEX_PATH)))goto fail;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    p->roster_paths=((effective.paths[p->scope]&REC_FIXED_PATH)?1U:0U)|((effective.paths[p->scope]&REC_REGEX_PATH)?2U:0U);
#endif
    for(size_t i=0;i<count;i++)if(prp_rule_check(p,i,program))goto fail;
    if(prp_live(p))goto fail;
    memset(program,0,sizeof(*program));free(program);r->busy=p->busy=0;return p;
fail:
    if(program){memset(program,0,sizeof(*program));free(program);}
    if(p)p->busy=0;
    prp_free(p);(void)pp_fail(r);return NULL;
}
static struct prp_projection *prp_open(struct pp_request *r,const struct prp_rule *rules,
        size_t count,prp_resolve resolve,void *ctx,rec_model_ready ready,void *policy_ctx) {
    return prp_open_common(r,rules,count,resolve,ctx,ready,policy_ctx,NULL,NULL);
}
static int prp_play_guard(void *ctx,const char *prompt,uint64_t *completed) {
    struct prp_projection *p=ctx;
    if(!p->busy||!p->play||prp_live(p)||p->play(p->play_context,prompt,completed)||
       prp_live(p))return -1;
    return 0;
}
static int prp_begin(struct prp_projection *p,struct pr_reply *reply,int *budget,
    pr_play play,void *ctx,const struct lx06_listen_asr *asr,unsigned start,unsigned max,uint64_t now) {
    if(!p||p->busy||!play)return -1;
    p->busy=1;p->play=play;p->play_context=ctx;
    int rc=pr_begin(reply,p->request,budget,prp_play_guard,prp_recognize,p,asr,start,max,now);
    p->play=NULL;p->play_context=NULL;p->busy=0;return rc;
}
static int prp_recognize(void *ctx,const char *text,const struct pp_request *r,
                          struct pr_answer *out) {
    struct prp_projection *p=ctx;
    if(!p||p->busy||r!=p->request||!r->busy||!out)return -1;
    p->busy=1;int rc=-1;struct rec_result result;struct pr_answer answer={0};
#if defined(LX06_ROSTER_SELECTION_FIXTURE) && defined(LX06_ROSTER_MATCHER_COMPOSITION)
    if(r->roster&&!p->count) {
        /* The original once-only reply/window remains the consumer. Retain the
         * typed choice on that request; never concatenate business fields. */
        struct rs_values rows={0};
        if(prp_live(p))goto done;
        int choice=rs_answer_paths(r->roster,text,&rows,p->roster_paths);
        if(choice!=RS_READY) {
            p->request->row_failure=choice;
            if(choice==RS_UNKNOWN)snprintf(p->request->row_notice,sizeof(p->request->row_notice),
                "%s不在名单里，请先到音箱后台添加信息后再试",rows.unknown);
            goto done;
        }
        if(prp_live(p)||!pp_text(text,257,0))goto done;
        size_t i;for(i=0;i<r->plan.fields;i++)if(!strcmp(r->plan.field[i].name,r->roster->slot)&&r->plan.field[i].completion)break;
        if(i==r->plan.fields)goto done;
        answer.match.kind=LX06_MATCH_TEMPLATE;answer.match.index=r->hit.match.index;answer.branch=r->plan.branch;
        answer.count=1;strcpy(answer.field[0].name,r->roster->slot);strcpy(answer.field[0].value,text);
        p->request->row_reply=rows;p->request->row_reply_ready=1;*out=answer;rc=0;goto done;
    }
#endif
    if(prp_live(p)||(p->startup?rec_match_startup_impl(&p->record->table,&p->record->settings,p->ready,
        p->policy_context,(enum decl_scope)p->scope,p->hit.script,text,&result,p->ready,NULL,p->startup_context,p->startup):
        rec_match(&p->record->table,&p->record->settings,p->ready,
        p->policy_context,(enum decl_scope)p->scope,p->hit.script,text,&result))||prp_live(p)||
       result.status!=REC_DETERMINISTIC)goto done;
    const struct prp_selected *selected=NULL;
    for(size_t i=0;i<p->count;i++) {
        const struct prp_rule *rule=&p->selected[i].rule;
        if(rule->index==result.match.index&&
           rule->branch==result.branch){selected=&p->selected[i];break;}
    }
    if(!selected||result.match.var_count<0||
       (size_t)result.match.var_count!=selected->captures)goto done;
    for(size_t i=0;i<selected->captures;i++) {
        int found=0;
        for(int j=0;j<result.match.var_count;j++)
            if(!strcmp(selected->names[i],result.match.vars[j].name))found++;
        if(found!=1)goto done;
    }
    answer.match=result.match;answer.branch=result.branch;answer.count=selected->rule.count;
    for(size_t i=0;i<answer.count;i++) {
        const struct prp_binding *b=&selected->rule.fields[i];const char *value=b->constant;
        if(b->capture[0]) {
            int j;
            for(j=0;j<result.match.var_count;j++)if(!strcmp(b->capture,result.match.vars[j].name))break;
            if(j==result.match.var_count)goto done;
            value=result.match.vars[j].value;
        }
        if(!pp_text(value,257,0))goto done;
        strcpy(answer.field[i].name,b->target);strcpy(answer.field[i].value,value);
    }
    if(prp_live(p))goto done;
    *out=answer;rc=0;
done:
    memset(&answer,0,sizeof(answer));p->busy=0;return rc;
}

#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
static int prp_ctl_mapping(const struct pp_plan *plan,const struct cfg_row *row,const char *raw) {
    if(strcmp(plan->op,row->op)||plan->args!=row->arg_count)return 0;
    for(size_t a=0;a<plan->args;a++) {
        const struct pp_arg *arg=&plan->arg[a];size_t b;
        for(b=0;b<row->arg_count;b++)if(!strcmp(arg->key,row->args[b].key))break;
        if(b==row->arg_count)return 0;
        if(arg->field>=0) {
            if((size_t)arg->field>=plan->fields||strcmp(row->args[b].ref,plan->field[arg->field].name))return 0;
        } else if(row->args[b].ref[0]||strlen(arg->constant)!=row->args[b].length||
            memcmp(arg->constant,raw+row->args[b].offset,row->args[b].length))return 0;
    }
    return 1;
}
static struct prp_projection *prp_open_ctl(struct pp_request *r,const struct rec_record *record,
    cfg_list_approve approve,void *approval_context,prp_resolve resolve,void *context,
    rec_model_ready ready,void *policy_context) {
    if(!r||r->busy||r->state!=PP_NEEDS_REPLY||r->reply_started||!record||
       record->table.source!=&record->cfg||strcmp(record->table.app,r->plan.app)||!approve||!resolve)return NULL;
    unsigned missing=r->values.missing_fields;
    for(size_t a=0;a<r->plan.args;a++)if(r->values.missing_args&(1U<<a)) {
        if(r->plan.arg[a].field<0||(size_t)r->plan.arg[a].field>=r->plan.fields)return NULL;
        missing|=1U<<r->plan.arg[a].field;
    }
    if(!missing||(missing&~((1U<<r->plan.fields)-1)))return NULL;
    for(size_t f=0;f<r->plan.fields;f++)if((missing&(1U<<f))&&
        (!r->plan.field[f].completion||r->field_values[f][0]))return NULL;
    struct prp_rule *rules=calloc(PRP_RULES,sizeof(*rules));
    struct expr_program *program=malloc(sizeof(*program));
    struct prp_projection *result=NULL;size_t count=0;
    if(!rules||!program)goto done;
    char key[81];int n=snprintf(key,sizeof(key),"LX06-%s-CTL",r->plan.app);
    if(n<0||(size_t)n>=sizeof(key))goto done;
    for(char *p=key;*p;p++)if(*p>='a'&&*p<='z')*p=(char)(*p-'a'+'A');
    r->busy=1;
    if(pp_live(r))goto done;
    for(size_t i=0;i<record->table.count[DECL_CTL];i++) {
        const char *raw=decl_ctl_row(&record->table,i);struct cfg_row row;struct lx06_match_candidate candidate;
        if(!raw||cfg_parse_row_scoped(key,raw,&row,approve,approval_context)||pp_live(r))goto done;
        if(!prp_ctl_mapping(&r->plan,&row,raw))continue;
        if(decl_candidate(&record->table,DECL_CTL,i,r->hit.script,&candidate)||
           lx06_expr_compile(candidate.phrase,strlen(candidate.phrase),program))goto done;
        int fixed=!program->syntax&&!program->slots,complete=1;
        for(unsigned b=0;b<program->branches;b++) {
            struct expr_branch branch;if(lx06_expr_branch(program,b,&branch))goto done;
            if(branch.list_mask){complete=0;break;}
            for(size_t f=0;f<r->plan.fields;f++)if(missing&(1U<<f)) {
                unsigned q;for(q=0;q<program->slots;q++)if(!strcmp(program->names[q],r->plan.field[f].name))break;
                if(q==program->slots||!(branch.slot_mask&(1U<<q))){complete=0;break;}
            }
            if(!complete)break;
        }
        if(!complete)continue; /* Never borrow another branch's captures. */
        if(program->branches>PRP_RULES-count)goto done;
        for(unsigned b=0;b<program->branches;b++) {
            struct prp_rule *rule=&rules[count++];rule->index=(int)i;rule->line=candidate.line;rule->branch=fixed?-1:(int)b;
            for(size_t f=0;f<r->plan.fields;f++)if(missing&(1U<<f)) {
                struct prp_binding *binding=&rule->fields[rule->count++];
                strcpy(binding->target,r->plan.field[f].name);strcpy(binding->capture,r->plan.field[f].name);
            }
        }
    }
    if(!count||pp_live(r))goto done;
    r->busy=0;result=prp_open(r,rules,count,resolve,context,ready,policy_context);
done:
    r->busy=0;free(program);free(rules);return result;
}
#endif
