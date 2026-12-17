/* Synthetic effective mapping/caps owner, real retained source and original
 * official instruction + dispatch_take. No actual capability or business op. */
#include "parameter-preparation.inc"
static struct pp_request ps;
static struct pp_plan ps_plan;
static struct pp_values ps_saved;
static int ps_valid=1,ps_mode,ps_current_calls,ps_reviews,ps_exports,ps_nested,ps_changed;
static int ps_current(void *ctx,const struct wt1_dispatch *d,int branch) {
    (void)ctx;(void)branch;ps_current_calls++;
    if(ps_mode==1)pp_cancel(&ps);
    if(ps_mode==2&&!ps_changed) {
        ps_changed=1;ps_nested=pp_start(&ps,&ps_plan,d,branch,ps_current,NULL,NULL);
    }
    if(ps_mode==3&&!ps_changed) {
        ps_changed=1;strcpy(ps_plan.arg[0].key,"changed");
        strcpy(ps_plan.field[0].default_value,"changed");
    }
    return !ps_valid||!rr||rec_router_check(rr)||d->owner!=3||d->epoch!=4;
}
/* Intentionally an OWNER STUB. No K3/caps implementation or fake readiness.
 * Shape/value refusal cases let tests verify fail-closed callback consumption. */
static int ps_validate(void *ctx,const struct pp_plan *p,const struct pp_values *v,int complete) {
    (void)ctx;ps_reviews++;
    if(ps_mode==4)return -1;
    if(ps_mode==5) {ps_valid=0;return 0;}
    if(ps_mode==6)pp_cancel(&ps);
    if(ps_mode==7&&!ps_changed) {
        ps_changed=1;struct pp_values tmp;
        ps_nested=pp_export(&ps,&ps.hit,&tmp);
    }
    if(ps_mode==8&&!ps_changed) {
        ps_changed=1;es_write(APPPERSIST "/other.sh","# changed\n",O_APPEND);
    }
    if(ps_mode==9&&complete&&ps_reviews>1)return -1;
    if(ps_mode==10&&!ps_changed) {ps_changed=1;ps_nested=pp_dispose(&ps);}
    if(strcmp(p->app,"demo")||strcmp(p->op,"perform"))return -1;
    for(size_t i=0;i<p->fields;i++)
        if(p->field[i].has_default&&!strcmp(p->field[i].default_value,"INVALID"))return -1;
    for(size_t i=0;i<p->args;i++)
        if(p->arg[i].has_default&&!strcmp(p->arg[i].default_value,"INVALID"))return -1;
    for(size_t i=0;i<v->count;i++)if(!strcmp(v->params[i].value,"INVALID"))return -1;
    return 0;
}
static int ps_prepare(void *ctx,const struct wt1_dispatch *d,int branch) {
    (void)ctx;
    if(pp_start(&ps,&ps_plan,d,branch,ps_current,ps_validate,NULL))return -1;
    return ps.state==PP_READY?0:-1;
}
static int ps_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;
    if(pp_export(&ps,d,&ps_saved))return -1;
    ps_exports++;return es_sink_rc;
}
int ps_event(const char *text,size_t size) {
    return oi_instruction_run(rr,text,size,oi_current,ps_prepare,ps_sink,NULL,&oi_call);
}
void ps_reset(void) {
    assert(!pp_dispose(&ps));memset(&ps_plan,0,sizeof(ps_plan));memset(&ps_saved,0,sizeof(ps_saved));
    ps_valid=1;ps_mode=ps_current_calls=ps_reviews=ps_exports=ps_nested=ps_changed=0;
}
void ps_set(const struct pp_plan *plan) {ps_plan=*plan;}
void ps_option(int option) {ps_mode=option;}
void ps_cancel(void) {pp_cancel(&ps);}
int ps_dispose(void) {return pp_dispose(&ps);}
int ps_start(void) {
    return rr?pp_start(&ps,&ps_plan,&rr->delivery,rr->branch,ps_current,ps_validate,NULL):-1;
}
int ps_missing_callback(int kind) {
    return pp_start(&ps,&ps_plan,&rr->delivery,rr->branch,
                    kind==1?NULL:ps_current,kind==2?NULL:ps_validate,NULL);
}
int ps_take(void) {return rec_router_take(rr,3,4,ps_sink,NULL);}
int ps_export_mutated(int kind) {
    struct wt1_dispatch d=ps.hit;d.consumed=1;
    if(kind==1)d.epoch++;
    else if(kind==2)d.match.vars[0].value[0]='x';
    else if(kind==3)d.script[0]='x';
    else if(kind==4)d.consumed=0;
    else if(kind==5)d.line++;
    return pp_export(&ps,&d,&ps_saved);
}
int ps_stat(int key) {
    int v[]={ps.state,ps_current_calls,ps_reviews,ps_exports,ps_nested,
        (int)ps.values.missing_fields,(int)ps.values.missing_args,ps.busy};
    return key<0||key>=8?-1:v[key];
}
void ps_values(struct pp_values *out) {*out=ps.values;}
void ps_output(struct pp_values *out) {*out=ps_saved;}
void ps_hit(struct wt1_dispatch *out) {*out=ps.hit;}
int ps_is_erased(void) {
    struct pp_plan plan={0};struct wt1_dispatch hit={0};struct pp_values values={0};
    return !memcmp(&plan,&ps.plan,sizeof(plan))&&!memcmp(&hit,&ps.hit,sizeof(hit))&&
        !memcmp(&values,&ps.values,sizeof(values))&&!ps.current&&!ps.validate&&!ps.context;
}
int ps_bad_capture(int kind) {
    struct wt1_dispatch d=rr->delivery;
    if(kind==1)memset(d.match.vars[0].name,'x',sizeof(d.match.vars[0].name));
    else if(kind==2)memset(d.match.vars[0].value,'x',sizeof(d.match.vars[0].value));
    else if(kind==3)d.match.var_count=5;
    else if(kind==4)d.match.kind=LX06_MATCH_INCOMPLETE;
    return pp_start(&ps,&ps_plan,&d,rr->branch,ps_current,ps_validate,NULL);
}
#ifdef PARAMETER_PREPARATION_RUNNER
static int ps_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=ps_fds();const char *names[]={"demo.sh","other.sh"};
    for(int i=0;i<60;i++)for(int fail=0;fail<3;fail++) {
        uh_init();rr_reset();oi_reset();ps_reset();wm_config(0,1,0,0);
        es_write(APPPERSIST "/demo.sh","# 小爱通道唤醒词: (播放 OR 点播){query}\nexit 2\n",O_TRUNC);
        es_write(APPPERSIST "/other.sh","# 小爱通道唤醒词: 其它\nexit 2\n",O_CREAT|O_TRUNC);
        assert(!rr_prepare(APPPERSIST,names,2));assert(!rr_final("点播 A B，C！"));
        strcpy(ps_plan.script,"demo.sh");strcpy(ps_plan.app,"demo");strcpy(ps_plan.op,"perform");
        ps_plan.index=0;ps_plan.line=0;ps_plan.branch=1;ps_plan.fields=2;ps_plan.args=2;
        strcpy(ps_plan.field[0].name,"query");ps_plan.field[0].captured=1;
        strcpy(ps_plan.field[1].name,"from");ps_plan.field[1].completion=1;
        strcpy(ps_plan.field[1].default_value,"示例默认");ps_plan.field[1].has_default=1;
        strcpy(ps_plan.arg[0].key,"value");ps_plan.arg[0].field=0;ps_plan.arg[0].required=1;
        strcpy(ps_plan.arg[1].key,"origin");ps_plan.arg[1].field=1;ps_plan.arg[1].required=1;
        if(fail==1)ps_plan.field[1].has_default=0;
        assert(!ps_start());assert(ps.state==(fail==1?PP_NEEDS_REPLY:PP_READY));
        if(fail==2)ps_mode=9;
        int rc=ps_take();assert((rc==0)==(fail==0));
        assert(ps_exports==(fail==0)&&es_matches==1);
        if(!fail) {
            assert(ps_saved.count==2&&!strcmp(ps_saved.params[0].value,"A B，C"));
            assert(!strcmp(ps_saved.params[1].value,"示例默认")&&ps_take()<0&&ps_is_erased());
        }
        assert(!ps_dispose());rr_release();assert(ps_fds()==before);
    }
    ps_reset();rr_reset();assert(!es_active&&!es_opens&&!es_closes);
    puts("scalar ready=60 pending=60 caps_recheck_refusal=60 single_match=1 FD_stable=1 no_ASR=1");
    return 0;
}
#endif
